#!/usr/bin/env python3
"""Strict, analysis-only replay of the original standard benchmark artifacts.

This command downloads the immutable artifacts from one exact Actions run, re-audits every
curve against the frozen measured source and plan, and then invokes the existing report and
scaling tools.  It never builds C++ or runs a benchmark binary.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import zipfile
from collections.abc import Mapping, Sequence
from pathlib import Path, PurePosixPath
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
SOURCE_SHA = "2cf8ceb0dfac1eecf55f4e9b6823eb70720e557c"
WORKFLOW_RUN = 46740690109
RUN_ATTEMPT = 1
ORDER_SEED = 12345
BOOTSTRAP_RESAMPLES = 10000
BOOTSTRAP_SEED = 20261127
EXPECTED_PROCESSES_PER_CURVE = 108
EXPECTED_EXCLUSIONS = 64
EXPECTED_CURVES = 32
EXPECTED_CHECKED_BINARY_ARTIFACT = 15540600576
EXPECTED_CHECKED_BINARY_ARCHIVE = "4021b80cda6f25a2c730b9e0674239aa1663f80a85f9f05a1158f237b12ce488"
EXPECTED_CHECKED_BINARY_TAR = "a1118b9490fb151bdd6b63e73b87f541ac055b36561a04badaba4b1ba3ab61f0"


class ReplayError(ValueError):
    """Raised when immutable replay evidence does not match the requested cohort."""


def _sha(value: str, label: str) -> str:
    if (
        not isinstance(value, str)
        or len(value) != 64
        or any(c not in "0123456789abcdef" for c in value)
    ):
        raise ReplayError(f"{label} is not a lowercase SHA256")
    return value


def _exact_sha(value: str, label: str) -> str:
    if (
        not isinstance(value, str)
        or len(value) != 40
        or any(c not in "0123456789abcdef" for c in value)
    ):
        raise ReplayError(f"{label} is not an exact source SHA")
    return value


def validate_curve_catalog(curves: Sequence[Mapping[str, Any]], expected: Sequence[str]) -> None:
    """Require one artifact record for every exact current plan curve."""
    expected_names = list(expected)
    names = [item.get("curve") for item in curves]
    if len(names) != len(expected_names) or sorted(names) != sorted(expected_names):
        raise ReplayError("curve catalog is missing, duplicated, renamed, or has an extra curve")
    for item in curves:
        if not isinstance(item.get("artifact_id"), int) or item["artifact_id"] <= 0:
            raise ReplayError("curve artifact id is invalid")
        digest = _sha(item.get("archive_sha256"), f"{item['curve']} archive_sha256")
        if (
            item.get("github_digest") != f"sha256:{digest}"
            or item.get("archive_digest_verified") is not True
        ):
            raise ReplayError(f"{item['curve']} archive digest metadata is not verified")
        member = item.get("inventory_member")
        expected_member = f"inventory/standard-{WORKFLOW_RUN}-{RUN_ATTEMPT}-{item['curve']}.json"
        if not isinstance(member, str) or member != expected_member:
            raise ReplayError(f"{item['curve']} inventory member is invalid")
        _sha(item.get("inventory_sha256"), f"{item['curve']} inventory_sha256")


def validate_cohort_manifest(
    manifest: Mapping[str, Any],
    *,
    expected_curves: Sequence[str],
    source_sha: str,
    workflow_run: int,
    attempt: int,
) -> None:
    """Validate the frozen 32-curve process-accounting manifest before downloading."""
    _exact_sha(source_sha, "source_sha")
    if manifest.get("version") != 1 or manifest.get("source_sha") != source_sha:
        raise ReplayError("cohort source/version mismatch")
    if manifest.get("workflow_run") != workflow_run or manifest.get("run_attempt") != attempt:
        raise ReplayError("cohort workflow run or attempt mismatch")
    if manifest.get("collection_state") != "complete":
        raise ReplayError("cohort collection is not complete")
    if manifest.get("expected_curves") != list(expected_curves):
        raise ReplayError("cohort expected curve catalog differs from the current plan")
    if (
        manifest.get("collected_curves") != EXPECTED_CURVES
        or manifest.get("uncollected_curves") != []
    ):
        raise ReplayError("cohort does not contain exactly 32 collected curves")
    if (
        manifest.get("full_plan_processes") != 3456
        or manifest.get("full_plan_explicit_exclusions") != EXPECTED_EXCLUSIONS
    ):
        raise ReplayError("cohort full-plan accounting changed")
    counts = manifest.get("counts_collected", {})
    expected_counts = {
        "planned": 3456,
        "attempted": 3456,
        "finished": 3456,
        "complete": 3130,
        "failed": 326,
        "partial": 0,
        "interrupted": 0,
        "missing": 0,
    }
    if counts != expected_counts:
        raise ReplayError("cohort process counts changed")
    if manifest.get("failed_exit_codes_collected") != {"5": 262, "124": 64}:
        raise ReplayError("cohort failure exit-code accounting changed")
    validate_curve_catalog(manifest.get("curves", []), expected_curves)
    if len(manifest["curves"]) != EXPECTED_CURVES:
        raise ReplayError("cohort curve records are not exactly 32")
    for curve in manifest["curves"]:
        curve_counts = curve.get("counts", {})
        if curve_counts.get("planned") != EXPECTED_PROCESSES_PER_CURVE:
            raise ReplayError(f"{curve['curve']} plan count is not 108")
        if curve_counts.get("attempted") != EXPECTED_PROCESSES_PER_CURVE:
            raise ReplayError(f"{curve['curve']} attempted count is not 108")
        if curve_counts.get("finished") != EXPECTED_PROCESSES_PER_CURVE:
            raise ReplayError(f"{curve['curve']} finished count is not 108")
        if any(curve_counts.get(key) != 0 for key in ("partial", "interrupted", "missing")):
            raise ReplayError(f"{curve['curve']} has incomplete process accounting")


def validate_selected_members(selected: Sequence[str], expected: Sequence[str]) -> None:
    """Reject omitted, duplicated, or stale report members before combining records."""
    if len(selected) != len(set(selected)) or list(selected) != list(expected):
        raise ReplayError("selected artifact members are not the exact current set")


def validate_artifact_metadata(
    artifacts: Sequence[Mapping[str, Any]],
    manifest: Mapping[str, Any],
    *,
    source_sha: str,
    workflow_run: int,
    attempt: int,
) -> None:
    """Require the Actions attempt to expose exactly the frozen 32+binary artifacts."""
    expected: dict[str, tuple[int, str]] = {
        f"standard-{curve['curve']}-{source_sha}": (curve["artifact_id"], curve["github_digest"])
        for curve in manifest["curves"]
    }
    binary = manifest["checked_binaries"]
    expected[f"checked-binaries-{source_sha}"] = (binary["artifact_id"], binary["github_digest"])
    seen: dict[str, Mapping[str, Any]] = {}
    for artifact in artifacts:
        name = artifact.get("name")
        if not isinstance(name, str) or name in seen:
            raise ReplayError("Actions artifact metadata contains a duplicate or malformed name")
        seen[name] = artifact
    if set(seen) != set(expected):
        raise ReplayError("Actions artifact metadata is missing, extra, or stale")
    for name, (artifact_id, digest) in expected.items():
        artifact = seen[name]
        if artifact.get("id") != artifact_id or artifact.get("digest") != digest:
            raise ReplayError(f"Actions artifact metadata changed for {name}")
        workflow = artifact.get("workflow_run")
        if not isinstance(workflow, Mapping):
            raise ReplayError(f"Actions artifact has no workflow identity: {name}")
        if (
            workflow.get("id") != workflow_run
            or workflow.get("head_sha") != source_sha
            or ("run_attempt" in workflow and workflow.get("run_attempt") != attempt)
        ):
            raise ReplayError(f"Actions artifact belongs to another run/source/attempt: {name}")


def query_artifact_metadata(repository: str, manifest: Mapping[str, Any]) -> None:
    """Read the exact workflow-attempt artifact catalog through gh without logging responses."""
    endpoint = f"repos/{repository}/actions/runs/{WORKFLOW_RUN}/artifacts?per_page=100"
    result = subprocess.run(
        ["gh", "api", endpoint],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        raise ReplayError("GitHub artifact metadata query failed")
    try:
        payload = json.loads(result.stdout)
    except json.JSONDecodeError as error:
        raise ReplayError("GitHub artifact metadata response is invalid") from error
    artifacts = payload.get("artifacts") if isinstance(payload, dict) else None
    if not isinstance(artifacts, list) or not all(isinstance(item, dict) for item in artifacts):
        raise ReplayError("GitHub artifact metadata response has the wrong shape")
    validate_artifact_metadata(
        artifacts,
        manifest,
        source_sha=SOURCE_SHA,
        workflow_run=WORKFLOW_RUN,
        attempt=RUN_ATTEMPT,
    )


def validate_inventory_identity(
    inventory: Mapping[str, Any], *, curve: str, source_sha: str, workflow_run: int, attempt: int
) -> None:
    expected_run_id = f"standard-{workflow_run}-{attempt}-{curve}"
    if inventory.get("source_sha") != source_sha or inventory.get("run_id") != expected_run_id:
        raise ReplayError(f"inventory identity mismatch for {curve}")


def validate_inventory(
    inventory: Mapping[str, Any],
    *,
    expected_processes: int,
    expected_exclusions: int,
    expected_jobs: Sequence[Mapping[str, Any]] | None = None,
) -> None:
    counts = inventory.get("counts", {})
    for key in ("planned", "attempted", "finished"):
        if counts.get(key) != expected_processes:
            raise ReplayError(f"inventory {key} count is not {expected_processes}")
    if any(counts.get(key) != 0 for key in ("partial", "interrupted", "missing")):
        raise ReplayError("inventory has partial, interrupted, or missing processes")
    if counts.get("complete", 0) + counts.get("failed", 0) != expected_processes:
        raise ReplayError("inventory complete/failed counts do not cover all processes")
    if inventory.get("excluded_timing_records") != expected_exclusions:
        raise ReplayError("inventory exclusion count changed")
    outcomes = inventory.get("outcomes")
    if not isinstance(outcomes, list) or [row.get("index") for row in outcomes] != list(
        range(1, expected_processes + 1)
    ):
        raise ReplayError("inventory outcome indices are missing, duplicated, or reordered")
    statuses = {"complete", "failed", "partial", "interrupted", "missing"}
    actual = {status: 0 for status in statuses}
    for row in outcomes:
        status = row.get("status")
        if status not in statuses:
            raise ReplayError(f"invalid inventory outcome status: {status}")
        actual[status] += 1
    if any(counts.get(status, 0) != count for status, count in actual.items()):
        raise ReplayError("inventory counts disagree with outcome rows")
    if expected_jobs is not None:
        if len(expected_jobs) != expected_processes:
            raise ReplayError("frozen plan does not contain 108 jobs")
        for row, job in zip(outcomes, expected_jobs, strict=True):
            expected = dict(job)
            actual_job = row.get("job")
            if actual_job != expected:
                raise ReplayError(
                    f"inventory job order or fields changed at index {row.get('index')}"
                )


def verify_archive_digest(payload: bytes | Path, expected_sha256: str, github_digest: str) -> None:
    expected = _sha(expected_sha256, "archive SHA256")
    actual = (
        _sha256_file(payload) if isinstance(payload, Path) else hashlib.sha256(payload).hexdigest()
    )
    if github_digest != f"sha256:{expected}" or actual != expected:
        raise ReplayError("downloaded ZIP does not match its GitHub archive digest")


def validate_binary_manifest(
    manifest: Mapping[str, Any],
    *,
    source_sha: str,
    metadata: Mapping[str, Any],
    expected_artifact_id: int,
    expected_archive_sha256: str,
    expected_tar_member_sha256: str,
    expected_inner_hash_count: int,
    actual_files: Mapping[str, str] | None = None,
) -> None:
    if manifest.get("version") != 1 or manifest.get("source_sha") != source_sha:
        raise ReplayError("checked-binary manifest source/version mismatch")
    if metadata.get("artifact_id") != expected_artifact_id:
        raise ReplayError("checked-binary artifact id mismatch")
    if (
        metadata.get("archive_sha256") != expected_archive_sha256
        or metadata.get("github_digest") != f"sha256:{expected_archive_sha256}"
    ):
        raise ReplayError("checked-binary ZIP digest metadata mismatch")
    if metadata.get("tar_member_sha256") != expected_tar_member_sha256:
        raise ReplayError("checked-binary tar member digest metadata mismatch")
    files = manifest.get("files")
    if not isinstance(files, dict) or len(files) != expected_inner_hash_count:
        raise ReplayError("checked-binary inner manifest does not contain six files")
    for name, digest in files.items():
        if not isinstance(name, str) or not name.startswith("build/"):
            raise ReplayError("checked-binary manifest contains an unexpected path")
        _sha(digest, f"checked-binary {name}")
    if actual_files is not None and dict(files) != dict(actual_files):
        raise ReplayError("checked-binary inner manifest does not match extracted file bytes")


def validate_zip_member_name(member: str) -> None:
    if not isinstance(member, str) or not member or "\\" in member:
        raise ReplayError("ZIP member is empty or uses an unsafe backslash")
    path = PurePosixPath(member)
    if path.is_absolute() or any(part in ("", ".", "..") for part in path.parts):
        raise ReplayError(f"unsafe ZIP member path: {member}")
    if len(path.parts[0]) >= 2 and path.parts[0][1] == ":":
        raise ReplayError(f"unsafe ZIP drive path: {member}")


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def download_artifact_zip(artifact_id: int, destination: Path, *, repository: str) -> None:
    """Download an artifact through gh with stderr retained privately."""
    destination.parent.mkdir(parents=True, exist_ok=True)
    command = ["gh", "api", f"repos/{repository}/actions/artifacts/{artifact_id}/zip"]
    with destination.open("wb") as output:
        result = subprocess.run(command, stdout=output, stderr=subprocess.PIPE, check=False)
    if result.returncode != 0:
        destination.unlink(missing_ok=True)
        raise ReplayError("gh artifact download failed; private stderr was not emitted")


def _stream_zip_member(archive: zipfile.ZipFile, info: zipfile.ZipInfo, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    with archive.open(info, "r") as source, destination.open("wb") as output:
        shutil.copyfileobj(source, output, length=1024 * 1024)


def extract_curve_members(
    archive_path: Path, *, curve: str, inventory_member: str, raw_root: Path, inventory_root: Path
) -> list[str]:
    """Stream only one curve's raw evidence and inventory out of its ZIP."""
    run_prefix = f"standard-{WORKFLOW_RUN}-{RUN_ATTEMPT}-{curve}"
    selected: list[str] = []
    with zipfile.ZipFile(archive_path) as archive:
        infos = archive.infolist()
        for info in infos:
            validate_zip_member_name(info.filename)
            mode = (info.external_attr >> 16) & 0o170000
            if mode == 0o120000:
                raise ReplayError(f"symlink ZIP member: {info.filename}")
        inventory_infos = []
        for info in infos:
            path = PurePosixPath(info.filename)
            if "inventory" not in path.parts:
                continue
            inventory_index = path.parts.index("inventory")
            relative = "/".join(path.parts[inventory_index:])
            if relative == inventory_member:
                inventory_infos.append(info)
        if len(inventory_infos) != 1:
            raise ReplayError(f"missing or duplicate inventory member for {curve}")
        raw_infos: list[zipfile.ZipInfo] = []
        raw_relative_names: set[str] = set()
        for info in infos:
            path = PurePosixPath(info.filename)
            if "raw" not in path.parts:
                continue
            mode = (info.external_attr >> 16) & 0o170000
            if mode == 0o040000:
                continue
            raw_index = path.parts.index("raw")
            relative = path.parts[raw_index + 1 :]
            if not relative:
                continue
            relative_name = "/".join(relative)
            if relative[0] == run_prefix or relative[0].startswith(f"{run_prefix}."):
                raw_infos.append(info)
                raw_relative_names.add(relative_name)
        required = {
            f"{run_prefix}.jsonl",
            f"{run_prefix}.plan.tsv",
            f"{run_prefix}.jobs/receipts.jsonl",
        }
        if not required.issubset(raw_relative_names):
            raise ReplayError(f"raw evidence is incomplete for {curve}")
        for info in [*inventory_infos, *raw_infos]:
            rel = PurePosixPath(info.filename)
            target_root = inventory_root if "inventory" in rel.parts else raw_root
            target = target_root.joinpath(
                *rel.parts[
                    rel.parts.index("inventory" if target_root == inventory_root else "raw") + 1 :
                ]
            )
            if not target.resolve().is_relative_to(target_root.resolve()):
                raise ReplayError("ZIP member escaped its extraction root")
            _stream_zip_member(archive, info, target)
            selected.append(info.filename)
    return selected


