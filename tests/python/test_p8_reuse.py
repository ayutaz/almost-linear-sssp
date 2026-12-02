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
REPLAY_SOURCE = "e" * 40
REPLAY_PATH = ".github/workflows/p8-analysis-replay.yml"
REPLAY_RUN_ID = 46914954777
REPLAY_ATTEMPT = 1
REPLAY_ARTIFACT_ID = 7312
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


def _failure_fixture(tmp_path: Path):
    protocol, provider, provider_zip, _ = _fixture(tmp_path)
    replay_success = {
        "version": 1,
        "status": "complete",
        "success": True,
        "measured_source": SOURCE_A,
        "analysis_source": REPLAY_SOURCE,
        "workflow_run": RUN_ID,
        "run_attempt": ATTEMPT,
        "analysis_only": True,
    }
    replay_provenance = replay_success | {
        "measurements_restarted": False,
        "checked_binary_archive_sha256": protocol["pilot_checked_binary"]["archive_sha256"],
        "checked_binary_manifest_sha256": protocol["pilot_checked_binary"]["manifest_sha256"],
        "workflow_head_sha": PILOT_HEAD,
        "workflow_ref": "owner/repo/.github/workflows/p8-analysis-replay.yml@refs/heads/test",
    }
    replay_receipt = {
        "version": 1,
        "status": "complete",
        "success": True,
        "analysis_only": True,
        "measurements_restarted": False,
        "measured_source": SOURCE_A,
        "analysis_source": REPLAY_SOURCE,
        "original_workflow_run": RUN_ID,
        "original_run_attempt": ATTEMPT,
        "original_workflow_head_sha": PILOT_HEAD,
        "original_workflow_path": WORKFLOW_PATH,
        "replay_workflow_run": REPLAY_RUN_ID,
        "replay_run_attempt": REPLAY_ATTEMPT,
        "replay_workflow_head_sha": REPLAY_SOURCE,
        "provider_artifacts": [
            {
                "artifact_id": ARTIFACT_ID,
                "artifact_name": ARTIFACT_NAME,
                "github_digest": provider["digest"],
                "provider_digest": provider["digest"],
                "provider_size": provider["size_in_bytes"],
            }
        ],
    }
    replay_success_marker = replay_receipt | {"marker": "strict-analysis-replay-success"}
    replay_zip_payload = io.BytesIO()
    with zipfile.ZipFile(replay_zip_payload, "w") as archive:
        archive.writestr("replay-receipt.json", json.dumps(replay_receipt, sort_keys=True))
        archive.writestr("replay-success.json", json.dumps(replay_success_marker, sort_keys=True))
        archive.writestr("success.json", json.dumps(replay_success, sort_keys=True))
        archive.writestr("provenance.json", json.dumps(replay_provenance, sort_keys=True))
    replay_zip = replay_zip_payload.getvalue()
    replay_digest = "sha256:" + _sha(replay_zip)
    protocol["pilot_failure_recovery"] = {
        "checked_job_name": "checked-binaries",
        "measure_job_names": ["measure (curve-a)", "measure (curve-b)"],
        "allowed_failed_job_names": ["report"],
        "replay": {
            "run_id": REPLAY_RUN_ID,
            "attempt": REPLAY_ATTEMPT,
            "workflow_path": REPLAY_PATH,
            "analysis_source_sha": REPLAY_SOURCE,
            "artifact_id": REPLAY_ARTIFACT_ID,
            "artifact_name": f"p8-analysis-replay-{REPLAY_RUN_ID}-{REPLAY_ATTEMPT}",
            "github_digest": replay_digest,
            "size_in_bytes": len(replay_zip),
        },
    }
    pilot_run = provider["workflow_run"] | {
        "run_attempt": ATTEMPT,
        "path": WORKFLOW_PATH,
        "head_sha": PILOT_HEAD,
        "status": "completed",
        "conclusion": "failure",
        "run_started_at": RUN_STARTED_AT,
    }
    pilot_jobs = {
        "jobs": [
            {"name": "prepare", "status": "completed", "conclusion": "success"},
            {"name": "checked-binaries", "status": "completed", "conclusion": "success"},
            {"name": "measure (curve-a)", "status": "completed", "conclusion": "success"},
            {"name": "measure (curve-b)", "status": "completed", "conclusion": "success"},
            {"name": "report", "status": "completed", "conclusion": "failure"},
        ]
    }
    replay_run = {
        "id": REPLAY_RUN_ID,
        "run_attempt": REPLAY_ATTEMPT,
        "path": REPLAY_PATH,
        "head_sha": REPLAY_SOURCE,
        "status": "completed",
        "conclusion": "success",
        "run_started_at": RUN_STARTED_AT,
    }
    replay_artifact = {
        "id": REPLAY_ARTIFACT_ID,
        "name": protocol["pilot_failure_recovery"]["replay"]["artifact_name"],
        "digest": replay_digest,
        "size_in_bytes": len(replay_zip),
        "workflow_run": {
            "id": REPLAY_RUN_ID,
            "run_attempt": REPLAY_ATTEMPT,
            "path": REPLAY_PATH,
            "head_sha": REPLAY_SOURCE,
        },
        "created_at": ARTIFACT_CREATED_AT,
    }
    return (
        protocol,
        provider,
        provider_zip,
        pilot_run,
        pilot_jobs,
        replay_run,
        replay_artifact,
        replay_zip,
    )


