"""Synthetic contract tests for the P8 multiseed tools.

These tests fabricate benchmark records and never start a runner, build a binary, dispatch an
Action, or treat the fabricated values as measurements.  The implementation is deliberately
imported from ``bench.p8_multiseed`` so the initial TDD RED is an honest missing-module
failure.
"""

from __future__ import annotations

import copy
import json
from dataclasses import replace
from pathlib import Path

import pytest
from bench import p8_multiseed as p8
from bench import schema
from bench_fixtures import synthetic_diag_record, synthetic_record

SHA = "0" * 40
RUN = "SYNTHETIC-TEST-DATA-p8-run"
SIZES = (100, 1_000, 10_000, 100_000)
GRAPH_SEEDS = (1, 17, 1_000)
SOLVER_SEEDS = (1, 17, 1_000)
MODE_B_SETTING = "q03-both-forced-b64-l4"


def config(**changes):
    base = p8.P8Config(
        graph_type="er",
        weight_dist="uniform_int",
        weight_type="uint64",
        densities=(2, 16),
        sizes=SIZES,
        graph_seeds=GRAPH_SEEDS,
        solver_seeds=SOLVER_SEEDS,
        algorithms=("dijkstra-binary", "paper-faithful", "paper-faithful-d1", "paper-experimental"),
        mode_b_settings=(MODE_B_SETTING,),
        sources=1,
        release_trials=3,
        release_warmup=1,
        diag_trials=1,
        diag_warmup=0,
        order_seed=20261202,
        timeout_sec=180,
        memory_limit_mb=6000,
    )
    return replace(base, **changes)


def plan_for(**changes):
    return p8.build_plan(config(**changes))


