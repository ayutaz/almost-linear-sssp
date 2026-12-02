"""RED contract for strict analysis-only replay of the original standard run."""

from __future__ import annotations

import copy
import hashlib
import json
import subprocess
import zipfile
from argparse import Namespace
from pathlib import Path

import pytest
from bench import plan
from ci import replay_standard_analysis as replay

ROOT = Path(__file__).resolve().parents[2]
COHORT_PATH = ROOT / "results" / "summary" / "standard" / "cohort.json"
BINARY_MANIFEST_PATH = ROOT / "results" / "summary" / "standard" / "binary-manifest.json"
SOURCE_SHA = "2cf8ceb0dfac1eecf55f4e9b6823eb70720e557c"
WORKFLOW_RUN = 46740690109
ATTEMPT = 1
CHECKED_BINARY_ARTIFACT = 15540600576
CHECKED_BINARY_ARCHIVE_SHA256 = "4021b80cda6f25a2c730b9e0674239aa1663f80a85f9f05a1158f237b12ce488"
CHECKED_BINARY_TAR_SHA256 = "a1118b9490fb151bdd6b63e73b87f541ac055b36561a04badaba4b1ba3ab61f0"


def cohort() -> dict:
    return json.loads(COHORT_PATH.read_text(encoding="utf-8"))


def binary_manifest() -> dict:
    return json.loads(BINARY_MANIFEST_PATH.read_text(encoding="utf-8"))


def test_exact_standard_curve_catalog_and_artifact_records_are_accepted():
    manifest = cohort()
    expected = plan.curve_catalog("standard")

    assert expected == manifest["expected_curves"]
    assert len(expected) == 32
    assert replay.validate_curve_catalog(manifest["curves"], expected) is None
    assert (
        replay.validate_cohort_manifest(
            manifest,
            expected_curves=expected,
            source_sha=SOURCE_SHA,
            workflow_run=WORKFLOW_RUN,
            attempt=ATTEMPT,
        )
        is None
    )


@pytest.mark.parametrize("mutation", ["missing", "duplicate", "wrong-name", "extra"])
def test_curve_catalog_rejects_missing_duplicate_wrong_name_and_extra(mutation):
    manifest = cohort()
    curves = copy.deepcopy(manifest["curves"])
    expected = plan.curve_catalog("standard")
    if mutation == "missing":
        curves.pop()
    elif mutation == "duplicate":
        curves[-1] = copy.deepcopy(curves[-2])
    elif mutation == "wrong-name":
        curves[0]["curve"] = "old-report--curve"
    else:
        curves.append(copy.deepcopy(curves[0]))
        curves[-1]["curve"] = "old-report--extra"

    with pytest.raises(ValueError):
        replay.validate_curve_catalog(curves, expected)


def test_selected_inventory_members_must_be_exactly_the_32_current_members():
    manifest = cohort()
    expected = [entry["inventory_member"] for entry in manifest["curves"]]
    assert replay.validate_selected_members(expected, expected) is None

    with pytest.raises(ValueError):
        replay.validate_selected_members(expected[:-1], expected)
    with pytest.raises(ValueError):
        replay.validate_selected_members(expected + ["inventory/old-report.json"], expected)
    with pytest.raises(ValueError):
        replay.validate_selected_members([*expected[:-1], expected[-2], expected[-1]], expected)


def test_actions_artifact_catalog_is_exact_for_run_attempt_source_and_digests():
    manifest = cohort()
    artifacts = [
        {
            "name": f"standard-{entry['curve']}-{SOURCE_SHA}",
            "id": entry["artifact_id"],
            "digest": entry["github_digest"],
            "workflow_run": {"id": WORKFLOW_RUN, "head_sha": SOURCE_SHA, "run_attempt": ATTEMPT},
        }
        for entry in manifest["curves"]
    ]
    binary = manifest["checked_binaries"]
    artifacts.append(
        {
            "name": f"checked-binaries-{SOURCE_SHA}",
            "id": binary["artifact_id"],
            "digest": binary["github_digest"],
            "workflow_run": {"id": WORKFLOW_RUN, "head_sha": SOURCE_SHA, "run_attempt": ATTEMPT},
        }
    )
    assert (
        replay.validate_artifact_metadata(
            artifacts, manifest, source_sha=SOURCE_SHA, workflow_run=WORKFLOW_RUN, attempt=ATTEMPT
        )
        is None
    )

    for mutation in (
        "missing",
        "duplicate",
        "wrong-source",
        "wrong-run",
        "wrong-attempt",
        "wrong-digest",
    ):
        changed = copy.deepcopy(artifacts)
        if mutation == "missing":
            changed.pop()
        elif mutation == "duplicate":
            changed.append(copy.deepcopy(changed[0]))
        elif mutation == "wrong-source":
            changed[0]["name"] = changed[0]["name"].replace(SOURCE_SHA, "1" * 40)
        elif mutation == "wrong-run":
            changed[0]["workflow_run"]["id"] = WORKFLOW_RUN - 1
        elif mutation == "wrong-attempt":
            changed[0]["workflow_run"]["run_attempt"] = ATTEMPT + 1
        else:
            changed[0]["digest"] = "sha256:" + "0" * 64
        with pytest.raises(ValueError):
            replay.validate_artifact_metadata(
                changed, manifest, source_sha=SOURCE_SHA, workflow_run=WORKFLOW_RUN, attempt=ATTEMPT
            )


