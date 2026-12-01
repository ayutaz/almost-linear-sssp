"""Remote TDD orchestration with fake processes; no compiler or network is used."""

from __future__ import annotations

import importlib.util
import json
import subprocess
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "scripts/ci/task_evidence.py"


@pytest.fixture
def module():
    spec = importlib.util.spec_from_file_location("task_evidence_under_test", SCRIPT)
    assert spec is not None and spec.loader is not None
    loaded = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(loaded)
    return loaded


@pytest.fixture
def root(tmp_path):
    evidence = tmp_path / "docs/tdd/tasks/P3-EXAMPLE.json"
    evidence.parent.mkdir(parents=True)
    evidence.write_text("{}", encoding="utf-8")
    return tmp_path


def config(**overrides):
    return {
        "task_id": "P3-EXAMPLE",
        "phases": ["RED"],
        "test_regex": "regression:example",
        "targets": ["sssp_regression_tests"],
        "reason": "The documented example returns the wrong distance before the repair.",
        **overrides,
    }


class Processes:
    def __init__(self, *, configure=0, build=0, discovered=None, record=0):
        self.codes = [configure, build]
        self.discovered = [{"name": "regression:example"}] if discovered is None else discovered
        self.record = record
        self.calls = []

    def __call__(self, command, **kwargs):
        assert isinstance(command, list)
        assert not kwargs.get("shell", False)
        self.calls.append(command)
        if len(self.calls) <= 2:
            return subprocess.CompletedProcess(command, self.codes[len(self.calls) - 1])
        if "--show-only=json-v1" in command:
            return subprocess.CompletedProcess(command, 0, json.dumps({"tests": self.discovered}))
        return subprocess.CompletedProcess(command, self.record)


@pytest.mark.parametrize("stage", ["configure", "build"])
def test_setup_failure_never_records_red(module, root, stage):
    processes = Processes(**{stage: 7})
    assert module.run_task(config(), root=root, run=processes) == 7
    assert all("scripts/tdd.py" not in command for command in processes.calls)


def test_empty_selection_fails_without_creating_an_event(module, root):
    processes = Processes(discovered=[])
    with pytest.raises(ValueError, match="no tests"):
        module.run_task(config(), root=root, run=processes)
    assert len(processes.calls) == 3


def test_recording_passes_the_actual_test_command_and_literal_filter(module, root):
    regex = "gap|example; echo NOT_A_COMMAND"
    processes = Processes()
    assert module.run_task(config(test_regex=regex), root=root, run=processes) == 0
    recorded = processes.calls[-1]
    separator = recorded.index("--")
    assert recorded[1:4] == ["scripts/tdd.py", "red", "P3-EXAMPLE"]
    assert recorded[recorded.index("--tests") + 1] == "regression:example"
    assert recorded[separator + 1] == "ctest"
    assert "--no-tests=error" in recorded[separator + 1 :]
    assert recorded[recorded.index("-R") + 1] == regex


def test_failed_green_stops_before_refactor(module, root):
    processes = Processes(record=1)
    cfg = config(phases=["GREEN", "REFACTOR"], reason="")
    assert module.run_task(cfg, root=root, run=processes) == 1
    assert len(processes.calls) == 4
    assert processes.calls[-1][2] == "green"


@pytest.mark.parametrize(
    "overrides",
    [
        {"task_id": "../outside"},
        {"phases": ["DONE"]},
        {"phases": []},
        {"phases": ["RED", "GREEN"]},
        {"reason": ""},
        {"targets": ["--help"]},
        {"targets": []},
        {"preset": "not-a-preset"},
        {"test_regex": ""},
        {"shell_command": "not supported"},
    ],
)
def test_invalid_configuration_starts_no_process(module, root, overrides):
    processes = Processes()
    with pytest.raises(ValueError):
        module.run_task(config(**overrides), root=root, run=processes)
    assert processes.calls == []
