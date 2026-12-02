"""Strict aggregation of one P8 Actions cohort.

The command consumes only curve artifacts produced by ``bench.p8_multiseed``.  It re-audits
each curve, keeps failure records in the combined JSONL, and passes the saved full plan to the
existing cluster analysis.  It never builds or starts a benchmark process.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import io
import json
import os
import re
import shutil
import stat
import subprocess
import zipfile
from collections.abc import Mapping, Sequence
from dataclasses import replace
from pathlib import Path
from posixpath import normpath
from typing import Any

from bench import p8_multiseed as p8

SHA40 = re.compile(r"[0-9a-f]{40}\Z")
SHA256 = re.compile(r"(?:sha256:)?[0-9a-f]{64}\Z")
ARTIFACT_METADATA = ".artifact-metadata.json"
PROVIDER_CATALOG = "_provider-artifact-catalog.json"
WORKFLOW_PATH = ".github/workflows/p8-multiseed.yml"
# The report job handles large raw JSONL archives; these are integrity/resource guards, not
# truncation limits.  A larger archive is rejected before extraction and must be investigated.
MAX_PROVIDER_ZIP_BYTES = 4 * 1024 * 1024 * 1024
MAX_EXTRACTED_BYTES = 16 * 1024 * 1024 * 1024


def _source(value: str, label: str) -> str:
    if not isinstance(value, str) or SHA40.fullmatch(value) is None:
        raise ValueError(f"{label} is not an exact lowercase source SHA")
    return value


def validate_workflow_identity(workflow_ref: str | None, workflow_head_sha: str | None) -> None:
    if workflow_ref is not None and (not isinstance(workflow_ref, str) or not workflow_ref.strip()):
        raise ValueError("workflow_ref must be a non-empty GitHub workflow reference")
    if workflow_head_sha is not None:
        _source(workflow_head_sha, "workflow_head_sha")


def _digest(value: Any, label: str) -> str:
    if not isinstance(value, str) or SHA256.fullmatch(value) is None:
        raise ValueError(f"{label} is not a lowercase SHA256")
    return value


def _same_provider_field(
    actual: Mapping[str, Any], expected: Mapping[str, Any], field: str, label: str
) -> None:
    if actual.get(field) != expected.get(field):
        raise ValueError(f"{label} does not match the trusted GitHub artifact catalog: {field}")


def _safe_zip_member(name: str) -> str:
    if not isinstance(name, str) or not name or "\\" in name or name.startswith("/"):
        raise ValueError(f"unsafe artifact ZIP member name: {name!r}")
    normalized = normpath(name)
    if normalized in ("", ".") or normalized == ".." or normalized.startswith("../"):
        raise ValueError(f"unsafe artifact ZIP member name: {name!r}")
    return normalized


def extract_verified_zip(
    data: bytes,
    *,
    destination: Path,
    provider_digest: str,
    provider_size: int | None = None,
) -> dict[str, Any]:
    """Verify a GitHub artifact ZIP and extract every member without path traversal."""
    digest = "sha256:" + hashlib.sha256(data).hexdigest()
    if len(data) > MAX_PROVIDER_ZIP_BYTES:
        raise ValueError("provider artifact ZIP exceeds the explicit report safety limit")
    if _digest(provider_digest, "provider artifact digest") != provider_digest:
        raise ValueError("provider artifact digest is malformed")
    if provider_digest != digest:
        raise ValueError("downloaded artifact ZIP does not match the provider digest")
    if provider_size is not None and provider_size != len(data):
        raise ValueError("downloaded artifact ZIP size does not match provider metadata")
    if destination.exists():
        raise ValueError(f"refusing to overwrite existing artifact directory: {destination}")
    destination.mkdir(parents=True)
    member_hashes: dict[str, str] = {}
    seen: set[str] = set()
    extracted_bytes = 0
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            for info in archive.infolist():
                member = _safe_zip_member(info.filename)
                if member in seen:
                    raise ValueError(f"duplicate artifact ZIP member: {member}")
                seen.add(member)
                mode = (info.external_attr >> 16) & 0o170000
                if mode == stat.S_IFLNK:
                    raise ValueError(f"symbolic link in artifact ZIP: {member}")
                target = destination.joinpath(*member.split("/"))
                if not target.is_relative_to(destination):
                    raise ValueError(f"artifact ZIP member escapes destination: {member}")
                if info.is_dir():
                    target.mkdir(parents=True, exist_ok=True)
                    continue
                target.parent.mkdir(parents=True, exist_ok=True)
                declared_size = info.file_size
                if not isinstance(declared_size, int) or declared_size < 0:
                    raise ValueError(f"invalid declared ZIP member size: {member}")
                if (
                    declared_size > MAX_EXTRACTED_BYTES
                    or extracted_bytes + declared_size > MAX_EXTRACTED_BYTES
                ):
                    raise ValueError(
                        "declared extracted provider artifact exceeds "
                        "the explicit report safety limit"
                    )
                payload = archive.read(info)
                if len(payload) != declared_size:
                    raise ValueError(f"ZIP member size changed during extraction: {member}")
                extracted_bytes += len(payload)
                if extracted_bytes > MAX_EXTRACTED_BYTES:
                    raise ValueError(
                        "extracted provider artifact exceeds the explicit report safety limit"
                    )
                target.write_bytes(payload)
                member_hashes[member] = hashlib.sha256(payload).hexdigest()
    except zipfile.BadZipFile as error:
        shutil.rmtree(destination, ignore_errors=True)
        raise ValueError("downloaded artifact is not a valid ZIP") from error
    except Exception:
        shutil.rmtree(destination, ignore_errors=True)
        raise
    return {
        "provider_digest": provider_digest,
        "provider_size": len(data),
        "member_hashes": member_hashes,
    }


def validate_curve_catalog(
    entries: Sequence[Mapping[str, Any]], expected_curves: Sequence[str]
) -> None:
    expected = list(expected_curves)
    if any(not isinstance(entry, Mapping) for entry in entries):
        raise ValueError("P8 curve catalog has a malformed entry")
    names = [entry.get("curve") for entry in entries]
    if (
        len(names) != len(expected)
        or len(set(names)) != len(names)
        or sorted(names) != sorted(expected)
    ):
        raise ValueError("P8 curve catalog is missing, duplicated, renamed, or has an extra curve")
    if any(not isinstance(name, str) or not name for name in names):
        raise ValueError("P8 curve catalog has a malformed curve name")


def validate_artifact_metadata(
    entries: Sequence[Mapping[str, Any]],
    *,
    expected_curves: Sequence[str],
    measured_source: str,
    workflow_run: int,
    attempt: int,
    provider_entries: Sequence[Mapping[str, Any]] | None = None,
) -> None:
    source = _source(measured_source, "measured_source")
    validate_curve_catalog(entries, expected_curves)
    provider_by_curve: dict[str, Mapping[str, Any]] = {}
    if provider_entries is not None:
        validate_curve_catalog(provider_entries, expected_curves)
        provider_by_curve = {entry["curve"]: entry for entry in provider_entries}
    ids: set[int] = set()
    for entry in entries:
        curve = entry["curve"]
        if not isinstance(entry.get("artifact_id"), int) or isinstance(entry["artifact_id"], bool):
            raise ValueError(f"invalid artifact id for {curve}")
        if entry["artifact_id"] <= 0:
            raise ValueError(f"invalid artifact id for {curve}")
        if entry["artifact_id"] in ids:
            raise ValueError(f"duplicate provider artifact id for {curve}")
        ids.add(entry["artifact_id"])
        _digest(entry.get("github_digest"), f"{curve}.github_digest")
        if (
            entry.get("source_sha") != source
            or entry.get("workflow_run") != workflow_run
            or entry.get("run_attempt") != attempt
        ):
            raise ValueError(f"artifact provenance mismatch for {curve}")
        name = entry.get("artifact_name")
        if not isinstance(name, str) or source not in name or curve not in name:
            raise ValueError(f"artifact name mismatch for {curve}")
        inventory = entry.get("inventory")
        if not isinstance(inventory, Mapping):
            raise ValueError(f"missing inventory metadata for {curve}")
        expected_run = f"p8-{workflow_run}-{attempt}-{curve}"
        if inventory.get("source_sha") != source or inventory.get("run_id") != expected_run:
            raise ValueError(f"inventory provenance mismatch for {curve}")
        if provider_entries is not None:
            provider = provider_by_curve[curve]
            for field in ("artifact_id", "artifact_name", "github_digest"):
                _same_provider_field(entry, provider, field, curve)


def validate_provenance(
    provenance: Mapping[str, Any],
    *,
    measured_source: str,
    analysis_source: str,
    protocol_ref: str,
    workflow_run: int,
    attempt: int,
    expected_curves: Sequence[str],
) -> None:
    measured = _source(measured_source, "measured_source")
    analysis = _source(analysis_source, "analysis_source")
    if provenance.get("version") != 1 or provenance.get("status") != "complete":
        raise ValueError("P8 provenance is not complete")
    if (
        provenance.get("measured_source") != measured
        or provenance.get("analysis_source") != analysis
    ):
        raise ValueError("P8 provenance source mismatch")
    if provenance.get("protocol_ref") != protocol_ref:
        raise ValueError("P8 protocol reference mismatch")
    if provenance.get("workflow_run") != workflow_run or provenance.get("run_attempt") != attempt:
        raise ValueError("P8 workflow attempt mismatch")
    if provenance.get("curve_count") != len(expected_curves):
        raise ValueError("P8 provenance curve count mismatch")
    if provenance.get("analysis_only") is not True:
        raise ValueError("P8 report is not marked analysis-only")
    if provenance.get("measurements_restarted") is not False:
        raise ValueError("P8 report claims a measurement restart")


def combine_curve_rows(
    rows_by_curve: Mapping[str, Sequence[Mapping[str, Any]]],
    *,
    expected_curves: Sequence[str],
) -> list[dict[str, Any]]:
    expected = list(expected_curves)
    if set(rows_by_curve) != set(expected) or len(rows_by_curve) != len(expected):
        raise ValueError("P8 row collection is missing or contains extra curves")
    combined: list[dict[str, Any]] = []
    for curve in expected:
        for row in rows_by_curve[curve]:
            if row.get("curve") != curve:
                raise ValueError(f"row is attributed to the wrong curve: {curve}")
            combined.append(dict(row))
    return combined


def validate_curve_vm_identities(
    entries: Sequence[Mapping[str, Any]], *, expected_curves: Sequence[str]
) -> None:
    validate_curve_catalog(entries, expected_curves)
    for entry in entries:
        identities = entry.get("vm_identities")
        if identities is None:
            identities = [entry.get("vm_identity")]
        if not isinstance(identities, Sequence) or isinstance(identities, (str, bytes)):
            raise ValueError(f"invalid VM identity collection for {entry['curve']}")
        if len(identities) == 0 or any(
            not isinstance(value, str) or not value for value in identities
        ):
            raise ValueError(f"missing VM identity for {entry['curve']}")
        if len(set(identities)) != 1:
            raise ValueError(f"curve {entry['curve']} mixes VM identities")


def _jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with path.open(encoding="utf-8") as stream:
        for line_number, line in enumerate(stream, 1):
            if not line.strip():
                continue
            try:
                value = json.loads(line)
            except json.JSONDecodeError as error:
                raise ValueError(f"invalid JSONL at {path}:{line_number}") from error
            if not isinstance(value, dict):
                raise ValueError(f"JSONL record is not an object at {path}:{line_number}")
            rows.append(value)
    return rows


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _gh_json(endpoint: str) -> Any:
    if not os.environ.get("GH_TOKEN"):
        raise ValueError("GH_TOKEN is required for verified GitHub artifact fetching")
    completed = subprocess.run(
        ["gh", "api", endpoint],
        check=True,
        capture_output=True,
        text=True,
        env=os.environ.copy(),
    )
    try:
        return json.loads(completed.stdout)
    except json.JSONDecodeError as error:
        raise ValueError("GitHub API returned non-JSON metadata") from error


def _gh_bytes(endpoint: str) -> bytes:
    if not os.environ.get("GH_TOKEN"):
        raise ValueError("GH_TOKEN is required for verified GitHub artifact fetching")
    completed = subprocess.run(
        ["gh", "api", endpoint],
        check=True,
        capture_output=True,
        env=os.environ.copy(),
    )
    return completed.stdout


def fetch_verified_artifacts(
    *,
    repository: str,
    workflow_run: int,
    attempt: int,
    phase: str,
    measured_source: str,
    expected_curves: Sequence[str],
    artifacts_root: Path,
    workflow_head_sha: str | None = None,
) -> list[dict[str, Any]]:
    """Fetch exact run artifacts through ``gh api`` and write a trusted provider catalog."""
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repository):
        raise ValueError("repository must be owner/name")
    source = _source(measured_source, "measured_source")
    validate_workflow_identity(None, workflow_head_sha)
    run_meta = _gh_json(f"repos/{repository}/actions/runs/{workflow_run}")
    attempt_meta = _gh_json(f"repos/{repository}/actions/runs/{workflow_run}/attempts/{attempt}")
    if attempt_meta.get("id") != workflow_run or attempt_meta.get("run_attempt") != attempt:
        raise ValueError("GitHub workflow attempt metadata does not match the requested run")
    if run_meta.get("path") != WORKFLOW_PATH or attempt_meta.get("path") != WORKFLOW_PATH:
        raise ValueError("GitHub artifact source workflow path is not the P8 workflow")
    observed_head = run_meta.get("head_sha")
    attempt_head = attempt_meta.get("head_sha")
    if not isinstance(observed_head, str) or attempt_head != observed_head:
        raise ValueError("GitHub workflow run and attempt head SHAs differ")
    if workflow_head_sha is not None and observed_head != workflow_head_sha:
        raise ValueError("GitHub workflow head SHA does not match the requested analysis source")
    provider_api: list[Mapping[str, Any]] = []
    page = 1
    while True:
        page_data = _gh_json(
            f"repos/{repository}/actions/runs/{workflow_run}/artifacts?per_page=100&page={page}"
        )
        if not isinstance(page_data, Mapping) or not isinstance(page_data.get("artifacts"), list):
            raise ValueError("GitHub artifact metadata has an invalid shape")
        provider_api.extend(page_data["artifacts"])
        if (
            len(provider_api) >= int(page_data.get("total_count", len(provider_api)))
            or not page_data["artifacts"]
        ):
            break
        page += 1
    expected_names = {f"p8-{phase}-{curve}-{source}" for curve in expected_curves}
    expected_names.add(f"p8-{phase}-checked-{source}")
    selected = [
        item
        for item in provider_api
        if isinstance(item, Mapping) and item.get("name") in expected_names
    ]
    if {item.get("name") for item in selected} != expected_names or len(selected) != len(
        expected_names
    ):
        raise ValueError("GitHub run artifacts do not match the exact P8 cohort")
    artifacts_root.mkdir(parents=True, exist_ok=False)
    verified: list[dict[str, Any]] = []
    for item in selected:
        if item.get("expired") is True:
            raise ValueError(f"GitHub artifact is expired: {item.get('name')}")
        artifact_id = item.get("id")
        name = item.get("name")
        digest = item.get("digest")
        size = item.get("size_in_bytes")
        if not isinstance(artifact_id, int) or artifact_id <= 0 or not isinstance(name, str):
            raise ValueError("GitHub artifact metadata has invalid id/name")
        _digest(digest, f"provider artifact {name}.digest")
        if not isinstance(size, int) or size < 0:
            raise ValueError(f"provider artifact {name} has invalid size")
        item_run = item.get("workflow_run")
        if not isinstance(item_run, Mapping) or item_run.get("id") != workflow_run:
            raise ValueError(f"provider artifact {name} is from a different workflow run")
        item_head = item_run.get("head_sha")
        if item_head is not None and item_head != observed_head:
            raise ValueError(f"provider artifact {name} is from a different workflow head")
        item_attempt = item_run.get("run_attempt")
        if item_attempt is not None and item_attempt != attempt:
            raise ValueError(f"provider artifact {name} is from a different run attempt")
        created_at = item.get("created_at")
        started_at = attempt_meta.get("run_started_at") or attempt_meta.get("created_at")
        if not isinstance(created_at, str) or not isinstance(started_at, str):
            raise ValueError(f"provider artifact {name} lacks attempt timestamp metadata")
        try:
            if dt.datetime.fromisoformat(
                created_at.replace("Z", "+00:00")
            ) < dt.datetime.fromisoformat(started_at.replace("Z", "+00:00")):
                raise ValueError(f"provider artifact {name} predates the requested run attempt")
        except ValueError:
            raise
        except (TypeError, OverflowError) as error:
            raise ValueError(f"provider artifact {name} has invalid timestamp metadata") from error
        payload = _gh_bytes(f"repos/{repository}/actions/artifacts/{artifact_id}/zip")
        target = artifacts_root / name
        extracted = extract_verified_zip(
            payload,
            destination=target,
            provider_digest=digest,
            provider_size=size,
        )
        metadata = {
            "artifact_id": artifact_id,
            "artifact_name": name,
            "github_digest": digest,
            "provider_size": size,
            "workflow_run": workflow_run,
            "workflow_run_id": workflow_run,
            "run_attempt": attempt,
            "workflow_head_sha": observed_head,
            **extracted,
        }
        (target / ARTIFACT_METADATA).write_text(
            json.dumps(metadata, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )
        verified.append(metadata)
    catalog = {
        "workflow_run": workflow_run,
        "run_attempt": attempt,
        "workflow_head_sha": observed_head,
        "artifacts": sorted(verified, key=lambda value: value["artifact_name"]),
    }
    (artifacts_root / PROVIDER_CATALOG).write_text(
        json.dumps(catalog, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return verified


def _curve_artifact(root: Path, phase: str, curve: str, source: str) -> Path:
    path = root / f"p8-{phase}-{curve}-{source}"
    if not path.is_dir():
        raise ValueError(f"missing exact P8 curve artifact: {curve}")
    return path


def _curve_metadata(
    path: Path, curve: str, source: str, workflow_run: int, attempt: int
) -> dict[str, Any]:
    result_files = list(path.glob("results/inventory/*.json"))
    if len(result_files) != 1:
        raise ValueError(f"missing or duplicate inventory for {curve}")
    inventory = json.loads(result_files[0].read_text(encoding="utf-8"))
    expected_run = f"p8-{workflow_run}-{attempt}-{curve}"
    if inventory.get("source_sha") != source or inventory.get("run_id") != expected_run:
        raise ValueError(f"inventory identity mismatch for {curve}")
    if not inventory.get("all_attempts_accounted"):
        raise ValueError(f"incomplete process accounting for {curve}")
    return inventory


def _artifact_metadata(
    path: Path, *, expected_name: str, workflow_run: int, attempt: int
) -> dict[str, Any]:
    metadata_path = path / ARTIFACT_METADATA
    if not metadata_path.is_file():
        raise ValueError(f"verified provider metadata is missing for {expected_name}")
    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    if not isinstance(metadata, Mapping):
        raise ValueError(f"provider metadata is not an object for {expected_name}")
    if metadata.get("artifact_name") != expected_name:
        raise ValueError(f"provider artifact name mismatch for {expected_name}")
    if (
        metadata.get("workflow_run") != workflow_run
        or metadata.get("workflow_run_id") != workflow_run
        or metadata.get("run_attempt") != attempt
    ):
        raise ValueError(f"provider workflow attempt mismatch for {expected_name}")
    _digest(metadata.get("github_digest"), f"{expected_name}.github_digest")
    return dict(metadata)


def _canonical_curve_plan(plan: p8.P8Plan, curve: p8.Curve) -> p8.P8Plan:
    expected = replace(plan.config, densities=(curve.density,), graph_seeds=(curve.graph_seed,))
    return p8.build_plan(expected)


def validate_environment_evidence(
    start_envs: Mapping[str, Mapping[str, Any]],
    end_envs: Mapping[str, Mapping[str, Any]],
    manifest: Mapping[str, Any],
    source: str,
    receipts: Sequence[Mapping[str, Any]],
    vm_sidecar: Mapping[str, Any],
) -> None:
    """Validate immutable build/source evidence without treating end-load fields as invariant."""
    source = _source(source, "measured_source")
    p8._validate_binary_manifest(dict(manifest))
    expected_presets = ("release", "release-diag")
    if set(start_envs) != set(expected_presets) or set(end_envs) != set(expected_presets):
        raise ValueError("P8 artifact must contain release and release-diag start/end environments")
    for preset in expected_presets:
        start = start_envs[preset]
        end = end_envs[preset]
        errors = p8.schema.validate_env(start)
        if errors:
            raise ValueError("invalid start environment: " + "; ".join(errors))
        errors = p8.schema.validate_env(end)
        if errors:
            raise ValueError("invalid end environment: " + "; ".join(errors))
        if start.get("git_sha") != source or start.get("git_dirty") is not False:
            raise ValueError(f"start environment source/clean contract failed: {preset}")
        p8._validate_env_build(dict(start), dict(manifest), preset)
        for field in p8._IMMUTABLE_ENV_FIELDS:
            if end.get(field) != start.get(field):
                raise ValueError(f"end environment immutable field changed: {preset}.{field}")
    expected_env_ids = {
        p8._immutable_env_identity(dict(start_envs[preset])) for preset in expected_presets
    }
    observed_env_ids = {item.get("env_identity") for item in receipts}
    if observed_env_ids != expected_env_ids:
        raise ValueError(
            "receipt immutable environment identities do not match checked start environments"
        )
    nonce = vm_sidecar.get("vm_instance_nonce")
    vm_identity = vm_sidecar.get("vm_identity")
    if (
        not isinstance(nonce, str)
        or not nonce
        or not isinstance(vm_identity, str)
        or not vm_identity
    ):
        raise ValueError("VM sidecar lacks immutable nonce or identity")
    if vm_identity != p8._vm_identity(dict(start_envs["release"])):
        raise ValueError("VM sidecar identity does not match release start environment")
    profile = vm_sidecar.get("hardware_profile")
    if not isinstance(profile, Mapping) or any(
        profile.get(field) != start_envs["release"].get(field) for field in p8._VM_ENV_FIELDS
    ):
        raise ValueError("VM sidecar hardware profile does not match release start environment")
    if {item.get("vm_instance_nonce") for item in receipts} != {nonce}:
        raise ValueError("receipt VM nonces do not match VM sidecar")
    if {item.get("vm_identity") for item in receipts} != {vm_identity}:
        raise ValueError("receipt VM identities do not match VM sidecar")


def validate_checked_plan(
    bootstrap_plan: Mapping[str, Any], provider_plan: Mapping[str, Any]
) -> None:
    if dict(bootstrap_plan) != dict(provider_plan):
        raise ValueError("checked artifact plan does not match the bootstrap plan")


def assemble_report(
    *,
    phase: str,
    plan_path: Path,
    artifacts_root: Path,
    output_root: Path,
    measured_source: str,
    analysis_source: str,
    protocol_ref: str,
    workflow_run: int,
    attempt: int,
    workflow_ref: str | None = None,
    workflow_head_sha: str | None = None,
) -> dict[str, Any]:
    source = _source(measured_source, "measured_source")
    analysis = _source(analysis_source, "analysis_source")
    validate_workflow_identity(workflow_ref, workflow_head_sha)
    plan = p8._load_plan(plan_path)
    expected_curves = [curve.curve_id for curve in plan.curves]
    artifact_paths = [path for path in artifacts_root.iterdir() if path.is_dir()]
    expected_names = {f"p8-{phase}-{curve}-{source}" for curve in expected_curves}
    checked_name = f"p8-{phase}-checked-{source}"
    names = {path.name for path in artifact_paths}
    if not expected_names.issubset(names):
        raise ValueError("P8 report is missing one or more exact curve artifacts")
    extras = names - expected_names - {checked_name}
    if extras:
        raise ValueError(f"P8 report has unexpected artifact(s): {sorted(extras)}")
    checked = artifacts_root / checked_name
    provider_catalog_path = artifacts_root / PROVIDER_CATALOG
    if not provider_catalog_path.is_file():
        raise ValueError("trusted GitHub artifact catalog is missing")
    provider_catalog = json.loads(provider_catalog_path.read_text(encoding="utf-8"))
    if not isinstance(provider_catalog, Mapping):
        raise ValueError("trusted GitHub artifact catalog is malformed")
    if (
        provider_catalog.get("workflow_run") != workflow_run
        or provider_catalog.get("run_attempt") != attempt
    ):
        raise ValueError("trusted GitHub artifact catalog workflow attempt mismatch")
    if (
        workflow_head_sha is not None
        and provider_catalog.get("workflow_head_sha") != workflow_head_sha
    ):
        raise ValueError("trusted GitHub artifact catalog workflow head mismatch")
    provider_items = provider_catalog.get("artifacts")
    if not isinstance(provider_items, list):
        raise ValueError("trusted GitHub artifact catalog has no artifact list")
    provider_by_name = {
        item.get("artifact_name"): item
        for item in provider_items
        if isinstance(item, Mapping) and isinstance(item.get("artifact_name"), str)
    }
    if set(provider_by_name) != expected_names | {checked_name}:
        raise ValueError("trusted GitHub artifact catalog has missing or extra artifacts")
    checked_provider = provider_by_name[checked_name]
    checked_metadata = _artifact_metadata(
        checked, expected_name=checked_name, workflow_run=workflow_run, attempt=attempt
    )
    for field in (
        "artifact_id",
        "artifact_name",
        "github_digest",
        "provider_size",
        "workflow_run_id",
    ):
        _same_provider_field(checked_metadata, checked_provider, field, checked_name)
    manifest_paths = list(checked.glob("binary-manifest.json")) if checked.is_dir() else []
    archive_paths = list(checked.glob("checked-binaries.tar.gz")) if checked.is_dir() else []
    if len(manifest_paths) != 1 or len(archive_paths) != 1:
        raise ValueError("checked binary artifact is missing or duplicated")
    checked_plan_paths = list(checked.glob("plan.json")) if checked.is_dir() else []
    if len(checked_plan_paths) != 1:
        raise ValueError("checked artifact plan is missing or duplicated")
    checked_plan = json.loads(checked_plan_paths[0].read_text(encoding="utf-8"))
    if not isinstance(checked_plan, Mapping):
        raise ValueError("checked artifact plan is malformed")
    validate_checked_plan(plan.to_json(), checked_plan)
    binary_manifest = json.loads(manifest_paths[0].read_text(encoding="utf-8"))
    if binary_manifest.get("source_sha") != source:
        raise ValueError("checked binary manifest source mismatch")
    p8._validate_binary_manifest(binary_manifest)

    rows_by_curve: dict[str, list[dict[str, Any]]] = {}
    raw_records_by_curve: dict[str, list[dict[str, Any]]] = {}
    receipts_by_curve: dict[str, list[dict[str, Any]]] = {}
    raw_paths_by_curve: dict[str, Path] = {}
    receipt_paths_by_curve: dict[str, Path] = {}
    inventory_paths_by_curve: dict[str, Path] = {}
    inventories_by_curve: dict[str, dict[str, Any]] = {}
    vm_nonces_by_curve: dict[str, str] = {}
    catalog: list[dict[str, Any]] = []
    provider_entries: list[dict[str, Any]] = []
    for curve in expected_curves:
        artifact = _curve_artifact(artifacts_root, phase, curve, source)
        artifact_name = artifact.name
        artifact_metadata = _artifact_metadata(
            artifact, expected_name=artifact_name, workflow_run=workflow_run, attempt=attempt
        )
        provider = provider_by_name.get(artifact_name)
        if provider is None:
            raise ValueError(f"trusted GitHub artifact metadata is missing for {curve}")
        for field in (
            "artifact_id",
            "artifact_name",
            "github_digest",
            "provider_size",
            "workflow_run_id",
        ):
            _same_provider_field(artifact_metadata, provider, field, artifact_name)
        inventory = _curve_metadata(artifact, curve, source, workflow_run, attempt)
        inventories_by_curve[curve] = inventory
        inventory_paths_by_curve[curve] = next(artifact.glob("results/inventory/*.json"))
        plan_files = list(artifact.glob(".cache/p8/curve-plan.json"))
        raw_files = list(artifact.glob("results/raw/*.jsonl"))
        receipt_files = list(artifact.glob("results/raw/*.jobs/receipts.jsonl"))
        log_dirs = list(artifact.glob("results/raw/*.jobs"))
        if (
            len(plan_files) != 1
            or len(raw_files) != 1
            or len(receipt_files) != 1
            or len(log_dirs) != 1
        ):
            raise ValueError(f"curve artifact layout is incomplete: {curve}")
        curve_plan = p8._load_plan(plan_files[0])
        if [item.curve_id for item in curve_plan.curves] != [curve]:
            raise ValueError(f"curve plan is not exactly one curve: {curve}")
        curve_obj = next(item for item in plan.curves if item.curve_id == curve)
        if curve_plan.to_json() != _canonical_curve_plan(plan, curve_obj).to_json():
            raise ValueError(f"curve plan differs from the canonical full-plan subplan: {curve}")
        run_id = inventory["run_id"]
        if raw_files[0].stem != run_id or receipt_files[0].parent.name != f"{run_id}.jobs":
            raise ValueError(f"curve raw/receipt run identity mismatch: {curve}")
        records = _jsonl(raw_files[0])
        receipts = _jsonl(receipt_files[0])
        raw_records_by_curve[curve] = [dict(record) | {"curve": curve} for record in records]
        receipts_by_curve[curve] = receipts
        raw_paths_by_curve[curve] = raw_files[0]
        receipt_paths_by_curve[curve] = receipt_files[0]
        vm_files = list(log_dirs[0].glob("vm-instance-*.json"))
        if len(vm_files) != 1:
            raise ValueError(f"missing or duplicate VM instance receipt for {curve}")
        vm_metadata = json.loads(vm_files[0].read_text(encoding="utf-8"))
        vm_nonce = (
            vm_metadata.get("vm_instance_nonce") if isinstance(vm_metadata, Mapping) else None
        )
        receipt_nonces = {item.get("vm_instance_nonce") for item in receipts}
        if not isinstance(vm_nonce, str) or receipt_nonces != {vm_nonce}:
            raise ValueError(f"VM instance nonce sidecar does not match receipts for {curve}")
        vm_nonces_by_curve[curve] = vm_nonce
        start_envs: dict[str, dict[str, Any]] = {}
        end_envs: dict[str, dict[str, Any]] = {}
        for preset in p8.P8_BUILDS:
            start_path = artifact / ".cache/p8" / f"{preset}-env.json"
            end_path = artifact / ".cache/p8" / f"{preset}-env-end.json"
            if not start_path.is_file() or not end_path.is_file():
                raise ValueError(f"missing start/end environment evidence for {curve}.{preset}")
            start_envs[preset] = json.loads(start_path.read_text(encoding="utf-8"))
            end_envs[preset] = json.loads(end_path.read_text(encoding="utf-8"))
        validate_environment_evidence(
            start_envs, end_envs, binary_manifest, source, receipts, vm_metadata
        )
        logs = {
            int(log.stem): log.read_text(encoding="utf-8", errors="replace")
            for log in log_dirs[0].glob("*.log")
            if log.stem.isdigit()
        }
        audited, usable = p8.audit_processes(
            curve_plan,
            records,
            receipts,
            logs,
            source_sha=source,
            run_id=run_id,
        )
        if audited.get("all_attempts_accounted") is not True:
            raise ValueError(f"curve audit is incomplete: {curve}")
        receipt_vms = [item.get("vm_identity") for item in receipts if isinstance(item, Mapping)]
        vm_entry = {"curve": curve, "vm_identities": receipt_vms}
        validate_curve_vm_identities([vm_entry], expected_curves=[curve])
        for row in usable:
            row["curve"] = curve
        rows_by_curve[curve] = usable
        provider_entries.append(
            {
                "curve": curve,
                "artifact_name": artifact_name,
                "artifact_id": artifact_metadata["artifact_id"],
                "github_digest": artifact_metadata["github_digest"],
                "source_sha": source,
                "workflow_run": workflow_run,
                "run_attempt": attempt,
                "inventory": inventory,
                "vm_instance_nonce": vm_nonce,
            }
        )
        catalog.append(
            {
                "curve": curve,
                "artifact_name": artifact.name,
                "artifact_id": artifact_metadata["artifact_id"],
                "github_digest": artifact_metadata["github_digest"],
                "source_sha": source,
                "workflow_run": workflow_run,
                "run_attempt": attempt,
                "inventory": inventory,
            }
        )

    validate_artifact_metadata(
        catalog,
        expected_curves=expected_curves,
        measured_source=source,
        workflow_run=workflow_run,
        attempt=attempt,
        provider_entries=provider_entries,
    )
    combined = combine_curve_rows(rows_by_curve, expected_curves=expected_curves)
    output_root.mkdir(parents=True, exist_ok=True)
    raw_out = output_root / "usable.jsonl"
    raw_out.write_text(
        "".join(json.dumps(row, sort_keys=True) + "\n" for row in combined), encoding="utf-8"
    )
    all_records = combine_curve_rows(raw_records_by_curve, expected_curves=expected_curves)
    (output_root / "all-records.jsonl").write_text(
        "".join(json.dumps(row, sort_keys=True) + "\n" for row in all_records), encoding="utf-8"
    )
    raw_copy = output_root / "raw"
    receipt_copy = output_root / "receipts"
    inventory_copy = output_root / "inventory"
    raw_copy.mkdir(exist_ok=True)
    receipt_copy.mkdir(exist_ok=True)
    inventory_copy.mkdir(exist_ok=True)
    for curve in expected_curves:
        # Preserve provider bytes exactly; derived combined JSONL is separate below.
        shutil.copyfile(raw_paths_by_curve[curve], raw_copy / f"{curve}.jsonl")
        shutil.copyfile(receipt_paths_by_curve[curve], receipt_copy / f"{curve}.jsonl")
        shutil.copyfile(inventory_paths_by_curve[curve], inventory_copy / f"{curve}.json")
    # The curve attribution is report metadata.  The benchmark schema intentionally rejects
    # unknown fields, so remove that outer attribution only at the analysis boundary while
    # retaining it in every published/raw JSONL copy above.
    analysis_rows = [
        {key: value for key, value in row.items() if key != "curve"} for row in combined
    ]
    analysis_result = p8.analyze_records(analysis_rows, plan)
    (output_root / "analysis.json").write_text(
        json.dumps(analysis_result, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    provenance = {
        "version": 1,
        "status": "complete",
        "phase": phase,
        "measured_source": source,
        "analysis_source": analysis,
        "protocol_ref": protocol_ref,
        "workflow_run": workflow_run,
        "run_attempt": attempt,
        "workflow_ref": workflow_ref,
        "workflow_head_sha": workflow_head_sha,
        "curve_count": len(expected_curves),
        "analysis_only": True,
        "measurements_restarted": False,
        "checked_binary_manifest_sha256": _sha256(manifest_paths[0]),
        "checked_binary_archive_sha256": _sha256(archive_paths[0]),
    }
    validate_provenance(
        provenance,
        measured_source=source,
        analysis_source=analysis,
        protocol_ref=protocol_ref,
        workflow_run=workflow_run,
        attempt=attempt,
        expected_curves=expected_curves,
    )
    (output_root / "provenance.json").write_text(
        json.dumps(provenance, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    report = {
        "version": 1,
        "status": "complete",
        "phase": phase,
        "measured_source": source,
        "analysis_source": analysis,
        "protocol_ref": protocol_ref,
        "workflow_run": workflow_run,
        "run_attempt": attempt,
        "curves": expected_curves,
        "curve_count": len(expected_curves),
        "failure_records": sum(row.get("status") != "ok" for row in combined),
        "raw_record_count": len(all_records),
        "usable_record_count": len(combined),
        "raw_records_preserved": True,
        "vm_instance_nonces": vm_nonces_by_curve,
        "analysis_only": True,
    }
    (output_root / "report.json").write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    (output_root / "success.json").write_text(
        json.dumps({**report, "success": True}, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return report


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--phase", choices=("pilot", "main"), required=True)
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--artifacts-root", type=Path, required=True)
    parser.add_argument("--output-root", type=Path, required=True)
    parser.add_argument("--measured-source", required=True)
    parser.add_argument("--analysis-source", required=True)
    parser.add_argument("--protocol-ref", required=True)
    parser.add_argument("--workflow-run", type=int, required=True)
    parser.add_argument("--attempt", type=int, required=True)
    parser.add_argument("--workflow-ref")
    parser.add_argument("--workflow-head-sha")
    parser.add_argument("--repository")
    parser.add_argument(
        "--download-artifacts",
        action="store_true",
        help="fetch exact run artifacts through the GitHub API before assembling",
    )
    args = parser.parse_args(argv)
    try:
        if args.download_artifacts:
            if not args.repository:
                raise ValueError("--repository is required with --download-artifacts")
            plan = p8._load_plan(args.plan)
            fetch_verified_artifacts(
                repository=args.repository,
                workflow_run=args.workflow_run,
                attempt=args.attempt,
                phase=args.phase,
                measured_source=args.measured_source,
                expected_curves=[curve.curve_id for curve in plan.curves],
                artifacts_root=args.artifacts_root,
                workflow_head_sha=args.workflow_head_sha,
            )
        assemble_report(
            phase=args.phase,
            plan_path=args.plan,
            artifacts_root=args.artifacts_root,
            output_root=args.output_root,
            measured_source=args.measured_source,
            analysis_source=args.analysis_source,
            protocol_ref=args.protocol_ref,
            workflow_run=args.workflow_run,
            attempt=args.attempt,
            workflow_ref=args.workflow_ref,
            workflow_head_sha=args.workflow_head_sha,
        )
        return 0
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(f"invalid P8 report input: {error}")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