def _load_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ReplayError(f"invalid JSON evidence: {path}") from error
    if not isinstance(value, dict):
        raise ReplayError(f"expected JSON object: {path}")
    return value


def _materialize_frozen_source(root: Path, source_sha: str, destination: Path) -> None:
    """Materialize the measured commit so audits cannot import the WIP checkout."""
    archive = subprocess.run(
        ["git", "archive", "--format=tar", source_sha],
        cwd=root,
        capture_output=True,
        check=False,
    )
    if archive.returncode != 0:
        raise ReplayError("measured source commit is unavailable for frozen audit")
    destination.mkdir(parents=True, exist_ok=True)
    with tarfile.open(fileobj=io.BytesIO(archive.stdout), mode="r:") as tar:
        for member in tar.getmembers():
            validate_zip_member_name(member.name)
            target = destination / PurePosixPath(member.name)
            if not target.resolve().is_relative_to(destination.resolve()):
                raise ReplayError("frozen source archive escaped its extraction root")
            if member.isdir():
                target.mkdir(parents=True, exist_ok=True)
            elif member.isfile():
                target.parent.mkdir(parents=True, exist_ok=True)
                stream = tar.extractfile(member)
                if stream is None:
                    raise ReplayError("frozen source archive member is unreadable")
                with target.open("wb") as output:
                    shutil.copyfileobj(stream, output, length=1024 * 1024)
            else:
                raise ReplayError("frozen source archive contains unsupported member type")