def test_artifact_metadata_uses_supported_run_level_endpoint(monkeypatch):
    manifest = cohort()
    expected = [
        {
            "name": f"standard-{entry['curve']}-{SOURCE_SHA}",
            "id": entry["artifact_id"],
            "digest": entry["github_digest"],
            "workflow_run": {"id": WORKFLOW_RUN, "head_sha": SOURCE_SHA},
        }
        for entry in manifest["curves"]
    ]
    expected.append(
        {
            "name": f"checked-binaries-{SOURCE_SHA}",
            "id": manifest["checked_binaries"]["artifact_id"],
            "digest": manifest["checked_binaries"]["github_digest"],
            "workflow_run": {"id": WORKFLOW_RUN, "head_sha": SOURCE_SHA},
        }
    )
    calls: list[list[str]] = []

    def fake_run(command, **kwargs):
        calls.append(command)
        return subprocess.CompletedProcess(command, 0, json.dumps({"artifacts": expected}), "")

    monkeypatch.setattr(replay.subprocess, "run", fake_run)
    assert replay.query_artifact_metadata("owner/repo", manifest) is None
    assert calls == [
        [
            "gh",
            "api",
            "repos/owner/repo/actions/runs/46740690109/artifacts?per_page=100",
        ]
    ]


def test_inventory_member_must_match_exact_archive_relative_path(tmp_path):
    curve = cohort()["curves"][0]
    run = f"standard-{WORKFLOW_RUN}-{ATTEMPT}-{curve['curve']}"
    archive_path = tmp_path / "curve.zip"
    with zipfile.ZipFile(archive_path, "w") as archive:
        archive.writestr(f"results/inventory/renamed/{Path(curve['inventory_member']).name}", "{}")
        archive.writestr(f"results/raw/{run}.jsonl", "")
        archive.writestr(f"results/raw/{run}.plan.tsv", "")
        archive.writestr(f"results/raw/{run}.jobs/receipts.jsonl", "")
    with pytest.raises(ValueError):
        replay.extract_curve_members(
            archive_path,
            curve=curve["curve"],
            inventory_member=curve["inventory_member"],
            raw_root=tmp_path / "raw",
            inventory_root=tmp_path / "inventory",
        )


def test_inventory_identity_requires_source_run_and_attempt(tmp_path):
    manifest = cohort()
    curve = next(item for item in manifest["curves"] if item["curve"] == "ba--constant--d16")
    path = ROOT / curve["inventory_path"]
    inventory = json.loads(path.read_text(encoding="utf-8"))
    assert (
        replay.validate_inventory_identity(
            inventory,
            curve=curve["curve"],
            source_sha=SOURCE_SHA,
            workflow_run=WORKFLOW_RUN,
            attempt=ATTEMPT,
        )
        is None
    )

    for field, value in (
        ("source_sha", "1" * 40),
        ("run_id", "standard-46740690108-1-ba--constant--d16"),
        ("run_id", "standard-46740690109-2-ba--constant--d16"),
        ("run_id", "standard-46740690109-1-old-report--curve"),
    ):
        changed = copy.deepcopy(inventory)
        changed[field] = value
        with pytest.raises(ValueError):
            replay.validate_inventory_identity(
                changed,
                curve=curve["curve"],
                source_sha=SOURCE_SHA,
                workflow_run=WORKFLOW_RUN,
                attempt=ATTEMPT,
            )


