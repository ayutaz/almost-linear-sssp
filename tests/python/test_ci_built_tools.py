"""Prevent real-tool verification from silently selecting an unbuilt preset in CI."""

import runpy
import stat
import subprocess
from pathlib import Path
from unittest.mock import patch

import pytest
from bench_fixtures import ROOT


def integration_module():
    return runpy.run_path(str(ROOT / "tests/python/test_bench_runner_integration.py"))


def test_selected_ci_binary_is_the_one_actually_invoked(tmp_path, monkeypatch):
    selected = tmp_path / "SYNTHETIC-ci-build"
    selected.mkdir()
    stub = selected / "sssp_bench_runner"
    stub.write_text("SYNTHETIC-TEST-DATA; never executed", encoding="utf-8")
    stub.chmod(stub.stat().st_mode | stat.S_IXUSR)
    monkeypatch.setenv("SSSP_BUILD_DIR", str(selected))
    module = integration_module()
    # No binary is executed locally. The full Linux gate runs this fixture against its
    # actual built executable; this regression pins the selected command and metadata dir.
    with patch("subprocess.run", return_value=subprocess.CompletedProcess([], 0, "", "")) as run:
        module["_runner"]("--list")
    assert Path(run.call_args.args[0][0]) == selected / "sssp_bench_runner"
    assert module["BUILD_DIR"] == selected


def test_local_default_remains_the_debug_build(monkeypatch):
    monkeypatch.delenv("SSSP_BUILD_DIR", raising=False)
    assert integration_module()["BUILD_DIR"] == ROOT / "build/debug"


@pytest.mark.parametrize("name", ["test_bench_runner_integration.py", "test_cross_language.py"])
def test_missing_explicit_build_is_a_failure_instead_of_a_skip(tmp_path, monkeypatch, name):
    monkeypatch.setenv("SSSP_BUILD_DIR", str(tmp_path / "SYNTHETIC-missing-build"))
    try:
        runpy.run_path(str(ROOT / "tests/python" / name))
    except (RuntimeError, pytest.skip.Exception) as error:
        assert isinstance(error, RuntimeError), "an explicitly requested CI build must not skip"
        assert "not built" in str(error)
    else:
        pytest.fail("an explicitly requested missing build must fail")
