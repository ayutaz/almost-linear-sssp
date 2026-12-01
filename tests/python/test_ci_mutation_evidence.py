"""Mutation orchestration: actual outcomes, bounded edits and byte-exact restoration."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import subprocess
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "scripts/ci/task_evidence.py"


@pytest.fixture
def module():
    spec = importlib.util.spec_from_file_location("mutation_evidence_under_test", SCRIPT)
    loaded = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(loaded)
    return loaded


@pytest.fixture
def root(tmp_path):
    task = tmp_path / "docs/tdd/tasks/P4-EXAMPLE.json"
    task.parent.mkdir(parents=True)
    task.write_text(
        json.dumps({"kind": "test-only", "files": {"covers": ["src/example.cpp"]}}),
        encoding="utf-8",
    )
    source = tmp_path / "src/example.cpp"
    source.parent.mkdir()
    source.write_bytes(b"return correct;\r\n")
    return tmp_path


def config(**overrides):
    return {
        "task_id": "P4-EXAMPLE",
        "phases": ["GREEN", "REFACTOR"],
        "test_regex": "example",
        "targets": ["sssp_differential_tests"],
        "mutations": [
            {
                "name": "incorrect-label",
                "file": "src/example.cpp",
                "before": "return correct;",
                "after": "return wrong;",
                "test_regex": "example",
            }
        ],
        **overrides,
    }


class Processes:
    def __init__(self, root, *, mutant_exit=8, output=None, build_exit=0, raise_on_test=False):
        self.root = root
        self.mutant_exit = mutant_exit
        self.output = "assertions: 1 | 1 failed\n" if output is None else output
        self.build_exit = build_exit
        self.raise_on_test = raise_on_test
        self.calls = []
        self.original = (root / "src/example.cpp").read_bytes()

    def __call__(self, command, **kwargs):
        self.calls.append(command)
        assert not kwargs.get("shell", False)
        changed = (self.root / "src/example.cpp").read_bytes() != self.original
        if command[0] == "cmake":
            return subprocess.CompletedProcess(command, self.build_exit if changed else 0)
        if "--show-only=json-v1" in command:
            return subprocess.CompletedProcess(command, 0, '{"tests":[{"name":"example"}]}')
        if "scripts/tdd.py" in command:
            assert not changed, "original GREEN/REFACTOR must never see a mutation"
            return subprocess.CompletedProcess(command, 0)
        assert command[0] == "ctest" and changed
        if self.raise_on_test:
            raise RuntimeError("simulated process failure")
        return subprocess.CompletedProcess(command, self.mutant_exit, self.output, "")


def report(root):
    return json.loads((root / ".tdd/runtime/mutations/report.json").read_text(encoding="utf-8"))


def test_detected_assertion_is_logged_and_original_bytes_are_restored(module, root):
    processes = Processes(root)
    assert module.run_task(config(), root=root, run=processes) == 0
    assert (root / "src/example.cpp").read_bytes() == processes.original
    result = report(root)
    assert result["detected"] == result["total"] == 1
    record = result["mutations"][0]
    assert record["status"] == "detected" and record["test_exit_code"] == 8
    assert record["original_sha256"] == hashlib.sha256(processes.original).hexdigest()
    assert record["restored_sha256"] == record["original_sha256"]
    assert record["mutant_sha256"] != record["original_sha256"]
    assert processes.calls[-1][2] == "refactor"
    assert processes.calls[-2][:2] == ["cmake", "--build"]
    log = root / ".tdd/runtime/mutations/incorrect-label.log"
    assert "assertions: 1 | 1 failed" in log.read_text(encoding="utf-8")


def test_survivor_fails_the_check_but_still_retests_original_source(module, root):
    processes = Processes(root, mutant_exit=0, output="all tests passed\n")
    assert module.run_task(config(), root=root, run=processes) == 1
    assert report(root)["detected"] == 0
    assert report(root)["mutations"][0]["status"] == "survived"
    assert processes.calls[-1][2] == "refactor"
    assert (root / "src/example.cpp").read_bytes() == processes.original


@pytest.mark.parametrize("output", ["CTest timed out", "test executable was not found"])
def test_non_assertion_failure_is_not_a_detection(module, root, output):
    processes = Processes(root, output=output)
    assert module.run_task(config(), root=root, run=processes) != 0
    assert report(root)["mutations"][0]["status"] == "invalid_test_failure"
    assert report(root)["detected"] == 0
    assert (root / "src/example.cpp").read_bytes() == processes.original


def test_failed_mutant_build_is_not_a_detection(module, root):
    processes = Processes(root, build_exit=7)
    assert module.run_task(config(), root=root, run=processes) != 0
    assert report(root)["mutations"][0]["status"] == "build_failed"
    assert report(root)["detected"] == 0
    assert (root / "src/example.cpp").read_bytes() == processes.original


def test_process_exception_always_restores_source(module, root):
    processes = Processes(root, raise_on_test=True)
    with pytest.raises(RuntimeError, match="simulated"):
        module.run_task(config(), root=root, run=processes)
    assert (root / "src/example.cpp").read_bytes() == processes.original


@pytest.mark.parametrize(
    "replacement",
    [
        {"file": "../outside.cpp"},
        {"file": "src/uncovered.cpp"},
        {"before": "not found"},
        {"after": "return correct;"},
        {"name": "../outside"},
        {"test_regex": ""},
    ],
)
def test_invalid_patch_starts_no_process(module, root, replacement):
    cfg = config()
    cfg["mutations"][0].update(replacement)
    processes = Processes(root)
    with pytest.raises(ValueError):
        module.run_task(cfg, root=root, run=processes)
    assert not processes.calls


def test_mutations_require_test_only_task_and_complete_cycle(module, root):
    processes = Processes(root)
    with pytest.raises(ValueError):
        module.run_task(config(phases=["GREEN"]), root=root, run=processes)
    path = root / "docs/tdd/tasks/P4-EXAMPLE.json"
    path.write_text('{"files":{"covers":["src/example.cpp"]}}', encoding="utf-8")
    with pytest.raises(ValueError):
        module.run_task(config(), root=root, run=processes)
    assert not processes.calls


def test_each_mutation_starts_from_the_same_original_bytes(module, root):
    cfg = config()
    second = {**cfg["mutations"][0], "name": "incorrect-parent", "after": "return other;"}
    cfg["mutations"].append(second)
    processes = Processes(root)
    assert module.run_task(cfg, root=root, run=processes) == 0
    result = report(root)
    assert result["detected"] == result["total"] == result["processed"] == 2
    assert len({r["original_sha256"] for r in result["mutations"]}) == 1
    assert len({r["mutant_sha256"] for r in result["mutations"]}) == 2
    assert (root / "src/example.cpp").read_bytes() == processes.original


def test_empty_mutant_selection_restores_without_detection(module, root):
    processes = Processes(root)

    def empty_mutant_selection(command, **kwargs):
        if "--show-only=json-v1" in command and (
            (root / "src/example.cpp").read_bytes() != processes.original
        ):
            return subprocess.CompletedProcess(command, 0, '{"tests":[]}')
        return processes(command, **kwargs)

    with pytest.raises(ValueError, match="no tests"):
        module.run_task(config(), root=root, run=empty_mutant_selection)
    assert report(root)["detected"] == 0
    assert (root / "src/example.cpp").read_bytes() == processes.original
