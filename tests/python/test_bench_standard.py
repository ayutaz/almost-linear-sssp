"""Standard-suite scheduling/accounting on SYNTHETIC fixtures, never measurements."""

import copy
import json

import pytest
from bench import plan
from bench.inventory import audit_jobs, job_hash, main, read_plan, verify_plan
from bench_fixtures import synthetic_record

SHA = "0" * 40
RUN = "SYNTHETIC-TEST-DATA-run"


def job(**changes):
    value = plan.Job(
        "release",
        "grid",
        1000,
        "-",
        "-",
        "uniform_int",
        "uint64",
        "paper-experimental",
        2,
        1,
        2,
        1,
        "setting=q03-outer-forced-b64,rng_seed=1",
    )
    return value._replace(**changes)


def receipts(jobs, *, code=0):
    return [
        {
            "index": i,
            "phase": phase,
            "exit_code": code if phase == "finished" else None,
            "job_hash": job_hash(j),
            "source_sha": SHA,
            "run_id": RUN,
        }
        for i, j in enumerate(jobs, 1)
        for phase in ("started", "finished")
    ]


def records(j):
    params = {"setting": j.params.split(",")[0].split("=", 1)[1], "rng_seed": 1}
    return [
        synthetic_record(
            algorithm=j.algorithm,
            mode="paper-experimental",
            n=961,
            m=1860,
            reachable=961,
            avg_degree=None,
            graph_type="grid",
            params=params,
            source=source,
            warmup=warmup,
            trial=trial,
        )
        for source in (0, 960)
        for warmup, count in ((True, j.warmup), (False, j.trials))
        for trial in range(count)
    ]


def audit(jobs, rows, receipt=None, logs=None):
    return audit_jobs(
        jobs,
        rows,
        receipts(jobs) if receipt is None else receipt,
        logs or {},
        source_sha=SHA,
        run_id=RUN,
    )


def test_actual_grid_size_and_all_rounds_are_required():
    j = job()
    rows = records(j)
    report, usable = audit([j], rows)
    assert report["counts"]["complete"] == 1
    assert report["counts"]["attempted"] == 1
    assert usable == rows


def test_partial_exit_zero_is_not_a_successful_measurement():
    j = job()
    rows = records(j)[:-1]
    report, usable = audit(
        [j],
        rows,
        logs={
            1: (
                "sssp_bench_runner: --timeout-sec 120 reached; wrote 5 of 6 planned record(s) "
                "and started no new run"
            )
        },
    )
    assert report["counts"]["partial"] == 1 and report["counts"]["complete"] == 0
    assert report["excluded_timing_records"] == len(rows)
    assert len(usable) == 1 and usable[0]["status"] == "timeout"
    assert all(v is None for v in usable[0]["times_ns"].values())


def test_duplicate_trial_is_not_silently_aggregated():
    j = job()
    rows = records(j)
    rows[-1] = copy.deepcopy(rows[-2])
    report, usable = audit([j], rows)
    assert report["counts"]["partial"] == 1
    assert all(r["status"] != "ok" for r in usable)


def test_missing_finish_receipt_is_an_interrupted_attempt():
    j = job()
    report, _ = audit([j], records(j), receipt=receipts([j])[:1])
    assert report["counts"]["interrupted"] == 1
    assert report["counts"]["complete"] == 0


def test_missing_start_cannot_be_inferred_from_absent_logs():
    j = job()
    report, _ = audit([j], [], receipt=[])
    assert report["counts"]["missing"] == 1
    assert report["counts"]["attempted"] == 0


@pytest.mark.parametrize(
    "field,value",
    [
        ("git_sha", "1" * 40),
        ("git_dirty", True),
        ("run_id", "another-run"),
        ("params", {"setting": "q03-scaled-L3-L2", "rng_seed": 1}),
    ],
)
def test_wrong_source_attempt_or_setting_is_rejected(field, value):
    j = job()
    rows = records(j)
    rows[0][field] = value
    with pytest.raises(ValueError):
        audit([j], rows)


