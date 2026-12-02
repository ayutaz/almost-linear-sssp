"""P8 multiseed benchmark planning, execution, inventory and cluster analysis.

This module is deliberately separate from the accepted standard-suite planner.  Its records
reuse the version-1 benchmark schema: ``seed`` is the graph/source seed and Mode B's existing
``params.rng_seed`` is the solver seed.  No function in this module runs a benchmark unless the
explicit ``run`` command is used by an Actions job.
"""

from __future__ import annotations

import argparse
import contextlib
import hashlib
import json
import math
import os
import re
import signal
import subprocess
import sys
import uuid
from collections import defaultdict
from collections.abc import Iterable, Sequence
from dataclasses import asdict, dataclass, replace
from pathlib import Path
from statistics import fmean, median
from typing import Any

from bench import schema

P8_MODE_B_SETTINGS = (
    "q03-outer-forced-b64",
    "q03-both-forced-b64-l4",
    "q03-both-forced-b1024-l31",
    "q03-scaled-L3-L2",
)
P8_ALGORITHMS = (
    "dijkstra-binary",
    "dijkstra-4ary",
    "dijkstra-fibonacci",
    "dijkstra-radix",
    "paper-faithful",
    "paper-faithful-d1",
    "practical-local",
    "paper-experimental",
)
P8_BUILDS = ("release", "release-diag")
SCAN_MAX_VERTICES = 1 << 17
DEFAULT_ORDER_SEED = 20261202
DEFAULT_TIMEOUT_SEC = 180
DEFAULT_MEMORY_LIMIT_MB = 6000


@dataclass(frozen=True)
class P8Config:
    graph_type: str = "er"
    weight_dist: str = "uniform_int"
    weight_type: str = "uint64"
    densities: tuple[int, ...] = (2, 16)
    sizes: tuple[int, ...] = (100, 1_000, 10_000, 100_000)
    graph_seeds: tuple[int, ...] = (1, 17, 1_000)
    solver_seeds: tuple[int, ...] = (1, 17, 1_000)
    algorithms: tuple[str, ...] = P8_ALGORITHMS
    mode_b_settings: tuple[str, ...] = P8_MODE_B_SETTINGS
    sources: int = 1
    release_trials: int = 3
    release_warmup: int = 1
    diag_trials: int = 1
    diag_warmup: int = 0
    order_seed: int = DEFAULT_ORDER_SEED
    timeout_sec: int = DEFAULT_TIMEOUT_SEC
    memory_limit_mb: int = DEFAULT_MEMORY_LIMIT_MB


@dataclass(frozen=True)
class Curve:
    graph_type: str
    density: int
    graph_seed: int
    sizes: tuple[int, ...]

    @property
    def curve_id(self) -> str:
        return f"{self.graph_type}--d{self.density}--g{self.graph_seed}"


@dataclass(frozen=True)
class Job:
    build: str
    graph_type: str
    density: int
    n: int
    avg_degree: int
    weight_dist: str
    weight_type: str
    algorithm: str
    trials: int
    warmup: int
    sources: int
    graph_seed: int
    solver_seed: int | None
    setting: str | None
    order_seed: int
    timeout_sec: int = DEFAULT_TIMEOUT_SEC

    @property
    def curve_id(self) -> str:
        return f"{self.graph_type}--d{self.density}--g{self.graph_seed}"

    @property
    def params(self) -> dict[str, Any]:
        if self.algorithm != "paper-experimental":
            return {}
        if self.setting is None or self.solver_seed is None:
            raise ValueError("Mode B jobs need setting and solver_seed")
        return {"setting": self.setting, "rng_seed": self.solver_seed}


@dataclass(frozen=True)
class Exclusion:
    job: Job
    reason: str


@dataclass(frozen=True)
class P8Plan:
    config: P8Config
    curves: tuple[Curve, ...]
    jobs: tuple[Job, ...]
    exclusions: tuple[Exclusion, ...]

    def to_json(self) -> dict[str, Any]:
        return {
            "version": 1,
            "config": _jsonable(self.config),
            "curves": [_jsonable(c) | {"curve_id": c.curve_id} for c in self.curves],
            "jobs": [
                _jsonable(j) | {"curve_id": j.curve_id, "params": j.params} for j in self.jobs
            ],
            "exclusions": [
                {"job": _jsonable(x.job) | {"curve_id": x.job.curve_id}, "reason": x.reason}
                for x in self.exclusions
            ],
        }


def _jsonable(value: Any) -> Any:
    if hasattr(value, "__dataclass_fields__"):
        return {k: _jsonable(v) for k, v in asdict(value).items()}
    if isinstance(value, tuple):
        return [_jsonable(v) for v in value]
    if isinstance(value, dict):
        return {k: _jsonable(v) for k, v in value.items()}
    return value


def _validate_config(c: P8Config) -> None:
    if c.graph_type != "er":
        raise ValueError("P8 currently freezes the primary cohort to graph_type=er")
    if c.weight_dist != "uniform_int" or c.weight_type != "uint64":
        raise ValueError("P8 currently freezes uniform_int/uint64 weights")
    if len(c.sizes) < 4 or max(c.sizes) < 100 * min(c.sizes):
        raise ValueError("P8 needs at least four sizes spanning 100x")
    if any(n < 1 for n in c.sizes) or any(s < 0 for s in (*c.graph_seeds, *c.solver_seeds)):
        raise ValueError("sizes and seeds must be non-negative, with sizes positive")
    if len(set(c.densities)) != len(c.densities) or any(d < 1 for d in c.densities):
        raise ValueError("densities must be distinct positive integers")
    if len(set(c.graph_seeds)) != len(c.graph_seeds):
        raise ValueError("graph seeds must be distinct")
    if len(set(c.solver_seeds)) != len(c.solver_seeds):
        raise ValueError("solver seeds must be distinct")
    if c.sources < 1 or c.release_trials < 1 or c.diag_trials < 1:
        raise ValueError("sources and trial counts must be positive")
    unknown = set(c.algorithms) - set(P8_ALGORITHMS)
    if unknown:
        raise ValueError(f"unknown P8 algorithm(s): {sorted(unknown)}")
    if "paper-experimental" in c.algorithms and not c.mode_b_settings:
        raise ValueError("Mode B requires at least one named setting")
    if any(s not in P8_MODE_B_SETTINGS for s in c.mode_b_settings):
        raise ValueError("unknown Mode B setting")


