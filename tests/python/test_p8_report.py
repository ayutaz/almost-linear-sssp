"""Synthetic RED contracts for the P8 Actions report assembler.

The fixtures in this file are metadata and fabricated JSON records only.  They never execute a
runner, consume a real artifact, fit timings, or dispatch Actions.  The report helper must keep
measured-source provenance separate from the analysis checkout and must reject an incomplete or
mixed curve cohort before any aggregation is attempted.
"""

from __future__ import annotations

import copy
import hashlib
import io
import json
import shutil
import zipfile
from pathlib import Path

import pytest
from bench import p8_multiseed as p8
from bench_fixtures import synthetic_diag_record, synthetic_record
from ci import p8_report as report
from test_p8_multiseed import config as p8_test_config
from test_p8_multiseed import receipts_for, rows_for

MEASURED_SOURCE = "a" * 40
ANALYSIS_SOURCE = "b" * 40
PROTOCOL_REF = "protocol-p8-b"
WORKFLOW_RUN = 123456
ATTEMPT = 1
CURVES = ("er--d2--g1", "er--d2--g17")


def _curve_entry(curve: str, *, source: str = MEASURED_SOURCE, vm: str = "vm-a") -> dict:
    return {
        "curve": curve,
        "artifact_name": f"p8-main-{curve}-{source}",
        "artifact_id": 1000 + CURVES.index(curve),
        "github_digest": "sha256:" + "1" * 64,
        "source_sha": source,
        "workflow_run": WORKFLOW_RUN,
        "run_attempt": ATTEMPT,
        "vm_identity": vm,
        "vm_identities": [vm],
        "inventory": {
            "curve": curve,
            "source_sha": source,
            "run_id": f"p8-{WORKFLOW_RUN}-{ATTEMPT}-{curve}",
            "all_complete": True,
        },
    }


def _provenance() -> dict:
    return {
        "version": 1,
        "status": "complete",
        "phase": "main",
        "measured_source": MEASURED_SOURCE,
        "analysis_source": ANALYSIS_SOURCE,
        "protocol_ref": PROTOCOL_REF,
        "workflow_run": WORKFLOW_RUN,
        "run_attempt": ATTEMPT,
        "curve_count": len(CURVES),
        "analysis_only": True,
        "measurements_restarted": False,
    }


def test_report_catalog_requires_exact_curve_set_and_rejects_stale_members():
    entries = [_curve_entry(curve) for curve in CURVES]
    assert report.validate_curve_catalog(entries, CURVES) is None

    for mutation in ("missing", "duplicate", "renamed", "extra"):
        changed = copy.deepcopy(entries)
        if mutation == "missing":
            changed.pop()
        elif mutation == "duplicate":
            changed[-1] = copy.deepcopy(changed[0])
        elif mutation == "renamed":
            changed[0]["curve"] = "old-report--curve"
        else:
            changed.append(copy.deepcopy(changed[0]))
            changed[-1]["curve"] = "old-report--extra"
        with pytest.raises(ValueError):
            report.validate_curve_catalog(changed, CURVES)


def test_report_catalog_requires_one_source_run_attempt_and_curve_artifact_digest():
    entries = [_curve_entry(curve) for curve in CURVES]
    assert (
        report.validate_artifact_metadata(
            entries,
            expected_curves=CURVES,
            measured_source=MEASURED_SOURCE,
            workflow_run=WORKFLOW_RUN,
            attempt=ATTEMPT,
            provider_entries=copy.deepcopy(entries),
        )
        is None
    )

    for field, value in (
        ("source_sha", "c" * 40),
        ("workflow_run", WORKFLOW_RUN + 1),
        ("run_attempt", ATTEMPT + 1),
        ("github_digest", "sha256:" + "2" * 64),
        ("artifact_id", 0),
    ):
        changed = copy.deepcopy(entries)
        changed[0][field] = value
        with pytest.raises(ValueError):
            report.validate_artifact_metadata(
                changed,
                expected_curves=CURVES,
                measured_source=MEASURED_SOURCE,
                workflow_run=WORKFLOW_RUN,
                attempt=ATTEMPT,
                provider_entries=entries,
            )


def test_inventory_metadata_uses_outer_curve_and_does_not_require_curve_field():
    entries = [_curve_entry(curve) for curve in CURVES]
    for entry in entries:
        entry["inventory"].pop("curve")
    assert (
        report.validate_artifact_metadata(
            entries,
            expected_curves=CURVES,
            measured_source=MEASURED_SOURCE,
            workflow_run=WORKFLOW_RUN,
            attempt=ATTEMPT,
            provider_entries=copy.deepcopy(entries),
        )
        is None
    )


