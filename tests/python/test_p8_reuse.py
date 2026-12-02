"""Synthetic provider contracts for strict main-run checked-binary reuse."""

from __future__ import annotations

import copy
import hashlib
import io
import json
import tarfile
import zipfile
from pathlib import Path

import pytest
from bench import p8_multiseed as p8
from ci import p8_reuse

SOURCE_A = "a" * 40
PILOT_HEAD = "b" * 40
PROTOCOL_REF = "c" * 40
WORKFLOW_PATH = ".github/workflows/p8-multiseed.yml"
RUN_STARTED_AT = "2026-12-03T00:00:00Z"
ARTIFACT_CREATED_AT = "2026-12-03T00:05:00Z"
RUN_ID = 46914954660
ATTEMPT = 1
ARTIFACT_ID = 7311
ARTIFACT_NAME = f"p8-pilot-checked-{SOURCE_A}"
TAR_FILES = (
    "build/release/sssp_bench_runner",
    "build/release/CMakeCache.txt",
    "build/release/compile_commands.json",
    "build/release-diag/sssp_bench_runner",
    "build/release-diag/CMakeCache.txt",
    "build/release-diag/compile_commands.json",
)
TAR_MANIFEST = ".cache/p8/binary-manifest.json"


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _fixture(tmp_path: Path) -> tuple[dict, dict, bytes, dict[str, bytes]]:
    tar_members: dict[str, bytes] = {}
    for index, name in enumerate(TAR_FILES):
        tar_members[name] = f"synthetic-binary-{index}".encode()
    manifest = {
        "version": 1,
        "source_sha": SOURCE_A,
        "files": {name: _sha(data) for name, data in tar_members.items()},
        "builds": {
            "release": {
                "compiler": "clang++-22",
                "build_type": "Release",
                "build_flags": "-O2 -fno-fast-math",
                "diagnostics_enabled": False,
            },
            "release-diag": {
                "compiler": "clang++-22",
                "build_type": "Release",
                "build_flags": "-O2 -fno-fast-math",
                "diagnostics_enabled": True,
            },
        },
    }
    manifest_bytes = (json.dumps(manifest, sort_keys=True, indent=2) + "\n").encode()
    tar_payload = io.BytesIO()
    with tarfile.open(fileobj=tar_payload, mode="w:gz") as archive:
        info = tarfile.TarInfo(TAR_MANIFEST)
        info.size = len(manifest_bytes)
        archive.addfile(info, io.BytesIO(manifest_bytes))
        for name, data in tar_members.items():
            info = tarfile.TarInfo(name)
            info.size = len(data)
            archive.addfile(info, io.BytesIO(data))
    archive_bytes = tar_payload.getvalue()
    zip_payload = io.BytesIO()
    with zipfile.ZipFile(zip_payload, "w") as archive:
        plan_bytes = (
            json.dumps(p8.build_plan(p8._default_config("pilot")).to_json(), sort_keys=True) + "\n"
        ).encode()
        archive.writestr("plan.json", plan_bytes)
        archive.writestr("binary-manifest.json", manifest_bytes)
        archive.writestr("checked-binaries.tar.gz", archive_bytes)
    provider_zip = zip_payload.getvalue()
    provider_digest = "sha256:" + _sha(provider_zip)
    protocol = {
        "source_sha": SOURCE_A,
        "protocol_ref": PROTOCOL_REF,
        "pilot_workflow_path": WORKFLOW_PATH,
        "pilot_workflow_head_sha": PILOT_HEAD,
        "pilot_checked_binary": {
            "run_id": RUN_ID,
            "attempt": ATTEMPT,
            "artifact_id": ARTIFACT_ID,
            "artifact_name": ARTIFACT_NAME,
            "github_digest": provider_digest,
            "size_in_bytes": len(provider_zip),
            "archive_sha256": _sha(archive_bytes),
            "manifest_sha256": _sha(manifest_bytes),
        },
    }
    provider = {
        "id": ARTIFACT_ID,
        "name": ARTIFACT_NAME,
        "digest": provider_digest,
        "size_in_bytes": len(provider_zip),
        "workflow_run": {
            "id": RUN_ID,
            "run_attempt": ATTEMPT,
            "path": WORKFLOW_PATH,
            "head_sha": PILOT_HEAD,
        },
        "created_at": ARTIFACT_CREATED_AT,
    }
    return protocol, provider, provider_zip, tar_members