def build_plan(config: P8Config = P8Config()) -> P8Plan:
    """Build the deterministic P8 job universe without starting a process."""
    _validate_config(config)
    curves = tuple(
        Curve(config.graph_type, density, graph_seed, tuple(config.sizes))
        for density in config.densities
        for graph_seed in config.graph_seeds
    )
    jobs: list[Job] = []
    exclusions: list[Exclusion] = []
    for curve in curves:
        for build in P8_BUILDS:
            trials = config.release_trials if build == "release" else config.diag_trials
            warmup = config.release_warmup if build == "release" else config.diag_warmup
            for n in curve.sizes:
                for algorithm in config.algorithms:
                    solver_seeds = (
                        config.solver_seeds if algorithm == "paper-experimental" else (None,)
                    )
                    settings = (
                        config.mode_b_settings if algorithm == "paper-experimental" else (None,)
                    )
                    for setting in settings:
                        for solver_seed in solver_seeds:
                            job = Job(
                                build=build,
                                graph_type=curve.graph_type,
                                density=curve.density,
                                n=n,
                                avg_degree=curve.density,
                                weight_dist=config.weight_dist,
                                weight_type=config.weight_type,
                                algorithm=algorithm,
                                trials=trials,
                                warmup=warmup,
                                sources=config.sources,
                                graph_seed=curve.graph_seed,
                                solver_seed=solver_seed,
                                setting=setting,
                                order_seed=config.order_seed,
                                timeout_sec=config.timeout_sec,
                            )
                            if algorithm == "paper-faithful" and n > SCAN_MAX_VERTICES:
                                exclusions.append(
                                    Exclusion(
                                        job,
                                        "paper-faithful scan base case is limited to n <= 2^17; "
                                        "no substitute solver",
                                    )
                                )
                            else:
                                jobs.append(job)
    # Stable order is part of the plan hash. The runner wrapper may shuffle execution only by
    # preserving this saved order; no random set iteration is allowed here.
    return P8Plan(config, curves, tuple(jobs), tuple(exclusions))