def test_artifact_digest_is_checked_against_independent_provider_catalog():
    entries = [_curve_entry(curve) for curve in CURVES]
    provider = copy.deepcopy(entries)
    changed = copy.deepcopy(entries)
    changed[0]["github_digest"] = "sha256:" + "2" * 64
    with pytest.raises(ValueError):
        report.validate_artifact_metadata(
            changed,
            expected_curves=CURVES,
            measured_source=MEASURED_SOURCE,
            workflow_run=WORKFLOW_RUN,
            attempt=ATTEMPT,
            provider_entries=provider,
        )


def test_verified_zip_rejects_unsafe_members_and_hashes_all_members():
    tmp_path = Path(".cache/work-p8-repairs/.tmp-p8-report-zip-test")
    shutil.rmtree(tmp_path, ignore_errors=True)
    tmp_path.mkdir(parents=True)
    payload = io.BytesIO()
    with zipfile.ZipFile(payload, "w") as archive:
        archive.writestr("results/raw.jsonl", b"{}\n")
    data = payload.getvalue()
    destination = tmp_path / "artifact"
    metadata = report.extract_verified_zip(
        data,
        destination=destination,
        provider_digest="sha256:" + hashlib.sha256(data).hexdigest(),
    )
    assert metadata["member_hashes"]["results/raw.jsonl"] == hashlib.sha256(b"{}\n").hexdigest()
    unsafe = io.BytesIO()
    with zipfile.ZipFile(unsafe, "w") as archive:
        archive.writestr("../escape", b"x")
    with pytest.raises(ValueError):
        report.extract_verified_zip(
            unsafe.getvalue(),
            destination=tmp_path / "unsafe",
            provider_digest="sha256:" + hashlib.sha256(unsafe.getvalue()).hexdigest(),
        )
    shutil.rmtree(tmp_path, ignore_errors=True)


def test_report_workflow_bootstraps_plan_before_strict_artifact_fetch_and_keeps_env_end_files():
    workflow_path = Path(__file__).resolve().parents[2] / ".github/workflows/p8-multiseed.yml"
    workflow = workflow_path.read_text(encoding="utf-8")
    report_start = workflow.index("\n  report:")
    report_workflow = workflow[report_start:]
    assert (
        "name: p8-${{ needs.prepare.outputs.phase }}-checked-"
        "${{ needs.prepare.outputs.source_sha }}" in report_workflow
    )
    assert "path: .cache/p8-bootstrap" in report_workflow
    assert "--plan .cache/p8-bootstrap/plan.json" in report_workflow
    assert "--artifacts-root .cache/p8-curves" in report_workflow
    assert "--download-artifacts" in report_workflow
    assert "*-env*.json" in workflow


def test_replay_workflow_is_analysis_only_and_binds_original_provider_cohort():
    workflow_path = Path(__file__).resolve().parents[2] / ".github/workflows/p8-report-replay.yml"
    workflow = workflow_path.read_text(encoding="utf-8")
    assert "wip/p8-replay-*" in workflow
    assert "46914954660" in workflow
    assert "364834b58876ebe9033d77dbc357ad01438fcaa5" in workflow
    assert "bench.p8_multiseed plan --phase pilot" in workflow
    assert "scripts/ci/p8_report.py" in workflow
    assert "--download-artifacts" in workflow
    assert '--measured-source "$MEASURED_SOURCE"' in workflow
    assert '--analysis-source "$ANALYSIS_SOURCE"' in workflow
    assert "replay-receipt.json" in workflow
    assert "replay-success.json" in workflow
    assert 'status") != "completed"' in workflow
    assert "expected_names" in workflow
    assert "len(artifacts) != 33" not in workflow
    assert 'ANALYSIS_SOURCE="$GITHUB_SHA"' in workflow
    assert "actions/upload-artifact" in workflow
    assert "bench.p8_multiseed run" not in workflow
    assert "scripts/run_benchmarks.sh" not in workflow


def test_verified_checked_plan_must_equal_bootstrap_plan():
    bootstrap = {"version": 1, "config": {"source": "bootstrap"}}
    provider = {"version": 1, "config": {"source": "provider"}}
    with pytest.raises(ValueError):
        report.validate_checked_plan(bootstrap, provider)
    assert report.validate_checked_plan(bootstrap, copy.deepcopy(bootstrap)) is None