def _frozen_plan_jobs(frozen_root: Path, curve: str) -> tuple[list[str], list[dict[str, Any]]]:
    code = (
        "import json; from bench import plan; "
        "print(json.dumps({'curves': plan.curve_catalog('standard'), "
        "'jobs': [job._asdict() for job in plan.build_jobs('standard', order_seed=12345, curve="
        + repr(curve)
        + ")]}, sort_keys=True))"
    )
    environment = os.environ.copy()
    environment["PYTHONPATH"] = os.pathsep.join(
        [str(frozen_root / "scripts"), environment.get("PYTHONPATH", "")]
    ).rstrip(os.pathsep)
    result = subprocess.run(
        [sys.executable, "-c", code],
        cwd=frozen_root,
        env=environment,
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        raise ReplayError("frozen measured source plan could not be loaded")
    try:
        payload = json.loads(result.stdout)
    except json.JSONDecodeError as error:
        raise ReplayError("frozen measured source plan returned invalid JSON") from error
    curves = payload.get("curves")
    jobs = payload.get("jobs")
    if (
        not isinstance(curves, list)
        or not isinstance(jobs, list)
        or not all(isinstance(job, dict) for job in jobs)
    ):
        raise ReplayError("frozen measured source plan shape changed")
    return curves, jobs


def _run_inventory_audit(
    *,
    frozen_root: Path,
    raw_root: Path,
    curve: str,
    source_sha: str,
    run_id: str,
    output_path: Path,
    usable_path: Path,
) -> None:
    plan_path = raw_root / f"{run_id}.plan.tsv"
    raw_path = raw_root / f"{run_id}.jsonl"
    receipts = raw_root / f"{run_id}.jobs" / "receipts.jsonl"
    logs = raw_root / f"{run_id}.jobs"
    args = [
        "audit",
        "--profile",
        "standard",
        "--curve",
        curve,
        "--source",
        source_sha,
        "--run-id",
        run_id,
        "--order-seed",
        str(ORDER_SEED),
        "--plan",
        str(plan_path),
        "--raw",
        str(raw_path),
        "--receipts",
        str(receipts),
        "--logs",
        str(logs),
        "--out",
        str(output_path),
        "--usable-out",
        str(usable_path),
    ]
    environment = os.environ.copy()
    environment["PYTHONPATH"] = os.pathsep.join(
        [str(frozen_root / "scripts"), environment.get("PYTHONPATH", "")]
    ).rstrip(os.pathsep)
    result = subprocess.run(
        [sys.executable, "-m", "bench.inventory", *args],
        cwd=frozen_root,
        env=environment,
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        raise ReplayError(f"strict inventory re-audit failed for {curve}")


def _remove_curve_raw(raw_root: Path, run_id: str) -> None:
    """Release the large raw archive payload once its audited JSONL is retained."""
    for path in (
        raw_root / f"{run_id}.jsonl",
        raw_root / f"{run_id}.plan.tsv",
        raw_root / f"{run_id}.jobs",
    ):
        if path.is_dir():
            shutil.rmtree(path)
        else:
            path.unlink(missing_ok=True)


def _run_analysis_cli(
    script: str,
    *,
    raw_root: Path,
    summary_root: Path,
    figures_root: Path,
    bootstrap_resamples: int,
    bootstrap_seed: int,
) -> None:
    print(f"starting {script} over the re-audited 32-curve cohort", flush=True)
    args = [
        sys.executable,
        str(ROOT / "scripts" / script),
        "--raw-dir",
        str(raw_root),
        "--summary-dir",
        str(summary_root),
        "--figures-dir",
        str(figures_root),
        "--bootstrap-resamples",
        str(bootstrap_resamples),
        "--bootstrap-seed",
        str(bootstrap_seed),
    ]
    result = subprocess.run(
        args,
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        raise ReplayError(f"{script} failed during strict analysis replay")
    print(f"finished {script}", flush=True)


def _verify_checked_binary_zip(
    zip_path: Path, metadata: Mapping[str, Any], manifest_path: Path
) -> None:
    verify_archive_digest(zip_path, metadata["archive_sha256"], metadata["github_digest"])
    with zipfile.ZipFile(zip_path) as archive:
        candidates = []
        for info in archive.infolist():
            validate_zip_member_name(info.filename)
            mode = (info.external_attr >> 16) & 0o170000
            if mode == 0o120000:
                raise ReplayError(f"symlink ZIP member: {info.filename}")
            if PurePosixPath(info.filename).name == "checked-binaries.tar.gz":
                candidates.append(info)
        if len(candidates) != 1:
            raise ReplayError("checked-binaries ZIP must contain one tar.gz member")
        tar_path = manifest_path.parent / "checked-binaries.tar.gz"
        tar_path.parent.mkdir(parents=True, exist_ok=True)
        with archive.open(candidates[0], "r") as source, tar_path.open("wb") as output:
            shutil.copyfileobj(source, output, length=1024 * 1024)
    try:
        if _sha256_file(tar_path) != metadata["tar_member_sha256"]:
            raise ReplayError("checked-binaries tar member digest mismatch")
        with tarfile.open(tar_path, mode="r:gz") as tar:
            members = [member for member in tar.getmembers() if member.isfile()]
            for member in members:
                validate_zip_member_name(member.name)
            manifest_members = [
                member
                for member in members
                if PurePosixPath(member.name).name == "binary-manifest.json"
            ]
            if len(manifest_members) != 1:
                raise ReplayError("checked-binaries tar lacks one binary manifest")
            extracted = tar.extractfile(manifest_members[0])
            if extracted is None:
                raise ReplayError("checked-binaries manifest is unreadable")
            manifest_path.parent.mkdir(parents=True, exist_ok=True)
            manifest_path.write_bytes(extracted.read())
            manifest = _load_json(manifest_path)
            actual_files: dict[str, str] = {}
            for name, expected in manifest.get("files", {}).items():
                matches = [
                    member
                    for member in members
                    if PurePosixPath(member.name).as_posix().endswith(name)
                ]
                if len(matches) != 1:
                    raise ReplayError(f"checked-binary member missing: {name}")
                stream = tar.extractfile(matches[0])
                if stream is None:
                    raise ReplayError(f"checked-binary member unreadable: {name}")
                digest = hashlib.sha256()
                while True:
                    chunk = stream.read(1024 * 1024)
                    if not chunk:
                        break
                    digest.update(chunk)
                actual = digest.hexdigest()
                actual_files[name] = actual
                if actual != expected:
                    raise ReplayError(f"checked-binary inner hash mismatch: {name}")
        validate_binary_manifest(
            manifest,
            source_sha=SOURCE_SHA,
            metadata=metadata,
            expected_artifact_id=EXPECTED_CHECKED_BINARY_ARTIFACT,
            expected_archive_sha256=EXPECTED_CHECKED_BINARY_ARCHIVE,
            expected_tar_member_sha256=EXPECTED_CHECKED_BINARY_TAR,
            expected_inner_hash_count=6,
            actual_files=actual_files,
        )
    finally:
        tar_path.unlink(missing_ok=True)


def _current_head(root: Path) -> str:
    value = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True)
    return _exact_sha(value.strip(), "analysis_source")


def run_replay(args: argparse.Namespace) -> int:
    if (
        args.measured_source != SOURCE_SHA
        or args.workflow_run != WORKFLOW_RUN
        or args.attempt != RUN_ATTEMPT
    ):
        raise ReplayError("this command is pinned to the original standard run/source/attempt")
    from bench import plan

    cohort_path = args.cohort.resolve()
    manifest = _load_json(cohort_path)
    expected_curves = plan.curve_catalog("standard")
    validate_cohort_manifest(
        manifest,
        expected_curves=expected_curves,
        source_sha=SOURCE_SHA,
        workflow_run=WORKFLOW_RUN,
        attempt=RUN_ATTEMPT,
    )
    current_head = _current_head(ROOT)
    analysis_source = args.analysis_source or current_head
    _exact_sha(analysis_source, "analysis_source")
    if analysis_source != current_head:
        raise ReplayError("analysis_source does not match the checked-out analysis commit")
    repo = args.repository or os.environ.get("GITHUB_REPOSITORY", "ayutaz/almost-linear-sssp")
    output_root = args.output_root.resolve()
    raw_root = (output_root.parent / "p6-analysis-raw").resolve()
    inventory_root = (output_root / "inventories").resolve()
    audited_root = (output_root / "audited").resolve()
    summary_root = (output_root / "summary").resolve()
    figures_root = (output_root / "figures").resolve()
    for path in (output_root, raw_root, inventory_root, audited_root, summary_root, figures_root):
        path.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="p6-frozen-", dir=output_root.parent) as frozen_dir:
        frozen_root = Path(frozen_dir)
        _materialize_frozen_source(ROOT, SOURCE_SHA, frozen_root)
        frozen_curves, _ = _frozen_plan_jobs(frozen_root, expected_curves[0])
        if frozen_curves != expected_curves:
            raise ReplayError("current and measured-source standard catalogs differ")
        query_artifact_metadata(repo, manifest)
        binary_zip = output_root.parent / "checked-binaries.zip"
        download_artifact_zip(EXPECTED_CHECKED_BINARY_ARTIFACT, binary_zip, repository=repo)
        _verify_checked_binary_zip(
            binary_zip, manifest["checked_binaries"], output_root / "binary-manifest.json"
        )
        binary_zip.unlink(missing_ok=True)
        expected_inventory_members = [item["inventory_member"] for item in manifest["curves"]]
        selected_inventory_members: list[str] = []

        for curve in manifest["curves"]:
            curve_name = curve["curve"]
            print(f"re-auditing curve {curve_name}", flush=True)
            frozen_curve_catalog, jobs = _frozen_plan_jobs(frozen_root, curve_name)
            if frozen_curve_catalog != expected_curves or len(jobs) != EXPECTED_PROCESSES_PER_CURVE:
                raise ReplayError(f"frozen measured source plan changed for {curve_name}")
            archive = output_root.parent / f"{curve_name}.zip"
            download_artifact_zip(curve["artifact_id"], archive, repository=repo)
            verify_archive_digest(archive, curve["archive_sha256"], curve["github_digest"])
            selected = extract_curve_members(
                archive,
                curve=curve_name,
                inventory_member=curve["inventory_member"],
                raw_root=raw_root,
                inventory_root=inventory_root,
            )
            selected_inventory_members.extend(
                PurePosixPath(member).name
                for member in selected
                if PurePosixPath(member).name == PurePosixPath(curve["inventory_member"]).name
            )
            extracted_inventory = inventory_root / PurePosixPath(curve["inventory_member"]).name
            if _sha256_file(extracted_inventory) != curve["inventory_sha256"]:
                raise ReplayError(f"inventory bytes changed for {curve_name}")
            original_inventory = _load_json(extracted_inventory)
            validate_inventory_identity(
                original_inventory,
                curve=curve_name,
                source_sha=SOURCE_SHA,
                workflow_run=WORKFLOW_RUN,
                attempt=RUN_ATTEMPT,
            )
            validate_inventory(
                original_inventory,
                expected_processes=EXPECTED_PROCESSES_PER_CURVE,
                expected_exclusions=curve["excluded_timing_records"],
                expected_jobs=jobs,
            )
            fresh_inventory = audited_root / f"{original_inventory['run_id']}.inventory.json"
            usable = audited_root / f"{original_inventory['run_id']}.jsonl"
            _run_inventory_audit(
                frozen_root=frozen_root,
                raw_root=raw_root,
                curve=curve_name,
                source_sha=SOURCE_SHA,
                run_id=original_inventory["run_id"],
                output_path=fresh_inventory,
                usable_path=usable,
            )
            if _load_json(fresh_inventory) != original_inventory:
                raise ReplayError(f"fresh inventory differs from original for {curve_name}")
            shutil.copy2(fresh_inventory, inventory_root / f"{curve_name}.json")
            _remove_curve_raw(raw_root, original_inventory["run_id"])
            archive.unlink(missing_ok=True)
            print(f"re-audited curve {curve_name}", flush=True)
        validate_selected_members(
            sorted(selected_inventory_members),
            sorted(PurePosixPath(member).name for member in expected_inventory_members),
        )
    _run_analysis_cli(
        "analyze_results.py",
        raw_root=audited_root,
        summary_root=summary_root,
        figures_root=figures_root,
        bootstrap_resamples=args.bootstrap_resamples,
        bootstrap_seed=args.bootstrap_seed,
    )
    _run_analysis_cli(
        "scaling_fit.py",
        raw_root=audited_root,
        summary_root=summary_root,
        figures_root=figures_root,
        bootstrap_resamples=args.bootstrap_resamples,
        bootstrap_seed=args.bootstrap_seed,
    )
    provenance = {
        "version": 1,
        "status": "complete",
        "analysis_source": analysis_source,
        "measured_source": SOURCE_SHA,
        "workflow_run": WORKFLOW_RUN,
        "run_attempt": RUN_ATTEMPT,
        "order_seed": ORDER_SEED,
        "bootstrap_resamples": args.bootstrap_resamples,
        "bootstrap_seed": args.bootstrap_seed,
        "curve_count": EXPECTED_CURVES,
        "process_counts": manifest["counts_collected"],
        "checked_binaries": manifest["checked_binaries"],
        "cohort_manifest_sha256": _sha256_file(cohort_path),
        "artifact_catalog_verified": True,
        "inventory_reaudit_verified": True,
        "curve_artifacts": [
            {
                "curve": curve["curve"],
                "artifact_id": curve["artifact_id"],
                "archive_sha256": curve["archive_sha256"],
                "github_digest": curve["github_digest"],
                "inventory_member": curve["inventory_member"],
                "inventory_sha256": curve["inventory_sha256"],
            }
            for curve in manifest["curves"]
        ],
        "analysis_only": True,
        "binaries_executed": False,
        "measurements_restarted": False,
    }
    (output_root / "provenance.json").write_text(
        json.dumps(provenance, indent=2) + "\n", encoding="utf-8"
    )
    (output_root / "success.json").write_text(
        json.dumps(
            {
                "version": 1,
                "status": "complete",
                "analysis_source": analysis_source,
                "measured_source": SOURCE_SHA,
                "workflow_run": WORKFLOW_RUN,
                "run_attempt": RUN_ATTEMPT,
                "curve_count": EXPECTED_CURVES,
                "analysis_only": True,
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--cohort", type=Path, default=ROOT / "results/summary/standard/cohort.json"
    )
    parser.add_argument("--output-root", type=Path, required=True)
    parser.add_argument("--repository", default=None)
    parser.add_argument("--measured-source", default=SOURCE_SHA)
    parser.add_argument("--workflow-run", type=int, default=WORKFLOW_RUN)
    parser.add_argument("--attempt", type=int, default=RUN_ATTEMPT)
    parser.add_argument("--analysis-source", default=None)
    parser.add_argument("--bootstrap-resamples", type=int, default=BOOTSTRAP_RESAMPLES)
    parser.add_argument("--bootstrap-seed", type=int, default=BOOTSTRAP_SEED)
    args = parser.parse_args(argv)
    if args.bootstrap_resamples < 1:
        parser.error("--bootstrap-resamples must be positive")
    try:
        return run_replay(args)
    except (
        OSError,
        ReplayError,
        subprocess.CalledProcessError,
        zipfile.BadZipFile,
        tarfile.TarError,
    ) as error:
        try:
            failure_root = args.output_root.resolve()
            failure_root.mkdir(parents=True, exist_ok=True)
            (failure_root / "failure.json").write_text(
                json.dumps(
                    {
                        "version": 1,
                        "status": "failed",
                        "analysis_only": True,
                        "measured_source": SOURCE_SHA,
                        "workflow_run": WORKFLOW_RUN,
                        "run_attempt": RUN_ATTEMPT,
                        "error": str(error),
                    },
                    indent=2,
                )
                + "\n",
                encoding="utf-8",
            )
        except OSError:
            pass
        print(f"strict standard analysis replay failed: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