def job_hash(job: Job) -> str:
    payload = json.dumps(
        _jsonable(job) | {"params": job.params}, sort_keys=True, separators=(",", ":")
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _shape_args(job: Job) -> list[str]:
    if job.graph_type in ("er", "chung_lu"):
        return ["--avg-degree", str(job.avg_degree)]
    if job.graph_type == "regular":
        return ["--degree", str(job.avg_degree)]
    if job.graph_type == "ba":
        return ["--attach", str(max(1, job.avg_degree // 2))]
    return []


def runner_argv(
    job: Job,
    *,
    env_json: str | Path,
    run_id: str,
    out: str | Path,
    runner: str | Path,
) -> list[str]:
    """Return an argv vector using only the existing runner CLI flags."""
    argv = [
        str(runner),
        "--type",
        job.graph_type,
        "--n",
        str(job.n),
        *_shape_args(job),
        "--weights",
        job.weight_dist,
        "--weight-type",
        job.weight_type,
        "--seed",
        str(job.graph_seed),
        "--sources",
        str(job.sources),
        "--algorithms",
        job.algorithm,
        "--trials",
        str(job.trials),
        "--warmup",
        str(job.warmup),
        "--order-seed",
        str(job.order_seed),
        "--timeout-sec",
        str(job.timeout_sec),
        "--verify",
        "reference",
        "--env-json",
        str(env_json),
        "--run-id",
        run_id,
        "--out",
        str(out),
        "--isolate",
    ]
    if job.algorithm == "paper-experimental":
        argv.extend(("--param", f"setting={job.setting}", "--param", f"rng_seed={job.solver_seed}"))
    return argv


def _expected_params(job: Job) -> dict[str, Any]:
    return job.params


def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"))


_IMMUTABLE_ENV_FIELDS = (
    "paper_version",
    "git_sha",
    "git_dirty",
    "compiler",
    "build_type",
    "build_flags",
    "diagnostics_enabled",
)
_VM_ENV_FIELDS = ("os", "cpu", "ram_bytes", "arch")


def _identity(env: dict[str, Any], fields: Sequence[str]) -> str:
    payload = {name: env.get(name) for name in fields}
    return hashlib.sha256(_canonical(payload).encode("utf-8")).hexdigest()


def _immutable_env_identity(env: dict[str, Any]) -> str:
    return _identity(env, _IMMUTABLE_ENV_FIELDS)


def _vm_identity(env: dict[str, Any]) -> str:
    return _identity(env, _VM_ENV_FIELDS)


def _record_matches(job: Job, record: dict[str, Any], source_sha: str, run_id: str) -> bool:
    expected_diag = job.build == "release-diag"
    return (
        record.get("git_sha") == source_sha
        and record.get("git_dirty") is False
        and record.get("run_id") == run_id
        and record.get("build_type") == "Release"
        and record.get("diagnostics_enabled") is expected_diag
        and record.get("graph_type") == job.graph_type
        and record.get("n") == job.n
        and record.get("avg_degree") == float(job.avg_degree)
        and record.get("weight_dist") == job.weight_dist
        and record.get("weight_type") == job.weight_type
        and record.get("algorithm") == job.algorithm
        and record.get("seed") == job.graph_seed
        and record.get("order_seed") == job.order_seed
        and _canonical(record.get("params")) == _canonical(_expected_params(job))
    )


def _record_matches_job_identity(job: Job, record: dict[str, Any]) -> bool:
    """Match the immutable job identity used by plan-backed analysis.

    Run/source provenance is checked by audit.  Analysis additionally verifies every row's
    static job identity against the saved plan so a caller cannot fit a raw, mixed series.
    """
    expected_diag = job.build == "release-diag"
    return (
        record.get("git_dirty") is False
        and record.get("build_type") == "Release"
        and record.get("diagnostics_enabled") is expected_diag
        and record.get("graph_type") == job.graph_type
        and record.get("n") == job.n
        and record.get("avg_degree") == float(job.avg_degree)
        and record.get("weight_dist") == job.weight_dist
        and record.get("weight_type") == job.weight_type
        and record.get("algorithm") == job.algorithm
        and record.get("seed") == job.graph_seed
        and record.get("order_seed") == job.order_seed
        and _canonical(record.get("params")) == _canonical(_expected_params(job))
    )


def _failure_from_job(
    job: Job, representative: dict[str, Any], run_id: str, status: str, error: str
) -> dict[str, Any]:
    env = {k: representative.get(k) for k in schema.ENV_FIELDS}
    return schema.make_failure_record(
        env,
        run_id=run_id,
        algorithm=job.algorithm,
        graph_type=job.graph_type,
        n=job.n,
        avg_degree=float(job.avg_degree),
        weight_dist=job.weight_dist,
        weight_type=job.weight_type,
        seed=job.graph_seed,
        status=status,
        error=error,
        order_seed=job.order_seed,
        params=_expected_params(job),
    )


def _failure_status(exit_code: int | None, log: str) -> tuple[str, str]:
    if "P8 memory cap setup failed" in log:
        return "error", "P8 memory cap setup failed before solver start"
    if exit_code in (124, 142) or "--timeout-sec" in log:
        return "timeout", "P8 process timeout or partial budget stop"
    if exit_code == 5:
        return "memory_limit", "P8 process reported an allocation limit"
    return "error", f"P8 process failed with exit code {exit_code}"


def _read_receipts(
    receipts: Iterable[dict[str, Any]], *, expected_jobs: int
) -> dict[int, dict[str, dict[str, Any]]]:
    phases: dict[int, dict[str, dict[str, Any]]] = defaultdict(dict)
    for item in receipts:
        index = item.get("index")
        phase = item.get("phase")
        if type(index) is not int or not 1 <= index <= expected_jobs:
            raise ValueError("invalid P8 receipt")
        if phase not in ("started", "finished"):
            raise ValueError("invalid P8 receipt")
        if type(item.get("attempt")) is not int or item["attempt"] < 1:
            raise ValueError("invalid P8 receipt attempt")
        if not isinstance(item.get("curve_id"), str) or not item["curve_id"]:
            raise ValueError("invalid P8 receipt curve")
        for field in (
            "env_identity",
            "vm_identity",
            "vm_instance_nonce",
            "source_sha",
            "run_id",
        ):
            if not isinstance(item.get(field), str) or not item[field]:
                raise ValueError(f"invalid P8 receipt {field}")
        if phase in phases[index]:
            raise ValueError("duplicate P8 receipt")
        phases[index][phase] = item
    return phases


def _expected_rounds(job: Job) -> set[tuple[bool, int]]:
    return {
        (warmup, trial)
        for _source in range(job.sources)
        for warmup, amount in ((True, job.warmup), (False, job.trials))
        for trial in range(amount)
    }


def audit_processes(
    jobs_or_plan: Sequence[Job] | P8Plan,
    records: Sequence[dict[str, Any]],
    receipts: Sequence[dict[str, Any]],
    logs: dict[int, str],
    *,
    source_sha: str,
    run_id: str,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Audit every P8 process; successful prefixes never become timing samples."""
    jobs = tuple(jobs_or_plan.jobs if isinstance(jobs_or_plan, P8Plan) else jobs_or_plan)
    if not jobs:
        raise ValueError("P8 plan is empty")
    phases = _read_receipts(receipts, expected_jobs=len(jobs))
    vm_nonces = {
        receipt["vm_instance_nonce"] for phase in phases.values() for receipt in phase.values()
    }
    if vm_nonces and len(vm_nonces) != 1:
        raise ValueError("P8 run mixes VM instance nonce values")
    by_job: dict[int, list[dict[str, Any]]] = {i: [] for i in range(1, len(jobs) + 1)}
    for record in records:
        errors = schema.validate_record(record)
        if errors:
            raise ValueError("invalid benchmark record: " + "; ".join(errors))
        matched = [
            i for i, job in enumerate(jobs, 1) if _record_matches(job, record, source_sha, run_id)
        ]
        if len(matched) != 1:
            raise ValueError("unplanned, mismatched, or duplicate P8 record")
        by_job[matched[0]].append(record)
    all_vm_ids = {_vm_identity(record) for rows in by_job.values() for record in rows}
    all_vm_ids.update(
        receipt["vm_identity"] for phase in phases.values() for receipt in phase.values()
    )
    if len(all_vm_ids) > 1:
        raise ValueError("P8 run mixes VM identities across curve/job attempts")

    outcomes: list[dict[str, Any]] = []
    usable: list[dict[str, Any]] = []
    counts = dict.fromkeys(
        (
            "planned",
            "attempted",
            "finished",
            "complete",
            "failed",
            "partial",
            "interrupted",
            "missing",
        ),
        0,
    )
    counts["planned"] = len(jobs)
    for index, job in enumerate(jobs, 1):
        rows = by_job[index]
        phase = phases.get(index, {})
        for receipt in phase.values():
            if (
                receipt.get("curve_id") != job.curve_id
                or receipt.get("job_hash") != job_hash(job)
                or receipt.get("source_sha") != source_sha
                or receipt.get("run_id") != run_id
            ):
                raise ValueError("P8 receipt does not match the saved job/source/run")
        row_env_ids = {_immutable_env_identity(row) for row in rows}
        row_vm_ids = {_vm_identity(row) for row in rows}
        receipt_env_ids = {receipt["env_identity"] for receipt in phase.values()}
        receipt_vm_ids = {receipt["vm_identity"] for receipt in phase.values()}
        if row_env_ids and row_env_ids != receipt_env_ids:
            raise ValueError("P8 receipt immutable environment does not match records")
        if row_vm_ids and row_vm_ids != receipt_vm_ids:
            raise ValueError("P8 receipt VM identity does not match records")
        status = ""
        reason = ""
        exit_code = None
        if "started" not in phase:
            status, reason = "missing", "no start receipt"
        else:
            counts["attempted"] += 1
            if "finished" not in phase:
                status, reason = "interrupted", "started but no finish receipt"
            else:
                counts["finished"] += 1
                exit_code = phase["finished"].get("exit_code")
                if type(exit_code) is not int:
                    raise ValueError("P8 finish receipt needs an integer exit_code")
                bad_rows = [r for r in rows if r["status"] != "ok"]
                sources = {r["source"] for r in rows if r["status"] == "ok"}
                # Source IDs are selected by the C++ runner from graph seed G and are not
                # necessarily 0..K-1.  Validate cardinality and per-source rounds instead.
                by_source = defaultdict(list)
                for row in rows:
                    if row["status"] == "ok":
                        by_source[row["source"]].append((row["warmup"], row["trial"]))
                if any(len(v) != len(set(v)) for v in by_source.values()):
                    raise ValueError("duplicate source/warmup/trial record")
                source_complete = len(sources) == job.sources and all(
                    len(v) == len(set(v)) and set(v) == _expected_rounds(job)
                    for v in by_source.values()
                )
                complete = (
                    exit_code == 0
                    and not bad_rows
                    and source_complete
                    and all(
                        r["correctness"]["verified"] and r["correctness"]["ok"] and r["isolated"]
                        for r in rows
                    )
                )
                if complete:
                    status = "complete"
                elif bad_rows or exit_code != 0:
                    status, reason = (
                        "failed",
                        f"process exit {exit_code}; {len(bad_rows)} failure record(s)",
                    )
                else:
                    status, reason = "partial", "exit 0 without all verified source/trial records"
        counts[status] += 1
        if status == "complete":
            usable.extend(rows)
        else:
            usable.extend(r for r in rows if r["status"] != "ok")
            if status in ("failed", "partial", "interrupted") and not any(
                r["status"] != "ok" for r in rows
            ):
                fs, fe = _failure_status(exit_code, logs.get(index, ""))
                representative = rows[0] if rows else None
                if representative is not None:
                    usable.append(
                        _failure_from_job(
                            job, representative, run_id, fs, fe + (": " + reason if reason else "")
                        )
                    )
        outcomes.append(
            {
                "index": index,
                "job": _jsonable(job),
                "expected": {
                    "job_hash": job_hash(job),
                    "build": job.build,
                    "graph_type": job.graph_type,
                    "density": job.density,
                    "n": job.n,
                    "algorithm": job.algorithm,
                    "graph_seed": job.graph_seed,
                    "solver_seed": job.solver_seed,
                    "setting": job.setting,
                },
                "status": status,
                "exit_code": exit_code,
                "reason": reason or None,
                "records": len(rows),
            }
        )
    report = {
        "version": 1,
        "source_sha": source_sha,
        "run_id": run_id,
        "counts": counts,
        "all_attempts_accounted": counts["finished"] == counts["planned"],
        "all_solver_success": counts["complete"] == counts["planned"],
        # Compatibility aliases retain their old names while making the two gates explicit.
        "all_attempted": counts["finished"] == counts["planned"],
        "all_complete": counts["complete"] == counts["planned"],
        "outcomes": outcomes,
    }
    return report, usable


def _seed_from_record(record: dict[str, Any]) -> int:
    return int(record["seed"])


def _solver_seed_from_record(record: dict[str, Any]) -> int | None:
    value = record.get("params", {}).get("rng_seed")
    if record.get("algorithm") == "paper-experimental":
        if not isinstance(value, int) or isinstance(value, bool) or value < 0:
            raise ValueError("Mode B record lacks a numeric params.rng_seed")
        return value
    return None


def series_key(item: Job | dict[str, Any]) -> tuple[Any, ...]:
    if isinstance(item, Job):
        params = item.params
        if item.algorithm == "paper-experimental":
            params = {"setting": item.setting}
        return (
            item.graph_type,
            float(item.density),
            item.weight_dist,
            item.weight_type,
            item.algorithm,
            item.build == "release-diag",
            _canonical(params),
        )
    params = item.get("params", {})
    if item.get("algorithm") == "paper-experimental":
        params = {"setting": params.get("setting")}
    return (
        item["graph_type"],
        item["avg_degree"],
        item["weight_dist"],
        item["weight_type"],
        item["algorithm"],
        bool(item["diagnostics_enabled"]),
        _canonical(params),
    )


def series_label(item: Job | dict[str, Any] | tuple[Any, ...]) -> str:
    """Stable JSON object key for a series, including the diagnostic build axis."""
    key = item if isinstance(item, tuple) else series_key(item)
    return json.dumps(list(key), separators=(",", ":"), ensure_ascii=False)


def _record_groups(
    records: Iterable[dict[str, Any]],
) -> dict[tuple[Any, ...], list[dict[str, Any]]]:
    groups: dict[tuple[Any, ...], list[dict[str, Any]]] = defaultdict(list)
    for record in records:
        if record.get("status") != "ok":
            continue
        errors = schema.validate_record(record)
        if errors:
            raise ValueError("invalid benchmark record: " + "; ".join(errors))
        if record.get("warmup"):
            continue
        _solver_seed_from_record(record)
        groups[series_key(record)].append(record)
    return groups


def summarize_records(records: Sequence[dict[str, Any]]) -> dict[str, Any]:
    """Summarise observations with graph seed as the independent cluster."""
    result: dict[str, Any] = {"version": 1, "series": {}}
    for key, rows in _record_groups(records).items():
        graph_seeds = sorted({_seed_from_record(r) for r in rows})
        solver_seeds = sorted(
            {s for s in (_solver_seed_from_record(r) for r in rows) if s is not None}
        )
        by_cluster: dict[tuple[int, int, int | None, int], list[int]] = defaultdict(list)
        for row in rows:
            by_cluster[
                (
                    _seed_from_record(row),
                    row["n"],
                    _solver_seed_from_record(row),
                    row["source"],
                )
            ].append(row["times_ns"]["sssp"])

        def percentile95(values: Sequence[int]) -> float:
            ordered = sorted(float(value) for value in values)
            if len(ordered) == 1:
                return ordered[0]
            position = 0.95 * (len(ordered) - 1)
            lower = math.floor(position)
            upper = math.ceil(position)
            if lower == upper:
                return ordered[lower]
            weight = position - lower
            return ordered[lower] + weight * (ordered[upper] - ordered[lower])

        trial_statistics = {
            "p95_definition": "linear interpolation of the empirical order statistic at 0.95",
            "stddev_definition": "population standard deviation (ddof=0)",
            "clusters": {},
        }
        for (graph_seed, n, solver_seed, source), values in by_cluster.items():
            mean = fmean(values)
            variance = fmean((value - mean) ** 2 for value in values)
            key_text = json.dumps([n, graph_seed, solver_seed, source], separators=(",", ":"))
            trial_statistics["clusters"][key_text] = {
                "median": float(median(values)),
                "mean": float(mean),
                "p95": float(percentile95(values)),
                "stddev": float(math.sqrt(variance)),
                "n": len(values),
                "min": min(values),
                "max": max(values),
            }
        summary: dict[str, Any] = {
            "graph_seed_count": len(graph_seeds),
            "solver_seed_count": len(solver_seeds),
            "nested_solver_cluster_count": len(by_cluster),
            "independent_cluster_count": len(graph_seeds),
            "observed_sizes": sorted({r["n"] for r in rows}),
            "raw_trial_count": len(rows),
            "cluster_medians": {str(k): median(v) for k, v in by_cluster.items()},
            "construction_timing": {
                "status": "not measured",
                "field": "times_ns.construction",
                "reason": (
                    "the schema has no independent construction timing; no estimate is inferred"
                ),
            },
        }
        if rows[0]["diagnostics_enabled"]:
            summary["observed_timing_reference"] = {
                "status": "diagnostic timing is observational only",
                "trial_statistics": trial_statistics,
            }
        else:
            summary["trial_statistics"] = trial_statistics
        if rows[0]["diagnostics_enabled"]:
            fallback_by_reason: dict[str, dict[str, int]] = {}
            retry_counters: dict[str, list[dict[str, int]]] = defaultdict(list)
            full_ops: list[dict[str, Any]] = []
            for row in rows:
                fallback = row.get("fallback") or {}
                fallback_records = []
                for item in fallback.get("records", []):
                    detail = dict(item)
                    vertices = detail.get("vertices", 0)
                    edges = detail.get("edges", 0)
                    detail["count"] = detail.get("count", 1)
                    detail["vertices"] = vertices
                    detail["edges"] = edges
                    detail["share_vertices_n"] = vertices / row["n"] if row["n"] else None
                    detail["share_edges_m"] = edges / row["m"] if row["m"] else None
                    fallback_records.append(detail)
                full_ops.append(
                    {
                        "n": row["n"],
                        "m": row["m"],
                        "graph_seed": _seed_from_record(row),
                        "solver_seed": _solver_seed_from_record(row),
                        "source": row["source"],
                        "trial": row["trial"],
                        "ops": row["ops"],
                        "counters": row["counters"],
                        "fallback": {
                            "count": fallback.get("count", len(fallback_records)),
                            "vertices": fallback.get("vertices", 0),
                            "edges": fallback.get("edges", 0),
                            "records": fallback_records,
                        },
                    }
                )
                for item in fallback.get("records", []):
                    reason = item["reason"]
                    bucket = fallback_by_reason.setdefault(
                        reason, {"count": 0, "vertices": 0, "edges": 0}
                    )
                    bucket["count"] += 1
                    bucket["vertices"] += item["vertices"]
                    bucket["edges"] += item["edges"]
                for name, value in (row.get("counters") or {}).items():
                    if any(token in name.lower() for token in ("retry", "reject", "trial", "cap")):
                        retry_counters[name].append(
                            {
                                "n": row["n"],
                                "graph_seed": _seed_from_record(row),
                                "solver_seed": _solver_seed_from_record(row),
                                "value": value,
                            }
                        )
            summary["diagnostics"] = {
                "full_ops": full_ops,
                "fallback_by_reason": fallback_by_reason,
                "retry_counters": dict(retry_counters),
            }
        result["series"][series_label(key)] = summary
    return result


def _cluster_bootstrap(
    values: dict[int, float], *, resamples: int = 1000, seed: int = 20261202
) -> dict[str, Any]:
    """Exploratory graph-cluster bootstrap; never represents theorem uncertainty."""
    if len(values) < 2:
        return {
            "status": "refused",
            "reason": "fewer than two graph seeds",
            "independent_unit": "graph_seed",
        }
    import numpy as np

    rng = np.random.default_rng(seed)
    keys = sorted(values)
    arr = np.asarray([values[k] for k in keys], dtype=float)
    samples = rng.choice(arr, size=(resamples, len(arr)), replace=True).mean(axis=1)
    return {
        "status": "exploratory",
        "independent_unit": "graph_seed",
        "graph_seed_count": len(keys),
        "resamples": resamples,
        "seed": seed,
        "mean": float(arr.mean()),
        "ci95": [float(np.quantile(samples, 0.025)), float(np.quantile(samples, 0.975))],
    }


def fit_scaling(
    records: Sequence[dict[str, Any]],
    *,
    expected_graph_seeds: Sequence[int] | None = None,
    expected_solver_seeds: Sequence[int | None] | None = None,
    expected_sizes: Sequence[int] | None = None,
    expected_trials: int | None = None,
    expected_source_count: int | None = None,
    expected_jobs: Sequence[Job] | None = None,
) -> dict[str, Any]:
    """Fit one series with nested solver/trial aggregation.

    Solver seeds are nested within a graph seed.  For each size and solver seed, repeated
    ``(source, warmup, trial)`` identities are validated and reduced first; solver-seed
    medians are then reduced into one graph-cluster point.  Only graph clusters are used as
    independent observations for the scaling fit and bootstrap.
    """
    protocol = (
        "preregistered"
        if any(
            value is not None
            for value in (
                expected_graph_seeds,
                expected_solver_seeds,
                expected_sizes,
                expected_trials,
                expected_source_count,
                expected_jobs,
            )
        )
        else "exploratory"
    )

    def refusal(reason: str, **details: Any) -> dict[str, Any]:
        return {"status": "refused", "protocol": protocol, "reason": reason, **details}

    groups = _record_groups(records)
    if len(groups) != 1:
        raise ValueError("fit_scaling expects exactly one algorithm/setting series")
    rows = next(iter(groups.values()))

    if expected_jobs is not None:
        for row in rows:
            matches = [job for job in expected_jobs if _record_matches_job_identity(job, row)]
            if len(matches) != 1:
                raise ValueError("record does not match exactly one saved P8 job identity")

    if rows[0].get("diagnostics_enabled") is True:
        return refusal(
            "diagnostics timings not a Release performance sample",
            observed_sizes=sorted({row["n"] for row in rows}),
        )

    sizes = sorted({r["n"] for r in rows})
    if expected_sizes is not None and set(sizes) != set(expected_sizes):
        return refusal(
            "protocol requires the complete size set",
            observed_sizes=sizes,
            expected_sizes=sorted(set(expected_sizes)),
        )
    if len(sizes) < 4 or max(sizes) < 100 * min(sizes):
        return refusal("fewer than four completed sizes spanning 100x", observed_sizes=sizes)
    graph_seeds = sorted({_seed_from_record(r) for r in rows})
    if expected_graph_seeds is not None and set(graph_seeds) != set(expected_graph_seeds):
        return refusal(
            "protocol requires the complete graph-seed set",
            observed_graph_seeds=graph_seeds,
            expected_graph_seeds=sorted(set(expected_graph_seeds)),
            observed_sizes=sizes,
        )

    expected_solver = None if expected_solver_seeds is None else set(expected_solver_seeds)
    # Keep source/trial identities separate from timing values.  A duplicate trial with a
    # different value must never be allowed to satisfy a count-based completeness check.
    by_solver: dict[tuple[int, int, int | None], dict[tuple[Any, bool, int], list[int]]] = (
        defaultdict(lambda: defaultdict(list))
    )
    for row in rows:
        key = (row["n"], _seed_from_record(row), _solver_seed_from_record(row))
        identity = (row["source"], bool(row["warmup"]), row["trial"])
        by_solver[key][identity].append(row["times_ns"]["sssp"])

    for n in sizes:
        for graph_seed in graph_seeds:
            observed_solvers = {
                solver for (size, seed, solver) in by_solver if size == n and seed == graph_seed
            }
            if expected_solver is not None and observed_solvers != expected_solver:
                return refusal(
                    "protocol requires the complete solver-seed set",
                    n=n,
                    graph_seed=graph_seed,
                    observed_solver_seeds=sorted(
                        (x for x in observed_solvers if x is not None),
                        key=lambda x: (x is None, x),
                    ),
                    expected_solver_seeds=sorted(
                        (x for x in expected_solver if x is not None),
                        key=lambda x: (x is None, x),
                    ),
                    observed_sizes=sizes,
                )
            for solver_seed in observed_solvers:
                cluster = by_solver[(n, graph_seed, solver_seed)]
                if any(len(values) != 1 for values in cluster.values()):
                    return refusal(
                        "duplicate trial identity",
                        n=n,
                        graph_seed=graph_seed,
                        solver_seed=solver_seed,
                    )
                sources = {identity[0] for identity in cluster}
                if expected_source_count is not None and len(sources) != expected_source_count:
                    return refusal(
                        "protocol requires complete source identity",
                        n=n,
                        graph_seed=graph_seed,
                        solver_seed=solver_seed,
                        observed_sources=sorted(sources),
                        expected_source_count=expected_source_count,
                    )
                if expected_trials is not None:
                    expected_identities = {
                        (source, False, trial)
                        for source in sources
                        for trial in range(expected_trials)
                    }
                    if set(cluster) != expected_identities:
                        return refusal(
                            "protocol requires complete trial identity",
                            n=n,
                            graph_seed=graph_seed,
                            solver_seed=solver_seed,
                            observed_trial_identities=sorted(
                                (list(identity) for identity in cluster), key=str
                            ),
                            expected_trials=expected_trials,
                        )

    # Trial median is computed independently for each solver seed (and source), then solver
    # medians are nested into the graph-seed curve.  This avoids pooling all S x trial rows.
    solver_cluster_medians: dict[tuple[int, int], dict[int | None, float]] = defaultdict(dict)
    for (n, graph_seed, solver_seed), cluster in by_solver.items():
        by_source: dict[Any, list[float]] = defaultdict(list)
        for (source, _warmup, _trial), values in cluster.items():
            by_source[source].append(float(values[0]))
        solver_cluster_medians[(n, graph_seed)][solver_seed] = median(
            [median(values) for values in by_source.values()]
        )

    graph_cluster_medians: dict[tuple[int, int], float] = {}
    for n in sizes:
        for graph_seed in graph_seeds:
            values = solver_cluster_medians.get((n, graph_seed), {})
            if expected_solver is not None and set(values) != expected_solver:
                return refusal(
                    "incomplete solver-seed x size clusters",
                    n=n,
                    graph_seed=graph_seed,
                    observed_sizes=sizes,
                )
            if not values:
                continue
            graph_cluster_medians[(n, graph_seed)] = median(values.values())

    cluster_points = [
        (n, g, graph_cluster_medians[(n, g)])
        for n in sizes
        for g in graph_seeds
        if (n, g) in graph_cluster_medians
    ]
    if len(cluster_points) != len(sizes) * len(graph_seeds):
        return refusal("incomplete graph-seed x size clusters", observed_sizes=sizes)
    import numpy as np

    # Fit each graph cluster separately. The returned point estimate is the mean exponent;
    # graph-cluster bootstrap is explicitly exploratory and is not an asymptotic guarantee.
    exponents: dict[int, float] = {}
    coefficients: dict[int, float] = {}
    for g in graph_seeds:
        ys = np.asarray([graph_cluster_medians[(n, g)] for n in sizes], dtype=float)
        alpha, log_c = np.polyfit(np.log(np.asarray(sizes, dtype=float)), np.log(ys), 1)
        exponents[g] = float(alpha)
        coefficients[g] = float(math.exp(log_c))
    graph_summary = {
        str(graph_seed): {str(n): graph_cluster_medians[(n, graph_seed)] for n in sizes}
        for graph_seed in graph_seeds
    }
    solver_summary = {
        str(graph_seed): {
            str(n): {
                str(seed): value
                for seed, value in sorted(
                    solver_cluster_medians[(n, graph_seed)].items(),
                    key=lambda item: (item[0] is None, item[0]),
                )
            }
            for n in sizes
        }
        for graph_seed in graph_seeds
    }
    return {
        "status": "ok",
        "protocol": protocol,
        "series": series_label(rows[0]),
        "observed_sizes": sizes,
        "graph_seed_count": len(graph_seeds),
        "independent_observation_count": len(cluster_points),
        "raw_trial_count": len(rows),
        "fit_observation_count": len(cluster_points),
        "solver_cluster_medians": solver_summary,
        "graph_cluster_medians": graph_summary,
        "alpha_by_graph_seed": exponents,
        "coefficient_by_graph_seed": coefficients,
        "alpha_mean": fmean(exponents.values()),
        "graph_seed_bootstrap": _cluster_bootstrap(exponents),
    }


def _default_config(phase: str) -> P8Config:
    if phase == "pilot":
        return P8Config(
            densities=(4,),
            sizes=(1_000, 10_000, 100_000, 1_000_000),
            graph_seeds=(1,),
            solver_seeds=(1, 17),
            algorithms=(
                "dijkstra-binary",
                "dijkstra-radix",
                "paper-faithful-d1",
                "practical-local",
                "paper-experimental",
            ),
            mode_b_settings=("q03-both-forced-b64-l4",),
        )
    if phase == "main":
        return P8Config()
    raise ValueError("phase must be pilot or main")


def _config_from_json(path: Path) -> P8Config:
    data = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(data, dict) and "config" in data:
        data = data["config"]
    if not isinstance(data, dict):
        raise ValueError("P8 config JSON must be an object")
    values = {
        key: tuple(value) if isinstance(value, list) else value for key, value in data.items()
    }
    return P8Config(**values)


def _write_plan(plan: P8Plan, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(plan.to_json(), indent=2, sort_keys=True) + "\n", encoding="utf-8")


def _load_plan(path: Path) -> P8Plan:
    data = json.loads(path.read_text(encoding="utf-8"))
    c = P8Config(**{k: tuple(v) if isinstance(v, list) else v for k, v in data["config"].items()})
    plan = build_plan(c)
    if data != plan.to_json():
        raise ValueError("saved P8 plan does not match its deterministic reconstruction")
    return plan


def analyze_records(records: Sequence[dict[str, Any]], plan: P8Plan) -> dict[str, Any]:
    """Summarise and fit every series declared by a plan, including fully failed series."""
    groups = _record_groups(records)
    expected_jobs: dict[tuple[Any, ...], list[Job]] = defaultdict(list)
    all_expected_keys: set[tuple[Any, ...]] = set()
    for job in plan.jobs:
        key = series_key(job)
        expected_jobs[key].append(job)
        all_expected_keys.add(key)
    for exclusion in plan.exclusions:
        all_expected_keys.add(series_key(exclusion.job))

    result = summarize_records(records)
    fits: dict[str, Any] = {}
    failure_counts: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    for record in records:
        if record.get("status") == "ok":
            continue
        label = series_label(series_key(record))
        failure_counts[label][record.get("status", "unknown")] += 1

    ordered_keys = sorted(all_expected_keys, key=series_label)
    for key in ordered_keys:
        label = series_label(key)
        group = groups.get(key, [])
        if not group:
            fits[label] = {
                "status": "refused",
                "protocol": "preregistered",
                "reason": "no complete samples",
            }
            continue
        jobs = expected_jobs.get(key, [])
        if not jobs:
            fits[label] = {
                "status": "refused",
                "protocol": "preregistered",
                "reason": "no complete samples",
            }
            continue
        fits[label] = fit_scaling(group, **_protocol_for_series(plan, key))

    result["expected_series"] = [series_label(key) for key in ordered_keys]
    result["fits"] = fits
    result["failure_counts"] = {
        label: dict(counts) for label, counts in sorted(failure_counts.items())
    }
    result["exclusions"] = [
        {
            "series": series_label(exclusion.job),
            "reason": exclusion.reason,
            "job": _jsonable(exclusion.job),
        }
        for exclusion in plan.exclusions
    ]
    return result


def _protocol_for_series(plan: P8Plan, key: tuple[Any, ...]) -> dict[str, Any]:
    jobs = [job for job in plan.jobs if series_key(job) == key]
    if not jobs:
        raise ValueError("analysis series is absent from the saved P8 plan")
    trials = {job.trials for job in jobs}
    if len(trials) != 1:
        raise ValueError("series has inconsistent trial counts in the saved P8 plan")
    return {
        "expected_graph_seeds": sorted({job.graph_seed for job in jobs}),
        "expected_solver_seeds": sorted(
            {job.solver_seed for job in jobs}, key=lambda x: (x is None, x)
        ),
        "expected_sizes": sorted({job.n for job in jobs}),
        "expected_trials": next(iter(trials)),
        "expected_source_count": next(iter({job.sources for job in jobs})),
        "expected_jobs": jobs,
    }


def _env_fields(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    errors = schema.validate_env(data)
    if errors:
        raise ValueError("invalid environment JSON: " + "; ".join(errors))
    return data


def _validate_binary_manifest(manifest: dict[str, Any]) -> None:
    """Validate build provenance in addition to file digests."""
    builds = manifest.get("builds")
    if not isinstance(builds, dict) or set(builds) != set(P8_BUILDS):
        raise ValueError("binary manifest must contain release and release-diag builds")
    for preset in P8_BUILDS:
        info = builds[preset]
        if not isinstance(info, dict):
            raise ValueError(f"binary manifest build metadata is not an object: {preset}")
        for field in ("compiler", "build_type", "build_flags"):
            if not isinstance(info.get(field), str) or not info[field]:
                raise ValueError(f"binary manifest missing {preset}.{field}")
        if info["build_type"] != "Release":
            raise ValueError(f"binary manifest has non-Release {preset} build")
        if type(info.get("diagnostics_enabled")) is not bool:
            raise ValueError(f"binary manifest missing {preset}.diagnostics_enabled")
        if info["diagnostics_enabled"] is not (preset == "release-diag"):
            raise ValueError(f"binary manifest diagnostics mismatch for {preset}")
        flags = info["build_flags"]
        if "-fno-fast-math" not in flags or "-ffast-math" in flags or "-Ofast" in flags:
            raise ValueError(f"binary manifest flags violate numeric contract for {preset}")


def _validate_env_build(env: dict[str, Any], manifest: dict[str, Any], preset: str) -> None:
    expected = manifest["builds"][preset]
    for field in ("compiler", "build_type", "build_flags", "diagnostics_enabled"):
        if env.get(field) != expected[field]:
            raise ValueError(f"start environment does not match binary manifest: {preset}.{field}")


def _write_receipt(
    path: Path,
    *,
    index: int,
    phase: str,
    job: Job,
    source_sha: str,
    run_id: str,
    env: dict[str, Any],
    vm_instance_nonce: str,
    attempt: int = 1,
    exit_code: int | None = None,
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    item = {
        "index": index,
        "phase": phase,
        "attempt": attempt,
        "curve_id": job.curve_id,
        "exit_code": exit_code,
        "job_hash": job_hash(job),
        "source_sha": source_sha,
        "run_id": run_id,
        "env_identity": _immutable_env_identity(env),
        "vm_identity": _vm_identity(env),
        "vm_instance_nonce": vm_instance_nonce,
    }
    with path.open("a", encoding="utf-8") as stream:
        stream.write(json.dumps(item, sort_keys=True) + "\n")


def _append_process_failure(
    out: Path,
    job: Job,
    env: dict[str, Any],
    *,
    source_sha: str,
    run_id: str,
    exit_code: int,
    log: str,
) -> None:
    """Persist a process-level failure when the runner emitted no failure row."""
    existing, _ = schema.load_jsonl(out) if out.exists() else ([], [])
    if any(
        record.get("status") != "ok" and _record_matches(job, record, source_sha, run_id)
        for record in existing
    ):
        return
    status, error = _failure_status(exit_code, log)
    failure = _failure_from_job(job, env, run_id, status, error)
    with out.open("a", encoding="utf-8") as stream:
        stream.write(json.dumps(failure, sort_keys=True) + "\n")


def _limit_memory(memory_limit_mb: int) -> None:
    import resource

    limit = memory_limit_mb * 1024 * 1024
    resource.setrlimit(resource.RLIMIT_AS, (limit, limit))


def _limit_memory_with_marker(memory_limit_mb: int, marker: Path) -> None:
    try:
        _limit_memory(memory_limit_mb)
    except Exception as error:  # pragma: no cover - runs in a child process
        try:
            marker.write_text(f"P8 memory cap setup failed: {error}\n", encoding="utf-8")
        finally:
            os._exit(125)


def _memory_cap_preflight(memory_limit_mb: int) -> None:
    """Reject unsupported cap enforcement before launching any solver process."""
    if os.name != "posix":
        raise ValueError("P8 requires POSIX RLIMIT_AS for the requested memory cap")
    try:
        import resource
    except ImportError as error:
        raise ValueError("P8 memory cap support is unavailable") from error
    if not hasattr(resource, "RLIMIT_AS"):
        raise ValueError("P8 memory cap requires RLIMIT_AS")
    if memory_limit_mb < 1:
        raise ValueError("P8 memory cap must be positive")


def run_plan(
    plan: P8Plan,
    *,
    root: Path,
    runner_paths: dict[str, Path],
    env_paths: dict[str, Path],
    source_sha: str,
    run_id: str,
    results_dir: Path,
    binary_manifest: Path | None = None,
    timeout_sec: int | None = None,
    memory_limit_mb: int | None = None,
) -> int:
    """Run a saved P8 plan with argv-only subprocesses and complete receipts."""
    if not re.fullmatch(r"[0-9a-f]{40}", source_sha):
        raise ValueError("run_plan requires an exact source SHA")
    curve_ids = {job.curve_id for job in plan.jobs}
    if len(curve_ids) != 1:
        raise ValueError("run_plan requires exactly one curve")
    if binary_manifest is None:
        raise ValueError("run_plan requires a checked binary manifest")
    if timeout_sec is not None and timeout_sec != plan.config.timeout_sec:
        raise ValueError("timeout override must equal the saved plan value")
    if memory_limit_mb is not None and memory_limit_mb != plan.config.memory_limit_mb:
        raise ValueError("memory limit override must equal the saved plan value")
    timeout = plan.config.timeout_sec
    memory = plan.config.memory_limit_mb
    raw = results_dir / "raw"
    logs = raw / f"{run_id}.jobs"
    receipts = logs / "receipts.jsonl"
    out = raw / f"{run_id}.jsonl"
    if out.exists() or receipts.exists():
        raise ValueError("P8 run id already exists")
    logs.mkdir(parents=True, exist_ok=True)
    start_envs: dict[str, dict[str, Any]] = {}
    for preset in P8_BUILDS:
        env = _env_fields(env_paths[preset])
        start_envs[preset] = env
        if env.get("git_sha") != source_sha or env.get("git_dirty") is not False:
            raise ValueError("benchmark environment is not the exact clean source")
        if env.get("build_type") != "Release" or env.get("diagnostics_enabled") is not (
            preset == "release-diag"
        ):
            raise ValueError(f"benchmark environment does not match preset {preset}")
        if not runner_paths[preset].is_file():
            raise ValueError(f"missing checked runner: {runner_paths[preset]}")
    from ci.bench_binaries import verify_manifest

    manifest = json.loads(binary_manifest.read_text(encoding="utf-8"))
    _validate_binary_manifest(manifest)
    verify_manifest(root, manifest, source_sha)
    for preset in P8_BUILDS:
        _validate_env_build(start_envs[preset], manifest, preset)
    _memory_cap_preflight(memory)
    vm_instance_nonce = uuid.uuid4().hex
    (logs / f"vm-instance-{vm_instance_nonce}.json").write_text(
        json.dumps(
            {
                "vm_instance_nonce": vm_instance_nonce,
                "vm_identity": _vm_identity(start_envs["release"]),
                "hardware_profile": {
                    field: start_envs["release"].get(field) for field in _VM_ENV_FIELDS
                },
            },
            indent=2,
            sort_keys=True,
        )
        + "\n",
        encoding="utf-8",
    )
    exit_status = 0
    for index, job in enumerate(plan.jobs, 1):
        _write_receipt(
            receipts,
            index=index,
            phase="started",
            job=job,
            source_sha=source_sha,
            run_id=run_id,
            env=start_envs[job.build],
            vm_instance_nonce=vm_instance_nonce,
        )
        log_path = logs / f"{index}.log"
        cap_error_path = log_path.resolve().with_suffix(".memory-cap-error")
        argv = runner_argv(
            job,
            env_json=env_paths[job.build],
            run_id=run_id,
            out=out,
            runner=runner_paths[job.build],
        )
        code = 1
        with log_path.open("w", encoding="utf-8") as log:
            try:
                popen_options = {
                    "cwd": root,
                    "stdout": log,
                    "stderr": subprocess.STDOUT,
                    "text": True,
                    "shell": False,
                }
                if os.name == "posix":
                    popen_options["start_new_session"] = True

                    def preexec(marker: Path = cap_error_path) -> None:
                        _limit_memory_with_marker(memory, marker)

                    popen_options["preexec_fn"] = preexec
                proc = subprocess.Popen(argv, **popen_options)
                try:
                    code = proc.wait(timeout=timeout)
                except subprocess.TimeoutExpired:
                    if os.name == "posix":
                        with contextlib.suppress(ProcessLookupError):
                            os.killpg(proc.pid, signal.SIGKILL)
                    else:
                        proc.kill()
                    proc.wait()
                    code = 124
                    log.write(f"\nP8 outer timeout after {timeout}s\n")
            except OSError as error:
                log.write(f"P8 process start failed: {error}\n")
                code = 1
            if cap_error_path.is_file():
                log.write(cap_error_path.read_text(encoding="utf-8", errors="replace"))
        has_matching_record = False
        if out.exists():
            existing, _ = schema.load_jsonl(out)
            has_matching_record = any(
                _record_matches(job, record, source_sha, run_id) for record in existing
            )
        if code != 0 or not has_matching_record:
            _append_process_failure(
                out,
                job,
                start_envs[job.build],
                source_sha=source_sha,
                run_id=run_id,
                exit_code=code,
                log=log_path.read_text(encoding="utf-8"),
            )
        _write_receipt(
            receipts,
            index=index,
            phase="finished",
            job=job,
            source_sha=source_sha,
            run_id=run_id,
            env=start_envs[job.build],
            vm_instance_nonce=vm_instance_nonce,
            exit_code=code,
        )
        if code not in (0, 124, 142, 5):
            exit_status = 1
    # The start and end environment are separate evidence.  Runtime collection is deliberately
    # outside the timed runner process and is invalidated if the resulting JSON is not schema-
    # compatible.  Binary metadata is stamped only when a checked manifest was supplied.
    from bench.envinfo import collect

    for preset in P8_BUILDS:
        end_path = env_paths[preset].with_name(env_paths[preset].stem + "-end.json")
        end_env = collect(runner_paths[preset].parent, repo=root)
        if binary_manifest is not None:
            from ci.bench_binaries import stamp_env

            end_env = stamp_env(end_env, manifest, preset)
        errors = schema.validate_env(end_env)
        if errors:
            exit_status = 1
            end_path.write_text(json.dumps({"errors": errors}, indent=2) + "\n", encoding="utf-8")
        else:
            end_path.write_text(json.dumps(end_env, indent=2) + "\n", encoding="utf-8")
    return exit_status


def _load_jsonl(path: Path) -> list[dict[str, Any]]:
    rows, errors = schema.load_jsonl(path)
    if errors:
        raise ValueError("invalid JSONL: " + "; ".join(errors))
    return rows


def _cmd_plan(args: argparse.Namespace) -> int:
    config = _config_from_json(args.config) if args.config else _default_config(args.phase)
    canonical = build_plan(config)
    if args.list_curves_json:
        print(json.dumps([curve.curve_id for curve in canonical.curves]))
        return 0
    if args.curve:
        selected = [curve for curve in canonical.curves if curve.curve_id == args.curve]
        if len(selected) != 1:
            raise ValueError(f"unknown P8 curve: {args.curve}")
        curve = selected[0]
        config = replace(
            canonical.config,
            densities=(curve.density,),
            graph_seeds=(curve.graph_seed,),
        )
        plan = build_plan(config)
    else:
        plan = canonical
    if args.out:
        _write_plan(plan, Path(args.out))
    else:
        print(json.dumps(plan.to_json(), indent=2, sort_keys=True))
    return 0


def _cmd_analyze(args: argparse.Namespace) -> int:
    rows = _load_jsonl(Path(args.raw))
    plan = _load_plan(Path(args.plan))
    result = analyze_records(rows, plan)
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(
            json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )
    else:
        print(json.dumps(result, indent=2, sort_keys=True))
    return 0


def _read_jsonl_records(path: Path) -> list[dict[str, Any]]:
    return [
        json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()
    ]


def _cmd_audit(args: argparse.Namespace) -> int:
    plan = _load_plan(Path(args.plan))
    logs_dir = Path(args.logs)
    logs = {
        index: (logs_dir / f"{index}.log").read_text(encoding="utf-8", errors="replace")
        for index in range(1, len(plan.jobs) + 1)
        if (logs_dir / f"{index}.log").is_file()
    }
    report, usable = audit_processes(
        plan,
        _read_jsonl_records(Path(args.raw)),
        _read_jsonl_records(Path(args.receipts)),
        logs,
        source_sha=args.source_sha,
        run_id=args.run_id,
    )
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    Path(args.usable_out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.usable_out).write_text(
        "".join(json.dumps(row, sort_keys=True) + "\n" for row in usable), encoding="utf-8"
    )
    print(json.dumps(report["counts"], sort_keys=True))
    return 0 if report["all_attempts_accounted"] else 1


def _cmd_run(args: argparse.Namespace) -> int:
    plan = _load_plan(Path(args.plan))
    runners = {"release": Path(args.release_runner), "release-diag": Path(args.diag_runner)}
    envs = {"release": Path(args.release_env), "release-diag": Path(args.diag_env)}
    return run_plan(
        plan,
        root=Path(args.root),
        runner_paths=runners,
        env_paths=envs,
        source_sha=args.source_sha,
        run_id=args.run_id,
        results_dir=Path(args.results_dir),
        binary_manifest=Path(args.binary_manifest) if args.binary_manifest else None,
        timeout_sec=args.timeout_sec,
        memory_limit_mb=args.memory_limit_mb,
    )


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    p_plan = sub.add_parser("plan")
    p_plan.add_argument("--phase", choices=("pilot", "main"), required=True)
    p_plan.add_argument("--config", type=Path)
    p_plan.add_argument("--curve")
    p_plan.add_argument("--list-curves-json", action="store_true")
    p_plan.add_argument("--out", type=Path)
    p_plan.set_defaults(func=_cmd_plan)
    p_analyze = sub.add_parser("analyze")
    p_analyze.add_argument("--raw", type=Path, required=True)
    p_analyze.add_argument("--plan", type=Path, required=True)
    p_analyze.add_argument("--out", type=Path)
    p_analyze.set_defaults(func=_cmd_analyze)
    p_audit = sub.add_parser("audit")
    p_audit.add_argument("--plan", type=Path, required=True)
    p_audit.add_argument("--raw", type=Path, required=True)
    p_audit.add_argument("--receipts", type=Path, required=True)
    p_audit.add_argument("--logs", type=Path, required=True)
    p_audit.add_argument("--out", type=Path, required=True)
    p_audit.add_argument("--usable-out", type=Path, required=True)
    p_audit.add_argument("--source-sha", required=True)
    p_audit.add_argument("--run-id", required=True)
    p_audit.set_defaults(func=_cmd_audit)
    p_run = sub.add_parser("run")
    p_run.add_argument("--plan", type=Path, required=True)
    p_run.add_argument("--root", type=Path, default=Path.cwd())
    p_run.add_argument("--release-runner", type=Path, required=True)
    p_run.add_argument("--diag-runner", type=Path, required=True)
    p_run.add_argument("--release-env", type=Path, required=True)
    p_run.add_argument("--diag-env", type=Path, required=True)
    p_run.add_argument("--binary-manifest", type=Path, required=True)
    p_run.add_argument("--source-sha", required=True)
    p_run.add_argument("--run-id", required=True)
    p_run.add_argument("--results-dir", type=Path, required=True)
    p_run.add_argument("--timeout-sec", type=int)
    p_run.add_argument("--memory-limit-mb", type=int)
    p_run.set_defaults(func=_cmd_run)
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(f"invalid P8 multiseed input: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