def test_verified_zip_checks_declared_size_before_read(monkeypatch):
    tmp_path = Path(".cache/work-p8-repairs/.tmp-p8-report-declared-size")
    shutil.rmtree(tmp_path, ignore_errors=True)

    class HugeInfo:
        filename = "huge.bin"
        file_size = report.MAX_EXTRACTED_BYTES + 1
        external_attr = 0

        def is_dir(self):
            return False

    class FakeZip:
        def __init__(self, _stream):
            self.read_called = False

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

        def infolist(self):
            return [HugeInfo()]

        def read(self, _info):
            self.read_called = True
            raise AssertionError("declared-size guard must run before ZIP read")

    monkeypatch.setattr(report.zipfile, "ZipFile", FakeZip)
    data = b"synthetic-zip-header"
    with pytest.raises(ValueError, match="declared"):
        report.extract_verified_zip(
            data,
            destination=tmp_path / "declared-too-large",
            provider_digest="sha256:" + hashlib.sha256(data).hexdigest(),
        )
    shutil.rmtree(tmp_path, ignore_errors=True)


def test_workflow_identity_and_environment_contract_reject_mutations():
    assert report.validate_workflow_identity("refs/heads/wip/p8-pilot-x", ANALYSIS_SOURCE) is None
    for bad_head in ("b" * 39, "B" * 40, "not-a-sha"):
        with pytest.raises(ValueError):
            report.validate_workflow_identity("refs/heads/wip/p8-pilot-x", bad_head)
    with pytest.raises(ValueError):
        report.validate_workflow_identity("", ANALYSIS_SOURCE)

    manifest = {
        "source_sha": MEASURED_SOURCE,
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
    release = synthetic_record(
        git_sha=MEASURED_SOURCE, compiler="clang++-22", build_flags="-O2 -fno-fast-math"
    )
    diag = synthetic_diag_record(
        git_sha=MEASURED_SOURCE, compiler="clang++-22", build_flags="-O2 -fno-fast-math"
    )
    envs = {"release": release, "release-diag": diag}
    end_envs = {name: copy.deepcopy(value) for name, value in envs.items()}
    receipts = [
        {
            "env_identity": p8._immutable_env_identity(release),
            "vm_identity": p8._vm_identity(release),
            "vm_instance_nonce": "nonce",
            "curve_id": CURVES[0],
        },
        {
            "env_identity": p8._immutable_env_identity(diag),
            "vm_identity": p8._vm_identity(release),
            "vm_instance_nonce": "nonce",
            "curve_id": CURVES[0],
        },
    ]
    vm_sidecar = {
        "vm_identity": p8._vm_identity(release),
        "vm_instance_nonce": "nonce",
        "hardware_profile": {field: release[field] for field in p8._VM_ENV_FIELDS},
    }
    assert (
        report.validate_environment_evidence(
            envs, end_envs, manifest, MEASURED_SOURCE, receipts, vm_sidecar
        )
        is None
    )
    mutated = copy.deepcopy(end_envs)
    mutated["release"]["build_flags"] = "-O3"
    with pytest.raises(ValueError):
        report.validate_environment_evidence(
            envs, mutated, manifest, MEASURED_SOURCE, receipts, vm_sidecar
        )


def test_provenance_separates_measured_source_analysis_source_and_protocol_ref():
    provenance = _provenance()
    assert (
        report.validate_provenance(
            provenance,
            measured_source=MEASURED_SOURCE,
            analysis_source=ANALYSIS_SOURCE,
            protocol_ref=PROTOCOL_REF,
            workflow_run=WORKFLOW_RUN,
            attempt=ATTEMPT,
            expected_curves=CURVES,
        )
        is None
    )

    for field, value in (
        ("measured_source", ANALYSIS_SOURCE),
        ("analysis_source", "b" * 39),
        ("protocol_ref", "wrong-protocol"),
        ("workflow_run", WORKFLOW_RUN + 1),
        ("analysis_only", False),
        ("measurements_restarted", True),
    ):
        changed = copy.deepcopy(provenance)
        changed[field] = value
        with pytest.raises(ValueError):
            report.validate_provenance(
                changed,
                measured_source=MEASURED_SOURCE,
                analysis_source=ANALYSIS_SOURCE,
                protocol_ref=PROTOCOL_REF,
                workflow_run=WORKFLOW_RUN,
                attempt=ATTEMPT,
                expected_curves=CURVES,
            )


def test_combining_curve_rows_preserves_failures_and_refuses_missing_or_duplicate_curves():
    rows = {
        CURVES[0]: [
            {"curve": CURVES[0], "status": "ok", "n": 100},
            {"curve": CURVES[0], "status": "memory_limit", "n": 1000},
        ],
        CURVES[1]: [
            {"curve": CURVES[1], "status": "ok", "n": 100},
            {"curve": CURVES[1], "status": "timeout", "n": 1000},
        ],
    }
    combined = report.combine_curve_rows(rows, expected_curves=CURVES)
    assert [row["status"] for row in combined] == ["ok", "memory_limit", "ok", "timeout"]
    assert {row["curve"] for row in combined} == set(CURVES)

    with pytest.raises(ValueError):
        report.combine_curve_rows({CURVES[0]: rows[CURVES[0]]}, expected_curves=CURVES)
    with pytest.raises(ValueError):
        report.combine_curve_rows(
            {CURVES[0]: rows[CURVES[0]], CURVES[1]: rows[CURVES[1]], "old": []},
            expected_curves=CURVES,
        )


def test_curve_vm_identity_must_be_stable_within_a_curve():
    entries = [_curve_entry(curve, vm="vm-a") for curve in CURVES]
    entries[1]["vm_identities"] = ["vm-a", "vm-b"]
    with pytest.raises(ValueError):
        report.validate_curve_vm_identities(entries, expected_curves=CURVES)


def test_assemble_cli_roundtrip_uses_provider_ids_and_preserves_raw_failure():
    tmp_path = Path(".cache/work-p8-repairs/.tmp-p8-report-roundtrip")
    shutil.rmtree(tmp_path, ignore_errors=True)

    tmp_path.mkdir(parents=True)
    source = "0" * 40
    curve = "er--d2--g1"
    run_id = f"p8-{WORKFLOW_RUN}-{ATTEMPT}-{curve}"
    plan = p8.build_plan(
        p8_test_config(
            densities=(2,),
            graph_seeds=(1,),
            solver_seeds=(1,),
            algorithms=("dijkstra-binary",),
        )
    )
    plan_path = tmp_path / "plan.json"
    plan_path.write_text(
        json.dumps(plan.to_json(), indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    artifacts = tmp_path / "artifacts"
    artifacts.mkdir()

    records = []
    for job in plan.jobs:
        job_records = rows_for(job, run_id=run_id)
        for record in job_records:
            record.update({"compiler": "clang++-22", "build_flags": "-O2 -fno-fast-math"})
        records.extend(job_records)
    records[-1]["status"] = "memory_limit"
    records[-1]["error"] = "synthetic failure preserved"
    receipts = receipts_for(plan.jobs, exit_codes={len(plan.jobs): 5})
    for receipt in receipts:
        receipt["run_id"] = run_id
        receipt["source_sha"] = source
        job = plan.jobs[receipt["index"] - 1]
        env = synthetic_diag_record() if job.build == "release-diag" else synthetic_record()
        env.update(
            {"git_sha": source, "compiler": "clang++-22", "build_flags": "-O2 -fno-fast-math"}
        )
        receipt["env_identity"] = p8._immutable_env_identity(env)
    audited, _usable = p8.audit_processes(
        plan.jobs, records, receipts, {}, source_sha=source, run_id=run_id
    )
    artifact_name = f"p8-main-{curve}-{source}"
    artifact = artifacts / artifact_name
    (artifact / "results/raw").mkdir(parents=True)
    (artifact / f"results/raw/{run_id}.jobs").mkdir(parents=True)
    (artifact / "results/inventory").mkdir(parents=True)
    (artifact / ".cache/p8").mkdir(parents=True)
    (artifact / ".cache/p8/curve-plan.json").write_text(
        json.dumps(plan.to_json(), indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    start_envs = {
        "release": synthetic_record(
            git_sha=source, compiler="clang++-22", build_flags="-O2 -fno-fast-math"
        ),
        "release-diag": synthetic_diag_record(
            git_sha=source, compiler="clang++-22", build_flags="-O2 -fno-fast-math"
        ),
    }
    for preset, env in start_envs.items():
        (artifact / f".cache/p8/{preset}-env.json").write_text(
            json.dumps(env, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )
        (artifact / f".cache/p8/{preset}-env-end.json").write_text(
            json.dumps(env, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )
    (artifact / f"results/raw/{run_id}.jsonl").write_text(
        "".join(json.dumps(row, sort_keys=True) + "\n" for row in records), encoding="utf-8"
    )
    (artifact / f"results/raw/{run_id}.jobs/receipts.jsonl").write_text(
        "".join(json.dumps(row, sort_keys=True) + "\n" for row in receipts), encoding="utf-8"
    )
    (artifact / f"results/raw/{run_id}.jobs/vm-instance-synthetic-vm-instance-1.json").write_text(
        json.dumps(
            {
                "vm_instance_nonce": "synthetic-vm-instance-1",
                "vm_identity": p8._vm_identity(start_envs["release"]),
                "hardware_profile": {
                    field: start_envs["release"][field] for field in p8._VM_ENV_FIELDS
                },
            },
            sort_keys=True,
        )
        + "\n",
        encoding="utf-8",
    )
    (artifact / f"results/inventory/{run_id}.json").write_text(
        json.dumps(
            {
                "curve": curve,
                "source_sha": source,
                "run_id": run_id,
                "all_attempts_accounted": audited["all_attempts_accounted"],
            },
            indent=2,
            sort_keys=True,
        )
        + "\n",
        encoding="utf-8",
    )

    checked_name = f"p8-main-checked-{source}"
    checked = artifacts / checked_name
    checked.mkdir(parents=True)
    (checked / "plan.json").write_text(
        json.dumps(plan.to_json(), indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    (checked / "binary-manifest.json").write_text(
        json.dumps(
            {
                "source_sha": source,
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
            },
            sort_keys=True,
        )
        + "\n",
        encoding="utf-8",
    )
    (checked / "checked-binaries.tar.gz").write_bytes(b"synthetic-binary-archive")

    def zip_digest(path: Path) -> tuple[str, int]:
        payload = io.BytesIO()
        with zipfile.ZipFile(payload, "w") as archive:
            for child in sorted(path.rglob("*")):
                if child.is_file():
                    archive.writestr(child.relative_to(path).as_posix(), child.read_bytes())
        data = payload.getvalue()
        return "sha256:" + hashlib.sha256(data).hexdigest(), len(data)

    curve_digest, curve_size = zip_digest(artifact)
    checked_digest, checked_size = zip_digest(checked)
    for path, name, digest, size, artifact_id in (
        (artifact, artifact_name, curve_digest, curve_size, 9101),
        (checked, checked_name, checked_digest, checked_size, 9102),
    ):
        (path / report.ARTIFACT_METADATA).write_text(
            json.dumps(
                {
                    "artifact_id": artifact_id,
                    "artifact_name": name,
                    "github_digest": digest,
                    "provider_size": size,
                    "workflow_run": WORKFLOW_RUN,
                    "workflow_run_id": WORKFLOW_RUN,
                    "run_attempt": ATTEMPT,
                },
                indent=2,
                sort_keys=True,
            )
            + "\n",
            encoding="utf-8",
        )
    (artifacts / report.PROVIDER_CATALOG).write_text(
        json.dumps(
            {
                "workflow_run": WORKFLOW_RUN,
                "run_attempt": ATTEMPT,
                "workflow_head_sha": ANALYSIS_SOURCE,
                "artifacts": [
                    json.loads((artifact / report.ARTIFACT_METADATA).read_text(encoding="utf-8")),
                    json.loads((checked / report.ARTIFACT_METADATA).read_text(encoding="utf-8")),
                ],
            },
            indent=2,
            sort_keys=True,
        )
        + "\n",
        encoding="utf-8",
    )
    output = tmp_path / "report"
    assert (
        report.main(
            [
                "--phase",
                "main",
                "--plan",
                str(plan_path),
                "--artifacts-root",
                str(artifacts),
                "--output-root",
                str(output),
                "--measured-source",
                source,
                "--analysis-source",
                ANALYSIS_SOURCE,
                "--protocol-ref",
                PROTOCOL_REF,
                "--workflow-run",
                str(WORKFLOW_RUN),
                "--attempt",
                str(ATTEMPT),
                "--workflow-head-sha",
                ANALYSIS_SOURCE,
            ]
        )
        == 0
    )
    raw_text = (output / "all-records.jsonl").read_text(encoding="utf-8")
    assert "synthetic failure preserved" in raw_text
    assert (
        json.loads((output / "report.json").read_text(encoding="utf-8"))["raw_records_preserved"]
        is True
    )
    shutil.rmtree(tmp_path, ignore_errors=True)
