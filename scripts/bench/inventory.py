"""Audit every planned benchmark process; exit zero alone never proves complete measurements."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path

from bench import plan, schema


def job_hash(job: plan.Job) -> str:
    return hashlib.sha256("\t".join(map(str, job)).encode()).hexdigest()


def read_plan(path: Path) -> list[plan.Job]:
    jobs = []
    integers = {"n", "trials", "warmup", "sources", "seed"}
    for line in path.read_text(encoding="utf-8").splitlines():
        fields = line.split("\t")
        if len(fields) != len(plan.Job._fields):
            raise ValueError("truncated or malformed saved plan")
        jobs.append(
            plan.Job(
                **{
                    key: int(value) if key in integers else value
                    for key, value in zip(plan.Job._fields, fields, strict=True)
                }
            )
        )
    return jobs


def verify_plan(expected: list[plan.Job], saved: list[plan.Job]) -> None:
    if not expected or Counter(expected) != Counter(saved) or len(set(saved)) != len(saved):
        raise ValueError("saved plan differs from the complete expected job universe")


def _params(job: plan.Job) -> dict:
    if job.params == plan.NONE:
        return {}
    return dict(schema._parse_param(kv) for kv in job.params.split(","))


def _canonical(value: dict) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"))


def _identity(job: plan.Job, n: int) -> tuple:
    return (
        job.build == "release-diag",
        job.graph_type,
        n,
        None if job.avg_degree == plan.NONE else float(job.avg_degree),
        job.weight_dist,
        job.weight_type,
        job.algorithm,
        job.seed,
        _canonical(_params(job)),
    )


def _actual_n(job: plan.Job) -> int:
    return math.isqrt(job.n) ** 2 if job.graph_type in ("grid", "road") else job.n


def _failure(job: plan.Job, env: dict, run_id: str, status: str, reason: str) -> dict:
    return schema.make_failure_record(
        env,
        run_id=run_id,
        algorithm=job.algorithm,
        graph_type=job.graph_type,
        n=job.n,
        avg_degree=None if job.avg_degree == plan.NONE else float(job.avg_degree),
        weight_dist=job.weight_dist,
        weight_type=job.weight_type,
        seed=job.seed,
        order_seed=env.get("order_seed"),
        status=status,
        error=reason,
        params=_params(job),
    )


def audit_jobs(
    jobs: list[plan.Job],
    records: list[dict],
    receipts: list[dict],
    logs: dict[int, str],
    *,
    source_sha: str,
    run_id: str,
    environments: dict[str, dict] | None = None,
) -> tuple[dict, list[dict]]:
    measured, failed = {}, {}
    for index, job in enumerate(jobs, 1):
        actual, nominal = _identity(job, _actual_n(job)), _identity(job, job.n)
        if actual in measured or nominal in failed:
            raise ValueError("duplicate job identity")
        measured[actual], failed[nominal] = index, index
    by_job: dict[int, list[dict]] = {i: [] for i in range(1, len(jobs) + 1)}
    for record in records:
        if (
            record["git_sha"] != source_sha
            or record["git_dirty"] is not False
            or record["run_id"] != run_id
            or record["build_type"] != "Release"
        ):
            raise ValueError("record source, build or VM-attempt identity differs")
        key = (
            record["diagnostics_enabled"],
            record["graph_type"],
            record["n"],
            record["avg_degree"],
            record["weight_dist"],
            record["weight_type"],
            record["algorithm"],
            record["seed"],
            _canonical(record["params"]),
        )
        # Job-level failures have no observed graph; the wrapper records nominal n.
        index = (failed if record["source"] is None else measured).get(key)
        if index is None:
            raise ValueError("unplanned record or wrong parameter variant")
        by_job[index].append(record)
    phases: dict[int, dict[str, dict]] = {i: {} for i in by_job}
    for receipt in receipts:
        index, phase = receipt["index"], receipt["phase"]
        if index not in phases or phase not in ("started", "finished"):
            raise ValueError("invalid receipt index or phase")
        if (
            phase in phases[index]
            or receipt["job_hash"] != job_hash(jobs[index - 1])
            or receipt["source_sha"] != source_sha
            or receipt["run_id"] != run_id
        ):
            raise ValueError("duplicate or mismatched execution receipt")
        phases[index][phase] = receipt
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
    outcomes, usable = [], []
    excluded_times = 0
    for index, job in enumerate(jobs, 1):
        rows, execution = by_job[index], phases[index]
        reason, code = "", None
        if "started" not in execution:
            if "finished" in execution:
                raise ValueError("finish without a start receipt")
            status, reason = "missing", "no start receipt"
        else:
            counts["attempted"] += 1
            if "finished" not in execution:
                status, reason = "interrupted", "started but no finish receipt"
            else:
                counts["finished"] += 1
                code = execution["finished"]["exit_code"]
                if type(code) is not int:
                    raise ValueError("finished receipt needs an actual integer exit code")
                errors = [r for r in rows if r["status"] != "ok"]
                if code != 0 or errors:
                    status, reason = "failed", f"process exit {code}; {len(errors)} failure records"
                else:
                    coords = [(r["source"], r["warmup"], r["trial"]) for r in rows]
                    sources = {r["source"] for r in rows}
                    expected = {
                        (s, warmup, trial)
                        for s in sources
                        for warmup, amount in ((True, job.warmup), (False, job.trials))
                        for trial in range(amount)
                    }
                    verified = all(
                        r["correctness"]["verified"] is True
                        and r["correctness"]["ok"] is True
                        and r["isolated"] is True
                        for r in rows
                    )
                    if (
                        len(sources) == job.sources
                        and None not in sources
                        and set(coords) == expected
                        and len(set(coords)) == len(coords)
                        and verified
                    ):
                        status = "complete"
                    else:
                        status, reason = (
                            "partial",
                            "exit 0 without all verified source/round records",
                        )
        counts[status] += 1
        if status == "complete":
            usable.extend(rows)
        else:
            excluded_times += sum(r["status"] == "ok" for r in rows)
            errors = [r for r in rows if r["status"] != "ok"]
            usable.extend(errors)
            # A partial graceful budget stop must be visible in status tables too. Its
            # successful prefix is retained raw but excluded from fair timing distributions.
            if status in ("failed", "partial") and not errors:
                marker = re.search(
                    r"--timeout-sec .+ reached; wrote \d+ of \d+ planned record",
                    logs.get(index, ""),
                )
                failure_status = (
                    "timeout" if code == 124 or marker else "memory_limit" if code == 5 else "error"
                )
                if marker:
                    reason += "; " + marker.group(0)
                env = rows[0] if rows else (environments or {}).get(job.build)
                if env is None:
                    raise ValueError("failure provenance needs captured build/VM environment")
                usable.append(_failure(job, env, run_id, failure_status, "inventory: " + reason))
        outcomes.append(
            {
                "index": index,
                "job": job._asdict(),
                "status": status,
                "exit_code": code,
                "reason": reason or None,
                "records": len(rows),
                "observed_n": _actual_n(job)
                if any(r["source"] is not None for r in rows)
                else None,
            }
        )
    return {
        "source_sha": source_sha,
        "run_id": run_id,
        "counts": counts,
        "all_attempted": counts["finished"] == counts["planned"] and bool(jobs),
        "all_complete": counts["complete"] == counts["planned"] and bool(jobs),
        "excluded_timing_records": excluded_times,
        "outcomes": outcomes,
    }, usable


def _jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    receipt = sub.add_parser("receipt")
    receipt.add_argument("--plan", type=Path, required=True)
    receipt.add_argument("--out", type=Path, required=True)
    receipt.add_argument("--index", type=int, required=True)
    receipt.add_argument("--phase", choices=("started", "finished"), required=True)
    receipt.add_argument("--exit-code", type=int)
    for p in (receipt,):
        p.add_argument("--source", required=True)
        p.add_argument("--run-id", required=True)
    audit = sub.add_parser("audit")
    for name in ("plan", "raw", "receipts", "logs", "out", "usable-out"):
        audit.add_argument("--" + name, type=Path, required=True)
    audit.add_argument("--source", required=True)
    audit.add_argument("--run-id", required=True)
    audit.add_argument("--profile", choices=tuple(plan.PROFILES), default="standard")
    audit.add_argument("--curve", required=True)
    audit.add_argument("--order-seed", type=int, default=12345)
    args = parser.parse_args(argv)
    try:
        saved = read_plan(args.plan)
        if args.command == "receipt":
            if not 1 <= args.index <= len(saved) or (
                args.phase == "finished" and args.exit_code is None
            ):
                raise ValueError("invalid receipt position or missing exit code")
            if args.phase == "started" and args.exit_code is not None:
                raise ValueError("a start receipt has no process exit code")
            item = {
                "index": args.index,
                "phase": args.phase,
                "exit_code": args.exit_code,
                "job_hash": job_hash(saved[args.index - 1]),
                "source_sha": args.source,
                "run_id": args.run_id,
                "timestamp": datetime.now(UTC).isoformat(),
            }
            args.out.parent.mkdir(parents=True, exist_ok=True)
            with args.out.open("a", encoding="utf-8") as stream:
                stream.write(json.dumps(item) + "\n")
            return 0
        selection = {"order_seed": args.order_seed, "curve": args.curve}
        expected = plan.build_jobs(args.profile, **selection)
        verify_plan(expected, saved)
        records, errors = schema.load_jsonl(args.raw) if args.raw.is_file() else ([], [])
        if errors:
            raise ValueError("; ".join(errors))
        if any(r["order_seed"] != args.order_seed for r in records):
            raise ValueError("recorded job ordering differs from the saved plan")
        environments = {
            preset: json.loads(
                (args.raw.parent / f"{args.run_id}.{preset}.env.json").read_text(encoding="utf-8")
            )
            for preset in plan.BUILDS
        }
        report, usable = audit_jobs(
            saved,
            records,
            _jsonl(args.receipts) if args.receipts.is_file() else [],
            {
                i: (args.logs / f"{i}.log").read_text(encoding="utf-8", errors="replace")
                for i in range(1, len(saved) + 1)
                if (args.logs / f"{i}.log").is_file()
            },
            source_sha=args.source,
            run_id=args.run_id,
            environments=environments,
        )
        report["excluded"] = [
            {"job": j._asdict(), "reason": reason}
            for j, reason in plan.excluded_jobs(args.profile, **selection)
        ]
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        args.usable_out.parent.mkdir(parents=True, exist_ok=True)
        args.usable_out.write_text("".join(json.dumps(r) + "\n" for r in usable), encoding="utf-8")
        print(json.dumps(report["counts"]))
        return 0 if report["all_attempted"] else 1
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(f"invalid or incomplete benchmark inventory: {error}")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
