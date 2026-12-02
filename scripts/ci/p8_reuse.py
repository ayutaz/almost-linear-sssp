"""Strict verification and reuse of the frozen pilot checked-binary artifact."""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import io
import json
import os
import shutil
import subprocess
import tarfile
import tempfile
from collections.abc import Mapping, Sequence
from pathlib import Path, PurePosixPath
from typing import Any

from ci import p8_report

SHA40 = p8_report.SHA40
SHA256 = p8_report.SHA256
WORKFLOW_PATH = p8_report.WORKFLOW_PATH
ZIP_MEMBERS = frozenset({"plan.json", "binary-manifest.json", "checked-binaries.tar.gz"})
TAR_FILES = frozenset(
    f"build/{preset}/{name}"
    for preset in ("release", "release-diag")
    for name in ("sssp_bench_runner", "CMakeCache.txt", "compile_commands.json")
)
TAR_MANIFEST = ".cache/p8/binary-manifest.json"
MAX_TAR_MEMBER_BYTES = p8_report.MAX_PROVIDER_ZIP_BYTES
MAX_TAR_TOTAL_BYTES = p8_report.MAX_EXTRACTED_BYTES


def _source(value: Any, label: str) -> str:
    if not isinstance(value, str) or SHA40.fullmatch(value) is None:
        raise ValueError(f"{label} is not an exact lowercase source SHA")
    return value


def _digest(value: Any, label: str) -> str:
    if not isinstance(value, str) or SHA256.fullmatch(value) is None:
        raise ValueError(f"{label} is not a SHA256 digest")
    return value


