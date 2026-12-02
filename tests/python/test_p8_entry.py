"""Pure input-resolution contracts for the P8 workflow entry point."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from ci import p8_entry

SOURCE_A = "a" * 40
WORKFLOW_SHA = "b" * 40
PROTOCOL_REF = "c" * 40


def test_pilot_push_uses_workflow_sha_and_has_no_protocol():
    assert p8_entry.resolve_entry(
        event_name="push",
        ref_name="wip/p8-pilot-synthetic",
        github_sha=WORKFLOW_SHA,
    ) == {
        "phase": "pilot",
        "source_sha": WORKFLOW_SHA,
        "protocol_ref": "",
        "workflow_head_sha": WORKFLOW_SHA,
    }


def test_main_push_reads_source_and_binds_protocol_to_workflow_head(tmp_path: Path):
    protocol = tmp_path / "p8-protocol.json"
    protocol.write_text(json.dumps({"source_sha": SOURCE_A}) + "\n", encoding="utf-8")
    assert p8_entry.resolve_entry(
        event_name="push",
        ref_name="wip/p8-main-registered",
        github_sha=WORKFLOW_SHA,
        protocol_file=protocol,
    ) == {
        "phase": "main",
        "source_sha": SOURCE_A,
        "protocol_ref": WORKFLOW_SHA,
        "workflow_head_sha": WORKFLOW_SHA,
    }


def test_dispatch_uses_explicit_inputs_and_does_not_substitute_workflow_sha():
    assert p8_entry.resolve_entry(
        event_name="workflow_dispatch",
        ref_name="main",
        github_sha=WORKFLOW_SHA,
        phase_input="main",
        source_sha_input=SOURCE_A,
        protocol_ref_input=PROTOCOL_REF,
    ) == {
        "phase": "main",
        "source_sha": SOURCE_A,
        "protocol_ref": PROTOCOL_REF,
        "workflow_head_sha": WORKFLOW_SHA,
    }


@pytest.mark.parametrize(
    ("event_name", "ref_name", "phase", "source", "protocol"),
    [
        ("schedule", "main", None, None, None),
        ("push", "wip/p8-main-no-protocol", None, None, None),
        ("push", "wip/p8-other", None, None, None),
        ("workflow_dispatch", "main", "main", SOURCE_A, ""),
        ("workflow_dispatch", "main", "pilot", "A" * 39, ""),
        ("workflow_dispatch", "main", "main", SOURCE_A, "C" * 40),
        ("workflow_dispatch", "main", "pilot", SOURCE_A, PROTOCOL_REF),
    ],
)
def test_invalid_event_phase_source_or_protocol_is_rejected(
    event_name: str,
    ref_name: str,
    phase: str | None,
    source: str | None,
    protocol: str | None,
):
    with pytest.raises(ValueError):
        p8_entry.resolve_entry(
            event_name=event_name,
            ref_name=ref_name,
            github_sha=WORKFLOW_SHA,
            phase_input=phase,
            source_sha_input=source,
            protocol_ref_input=protocol,
        )


def test_invalid_workflow_sha_and_protocol_source_are_rejected(tmp_path: Path):
    protocol = tmp_path / "p8-protocol.json"
    protocol.write_text(json.dumps({"source_sha": "D" * 40}) + "\n", encoding="utf-8")
    with pytest.raises(ValueError):
        p8_entry.resolve_entry(
            event_name="push",
            ref_name="wip/p8-pilot-invalid",
            github_sha="B" * 40,
        )
    with pytest.raises(ValueError):
        p8_entry.resolve_entry(
            event_name="push",
            ref_name="wip/p8-main-invalid",
            github_sha=WORKFLOW_SHA,
            protocol_file=protocol,
        )


def test_workflow_routes_phase_source_protocol_and_artifacts_through_prepare():
    workflow_path = Path(__file__).resolve().parents[2] / ".github/workflows/p8-multiseed.yml"
    workflow = workflow_path.read_text(encoding="utf-8")
    assert '"wip/p8-main-*"' in workflow
    assert "  prepare:" in workflow
    assert "needs: prepare" in workflow
    assert "needs: [prepare, checked-binaries]" in workflow
    assert "needs: [prepare, checked-binaries, measure]" in workflow
    assert (
        "p8-${{ needs.prepare.outputs.phase }}-checked-${{ needs.prepare.outputs.source_sha }}"
        in workflow
    )
    assert (
        "p8-${{ needs.prepare.outputs.phase }}-${{ matrix.curve }}-"
        "${{ needs.prepare.outputs.source_sha }}" in workflow
    )
    assert (
        "p8-report-${{ needs.prepare.outputs.phase }}-${{ needs.prepare.outputs.source_sha }}"
        in workflow
    )


def test_dispatch_inputs_are_required_and_concurrency_keeps_entry_parameters_separate():
    workflow_path = Path(__file__).resolve().parents[2] / ".github/workflows/p8-multiseed.yml"
    workflow = workflow_path.read_text(encoding="utf-8")
    phase_block = workflow.split("      phase:\n", 1)[1].split("      source_sha:\n", 1)[0]
    source_block = workflow.split("      source_sha:\n", 1)[1].split("      protocol_ref:\n", 1)[0]
    assert "required: true" in phase_block
    assert "required: true" in source_block
    assert "group: p8-workflow-${{ github.workflow }}-${{ github.sha }}-" in workflow
    assert "inputs.phase" in workflow
    assert "inputs.source_sha" in workflow
    assert "inputs.protocol_ref" in workflow