def rows_for(job, *, run_id=RUN, release_trials=None, diag_trials=None):
    """Return schema-shaped synthetic records for one complete process job."""
    diagnostics = job.build == "release-diag"
    trials = diag_trials if diagnostics and diag_trials is not None else release_trials
    if trials is None:
        trials = job.trials
    warmup = job.warmup
    params = {}
    if job.algorithm == "paper-experimental":
        params = {"setting": job.setting, "rng_seed": job.solver_seed}
    make = synthetic_diag_record if diagnostics else synthetic_record
    rows = []
    for warm, count in ((True, warmup), (False, trials)):
        for trial in range(count):
            rows.append(
                make(
                    run_id=run_id,
                    git_sha=SHA,
                    build_type="Release",
                    diagnostics_enabled=diagnostics,
                    graph_type=job.graph_type,
                    n=job.n,
                    m=max(1, job.n * job.avg_degree // 2),
                    avg_degree=float(job.avg_degree),
                    weight_dist=job.weight_dist,
                    weight_type=job.weight_type,
                    algorithm=job.algorithm,
                    mode=(
                        "paper-experimental"
                        if job.algorithm == "paper-experimental"
                        else "baseline"
                    ),
                    params=params,
                    seed=job.graph_seed,
                    source=0,
                    reachable=min(job.n, 1_000),
                    trial=trial if not warm else trial,
                    warmup=warm,
                    order_seed=job.order_seed,
                    times_ns={
                        "graph_gen": 1_000,
                        "preprocess": None,
                        "sssp": 10_000 + job.n,
                        "tree": None,
                        "end_to_end": 10_000 + job.n,
                        "verify": 2_000,
                    },
                    correctness={
                        "verified": True,
                        "ok": True,
                        "method": "reference:dijkstra-binary",
                    },
                )
            )
    return rows


def receipts_for(jobs, *, exit_codes=None):
    exit_codes = exit_codes or {}
    return [
        {
            "index": i,
            "phase": phase,
            "attempt": 1,
            "curve_id": job.curve_id,
            "exit_code": exit_codes.get(i, 0) if phase == "finished" else None,
            "job_hash": p8.job_hash(job),
            "source_sha": SHA,
            "run_id": RUN,
            "env_identity": p8._immutable_env_identity(
                synthetic_diag_record() if job.build == "release-diag" else synthetic_record()
            ),
            "vm_identity": p8._vm_identity(synthetic_record()),
            "vm_instance_nonce": "synthetic-vm-instance-1",
        }
        for i, job in enumerate(jobs, 1)
        for phase in ("started", "finished")
    ]


def test_plan_is_deterministic_and_has_six_same_vm_curves():
    first = plan_for()
    second = plan_for()
    assert first == second
    assert len(first.curves) == 6
    assert {c.density for c in first.curves} == {2, 16}
    assert {c.graph_seed for c in first.curves} == set(GRAPH_SEEDS)
    assert all(c.sizes == SIZES for c in first.curves)
    assert all(max(c.sizes) >= 100 * min(c.sizes) for c in first.curves)


def test_baselines_are_once_per_graph_seed_and_mode_b_has_nested_solver_seed_axis():
    plan = plan_for()
    baseline = [j for j in plan.jobs if j.algorithm == "dijkstra-binary" and j.build == "release"]
    assert {(j.density, j.graph_seed, j.n) for j in baseline} == {
        (d, g, n) for d in (2, 16) for g in GRAPH_SEEDS for n in SIZES
    }
    mode_b = [
        j
        for j in plan.jobs
        if j.algorithm == "paper-experimental" and j.build == "release" and j.n == 10_000
    ]
    assert {j.solver_seed for j in mode_b} == set(SOLVER_SEEDS)
    assert len({(j.graph_seed, j.solver_seed) for j in mode_b}) == 9


def test_paper_faithful_scan_large_size_is_an_explicit_exclusion():
    plan = plan_for(sizes=(100, 1_000, 10_000, 1_000_000))
    assert any(
        x.job.algorithm == "paper-faithful" and x.job.n == 1_000_000 and "2^17" in x.reason
        for x in plan.exclusions
    )
    assert not any(j.algorithm == "paper-faithful" and j.n == 1_000_000 for j in plan.jobs)


def test_cli_uses_existing_flags_and_keeps_solver_seed_in_mode_b_params():
    plan = plan_for()
    baseline = next(
        j for j in plan.jobs if j.algorithm == "dijkstra-binary" and j.build == "release"
    )
    mode_b = next(
        j
        for j in plan.jobs
        if j.algorithm == "paper-experimental" and j.solver_seed == 17 and j.build == "release"
    )
    base_args = p8.runner_argv(
        baseline, env_json="env.json", run_id=RUN, out="raw.jsonl", runner="runner"
    )
    mode_args = p8.runner_argv(
        mode_b, env_json="env.json", run_id=RUN, out="raw.jsonl", runner="runner"
    )
    assert base_args[:2] == ["runner", "--type"]
    assert "--seed" in base_args and base_args[base_args.index("--seed") + 1] == str(
        baseline.graph_seed
    )
    assert "--sources" in base_args and base_args[base_args.index("--sources") + 1] == "1"
    assert "--isolate" in base_args and "--verify" in base_args
    assert "--param" not in base_args
    assert mode_args.count("--param") == 2
    assert "setting=" + MODE_B_SETTING in mode_args
    assert "rng_seed=17" in mode_args


def test_audit_requires_exact_source_build_seed_params_and_schema_fields():
    job = next(
        j for j in plan_for().jobs if j.build == "release" and j.algorithm == "paper-experimental"
    )
    rows = rows_for(job)
    report, usable = p8.audit_processes(
        [job], rows, receipts_for([job]), {}, source_sha=SHA, run_id=RUN
    )
    assert report["counts"]["complete"] == 1
    assert len(usable) == len(rows)

    for mutate in (
        lambda r: r.update(git_sha="1" * 40),
        lambda r: r.update(seed=999),
        lambda r: r.update(order_seed=999),
        lambda r: r.update(params={"setting": MODE_B_SETTING, "rng_seed": 999}),
        lambda r: r.update(diagnostics_enabled=True),
        lambda r: r.update(unknown_field="must be rejected"),
    ):
        bad = copy.deepcopy(rows)
        mutate(bad[0])
        with pytest.raises(ValueError):
            p8.audit_processes([job], bad, receipts_for([job]), {}, source_sha=SHA, run_id=RUN)


def test_audit_rejects_duplicate_or_missing_source_trial_and_preserves_failed_process():
    jobs = [
        next(
            j for j in plan_for().jobs if j.build == "release" and j.algorithm == "dijkstra-binary"
        ),
        next(
            j
            for j in plan_for().jobs
            if j.build == "release-diag" and j.algorithm == "dijkstra-binary"
        ),
    ]
    rows = rows_for(jobs[0]) + rows_for(jobs[1], release_trials=1, diag_trials=1)
    duplicate = copy.deepcopy(rows)
    duplicate[-1] = copy.deepcopy(duplicate[-2])
    with pytest.raises(ValueError):
        p8.audit_processes(jobs, duplicate, receipts_for(jobs), {}, source_sha=SHA, run_id=RUN)

    failed = rows_for(jobs[0]) + rows_for(jobs[1], release_trials=1, diag_trials=1)
    failed[-1]["status"] = "memory_limit"
    failed[-1]["error"] = "SYNTHETIC allocation failure"
    report, usable = p8.audit_processes(
        jobs,
        failed,
        receipts_for(jobs, exit_codes={2: 5}),
        {},
        source_sha=SHA,
        run_id=RUN,
    )
    assert report["counts"]["failed"] == 1
    assert report["counts"]["complete"] == 1
    assert report["all_attempts_accounted"] is True
    assert report["all_solver_success"] is False
    assert any(r["status"] == "memory_limit" for r in usable)


def test_exit_zero_partial_prefix_is_not_complete_and_gets_censored_failure():
    job = next(
        j for j in plan_for().jobs if j.build == "release" and j.algorithm == "dijkstra-binary"
    )
    rows = rows_for(job)[:-1]
    report, usable = p8.audit_processes(
        [job],
        rows,
        receipts_for([job]),
        {1: "--timeout-sec 180 reached; wrote 3 of 4 planned record(s)"},
        source_sha=SHA,
        run_id=RUN,
    )
    assert report["counts"]["partial"] == 1
    assert report["counts"]["complete"] == 0
    assert any(r["status"] == "timeout" for r in usable)
    assert not any(r["status"] == "ok" for r in usable)


def test_summary_keeps_graph_clusters_and_solver_clusters_nested():
    plan = plan_for()
    selected = [
        j
        for j in plan.jobs
        if j.build == "release"
        and j.density == 2
        and j.n == 10_000
        and (j.algorithm == "dijkstra-binary" or j.algorithm == "paper-experimental")
    ]
    records = [r for j in selected for r in rows_for(j)]
    summary = p8.summarize_records(records)
    base = summary["series"][p8.series_label(selected[0])]
    mode = summary["series"][
        p8.series_label(next(j for j in selected if j.algorithm == "paper-experimental"))
    ]
    assert base["graph_seed_count"] == 3
    assert base["independent_cluster_count"] == 3
    assert mode["graph_seed_count"] == 3
    assert mode["solver_seed_count"] == 3
    assert mode["independent_cluster_count"] == 3
    assert mode["nested_solver_cluster_count"] == 9


def test_summary_is_json_roundtrippable_and_keeps_release_diag_series_separate():
    release = next(
        j
        for j in plan_for().jobs
        if (
            j.build == "release"
            and j.density == 2
            and j.n == 10_000
            and j.algorithm == "dijkstra-binary"
        )
    )
    diag = replace(release, build="release-diag", trials=1, warmup=0)
    summary = p8.summarize_records(
        rows_for(release) + rows_for(diag, release_trials=1, diag_trials=1)
    )
    encoded = json.dumps(summary, sort_keys=True)
    decoded = json.loads(encoded)
    assert len(decoded["series"]) == 2
    assert p8.series_label(release) in decoded["series"]
    assert p8.series_label(diag) in decoded["series"]


def test_scaling_fit_refuses_missing_protocol_seed_or_trial_cluster():
    plan = plan_for()
    jobs = [
        j
        for j in plan.jobs
        if j.build == "release"
        and j.density == 2
        and j.algorithm == "dijkstra-binary"
        and j.graph_seed in GRAPH_SEEDS[:2]
    ]
    rows = [r for j in jobs for r in rows_for(j)]
    refused = p8.fit_scaling(
        rows,
        expected_graph_seeds=GRAPH_SEEDS,
        expected_solver_seeds=(None,),
        expected_sizes=SIZES,
        expected_trials=3,
    )
    assert refused["status"] == "refused"
    assert "graph-seed" in refused["reason"]


def test_saved_plan_rejects_a_mutated_job_manifest(tmp_path: Path):
    plan = plan_for()
    path = tmp_path / "plan.json"
    path.write_text(json.dumps(plan.to_json()), encoding="utf-8")
    payload = json.loads(path.read_text(encoding="utf-8"))
    payload["jobs"][0]["n"] += 1
    path.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(ValueError, match="deterministic reconstruction"):
        p8._load_plan(path)


def test_mock_run_persists_process_failures_and_receipts(tmp_path: Path, monkeypatch):
    plan = plan_for(
        densities=(2,),
        graph_seeds=(1,),
        solver_seeds=(1,),
        algorithms=("dijkstra-binary",),
        mode_b_settings=(),
        release_trials=1,
        release_warmup=0,
        diag_trials=1,
        diag_warmup=0,
    )
    env = {k: synthetic_record()[k] for k in schema.ENV_FIELDS}
    env["git_sha"] = SHA
    env["git_dirty"] = False
    env["build_flags"] = "-O3 -fno-fast-math"
    diag_env = dict(env)
    diag_env["diagnostics_enabled"] = True
    env_path = tmp_path / "env.json"
    diag_env_path = tmp_path / "diag-env.json"
    env_path.write_text(json.dumps(env), encoding="utf-8")
    diag_env_path.write_text(json.dumps(diag_env), encoding="utf-8")
    release_runner = tmp_path / "release-runner"
    diag_runner = tmp_path / "diag-runner"
    release_runner.write_text("synthetic", encoding="utf-8")
    diag_runner.write_text("synthetic", encoding="utf-8")
    manifest = {
        "version": 1,
        "source_sha": SHA,
        "files": {},
        "builds": {
            preset: {
                "compiler": env["compiler"],
                "build_type": "Release",
                "build_flags": env["build_flags"],
                "diagnostics_enabled": preset == "release-diag",
            }
            for preset in ("release", "release-diag")
        },
    }
    manifest_path = tmp_path / "binary-manifest.json"
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    monkeypatch.setattr("ci.bench_binaries.verify_manifest", lambda root, value, source: None)

    class FailedProcess:
        def wait(self, timeout):
            return 5

        def kill(self):
            return None

    monkeypatch.setattr(p8.subprocess, "Popen", lambda *args, **kwargs: FailedProcess())
    monkeypatch.setattr(p8, "_memory_cap_preflight", lambda memory_limit_mb: None)
    monkeypatch.setattr("bench.envinfo.collect", lambda build_dir, repo: dict(env))
    run_id = "SYNTHETIC-TEST-DATA-mock-run"
    assert (
        p8.run_plan(
            plan,
            root=tmp_path,
            runner_paths={"release": release_runner, "release-diag": diag_runner},
            env_paths={"release": env_path, "release-diag": diag_env_path},
            source_sha=SHA,
            run_id=run_id,
            results_dir=tmp_path / "results",
            binary_manifest=manifest_path,
        )
        == 0
    )
    raw = tmp_path / "results" / "raw" / f"{run_id}.jsonl"
    rows = [json.loads(line) for line in raw.read_text(encoding="utf-8").splitlines()]
    assert len(rows) == len(plan.jobs)
    assert {row["status"] for row in rows} == {"memory_limit"}
    assert all(not schema.validate_record(row) for row in rows)
    receipts = tmp_path / "results" / "raw" / f"{run_id}.jobs" / "receipts.jsonl"
    assert len(receipts.read_text(encoding="utf-8").splitlines()) == 2 * len(plan.jobs)


def test_run_requires_one_curve_manifest_and_saved_resource_limits(tmp_path: Path):
    common = {
        "root": tmp_path,
        "runner_paths": {},
        "env_paths": {},
        "source_sha": SHA,
        "run_id": "SYNTHETIC-TEST-DATA-validation",
        "results_dir": tmp_path / "results",
    }
    with pytest.raises(ValueError, match="exactly one curve"):
        p8.run_plan(plan_for(), **common)

    one_curve = plan_for(densities=(2,), graph_seeds=(1,))
    with pytest.raises(ValueError, match="checked binary manifest"):
        p8.run_plan(one_curve, **common)
    with pytest.raises(ValueError, match="timeout override"):
        p8.run_plan(one_curve, binary_manifest=tmp_path / "unused.json", timeout_sec=181, **common)
    with pytest.raises(ValueError, match="memory limit override"):
        p8.run_plan(
            one_curve,
            binary_manifest=tmp_path / "unused.json",
            memory_limit_mb=5_999,
            **common,
        )


def test_summary_reports_release_trial_noise_and_diagnostic_fallback_denominators():
    release = next(
        j
        for j in plan_for().jobs
        if j.build == "release"
        and j.density == 2
        and j.graph_seed == GRAPH_SEEDS[0]
        and j.algorithm == "dijkstra-binary"
        and j.n == SIZES[0]
    )
    release_rows = rows_for(release)
    for row, value in zip(
        [row for row in release_rows if not row["warmup"]], (1, 2, 3), strict=True
    ):
        row["times_ns"]["sssp"] = value
    release_summary = p8.summarize_records(release_rows)["series"][p8.series_label(release)]
    stats = release_summary["trial_statistics"]["clusters"]["[100,1,null,0]"]
    assert stats["median"] == 2.0
    assert stats["mean"] == 2.0
    assert stats["n"] == 3
    assert stats["stddev"] > 0
    assert "population" in release_summary["trial_statistics"]["stddev_definition"]
    assert "linear interpolation" in release_summary["trial_statistics"]["p95_definition"]
    assert release_summary["construction_timing"]["status"] == "not measured"

    diag = replace(release, build="release-diag", trials=1, warmup=0)
    diag_row = rows_for(diag, release_trials=1, diag_trials=1)[0]
    diag_row["m"] = 200
    diag_row["fallback"] = {
        "count": 2,
        "vertices": 12,
        "edges": 30,
        "records": [
            {"reason": "cap", "vertices": 12, "edges": 30},
            {"reason": "cap", "vertices": 0, "edges": 0},
        ],
    }
    diag_summary = p8.summarize_records([diag_row])["series"][p8.series_label(diag)]
    full = diag_summary["diagnostics"]["full_ops"][0]
    assert full["m"] == 200
    assert full["fallback"]["count"] == 2
    assert full["fallback"]["records"][0]["share_vertices_n"] == 0.12
    assert full["fallback"]["records"][0]["share_edges_m"] == 0.15


def test_diagnostic_timing_is_refused_as_primary_scaling_sample():
    job = next(
        j
        for j in plan_for().jobs
        if j.build == "release-diag"
        and j.density == 2
        and j.graph_seed == GRAPH_SEEDS[0]
        and j.algorithm == "dijkstra-binary"
    )
    result = p8.fit_scaling(
        [row for n in SIZES for row in rows_for(replace(job, n=n), diag_trials=1)]
    )
    assert result["status"] == "refused"
    assert "diagnostics" in result["reason"]


def test_analyze_records_reports_expected_series_with_no_complete_samples():
    plan = plan_for(
        densities=(2,),
        graph_seeds=(1,),
        solver_seeds=(1,),
        algorithms=("dijkstra-binary",),
        mode_b_settings=(),
    )
    failures = [
        p8._failure_from_job(
            job,
            synthetic_record(),
            RUN,
            "timeout",
            "SYNTHETIC timeout",
        )
        for job in plan.jobs
    ]
    result = p8.analyze_records(failures, plan)
    label = p8.series_label(plan.jobs[0])
    assert label in result["expected_series"]
    assert result["fits"][label]["status"] == "refused"
    assert result["fits"][label]["reason"] == "no complete samples"
    assert result["failure_counts"][label]["timeout"] == len(failures)


def test_receipts_reject_bool_zero_and_out_of_range_indices():
    job = next(
        j for j in plan_for().jobs if j.build == "release" and j.algorithm == "dijkstra-binary"
    )
    rows = rows_for(job)
    for bad_index in (True, 0, 2):
        receipts = receipts_for([job])
        receipts[0]["index"] = bad_index
        with pytest.raises(ValueError, match="receipt"):
            p8.audit_processes([job], rows, receipts, {}, source_sha=SHA, run_id=RUN)


def test_memory_cap_is_explicitly_rejected_without_posix_support(monkeypatch):
    monkeypatch.setattr(p8.os, "name", "nt")
    with pytest.raises(ValueError, match="POSIX RLIMIT_AS"):
        p8._memory_cap_preflight(6_000)


def test_audit_rejects_receipt_vm_identity_mixing():
    job = next(
        j for j in plan_for().jobs if j.build == "release" and j.algorithm == "dijkstra-binary"
    )
    receipts = receipts_for([job])
    receipts[1]["vm_identity"] = "different-vm"
    with pytest.raises(ValueError, match="VM identities"):
        p8.audit_processes([job], rows_for(job), receipts, {}, source_sha=SHA, run_id=RUN)


def test_audit_rejects_vm_instance_nonce_mixing_with_same_hardware_profile():
    job = next(
        j for j in plan_for().jobs if j.build == "release" and j.algorithm == "dijkstra-binary"
    )
    receipts = receipts_for([job])
    receipts[1]["vm_instance_nonce"] = "synthetic-vm-instance-2"
    with pytest.raises(ValueError, match="VM instance nonce"):
        p8.audit_processes([job], rows_for(job), receipts, {}, source_sha=SHA, run_id=RUN)


def test_fit_uses_nested_solver_then_trial_medians():
    plan = plan_for()
    jobs = [
        j
        for j in plan.jobs
        if j.build == "release"
        and j.density == 2
        and j.algorithm == "paper-experimental"
        and j.setting == MODE_B_SETTING
        and j.graph_seed == GRAPH_SEEDS[0]
        and j.n == SIZES[0]
    ]
    rows = []
    for job in jobs:
        for n in SIZES:
            current = rows_for(replace(job, n=n))
            values = {
                1: (1, 100, 100),
                17: (2, 2, 2),
                1000: (3, 3, 3),
            }[job.solver_seed]
            for row, value in zip([r for r in current if not r["warmup"]], values, strict=True):
                row["times_ns"]["sssp"] = value
            rows.extend(current)
    result = p8.fit_scaling(
        rows,
        expected_graph_seeds=(GRAPH_SEEDS[0],),
        expected_solver_seeds=SOLVER_SEEDS,
        expected_sizes=SIZES,
        expected_trials=3,
        expected_source_count=1,
    )
    assert result["status"] == "ok"
    assert result["graph_cluster_medians"][str(GRAPH_SEEDS[0])] == {str(n): 3.0 for n in SIZES}


def test_fit_refuses_duplicate_trial_identity_even_when_count_matches():
    job = next(
        j
        for j in plan_for().jobs
        if j.build == "release"
        and j.density == 2
        and j.algorithm == "dijkstra-binary"
        and j.graph_seed == GRAPH_SEEDS[0]
    )
    rows = [r for n in SIZES for r in rows_for(replace(job, n=n))]
    target = [r for r in rows if r["n"] == SIZES[0] and not r["warmup"]]
    rows.remove(target[0])
    rows.append(copy.deepcopy(target[1]))
    result = p8.fit_scaling(
        rows,
        expected_graph_seeds=(GRAPH_SEEDS[0],),
        expected_solver_seeds=(None,),
        expected_sizes=SIZES,
        expected_trials=3,
        expected_source_count=1,
    )
    assert result["status"] == "refused"
    assert "trial identity" in result["reason"]


def test_planless_fit_is_explicitly_exploratory():
    job = next(
        j
        for j in plan_for().jobs
        if j.build == "release"
        and j.density == 2
        and j.algorithm == "dijkstra-binary"
        and j.graph_seed == GRAPH_SEEDS[0]
    )
    result = p8.fit_scaling([r for n in SIZES for r in rows_for(replace(job, n=n))])
    assert result["status"] == "ok"
    assert result["protocol"] == "exploratory"


def test_scaling_fit_refuses_incomplete_four_size_series_without_imputation():
    job = next(
        j
        for j in plan_for().jobs
        if j.build == "release"
        and j.density == 2
        and j.graph_seed == 1
        and j.algorithm == "dijkstra-binary"
    )
    rows = []
    for n in SIZES[:-1]:
        rows.extend(rows_for(replace(job, n=n)))
    result = p8.fit_scaling(rows)
    assert result["status"] == "refused"
    assert "four" in result["reason"] or "size" in result["reason"]
    assert result["observed_sizes"] == list(SIZES[:-1])


def test_scaling_fit_uses_one_point_per_graph_cluster_and_reports_seed_uncertainty():
    plan = plan_for()
    jobs = [
        j
        for j in plan.jobs
        if j.build == "release"
        and j.density == 2
        and j.algorithm == "dijkstra-binary"
        and j.n in SIZES
    ]
    rows = [r for j in jobs for r in rows_for(j)]
    result = p8.fit_scaling(rows)
    assert result["status"] == "ok"
    assert result["observed_sizes"] == list(SIZES)
    assert result["graph_seed_count"] == 3
    assert result["independent_observation_count"] == 3 * len(SIZES)
    assert result["raw_trial_count"] == 3 * 3 * len(SIZES)
    assert result["fit_observation_count"] == 3 * len(SIZES)