def _integer(value: Any, label: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ValueError(f"{label} is not a positive integer")
    return value


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _timestamp(value: Any, label: str) -> dt.datetime:
    if not isinstance(value, str) or not value:
        raise ValueError(f"{label} is missing")
    try:
        parsed = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (TypeError, ValueError, OverflowError) as error:
        raise ValueError(f"{label} is not a valid ISO-8601 timestamp") from error
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError(f"{label} must include a UTC offset")
    return parsed.astimezone(dt.UTC)


def _binary(protocol: Mapping[str, Any]) -> Mapping[str, Any]:
    value = protocol.get("pilot_checked_binary")
    if not isinstance(value, Mapping):
        raise ValueError("protocol has no pilot_checked_binary record")
    required = (
        "run_id",
        "attempt",
        "artifact_id",
        "artifact_name",
        "github_digest",
        "size_in_bytes",
        "archive_sha256",
        "manifest_sha256",
    )
    if any(field not in value for field in required):
        raise ValueError("pilot_checked_binary is incomplete")
    return value


def _failure_recovery(protocol: Mapping[str, Any]) -> tuple[Mapping[str, Any], Mapping[str, Any]]:
    value = protocol.get("pilot_failure_recovery")
    if not isinstance(value, Mapping):
        raise ValueError("failed pilot requires a pilot_failure_recovery record")
    checked = value.get("checked_job_name")
    measures = value.get("measure_job_names")
    allowed = value.get("allowed_failed_job_names")
    if (
        not isinstance(checked, str)
        or not checked
        or not isinstance(measures, list)
        or not measures
        or any(not isinstance(name, str) or not name for name in measures)
        or len(set(measures)) != len(measures)
        or not isinstance(allowed, list)
        or any(not isinstance(name, str) or not name for name in allowed)
        or len(set(allowed)) != len(allowed)
        or checked in measures
        or checked in allowed
        or set(measures) & set(allowed)
    ):
        raise ValueError("pilot failure job policy is malformed")
    replay = value.get("replay")
    if not isinstance(replay, Mapping):
        raise ValueError("failed pilot has no analysis-only replay record")
    required = (
        "run_id",
        "attempt",
        "workflow_path",
        "analysis_source_sha",
        "artifact_id",
        "artifact_name",
        "github_digest",
        "size_in_bytes",
    )
    if any(field not in replay for field in required):
        raise ValueError("analysis-only replay record is incomplete")
    _integer(replay.get("run_id"), "analysis replay run id")
    _integer(replay.get("attempt"), "analysis replay run attempt")
    if not isinstance(replay.get("workflow_path"), str) or not replay.get("workflow_path"):
        raise ValueError("analysis replay workflow path is malformed")
    _source(replay.get("analysis_source_sha"), "analysis replay source SHA")
    _integer(replay.get("artifact_id"), "analysis replay artifact id")
    if not isinstance(replay.get("artifact_name"), str) or not replay.get("artifact_name"):
        raise ValueError("analysis replay artifact name is malformed")
    _digest(replay.get("github_digest"), "analysis replay provider digest")
    _integer(replay.get("size_in_bytes"), "analysis replay provider size")
    return value, replay


def _verify_pilot_jobs(
    jobs_response: Mapping[str, Any], recovery: Mapping[str, Any]
) -> dict[str, Any]:
    jobs = jobs_response.get("jobs")
    if not isinstance(jobs, list):
        raise ValueError("failed pilot jobs response has no jobs list")
    checked = recovery["checked_job_name"]
    measures = set(recovery["measure_job_names"])
    allowed = set(recovery["allowed_failed_job_names"])
    expected = {checked} | measures | allowed
    seen: set[str] = set()
    failed: list[str] = []
    for job in jobs:
        if not isinstance(job, Mapping) or not isinstance(job.get("name"), str):
            raise ValueError("failed pilot jobs response has a malformed job")
        name = job["name"]
        if name in seen:
            raise ValueError(f"failed pilot jobs response duplicates job: {name}")
        seen.add(name)
        if job.get("status") != "completed":
            raise ValueError(f"pilot job is not completed: {name}")
        conclusion = job.get("conclusion")
        if conclusion != "success":
            failed.append(name)
            if name not in allowed:
                raise ValueError(f"pilot job failed outside the allowed report set: {name}")
    missing = expected - seen
    if missing:
        raise ValueError(f"failed pilot jobs response is missing jobs: {sorted(missing)}")
    if not failed or not set(failed) <= allowed:
        raise ValueError("failed pilot has no explicitly allowed failed job")
    for required in (checked, *measures):
        job = next(item for item in jobs if item.get("name") == required)
        if job.get("conclusion") != "success":
            raise ValueError(f"checked or measure job did not succeed: {required}")
    return {"checked_job": checked, "measure_jobs": sorted(measures), "failed_jobs": sorted(failed)}


def _verify_analysis_replay(
    *,
    recovery: Mapping[str, Any],
    replay: Mapping[str, Any],
    source: str,
    binary: Mapping[str, Any],
    pilot_run: Mapping[str, Any],
    replay_run: Mapping[str, Any],
    replay_artifact: Mapping[str, Any],
    replay_zip: bytes,
) -> dict[str, Any]:
    replay_source = _source(replay["analysis_source_sha"], "analysis replay source SHA")
    _equal(replay_run.get("id"), replay["run_id"], "analysis replay run id")
    _equal(replay_run.get("run_attempt"), replay["attempt"], "analysis replay run attempt")
    _equal(replay_run.get("path"), replay["workflow_path"], "analysis replay workflow path")
    _equal(replay_run.get("head_sha"), replay_source, "analysis replay workflow head SHA")
    _equal(replay_run.get("status"), "completed", "analysis replay run status")
    _equal(replay_run.get("conclusion"), "success", "analysis replay run conclusion")
    artifact_id = _integer(replay["artifact_id"], "analysis replay artifact id")
    _equal(replay_artifact.get("id"), artifact_id, "analysis replay artifact id")
    _equal(replay_artifact.get("name"), replay["artifact_name"], "analysis replay artifact name")
    provider_run = replay_artifact.get("workflow_run")
    if not isinstance(provider_run, Mapping):
        raise ValueError("analysis replay artifact has no workflow run identity")
    _equal(provider_run.get("id"), replay["run_id"], "analysis replay provider run id")
    for field in ("run_attempt", "path", "head_sha"):
        if field in provider_run:
            _equal(
                provider_run.get(field),
                replay_run.get(field),
                f"analysis replay provider {field}",
            )
    if replay_artifact.get("expired", False) is not False:
        raise ValueError("analysis replay artifact is expired")
    created_at = _timestamp(
        replay_artifact.get("created_at"), "analysis replay artifact created_at"
    )
    started_at = _timestamp(
        replay_run.get("run_started_at") or replay_run.get("created_at"),
        "analysis replay attempt start timestamp",
    )
    if created_at < started_at:
        raise ValueError("analysis replay artifact predates the requested attempt")
    provider_digest = _digest(replay["github_digest"], "analysis replay provider digest")
    _equal(replay_artifact.get("digest"), provider_digest, "analysis replay provider digest")
    size = _integer(replay["size_in_bytes"], "analysis replay provider size")
    _equal(replay_artifact.get("size_in_bytes"), size, "analysis replay provider size")
    with tempfile.TemporaryDirectory() as temp:
        extracted_path = Path(temp) / "replay"
        p8_report.extract_verified_zip(
            replay_zip,
            destination=extracted_path,
            provider_digest=provider_digest,
            provider_size=size,
        )
        required = {
            "replay-receipt.json",
            "replay-success.json",
            "success.json",
            "provenance.json",
        }
        if not required <= {path.name for path in extracted_path.iterdir() if path.is_file()}:
            raise ValueError("analysis replay artifact lacks strict receipt/provenance markers")
        receipt = json.loads((extracted_path / "replay-receipt.json").read_text(encoding="utf-8"))
        replay_success = json.loads(
            (extracted_path / "replay-success.json").read_text(encoding="utf-8")
        )
        success = json.loads((extracted_path / "success.json").read_text(encoding="utf-8"))
        provenance = json.loads((extracted_path / "provenance.json").read_text(encoding="utf-8"))
    if (
        not isinstance(receipt, Mapping)
        or not isinstance(replay_success, Mapping)
        or not isinstance(success, Mapping)
        or not isinstance(provenance, Mapping)
    ):
        raise ValueError("analysis replay markers are malformed")
    _equal(receipt.get("version"), 1, "analysis replay receipt version")
    _equal(receipt.get("status"), "complete", "analysis replay receipt status")
    _equal(receipt.get("success"), True, "analysis replay receipt success")
    _equal(receipt.get("analysis_only"), True, "analysis replay receipt analysis_only")
    _equal(receipt.get("measurements_restarted"), False, "analysis replay receipt restart")
    _equal(receipt.get("measured_source"), source, "analysis replay receipt measured source")
    _equal(receipt.get("analysis_source"), replay_source, "analysis replay receipt source")
    _equal(
        receipt.get("original_workflow_run"),
        pilot_run.get("id"),
        "analysis replay receipt pilot run",
    )
    _equal(
        receipt.get("original_run_attempt"),
        pilot_run.get("run_attempt"),
        "analysis replay receipt pilot attempt",
    )
    _equal(
        receipt.get("original_workflow_head_sha"),
        pilot_run.get("head_sha"),
        "analysis replay receipt pilot head",
    )
    _equal(
        receipt.get("original_workflow_path"),
        WORKFLOW_PATH,
        "analysis replay receipt pilot path",
    )
    _equal(receipt.get("replay_workflow_run"), replay_run.get("id"), "analysis replay receipt run")
    _equal(
        receipt.get("replay_run_attempt"),
        replay_run.get("run_attempt"),
        "analysis replay receipt attempt",
    )
    _equal(
        receipt.get("replay_workflow_head_sha"),
        replay_source,
        "analysis replay receipt head",
    )
    artifacts = receipt.get("provider_artifacts")
    if not isinstance(artifacts, list):
        raise ValueError("analysis replay receipt has no provider artifact catalog")
    matching = [
        item
        for item in artifacts
        if isinstance(item, Mapping) and item.get("artifact_id") == binary.get("artifact_id")
    ]
    if len(matching) != 1:
        raise ValueError("analysis replay receipt lacks the checked artifact")
    checked_record = matching[0]
    for field, expected in (
        ("artifact_name", binary.get("artifact_name")),
        ("github_digest", binary.get("github_digest")),
        ("provider_digest", binary.get("github_digest")),
        ("provider_size", binary.get("size_in_bytes")),
    ):
        _equal(checked_record.get(field), expected, f"analysis replay receipt checked {field}")
    _equal(
        replay_success.get("marker"),
        "strict-analysis-replay-success",
        "analysis replay success marker",
    )
    for field in (
        "version",
        "status",
        "success",
        "analysis_only",
        "measurements_restarted",
        "analysis_source",
        "measured_source",
        "original_workflow_run",
        "original_run_attempt",
        "original_workflow_head_sha",
        "original_workflow_path",
        "replay_workflow_run",
        "replay_run_attempt",
        "replay_workflow_head_sha",
        "provider_artifacts",
    ):
        _equal(
            replay_success.get(field),
            receipt.get(field),
            f"analysis replay success receipt field {field}",
        )
    for label, marker in (("success", success), ("provenance", provenance)):
        _equal(marker.get("version"), 1, f"analysis replay {label} version")
        _equal(marker.get("status"), "complete", f"analysis replay {label} status")
        _equal(marker.get("analysis_source"), replay_source, f"analysis replay {label} source")
        _equal(marker.get("measured_source"), source, f"analysis replay {label} measured source")
        if "original_workflow_run" in marker:
            _equal(
                marker.get("original_workflow_run"),
                pilot_run.get("id"),
                f"analysis replay {label} original pilot run",
            )
            _equal(
                marker.get("original_run_attempt"),
                pilot_run.get("run_attempt"),
                f"analysis replay {label} original pilot attempt",
            )
            _equal(
                marker.get("replay_workflow_run"),
                replay_run.get("id"),
                f"analysis replay {label} replay run",
            )
            _equal(
                marker.get("replay_run_attempt"),
                replay_run.get("run_attempt"),
                f"analysis replay {label} replay attempt",
            )
            if "replay_workflow_head" in marker:
                _equal(
                    marker.get("replay_workflow_head"),
                    replay_source,
                    f"analysis replay {label} replay head",
                )
        else:
            _equal(
                marker.get("workflow_run"),
                pilot_run.get("id"),
                f"analysis replay {label} pilot run",
            )
            _equal(
                marker.get("run_attempt"),
                pilot_run.get("run_attempt"),
                f"analysis replay {label} pilot attempt",
            )
        _equal(marker.get("analysis_only"), True, f"analysis replay {label} analysis_only")
    _equal(success.get("success"), True, "analysis replay report success")
    _equal(
        provenance.get("measurements_restarted"),
        False,
        "analysis replay measurements_restarted",
    )
    _equal(
        provenance.get("checked_binary_archive_sha256"),
        binary.get("archive_sha256"),
        "analysis replay checked archive",
    )
    _equal(
        provenance.get("checked_binary_manifest_sha256"),
        binary.get("manifest_sha256"),
        "analysis replay checked manifest",
    )
    _equal(
        provenance.get("workflow_head_sha"),
        pilot_run.get("head_sha"),
        "analysis replay provenance pilot head",
    )
    checked = provenance.get("checked_binaries")
    if isinstance(checked, Mapping):
        for field in ("artifact_id", "github_digest", "archive_sha256", "manifest_sha256"):
            _equal(checked.get(field), binary.get(field), f"analysis replay checked-binary {field}")
        _equal(checked.get("all_six_inner_hashes_verified"), True, "analysis replay inner hashes")
    return {
        "run_id": replay["run_id"],
        "attempt": replay["attempt"],
        "artifact_id": artifact_id,
        "analysis_source_sha": replay_source,
    }


def _safe_tar_name(name: str) -> str:
    path = PurePosixPath(name)
    if not name or "\\" in name or path.is_absolute() or ".." in path.parts:
        raise ValueError(f"unsafe checked-binary member name: {name!r}")
    return name


def _verify_tar_members(
    archive_bytes: bytes, manifest: Mapping[str, Any], manifest_bytes: bytes
) -> list[str]:
    files = manifest.get("files")
    if not isinstance(files, Mapping) or set(files) != TAR_FILES:
        raise ValueError("binary manifest does not enumerate the exact six checked files")
    expected_members = TAR_FILES | {TAR_MANIFEST}
    seen: set[str] = set()
    declared_total = 0
    with tarfile.open(fileobj=io.BytesIO(archive_bytes), mode="r:gz") as archive:
        for member in archive:
            name = _safe_tar_name(member.name)
            if name not in expected_members or name in seen or not member.isfile():
                raise ValueError(f"checked-binary archive has invalid member: {name}")
            declared_size = member.size
            if (
                not isinstance(declared_size, int)
                or declared_size < 0
                or declared_size > MAX_TAR_MEMBER_BYTES
                or declared_total + declared_size > MAX_TAR_TOTAL_BYTES
            ):
                raise ValueError(f"checked-binary member exceeds declared size limits: {name}")
            seen.add(name)
            declared_total += declared_size
            payload = archive.extractfile(member)
            if payload is None:
                raise ValueError(f"checked-binary archive member is unreadable: {name}")
            data = payload.read()
            if name == TAR_MANIFEST:
                if data != manifest_bytes:
                    raise ValueError("embedded binary manifest differs from ZIP manifest")
                continue
            expected = files.get(name)
            if _digest(expected, f"binary manifest {name}") != _sha(data):
                raise ValueError(f"checked-binary member hash mismatch: {name}")
    if seen != expected_members:
        raise ValueError("checked-binary archive has unexpected manifest or binary members")
    return sorted(TAR_FILES)


def _equal(actual: Any, expected: Any, label: str) -> None:
    if actual != expected:
        raise ValueError(f"{label} does not match the frozen pilot metadata")


def verify_pilot_checked_binary(
    protocol: Mapping[str, Any],
    *,
    main_source_sha: str,
    protocol_ref: str,
    pilot_run: Mapping[str, Any],
    provider_artifact: Mapping[str, Any],
    provider_zip: bytes,
    destination: Path,
    pilot_jobs: Mapping[str, Any] | None = None,
    replay_run: Mapping[str, Any] | None = None,
    replay_artifact: Mapping[str, Any] | None = None,
    replay_zip: bytes | None = None,
) -> dict[str, Any]:
    source = _source(main_source_sha, "main_source_sha")
    protocol_sha = _source(protocol_ref, "protocol_ref")
    if "protocol_ref" in protocol:
        _equal(protocol.get("protocol_ref"), protocol_sha, "protocol ref")
    _equal(protocol.get("source_sha"), source, "protocol source_sha")
    binary = _binary(protocol)
    _equal(protocol.get("pilot_workflow_path"), WORKFLOW_PATH, "pilot workflow path")
    pilot_head = _source(protocol.get("pilot_workflow_head_sha"), "pilot workflow head SHA")
    _equal(binary.get("run_id"), pilot_run.get("id"), "pilot run id")
    _equal(binary.get("attempt"), pilot_run.get("run_attempt"), "pilot run attempt")
    _equal(pilot_run.get("path"), WORKFLOW_PATH, "pilot workflow path")
    _equal(pilot_run.get("head_sha"), pilot_head, "pilot workflow head SHA")
    _equal(pilot_run.get("status"), "completed", "pilot run status")
    conclusion = pilot_run.get("conclusion")
    recovery_result: dict[str, Any] | None = None
    if conclusion == "success":
        pass
    elif conclusion == "failure":
        recovery, replay = _failure_recovery(protocol)
        if pilot_jobs is None:
            raise ValueError("failed pilot has no verified jobs response")
        _verify_pilot_jobs(pilot_jobs, recovery)
        if replay_run is None or replay_artifact is None or replay_zip is None:
            raise ValueError("failed pilot has no verified analysis-only replay")
        recovery_result = _verify_analysis_replay(
            recovery=recovery,
            replay=replay,
            source=source,
            binary=binary,
            pilot_run=pilot_run,
            replay_run=replay_run,
            replay_artifact=replay_artifact,
            replay_zip=replay_zip,
        )
    else:
        raise ValueError(
            "pilot run conclusion is neither success nor an explicitly recoverable failure"
        )
    _equal(binary.get("artifact_name"), f"p8-pilot-checked-{source}", "pilot artifact name")
    _equal(provider_artifact.get("id"), binary.get("artifact_id"), "provider artifact id")
    _equal(provider_artifact.get("name"), binary.get("artifact_name"), "provider artifact name")
    provider_run = provider_artifact.get("workflow_run")
    if not isinstance(provider_run, Mapping):
        raise ValueError("provider artifact has no workflow run identity")
    _equal(
        provider_run.get("id"),
        binary.get("run_id"),
        "provider run id",
    )
    if provider_artifact.get("expired", False) is not False:
        raise ValueError("pilot provider artifact is expired")
    for field in ("run_attempt", "path", "head_sha"):
        if field in provider_run:
            _equal(provider_run.get(field), pilot_run.get(field), f"provider workflow run {field}")
    artifact_created = _timestamp(
        provider_artifact.get("created_at"), "provider artifact created_at"
    )
    attempt_started = _timestamp(
        pilot_run.get("run_started_at") or pilot_run.get("created_at"),
        "pilot attempt start timestamp",
    )
    if artifact_created < attempt_started:
        raise ValueError("pilot provider artifact predates the requested run attempt")
    provider_digest = _digest(binary.get("github_digest"), "pilot provider digest")
    _equal(provider_artifact.get("digest"), provider_digest, "provider digest")
    size = _integer(binary.get("size_in_bytes"), "pilot provider size")
    _equal(provider_artifact.get("size_in_bytes"), size, "provider size")
    _digest(binary.get("archive_sha256"), "checked-binary archive SHA256")
    _digest(binary.get("manifest_sha256"), "checked-binary manifest SHA256")
    if destination.exists():
        raise ValueError(f"refusing to overwrite existing reuse destination: {destination}")
    extracted = p8_report.extract_verified_zip(
        provider_zip,
        destination=destination,
        provider_digest=provider_digest,
        provider_size=size,
    )
    try:
        members = set(extracted["member_hashes"])
        if members != ZIP_MEMBERS:
            raise ValueError("pilot checked artifact ZIP has missing or extra members")
        plan = json.loads((destination / "plan.json").read_text(encoding="utf-8"))
        manifest_bytes = (destination / "binary-manifest.json").read_bytes()
        archive_bytes = (destination / "checked-binaries.tar.gz").read_bytes()
        manifest = json.loads(manifest_bytes)
        if not isinstance(plan, Mapping) or not isinstance(manifest, Mapping):
            raise ValueError("pilot checked plan or binary manifest is malformed")
        expected_plan = p8_report.p8.build_plan(p8_report.p8._default_config("pilot")).to_json()
        _equal(plan, expected_plan, "checked pilot plan")
        _equal(manifest.get("source_sha"), source, "checked manifest source")
        _equal(_sha(manifest_bytes), binary.get("manifest_sha256"), "manifest SHA")
        _equal(_sha(archive_bytes), binary.get("archive_sha256"), "archive SHA")
        tar_members = _verify_tar_members(archive_bytes, manifest, manifest_bytes)
    except Exception:
        shutil.rmtree(destination, ignore_errors=True)
        raise
    result = {
        "source_sha": source,
        "protocol_ref": protocol_sha,
        "pilot_run_id": binary["run_id"],
        "pilot_attempt": binary["attempt"],
        "artifact_id": binary["artifact_id"],
        "artifact_name": binary["artifact_name"],
        "provider_digest": provider_digest,
        "provider_size": size,
        "manifest_sha256": binary["manifest_sha256"],
        "archive_sha256": binary["archive_sha256"],
        "tar_members": tar_members,
    }
    if recovery_result is not None:
        result["failure_recovery"] = recovery_result
    return result


def _gh_json(repository: str, endpoint: str) -> Any:
    if not os.environ.get("GH_TOKEN"):
        raise OSError("GH_TOKEN is required for pilot checked-binary reuse")
    result = subprocess.run(
        ["gh", "api", f"repos/{repository}/{endpoint}"],
        check=True,
        capture_output=True,
        text=True,
    )
    return json.loads(result.stdout)


def _gh_bytes(repository: str, endpoint: str) -> bytes:
    if not os.environ.get("GH_TOKEN"):
        raise OSError("GH_TOKEN is required for pilot checked-binary reuse")
    with tempfile.TemporaryDirectory() as temp:
        path = Path(temp) / "artifact.zip"
        with path.open("wb") as output:
            subprocess.run(
                ["gh", "api", f"repos/{repository}/{endpoint}"],
                check=True,
                stdout=output,
            )
        return path.read_bytes()


def fetch_pilot_checked_binary(
    *,
    repository: str,
    protocol: Mapping[str, Any],
    source_sha: str,
    protocol_ref: str,
    destination: Path,
) -> dict[str, Any]:
    source = _source(source_sha, "source_sha")
    protocol_sha = _source(protocol_ref, "protocol_ref")
    binary = _binary(protocol)
    run_id = _integer(binary.get("run_id"), "pilot run id")
    attempt = _integer(binary.get("attempt"), "pilot run attempt")
    run = _gh_json(repository, f"actions/runs/{run_id}/attempts/{attempt}")
    recovery: Mapping[str, Any] | None = None
    replay: Mapping[str, Any] | None = None
    jobs: Mapping[str, Any] | None = None
    if (
        isinstance(run, Mapping)
        and run.get("status") == "completed"
        and run.get("conclusion") == "failure"
    ):
        recovery, replay = _failure_recovery(protocol)
        jobs = _gh_json(repository, f"actions/runs/{run_id}/attempts/{attempt}/jobs?per_page=100")
    artifacts = _gh_json(repository, f"actions/runs/{run_id}/artifacts?per_page=100")
    items = artifacts.get("artifacts") if isinstance(artifacts, Mapping) else None
    if not isinstance(items, list):
        raise ValueError("GitHub artifact response has no artifact list")
    expected_name = f"p8-pilot-checked-{source}"
    matches = [
        item for item in items if isinstance(item, Mapping) and item.get("name") == expected_name
    ]
    if len(matches) != 1:
        raise ValueError("pilot checked-binary artifact is missing or duplicated")
    provider = matches[0]
    provider_id = _integer(provider.get("id"), "provider artifact id")
    if provider_id != binary.get("artifact_id"):
        raise ValueError("provider artifact id differs from frozen protocol")
    provider_zip = _gh_bytes(repository, f"actions/artifacts/{provider_id}/zip")
    replay_run = replay_artifact = None
    replay_zip = None
    if recovery is not None and replay is not None:
        replay_run_id = _integer(replay.get("run_id"), "analysis replay run id")
        replay_attempt = _integer(replay.get("attempt"), "analysis replay run attempt")
        replay_run = _gh_json(repository, f"actions/runs/{replay_run_id}/attempts/{replay_attempt}")
        replay_catalog = _gh_json(
            repository, f"actions/runs/{replay_run_id}/artifacts?per_page=100"
        )
        replay_items = (
            replay_catalog.get("artifacts") if isinstance(replay_catalog, Mapping) else None
        )
        if not isinstance(replay_items, list):
            raise ValueError("analysis replay artifact response has no artifact list")
        replay_matches = [
            item
            for item in replay_items
            if isinstance(item, Mapping) and item.get("name") == replay.get("artifact_name")
        ]
        if len(replay_matches) != 1:
            raise ValueError("analysis replay artifact is missing or duplicated")
        replay_artifact = replay_matches[0]
        if replay_artifact.get("id") != replay.get("artifact_id"):
            raise ValueError("analysis replay artifact id differs from frozen protocol")
        replay_zip = _gh_bytes(repository, f"actions/artifacts/{replay_artifact['id']}/zip")
    return verify_pilot_checked_binary(
        protocol,
        main_source_sha=source,
        protocol_ref=protocol_sha,
        pilot_run=run,
        provider_artifact=provider,
        provider_zip=provider_zip,
        destination=destination,
        pilot_jobs=jobs,
        replay_run=replay_run,
        replay_artifact=replay_artifact,
        replay_zip=replay_zip,
    )


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    subparsers = parser.add_subparsers(dest="command", required=True)
    fetch = subparsers.add_parser("fetch")
    fetch.add_argument("--repository", required=True)
    fetch.add_argument("--protocol-file", type=Path, required=True)
    fetch.add_argument("--source", required=True)
    fetch.add_argument("--protocol-ref", required=True)
    fetch.add_argument("--destination", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == "fetch":
            protocol = json.loads(args.protocol_file.read_text(encoding="utf-8"))
            if not isinstance(protocol, Mapping):
                raise ValueError("protocol file must contain an object")
            result = fetch_pilot_checked_binary(
                repository=args.repository,
                protocol=protocol,
                source_sha=args.source,
                protocol_ref=args.protocol_ref,
                destination=args.destination,
            )
            print(json.dumps(result, sort_keys=True))
            return 0
    except (OSError, ValueError, KeyError, TypeError, json.JSONDecodeError) as error:
        print(f"invalid pilot checked-binary reuse input: {error}")
        return 2
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
