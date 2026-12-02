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
    _equal(pilot_run.get("conclusion"), "success", "pilot run conclusion")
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
    return {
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
    return verify_pilot_checked_binary(
        protocol,
        main_source_sha=source,
        protocol_ref=protocol_sha,
        pilot_run=run,
        provider_artifact=provider,
        provider_zip=provider_zip,
        destination=destination,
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