def test_reuse_verifies_provider_identity_all_members_and_manifest_hashes(tmp_path: Path):
    protocol, provider, provider_zip, tar_members = _fixture(tmp_path)
    result = p8_reuse.verify_pilot_checked_binary(
        protocol,
        main_source_sha=SOURCE_A,
        protocol_ref=PROTOCOL_REF,
        pilot_run=provider["workflow_run"]
        | {
            "run_attempt": ATTEMPT,
            "path": WORKFLOW_PATH,
            "head_sha": PILOT_HEAD,
            "status": "completed",
            "conclusion": "success",
            "run_started_at": RUN_STARTED_AT,
        },
        provider_artifact=provider,
        provider_zip=provider_zip,
        destination=tmp_path / "checked",
    )
    assert result["source_sha"] == SOURCE_A
    assert result["protocol_ref"] == PROTOCOL_REF
    assert set(result["tar_members"]) == set(tar_members)
    assert (tmp_path / "checked" / "binary-manifest.json").is_file()


def test_fetch_uses_exact_run_attempt_and_provider_artifact_metadata(monkeypatch, tmp_path: Path):
    protocol, provider, provider_zip, _ = _fixture(tmp_path)
    run = provider["workflow_run"] | {
        "run_attempt": ATTEMPT,
        "path": WORKFLOW_PATH,
        "head_sha": PILOT_HEAD,
        "status": "completed",
        "conclusion": "success",
        "run_started_at": RUN_STARTED_AT,
    }
    calls: list[str] = []
    monkeypatch.setenv("GH_TOKEN", "synthetic")

    def fake_json(repository: str, endpoint: str):
        calls.append(endpoint)
        if endpoint == f"actions/runs/{RUN_ID}/attempts/{ATTEMPT}":
            return run
        if endpoint == f"actions/runs/{RUN_ID}/artifacts?per_page=100":
            return {"artifacts": [provider]}
        raise AssertionError(endpoint)

    monkeypatch.setattr(p8_reuse, "_gh_json", fake_json)
    monkeypatch.setattr(
        p8_reuse,
        "_gh_bytes",
        lambda repository, endpoint: provider_zip,
    )
    result = p8_reuse.fetch_pilot_checked_binary(
        repository="owner/repo",
        protocol=protocol,
        source_sha=SOURCE_A,
        protocol_ref=PROTOCOL_REF,
        destination=tmp_path / "fetched",
    )
    assert result["artifact_id"] == ARTIFACT_ID
    assert calls == [
        f"actions/runs/{RUN_ID}/attempts/{ATTEMPT}",
        f"actions/runs/{RUN_ID}/artifacts?per_page=100",
    ]


@pytest.mark.parametrize("field", ["run_attempt", "path", "head_sha"])
def test_reuse_rejects_nested_provider_workflow_identity(tmp_path: Path, field: str):
    protocol, provider, provider_zip, _ = _fixture(tmp_path)
    run = provider["workflow_run"] | {
        "run_attempt": ATTEMPT,
        "path": WORKFLOW_PATH,
        "head_sha": PILOT_HEAD,
        "status": "completed",
        "conclusion": "success",
    }
    provider["workflow_run"][field] = {
        "run_attempt": ATTEMPT + 1,
        "path": ".github/workflows/other.yml",
        "head_sha": "d" * 40,
    }[field]
    with pytest.raises(ValueError):
        p8_reuse.verify_pilot_checked_binary(
            protocol,
            main_source_sha=SOURCE_A,
            protocol_ref=PROTOCOL_REF,
            pilot_run=run,
            provider_artifact=provider,
            provider_zip=provider_zip,
            destination=tmp_path / "nested-mismatch",
        )


def test_reuse_rejects_artifact_created_before_verified_attempt(tmp_path: Path):
    protocol, provider, provider_zip, _ = _fixture(tmp_path)
    run = provider["workflow_run"] | {
        "run_attempt": ATTEMPT,
        "path": WORKFLOW_PATH,
        "head_sha": PILOT_HEAD,
        "status": "completed",
        "conclusion": "success",
        "run_started_at": RUN_STARTED_AT,
    }
    provider["created_at"] = "2026-12-02T23:59:59Z"
    with pytest.raises(ValueError):
        p8_reuse.verify_pilot_checked_binary(
            protocol,
            main_source_sha=SOURCE_A,
            protocol_ref=PROTOCOL_REF,
            pilot_run=run,
            provider_artifact=provider,
            provider_zip=provider_zip,
            destination=tmp_path / "old-attempt",
        )