def test_recorded_error_excludes_partial_success_times_even_on_exit_zero():
    j = job()
    rows = records(j)
    rows[-1]["status"] = "error"
    rows[-1]["error"] = "SYNTHETIC failure"
    report, usable = audit([j], rows)
    assert report["counts"]["failed"] == 1
    assert all(r["status"] != "ok" for r in usable)


def test_four_settings_are_distinct_process_identities():
    jobs = [job(params=f"setting={s},rng_seed=1") for s in plan.MODE_B_SETTINGS]
    report, usable = audit(jobs, [r for j in jobs for r in records(j)])
    assert report["counts"]["complete"] == 4
    assert len(usable) == 24


def test_saved_plan_cannot_truncate_the_expected_universe():
    jobs = [job(), job(n=10000)]
    with pytest.raises(ValueError):
        verify_plan(jobs, jobs[:1])
    with pytest.raises(ValueError):
        verify_plan(jobs, jobs + [jobs[0]])


def test_curves_partition_all_sizes_builds_algorithms_and_exclusions():
    catalog = plan.curve_catalog("standard")
    assert len(catalog) == 32
    whole = plan.build_jobs("standard", order_seed=3)
    parts = [plan.build_jobs("standard", order_seed=3, curve=c) for c in catalog]
    assert len([j for part in parts for j in part]) == len(whole)
    assert {j for part in parts for j in part} == set(whole)
    for part in parts:
        assert len({(j.graph_type, j.weight_dist, j.avg_degree) for j in part}) == 1
        assert {j.build for j in part} == set(plan.BUILDS)
        assert {j.algorithm for j in part} == set(plan.BENCH_ALGORITHMS)
    scan = {j.n for j in whole if j.algorithm == "paper-faithful"}
    assert len(scan) >= 4 and max(scan) >= 100 * min(scan)


def test_cli_preserves_receipts_and_writes_schema_valid_timeout_inventory(tmp_path, monkeypatch):
    j = job()
    jobs = [j]
    saved = tmp_path / "plan.tsv"
    saved.write_text("\t".join(map(str, j)) + "\n", encoding="utf-8")
    assert read_plan(saved) == jobs
    rows = records(j)[:-1]
    raw = tmp_path / "raw.jsonl"
    raw.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    logs = tmp_path / "jobs"
    logs.mkdir()
    receipt_file = logs / "receipts.jsonl"
    for phase in ("started", "finished"):
        args = [
            "receipt",
            "--plan",
            str(saved),
            "--out",
            str(receipt_file),
            "--index",
            "1",
            "--phase",
            phase,
            "--source",
            SHA,
            "--run-id",
            RUN,
        ]
        if phase == "finished":
            args += ["--exit-code", "0"]
        assert main(args) == 0
    (logs / "1.log").write_text(
        "--timeout-sec 120 reached; wrote 5 of 6 planned record(s)", encoding="utf-8"
    )
    for preset in plan.BUILDS:
        (tmp_path / f"{RUN}.{preset}.env.json").write_text(json.dumps(rows[0]), encoding="utf-8")
    monkeypatch.setattr(plan, "build_jobs", lambda *_args, **_kwargs: jobs)
    monkeypatch.setattr(plan, "excluded_jobs", lambda *_args, **_kwargs: [])
    output, usable = tmp_path / "inventory.json", tmp_path / "usable.jsonl"
    args = [
        "audit",
        "--plan",
        str(saved),
        "--raw",
        str(raw),
        "--receipts",
        str(receipt_file),
        "--logs",
        str(logs),
        "--out",
        str(output),
        "--usable-out",
        str(usable),
        "--source",
        SHA,
        "--run-id",
        RUN,
        "--curve",
        "SYNTHETIC",
        "--order-seed",
        "7",
    ]
    assert main(args) == 0  # every process attempted; it is still not a complete measurement
    report = json.loads(output.read_text(encoding="utf-8"))
    assert report["all_attempted"] and not report["all_complete"]
    from bench import schema

    audited, errors = schema.load_jsonl(usable)
    assert not errors and [r["status"] for r in audited] == ["timeout"]
    receipt_file.unlink()
    assert main(args) == 1  # logs and partial samples never imply a process finished
    assert json.loads(output.read_text(encoding="utf-8"))["counts"]["missing"] == 1
