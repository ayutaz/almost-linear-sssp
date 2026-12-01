"""The real C++ runner against the Python schema validator.

Runs tiny graphs only; nothing here is a performance measurement. Skipped (with the reason)
when the default debug build has not been made. An explicit SSSP_BUILD_DIR must exist.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
from bench import plan, schema
from bench_fixtures import ROOT, SCRIPTS

BUILD_DIR = Path(os.environ.get("SSSP_BUILD_DIR", ROOT / "build" / "debug"))
RUNNER = BUILD_DIR / "sssp_bench_runner"
if "SSSP_BUILD_DIR" in os.environ and not (RUNNER.is_file() and os.access(RUNNER, os.X_OK)):
    raise RuntimeError("explicitly requested C++ benchmark runner is not built")

pytestmark = pytest.mark.skipif(
    not (RUNNER.is_file() and os.access(RUNNER, os.X_OK)),
    reason="build/debug/sssp_bench_runner is not built (cmake --preset debug && cmake --build "
    "--preset debug)",
)


def _py(*args, **kw):
    env = {**os.environ, "PYTHONPATH": str(SCRIPTS)}
    return subprocess.run(
        [sys.executable, *args], capture_output=True, text=True, env=env, timeout=120, **kw
    )


@pytest.fixture(scope="module")
def env_json(tmp_path_factory):
    path = tmp_path_factory.mktemp("env") / "debug.env.json"
    res = _py("-m", "bench.envinfo", "--build-dir", str(BUILD_DIR), "--out", str(path))
    assert res.returncode == 0, res.stderr
    return path


def _runner(*args):
    return subprocess.run(
        [str(RUNNER), *map(str, args)], capture_output=True, text=True, timeout=120
    )


def _validate(path):
    return _py("-m", "bench.schema", "validate", str(path))


def _records(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def test_baselines_on_small_graphs_pass_schema_validation(env_json, tmp_path):
    out = tmp_path / "SYNTHETIC-TEST-DATA.jsonl"
    common = ("--env-json", env_json, "--run-id", "SYNTHETIC-TEST-DATA-run", "--out", out)
    jobs = [
        (
            "--type",
            "er",
            "--n",
            "200",
            "--avg-degree",
            "4",
            "--weights",
            "uniform_int",
            "--algorithms",
            "dijkstra-binary,dijkstra-4ary,dijkstra-fibonacci,dijkstra-radix,bellman-ford",
            "--sources",
            "2",
            "--trials",
            "2",
            "--warmup",
            "1",
            "--order-seed",
            "12345",
        ),
        (
            "--type",
            "grid",
            "--n",
            "100",
            "--weights",
            "uniform_real",
            "--weight-type",
            "double",
            "--algorithms",
            "dijkstra-fibonacci",
            "--trials",
            "2",
            "--warmup",
            "0",
            "--isolate",
        ),
        (
            "--type",
            "road",
            "--n",
            "100",
            "--weights",
            "builtin",
            "--algorithms",
            "bellman-ford",
            "--verify",
            "bellman-ford",
            "--trials",
            "1",
            "--warmup",
            "0",
            "--isolate",
        ),
        (
            "--type",
            "ba",
            "--n",
            "100",
            "--attach",
            "2",
            "--algorithms",
            "dijkstra-4ary",
            "--verify",
            "none",
            "--trials",
            "1",
            "--warmup",
            "0",
        ),
    ]
    for job in jobs:
        res = _runner(*job, *common)
        assert res.returncode == 0, res.stderr
    res = _validate(out)
    assert res.returncode == 0, res.stderr + res.stdout
    records = _records(out)
    assert len(records) == 2 * 3 * 5 + 2 + 1 + 1
    env = json.loads(env_json.read_text(encoding="utf-8"))
    for rec in records:
        assert list(rec) == list(schema.REQUIRED_FIELDS)
        for key in schema.ENV_FIELDS:
            assert rec[key] == env[key]
        assert rec["status"] == "ok"
        # Follow the selected compiled mode, including the timing build's OFF contract.
        if env["diagnostics_enabled"]:
            assert rec["ops"] is not None
            assert rec["counters"] is not None
        else:
            assert rec["ops"] is None
            assert rec["counters"] is None
    assert {r["algorithm"] for r in records} == set(schema.BASELINE_ALGORITHMS)
    isolated = [r for r in records if r["isolated"]]
    assert isolated and all(r["peak_rss_bytes"] for r in isolated)
    assert all(r["peak_rss_bytes"] is None for r in records if not r["isolated"])


@pytest.mark.parametrize("weight_type", ["uint64", "double"])
def test_mode_a_records_pass_schema_validation_with_fallbacks(env_json, tmp_path, weight_type):
    out = tmp_path / "SYNTHETIC-TEST-DATA.jsonl"
    weights = "uniform_int" if weight_type == "uint64" else "uniform_real"
    res = _runner(
        "--type",
        "er",
        "--n",
        "150",
        "--weights",
        weights,
        "--weight-type",
        weight_type,
        "--algorithms",
        "paper-faithful,paper-faithful-d1",
        "--trials",
        "1",
        "--warmup",
        "0",
        "--env-json",
        env_json,
        "--run-id",
        "SYNTHETIC-TEST-DATA-run",
        "--out",
        out,
    )
    assert res.returncode == 0, res.stderr
    res = _validate(out)
    assert res.returncode == 0, res.stderr + res.stdout
    records = _records(out)
    assert sorted(r["algorithm"] for r in records) == ["paper-faithful", "paper-faithful-d1"]
    for rec in records:
        assert rec["mode"] == "paper-faithful"
        assert rec["status"] == "ok"
        assert rec["correctness"]["ok"] is True
        fb = rec["fallback"]
        assert fb["count"] == 1
        (f,) = fb["records"]
        assert f["reason"].startswith("outer: N <= L_N^64 (paper base case, ")
        assert ("deviation D-1" in f["reason"]) == (rec["algorithm"] == "paper-faithful-d1")
        assert 1 <= f["vertices"] <= rec["n"] and f["edges"] <= rec["m"]
        assert (fb["vertices"], fb["edges"]) == (f["vertices"], f["edges"])


def test_list_limits_match_the_plan_exclusions():
    res = _runner("--list")
    assert res.returncode == 0, res.stderr
    listed = {a["name"]: a["max_vertices"] for a in json.loads(res.stdout)["algorithms"]}
    assert {k: v for k, v in listed.items() if v is not None} == {
        a: limit for a, (limit, _) in plan.VERTEX_LIMITS.items()
    }
    for a in plan.BENCH_ALGORITHMS:
        assert a in listed, a  # every planned algorithm is registered


def test_scan_base_case_above_its_limit_exits_3(env_json, tmp_path):
    limit, _ = plan.VERTEX_LIMITS["paper-faithful"]
    out = tmp_path / "out.jsonl"
    res = _runner(
        "--type",
        "tree",
        "--n",
        limit + 1,
        "--algorithms",
        "paper-faithful",
        "--verify",
        "none",
        "--env-json",
        env_json,
        "--run-id",
        "R",
        "--out",
        out,
    )
    assert res.returncode == 3, res.stderr
    assert f"paper-faithful is limited to n <= {limit}" in res.stderr
    assert not out.exists()


@pytest.mark.parametrize(
    ("args", "code"),
    [
        (("--type", "er", "--algorithms", "dijkstra-binary", "--trials", "0"), 2),
        (("--type", "er", "--algorithms", "dijkstra-binary,dijkstra-4ary", "--isolate"), 2),
        (
            (
                "--type",
                "er",
                "--algorithms",
                "dijkstra-binary",
                "--sources",
                "1",
                "--source-list",
                "0",
            ),
            2,
        ),
        (
            (
                "--type",
                "er",
                "--algorithms",
                "dijkstra-radix",
                "--weights",
                "uniform_real",
                "--weight-type",
                "double",
            ),
            3,
        ),
        (("--type", "er", "--algorithms", "paper"), 3),
    ],
)
def test_refusals_exit_with_documented_codes_and_write_nothing(env_json, tmp_path, args, code):
    out = tmp_path / "out.jsonl"
    res = _runner(*args, "--n", "50", "--env-json", env_json, "--run-id", "R", "--out", out)
    assert res.returncode == code, res.stderr
    assert res.stderr.strip()
    assert not out.exists()


def test_env_json_from_another_build_is_rejected(env_json, tmp_path):
    other = json.loads(env_json.read_text(encoding="utf-8"))
    other["diagnostics_enabled"] = not other["diagnostics_enabled"]
    path = tmp_path / "other.env.json"
    path.write_text(json.dumps(other), encoding="utf-8")
    out = tmp_path / "out.jsonl"
    res = _runner(
        "--type",
        "er",
        "--n",
        "50",
        "--algorithms",
        "dijkstra-binary",
        "--env-json",
        path,
        "--run-id",
        "R",
        "--out",
        out,
    )
    assert res.returncode == 2
    assert "diagnostics_enabled" in res.stderr
    assert not out.exists()


def test_list_matches_schema_names():
    res = _runner("--list")
    assert res.returncode == 0, res.stderr
    listing = json.loads(res.stdout)
    for algo in listing["algorithms"]:
        assert schema.ALGORITHM_MODES[algo["name"]] == algo["mode"]
        if algo["name"] in schema.INTEGER_ONLY_ALGORITHMS:
            assert algo["weight_types"] == ["uint64"]
    res = _runner("--version")
    assert res.returncode == 0
    assert schema.PAPER_VERSION in res.stdout


def test_practical_local_records_fallback_and_refuses_double(env_json, tmp_path):
    """practical-local: uint64 only; the record carries the per-record fallback (Q-69)."""
    common = ("--env-json", env_json, "--run-id", "SYNTHETIC-TEST-DATA-run")
    out = tmp_path / "SYNTHETIC-TEST-DATA.jsonl"
    res = _runner(
        "--type", "er", "--n", "150", "--weights", "uniform_int", "--algorithms", "practical-local",
        "--trials", "1", "--warmup", "0", "--out", out, *common,
    )  # fmt: skip
    assert res.returncode == 0, res.stderr
    assert _validate(out).returncode == 0
    (rec,) = _records(out)
    assert rec["algorithm"] == "practical-local"
    assert rec["mode"] == "practical-optimized"
    assert rec["status"] == "ok"
    assert rec["correctness"]["ok"] is True
    fb = rec["fallback"]
    assert fb is not None
    # Per reason: vertices / N and edges / m (never summed across reasons).
    assert fb["count"] == len(fb["records"]) <= 1
    for f in fb["records"]:
        assert f["reason"].startswith("practical-local: ")
        assert f["vertices"] <= rec["n"] and f["edges"] <= rec["m"]
    # A tiny component is solved by the direct search (threshold 16) and recorded as such.
    out2 = tmp_path / "SYNTHETIC-TEST-DATA-tiny.jsonl"
    res = _runner(
        "--type", "er", "--n", "12", "--weights", "uniform_int", "--algorithms", "practical-local",
        "--trials", "1", "--warmup", "0", "--out", out2, *common,
    )  # fmt: skip
    assert res.returncode == 0, res.stderr
    (rec,) = _records(out2)
    (f,) = rec["fallback"]["records"]
    assert "<= 16" in f["reason"] or "N = 1" in f["reason"]
    assert 1 <= f["vertices"] <= 12
    out3 = tmp_path / "SYNTHETIC-TEST-DATA-double.jsonl"
    res = _runner(
        "--type", "er", "--n", "50", "--weights", "uniform_real", "--weight-type", "double",
        "--algorithms", "practical-local", "--out", out3, *common,
    )  # fmt: skip
    assert res.returncode == 3
    assert "practical-local" in res.stderr and "double" in res.stderr
    assert not out3.exists()


@pytest.mark.parametrize("weight_type", ["uint64", "double"])
def test_mode_b_real_records_keep_each_setting_and_seed(env_json, tmp_path, weight_type):
    """Real CLI/schema interoperability, not timing data for a report."""
    for setting in plan.MODE_B_SETTINGS:
        out = tmp_path / f"SYNTHETIC-TEST-DATA-{setting}-{weight_type}.jsonl"
        result = _runner(
            "--type", "tree", "--n", "1600", "--weights", "constant",
            "--weight-type", weight_type, "--algorithms", "paper-experimental",
            "--sources", "1", "--trials", "1", "--warmup", "0", "--verify", "reference",
            "--param", f"setting={setting}", "--param", "rng_seed=19",
            "--env-json", env_json, "--run-id", "SYNTHETIC-TEST-DATA-run", "--out", out,
        )  # fmt: skip
        assert result.returncode == 0, result.stderr
        records, errors = schema.load_jsonl(out)
        assert errors == []
        assert len(records) == 1
        record = records[0]
        assert record["status"] == "ok"
        assert record["correctness"]["verified"] is True
        assert record["correctness"]["ok"] is True
        assert record["mode"] == "paper-experimental"
        assert record["params"] == {"setting": setting, "rng_seed": 19}