def test_failed_pilot_requires_complete_jobs_and_bound_analysis_replay(tmp_path: Path):
    (
        protocol,
        provider,
        provider_zip,
        pilot_run,
        pilot_jobs,
        replay_run,
        replay_artifact,
        replay_zip,
    ) = _failure_fixture(tmp_path)
    result = p8_reuse.verify_pilot_checked_binary(
        protocol,
        main_source_sha=SOURCE_A,
        protocol_ref=PROTOCOL_REF,
        pilot_run=pilot_run,
        provider_artifact=provider,
        provider_zip=provider_zip,
        destination=tmp_path / "failed-recovery",
        pilot_jobs=pilot_jobs,
        replay_run=replay_run,
        replay_artifact=replay_artifact,
        replay_zip=replay_zip,
    )
    assert result["failure_recovery"]["run_id"] == REPLAY_RUN_ID


@pytest.mark.parametrize(
    "mutation",
    [
        "missing_jobs",
        "measure_failure",
        "replay_run",
        "replay_attempt",
        "replay_source",
        "replay_digest",
        "replay_marker",
        "replay_success_false",
        "replay_binary_digest",
    ],
)
def test_failed_pilot_rejects_unproven_recovery(tmp_path: Path, mutation: str):
    (
        protocol,
        provider,
        provider_zip,
        pilot_run,
        pilot_jobs,
        replay_run,
        replay_artifact,
        replay_zip,
    ) = _failure_fixture(tmp_path)
    protocol = copy.deepcopy(protocol)
    pilot_jobs = copy.deepcopy(pilot_jobs)
    replay_run = copy.deepcopy(replay_run)
    replay_artifact = copy.deepcopy(replay_artifact)
    if mutation == "missing_jobs":
        pilot_jobs["jobs"] = pilot_jobs["jobs"][:-1]
    elif mutation == "measure_failure":
        pilot_jobs["jobs"][2]["conclusion"] = "failure"
    elif mutation == "replay_run":
        replay_run["id"] += 1
    elif mutation == "replay_attempt":
        replay_run["run_attempt"] += 1
    elif mutation == "replay_source":
        replay_run["head_sha"] = "f" * 40
    elif mutation == "replay_digest":
        replay_artifact["digest"] = "sha256:" + "f" * 64
    elif mutation == "replay_marker":
        replay_zip = replay_zip.replace(b'"analysis_only": true', b'"analysis_only": false')
    elif mutation == "replay_success_false":
        replay_zip = replay_zip.replace(
            b'"marker": "strict-analysis-replay-success"', b'"marker": "failed"'
        )
    else:
        replay_zip = replay_zip.replace(
            provider["digest"].encode(), ("sha256:" + "f" * 64).encode()
        )
    with pytest.raises(ValueError):
        p8_reuse.verify_pilot_checked_binary(
            protocol,
            main_source_sha=SOURCE_A,
            protocol_ref=PROTOCOL_REF,
            pilot_run=pilot_run,
            provider_artifact=provider,
            provider_zip=provider_zip,
            destination=tmp_path / f"failed-{mutation}",
            pilot_jobs=pilot_jobs,
            replay_run=replay_run,
            replay_artifact=replay_artifact,
            replay_zip=replay_zip,
        )