def test_inventory_process_shape_and_exclusions_are_reaudited():
    manifest = cohort()
    curve = manifest["curves"][0]
    inventory = json.loads((ROOT / curve["inventory_path"]).read_text(encoding="utf-8"))

    assert (
        replay.validate_inventory(
            inventory,
            expected_processes=108,
            expected_exclusions=curve["excluded_timing_records"],
        )
        is None
    )

    changed = copy.deepcopy(inventory)
    changed["counts"]["complete"] += 1
    with pytest.raises(ValueError):
        replay.validate_inventory(changed, expected_processes=108, expected_exclusions=0)


def test_archive_digest_requires_both_bytes_and_github_digest_to_match():
    payload = b"synthetic ZIP bytes"
    digest = hashlib.sha256(payload).hexdigest()
    assert replay.verify_archive_digest(payload, digest, f"sha256:{digest}") is None

    with pytest.raises(ValueError):
        replay.verify_archive_digest(payload + b"tampered", digest, f"sha256:{digest}")
    with pytest.raises(ValueError):
        replay.verify_archive_digest(payload, "0" * 64, f"sha256:{digest}")
    with pytest.raises(ValueError):
        replay.verify_archive_digest(payload, digest, "sha256:" + "0" * 64)


def test_checked_binary_manifest_requires_source_six_inner_hashes_and_archive_metadata():
    manifest = binary_manifest()
    metadata = cohort()["checked_binaries"]
    assert (
        replay.validate_binary_manifest(
            manifest,
            source_sha=SOURCE_SHA,
            metadata=metadata,
            expected_artifact_id=CHECKED_BINARY_ARTIFACT,
            expected_archive_sha256=CHECKED_BINARY_ARCHIVE_SHA256,
            expected_tar_member_sha256=CHECKED_BINARY_TAR_SHA256,
            expected_inner_hash_count=6,
            actual_files=manifest["files"],
        )
        is None
    )

    for mutation in ("source", "missing-file", "wrong-hash", "wrong-archive", "wrong-tar"):
        changed = copy.deepcopy(manifest)
        changed_metadata = copy.deepcopy(metadata)
        if mutation == "source":
            changed["source_sha"] = "1" * 40
        elif mutation == "missing-file":
            changed["files"].pop(next(iter(changed["files"])))
        elif mutation == "wrong-hash":
            first = next(iter(changed["files"]))
            changed["files"][first] = "0" * 64
        elif mutation == "wrong-archive":
            changed_metadata["archive_sha256"] = "0" * 64
            with pytest.raises(ValueError):
                replay.validate_binary_manifest(
                    changed,
                    source_sha=SOURCE_SHA,
                    metadata=changed_metadata,
                    expected_artifact_id=CHECKED_BINARY_ARTIFACT,
                    expected_archive_sha256=CHECKED_BINARY_ARCHIVE_SHA256,
                    expected_tar_member_sha256=CHECKED_BINARY_TAR_SHA256,
                    expected_inner_hash_count=6,
                    actual_files=manifest["files"],
                )
            continue
        else:
            changed_metadata["tar_member_sha256"] = "0" * 64
            with pytest.raises(ValueError):
                replay.validate_binary_manifest(
                    changed,
                    source_sha=SOURCE_SHA,
                    metadata=changed_metadata,
                    expected_artifact_id=CHECKED_BINARY_ARTIFACT,
                    expected_archive_sha256=CHECKED_BINARY_ARCHIVE_SHA256,
                    expected_tar_member_sha256=CHECKED_BINARY_TAR_SHA256,
                    expected_inner_hash_count=6,
                    actual_files=manifest["files"],
                )
            continue
        with pytest.raises(ValueError):
            replay.validate_binary_manifest(
                changed,
                source_sha=SOURCE_SHA,
                metadata=changed_metadata,
                expected_artifact_id=CHECKED_BINARY_ARTIFACT,
                expected_archive_sha256=CHECKED_BINARY_ARCHIVE_SHA256,
                expected_tar_member_sha256=CHECKED_BINARY_TAR_SHA256,
                expected_inner_hash_count=6,
                actual_files=manifest["files"],
            )


@pytest.mark.parametrize(
    "member", ["../escape.json", "..\\escape.json", "/absolute.json", "C:\\absolute.json", ""]
)
def test_zip_member_paths_reject_absolute_parent_and_empty_names(member):
    with pytest.raises(ValueError):
        replay.validate_zip_member_name(member)