@pytest.mark.parametrize(
    "mutation",
    [
        "run",
        "attempt",
        "path",
        "head",
        "conclusion",
        "artifact_id",
        "artifact_name",
        "digest",
        "size",
        "archive_sha",
        "manifest_sha",
        "source",
        "protocol_ref",
    ],
)
def test_reuse_rejects_provider_or_protocol_identity_mutations(tmp_path: Path, mutation: str):
    protocol, provider, provider_zip, _ = _fixture(tmp_path)
    run = provider["workflow_run"] | {
        "run_attempt": ATTEMPT,
        "path": WORKFLOW_PATH,
        "head_sha": PILOT_HEAD,
        "status": "completed",
        "conclusion": "success",
    }
    protocol = copy.deepcopy(protocol)
    provider = copy.deepcopy(provider)
    if mutation == "run":
        run["id"] += 1
    elif mutation == "attempt":
        run["run_attempt"] += 1
    elif mutation == "path":
        run["path"] = ".github/workflows/other.yml"
    elif mutation == "head":
        run["head_sha"] = "d" * 40
    elif mutation == "conclusion":
        run["conclusion"] = "failure"
    elif mutation == "artifact_id":
        provider["id"] += 1
    elif mutation == "artifact_name":
        provider["name"] = "p8-pilot-checked-old"
    elif mutation == "digest":
        provider["digest"] = "sha256:" + "d" * 64
    elif mutation == "size":
        provider["size_in_bytes"] += 1
    elif mutation == "archive_sha":
        protocol["pilot_checked_binary"]["archive_sha256"] = "d" * 64
    elif mutation == "manifest_sha":
        protocol["pilot_checked_binary"]["manifest_sha256"] = "d" * 64
    elif mutation == "source":
        protocol["source_sha"] = "d" * 40
    else:
        with pytest.raises(ValueError):
            p8_reuse.verify_pilot_checked_binary(
                protocol,
                main_source_sha=SOURCE_A,
                protocol_ref="d" * 40,
                pilot_run=run,
                provider_artifact=provider,
                provider_zip=provider_zip,
                destination=tmp_path / "checked",
            )
        return
    with pytest.raises(ValueError):
        p8_reuse.verify_pilot_checked_binary(
            protocol,
            main_source_sha=SOURCE_A,
            protocol_ref=PROTOCOL_REF,
            pilot_run=run,
            provider_artifact=provider,
            provider_zip=provider_zip,
            destination=tmp_path / "checked",
        )


def test_reuse_rejects_changed_zip_members_extra_members_and_existing_destination(tmp_path: Path):
    protocol, provider, provider_zip, _ = _fixture(tmp_path)
    run = provider["workflow_run"] | {
        "run_attempt": ATTEMPT,
        "path": WORKFLOW_PATH,
        "head_sha": PILOT_HEAD,
        "status": "completed",
        "conclusion": "success",
    }
    with pytest.raises(ValueError):
        p8_reuse.verify_pilot_checked_binary(
            protocol,
            main_source_sha=SOURCE_A,
            protocol_ref=PROTOCOL_REF,
            pilot_run=run,
            provider_artifact=provider,
            provider_zip=provider_zip[:-1] + bytes([provider_zip[-1] ^ 1]),
            destination=tmp_path / "changed",
        )
    extra = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(provider_zip)) as source, zipfile.ZipFile(extra, "w") as target:
        for member in source.infolist():
            target.writestr(member, source.read(member))
        target.writestr("unexpected", b"x")
    extra_provider = copy.deepcopy(provider)
    extra_provider["digest"] = "sha256:" + _sha(extra.getvalue())
    extra_provider["size_in_bytes"] = len(extra.getvalue())
    with pytest.raises(ValueError):
        p8_reuse.verify_pilot_checked_binary(
            protocol,
            main_source_sha=SOURCE_A,
            protocol_ref=PROTOCOL_REF,
            pilot_run=run,
            provider_artifact=extra_provider,
            provider_zip=extra.getvalue(),
            destination=tmp_path / "extra",
        )
    destination = tmp_path / "existing"
    destination.mkdir()
    with pytest.raises(ValueError):
        p8_reuse.verify_pilot_checked_binary(
            protocol,
            main_source_sha=SOURCE_A,
            protocol_ref=PROTOCOL_REF,
            pilot_run=run,
            provider_artifact=provider,
            provider_zip=provider_zip,
            destination=destination,
        )


def test_main_checked_job_reuses_frozen_artifact_without_rebuilding():
    workflow = Path(__file__).parents[2] / ".github" / "workflows" / "p8-multiseed.yml"
    text = workflow.read_text(encoding="utf-8")
    reuse = text.index("Reuse the frozen pilot checked binaries for main")
    build = text.index("Toolchain and checked Release/diagnostic binaries")
    plan = text.index("Create the exact P8 plan and binary manifest")
    assert "if: ${{ needs.prepare.outputs.phase == 'main' }}" in text[reuse:]
    assert 'git show "$PROTOCOL_REF:scripts/ci/p8_reuse.py"' in text[reuse:]
    assert "--destination .cache/p8-reused" in text[reuse:]
    assert "if: ${{ needs.prepare.outputs.phase != 'main' }}" in text[build:]
    assert text.index("Reuse the frozen pilot checked binaries for main") > build
    assert plan > reuse
    plan_block = text[plan:]
    assert 'if [ "$PHASE" != main ]; then' in plan_block
    assert "test -f .cache/p8/checked-binaries.tar.gz" in plan_block
    assert (
        'git diff --exit-code "$SOURCE" "$PROTOCOL_REF" -- scripts/ci/p8_report.py scripts/bench'
        in text
    )