def test_fetch_failed_pilot_fetches_jobs_and_replay_attempt(monkeypatch, tmp_path: Path):
    (
        protocol,
        provider,
        provider_zip,
        pilot_run,
        pilot_jobs,
        replay_run,
        replay_artifact,
        replay_zip,
    ) = _failure_fixture(tmp_path)
    calls: list[str] = []
    monkeypatch.setenv("GH_TOKEN", "synthetic")

    def fake_json(repository: str, endpoint: str):
        calls.append(endpoint)
        responses = {
            f"actions/runs/{RUN_ID}/attempts/{ATTEMPT}": pilot_run,
            f"actions/runs/{RUN_ID}/attempts/{ATTEMPT}/jobs?per_page=100": pilot_jobs,
            f"actions/runs/{RUN_ID}/artifacts?per_page=100": {"artifacts": [provider]},
            f"actions/runs/{REPLAY_RUN_ID}/attempts/{REPLAY_ATTEMPT}": replay_run,
            f"actions/runs/{REPLAY_RUN_ID}/artifacts?per_page=100": {
                "artifacts": [replay_artifact]
            },
        }
        return responses[endpoint]

    monkeypatch.setattr(p8_reuse, "_gh_json", fake_json)
    monkeypatch.setattr(
        p8_reuse,
        "_gh_bytes",
        lambda repository, endpoint: (
            provider_zip if endpoint == f"actions/artifacts/{ARTIFACT_ID}/zip" else replay_zip
        ),
    )
    result = p8_reuse.fetch_pilot_checked_binary(
        repository="owner/repo",
        protocol=protocol,
        source_sha=SOURCE_A,
        protocol_ref=PROTOCOL_REF,
        destination=tmp_path / "failed-fetch",
    )
    assert result["failure_recovery"]["run_id"] == REPLAY_RUN_ID
    assert calls == [
        f"actions/runs/{RUN_ID}/attempts/{ATTEMPT}",
        f"actions/runs/{RUN_ID}/attempts/{ATTEMPT}/jobs?per_page=100",
        f"actions/runs/{RUN_ID}/artifacts?per_page=100",
        f"actions/runs/{REPLAY_RUN_ID}/attempts/{REPLAY_ATTEMPT}",
        f"actions/runs/{REPLAY_RUN_ID}/artifacts?per_page=100",
    ]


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
    report = text.index("  report:")
    assert "if: ${{ needs.prepare.outputs.phase == 'main' }}" in text[reuse:]
    assert 'git show "$PROTOCOL_REF:scripts/ci/p8_reuse.py"' in text[reuse:]
    assert 'git show "$PROTOCOL_REF:scripts/ci/p8_report.py"' in text[reuse:]
    assert 'git diff --exit-code "$SOURCE" "$PROTOCOL_REF" -- scripts/bench' in text
    assert "PYTHONPATH=.cache/p8-helper:scripts" in text
    assert "--destination .cache/p8-reused" in text[reuse:]
    assert "if: ${{ needs.prepare.outputs.phase != 'main' }}" in text[build:]
    assert text.index("Reuse the frozen pilot checked binaries for main") > build
    assert plan > reuse
    plan_block = text[plan:]
    assert 'if [ "$PHASE" != main ]; then' in plan_block
    assert "test -f .cache/p8/checked-binaries.tar.gz" in plan_block
    assert "ref: ${{ github.sha }}" in text[report:]
    assert 'git diff --exit-code "$SOURCE" "$analysis_source" -- scripts/bench' in text[report:]
