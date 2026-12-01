"""Publication-safe evidence redaction preserves every validation outcome."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest


@pytest.fixture
def manager(tmp_path, monkeypatch):
    script = Path(__file__).resolve().parents[2] / "scripts/tdd.py"
    spec = importlib.util.spec_from_file_location("tdd_redaction_under_test", script)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    monkeypatch.setattr(module, "ROOT", tmp_path)
    monkeypatch.setattr(module, "TASKS_DIR", tmp_path / "docs/tdd/tasks")
    return module


@pytest.mark.parametrize(
    "path",
    [
        r"D:\Users\EXAMPLE_USER\repo\test.cpp",
        r"D:\\Users\\EXAMPLE_USER\\repo\\test.cpp",
        "D:/Users/EXAMPLE_USER/repo/test.cpp",  # public-safety: allow - synthetic path
    ],
)
def test_windows_profile_paths_are_removed_before_recording(manager, path):
    result = manager.redact(f"failed at {path}")
    assert "EXAMPLE_USER" not in result
    assert "test.cpp" in result


def test_escaped_repository_root_becomes_relative(manager):
    escaped = str(manager.ROOT).replace("\\", "\\\\")
    assert manager.redact(escaped) == "."


def test_previously_redacted_home_paths_keep_only_the_filename(manager):
    assert manager.redact(r"~/Desktop\\Private\\example\\test.cpp") == "~/test.cpp"


def test_windows_temp_separator_is_normalized(manager, monkeypatch):
    monkeypatch.setattr(manager.tempfile, "gettempdir", lambda: r"D:\Temp")
    assert manager.redact(r"D:\Temp\case.log") == "$TMPDIR/case.log"


def test_redact_task_preserves_outcomes_and_is_idempotent(manager):
    task = {
        "id": "P3-EXAMPLE",
        "spec": "An exact distance is returned.",
        "files": {"impl": [], "tests": []},
        "phase": "RED",
        "commit": None,
        "events": [
            {
                "phase": "RED",
                "exit_code": 8,
                "timestamp": "2026-12-01T10:00:00+09:00",
                "reason": "The exact distance was 5 but the implementation returned 4.",
                "command": "ctest -R example",
                "output_tail": r"D:\\Users\\EXAMPLE_USER\\repo\\test.cpp: expected 5, got 4",
            }
        ],
    }
    path = manager.task_path(task["id"])
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps(task), encoding="utf-8")
    assert manager.main(["redact-task", task["id"]]) == 0
    result = json.loads(path.read_text(encoding="utf-8"))
    assert "EXAMPLE_USER" not in result["events"][0]["output_tail"]
    for key in ("phase", "exit_code", "timestamp", "reason", "command"):
        assert result["events"][0][key] == task["events"][0][key]
    assert result["phase"] == "RED" and result["commit"] is None
    assert len(result["events"]) == 1
    assert result["redactions"][-1]["fields"] == ["events.0.output_tail"]
    first = path.read_bytes()
    assert manager.main(["redact-task", task["id"]]) == 0
    assert path.read_bytes() == first