def test_zip_member_paths_allow_only_workspace_relative_members():
    assert replay.validate_zip_member_name("inventory/curve.json") is None
    assert replay.validate_zip_member_name("raw/curve.jsonl") is None


def test_replay_controlflow_is_analysis_only_and_processes_all_32_curves(tmp_path, monkeypatch):
    manifest = cohort()
    expected_curves = manifest["expected_curves"]
    jobs_by_curve = {
        entry["curve"]: [
            job._asdict()
            for job in plan.build_jobs("standard", order_seed=12345, curve=entry["curve"])
        ]
        for entry in manifest["curves"]
    }
    run_to_inventory = {
        f"standard-{WORKFLOW_RUN}-{ATTEMPT}-{entry['curve']}": ROOT / entry["inventory_path"]
        for entry in manifest["curves"]
    }
    visited: list[str] = []

    monkeypatch.setattr(replay, "_materialize_frozen_source", lambda *args: None)
    monkeypatch.setattr(replay, "_current_head", lambda _root: "1" * 40)
    monkeypatch.setattr(
        replay,
        "_frozen_plan_jobs",
        lambda _root, curve: (expected_curves, jobs_by_curve[curve]),
    )
    monkeypatch.setattr(replay, "query_artifact_metadata", lambda *args: None)
    monkeypatch.setattr(replay, "verify_archive_digest", lambda *args: None)
    monkeypatch.setattr(replay, "_verify_checked_binary_zip", lambda *args: None)
    monkeypatch.setattr(replay, "_remove_curve_raw", lambda *args: None)

    def fake_download(_artifact_id, destination, *, repository):
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(b"synthetic archive")

    monkeypatch.setattr(replay, "download_artifact_zip", fake_download)

    def fake_extract(_archive, *, curve, inventory_member, raw_root, inventory_root):
        entry = next(item for item in manifest["curves"] if item["curve"] == curve)
        destination = inventory_root / Path(inventory_member).name
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes((ROOT / entry["inventory_path"]).read_bytes())
        visited.append(curve)
        return [inventory_member]

    monkeypatch.setattr(replay, "extract_curve_members", fake_extract)

    def fake_audit(*, frozen_root, raw_root, curve, source_sha, run_id, output_path, usable_path):
        output_path.write_bytes(run_to_inventory[run_id].read_bytes())
        usable_path.write_text("{}\n", encoding="utf-8")

    monkeypatch.setattr(replay, "_run_inventory_audit", fake_audit)
    monkeypatch.setattr(replay, "_run_analysis_cli", lambda *args, **kwargs: None)

    args = Namespace(
        cohort=COHORT_PATH,
        output_root=tmp_path / "output",
        repository="owner/repo",
        measured_source=SOURCE_SHA,
        workflow_run=WORKFLOW_RUN,
        attempt=ATTEMPT,
        analysis_source="1" * 40,
        bootstrap_resamples=10000,
        bootstrap_seed=20261127,
    )
    assert replay.run_replay(args) == 0
    assert visited == expected_curves
    provenance = json.loads((args.output_root / "provenance.json").read_text(encoding="utf-8"))
    assert provenance["analysis_only"] is True
    assert provenance["binaries_executed"] is False
    assert provenance["measurements_restarted"] is False


def test_analysis_workflow_is_pinned_and_never_uploads_reaudited_raw_jsonl():
    workflow = (ROOT / ".github" / "workflows" / "analysis-standard.yml").read_text(
        encoding="utf-8"
    )
    assert "runs-on: ubuntu-26.04" in workflow
    assert "timeout-minutes: 120" in workflow
    assert 'UV_PYTHON: "3.12"' in workflow
    assert "PYTHONPATH: scripts" in workflow
    assert "contents: read" in workflow and "actions: read" in workflow
    approved = next(
        line.split("setup-uv@", 1)[1].split()[0]
        for line in (ROOT / ".github" / "workflows" / "ci.yml")
        .read_text(encoding="utf-8")
        .splitlines()
        if "setup-uv@" in line
    )
    assert f"setup-uv@{approved}" in workflow
    assert "p6-analysis-output/audited" not in workflow
    assert "p6-analysis-output/summary/" in workflow
    assert "p6-analysis-output/figures/" in workflow
    assert "p6-analysis-output/inventories/" in workflow
    assert "--measured-source 2cf8ceb0dfac1eecf55f4e9b6823eb70720e557c" in workflow
