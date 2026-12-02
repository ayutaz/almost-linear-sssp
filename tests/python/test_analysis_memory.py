"""TDD RED tests for bounded-memory benchmark analysis.

All records in this module are synthetic fixtures.  These tests intentionally describe the
streaming/compaction contract before its implementation is added.
"""

from __future__ import annotations

import copy
import gc
import json
import weakref
from pathlib import Path

import analyze_results
import pandas as pd
import pytest
import scaling_fit
from bench import analysis, schema
from bench_fixtures import synthetic_diag_record, synthetic_record, write_jsonl


def _fallback(n: int) -> dict:
    records = [
        {"reason": "outer", "vertices": n // 4, "edges": n // 2},
        {"reason": "outer", "vertices": n // 8, "edges": n // 4},
        {"reason": "local", "vertices": n // 16, "edges": n // 8},
        {"reason": "local", "vertices": n // 32, "edges": n // 16},
    ]
    return {
        "count": len(records),
        "records": records,
        "vertices": sum(r["vertices"] for r in records),
        "edges": sum(r["edges"] for r in records),
    }


def _diag(n: int, *, counters: dict | None = None, fallback: dict | None = None):
    return synthetic_diag_record(
        algorithm="paper-faithful",
        mode="paper-faithful",
        n=n,
        m=2 * n,
        reachable=n,
        fallback=_fallback(n) if fallback is None else fallback,
        counters={} if counters is None else counters,
    )


def _timeout():
    return synthetic_record(
        algorithm="paper-faithful",
        mode="paper-faithful",
        status="timeout",
        error="synthetic timeout",
        m=None,
        source=None,
        reachable=None,
        trial=None,
        times_ns={k: None for k in schema.TIME_KEYS},
        peak_rss_bytes=None,
        rss_after_graph_bytes=None,
        correctness={"verified": False, "ok": None, "method": None},
    )


def test_iter_jsonl_is_lazy_and_yields_validation_result_per_line(monkeypatch):
    first = synthetic_record()
    second = synthetic_record(n=1001, m=2002, reachable=1001)
    lines = iter([json.dumps(first), json.dumps(second)])

    class GateFile:
        def __init__(self):
            self.reads = 0

        def __enter__(self):
            return self

        def __exit__(self, *_):
            return False

        def __iter__(self):
            return self

        def __next__(self):
            self.reads += 1
            return next(lines) + "\n"

    gate = GateFile()
    monkeypatch.setattr(schema.Path, "open", lambda *args, **kwargs: gate)
    stream = schema.iter_jsonl(Path("synthetic.jsonl"))
    assert next(stream) == (first, [])
    assert gate.reads == 1
    assert next(stream) == (second, [])
    assert gate.reads == 2
    with pytest.raises(StopIteration):
        next(stream)


def test_iter_jsonl_reports_invalid_line_without_discarding_valid_lines(tmp_path):
    path = tmp_path / "records.jsonl"
    path.write_text(
        json.dumps(synthetic_record())
        + "\n"
        + "{bad json}\n"
        + json.dumps(synthetic_record(n=1001, m=2002, reachable=1001))
        + "\n",
        encoding="utf-8",
    )
    stream = schema.iter_jsonl(path)
    valid, errors = next(stream)
    assert valid is not None and errors == []
    invalid, errors = next(stream)
    assert invalid is None and errors and "invalid JSON" in errors[0]
    valid, errors = next(stream)
    assert valid is not None and errors == []
    records, load_errors = schema.load_jsonl(path)
    assert records == [synthetic_record(), synthetic_record(n=1001, m=2002, reachable=1001)]
    assert len(load_errors) == 1 and "invalid JSON" in load_errors[0]


def test_compact_record_reduces_fallback_by_reason_without_mutating_raw():
    raw = _diag(1024, counters={"contract_retained_vertices": 512, "contract_retained_edges": 900})
    before = copy.deepcopy(raw)
    compact = analysis.compact_record(raw)

    assert raw == before
    assert compact is not raw
    assert compact["status"] == raw["status"]
    assert compact["warmup"] == raw["warmup"]
    assert compact["times_ns"] == raw["times_ns"]
    assert compact["counters"] == raw["counters"]
    assert compact["fallback"]["count"] == raw["fallback"]["count"]
    assert compact["fallback"]["vertices"] == raw["fallback"]["vertices"]
    assert compact["fallback"]["edges"] == raw["fallback"]["edges"]
    by_reason = {r["reason"]: r for r in compact["fallback"]["records"]}
    assert by_reason == {
        "outer": {"reason": "outer", "vertices": 384, "edges": 768, "_analysis_count": 2},
        "local": {"reason": "local", "vertices": 96, "edges": 192, "_analysis_count": 2},
    }
    assert len(compact["fallback"]["records"]) <= raw["fallback"]["count"]


@pytest.mark.parametrize("fallback", [None, {"count": 0, "records": [], "vertices": 0, "edges": 0}])
def test_compact_record_preserves_empty_and_none_fallbacks(fallback):
    raw = _diag(1024, fallback=fallback)
    if fallback is None:
        raw = synthetic_record(diagnostics_enabled=True, ops={}, counters={}, fallback=None)
    compact = analysis.compact_record(raw)
    assert compact["fallback"] == fallback


def test_compact_record_preserves_warmup_and_failed_record_metadata():
    for raw in (synthetic_record(warmup=True), _timeout()):
        compact = analysis.compact_record(raw)
        assert compact["status"] == raw["status"]
        assert compact["warmup"] == raw["warmup"]
        assert compact["times_ns"] == raw["times_ns"]
        assert compact["correctness"] == raw["correctness"]


def test_common_loader_and_public_loaders_return_compacted_records(tmp_path):
    raw = _diag(1024)
    path = write_jsonl(tmp_path / "one.jsonl", [raw])
    expected, errors = analysis.load_records(tmp_path)
    assert errors == []
    assert expected[0]["fallback"]["records"][0]["_analysis_count"] == 2
    assert analyze_results.load_records(tmp_path) == (expected, errors)
    assert scaling_fit.load_records(tmp_path) == (expected, errors)
    assert path.exists()


def _summary_dataset():
    sizes = (1024, 4096, 16384, 131072)
    records = []
    for algorithm, mode, multiplier in (
        ("dijkstra-binary", "baseline", 10),
        ("paper-faithful", "paper-faithful", 7),
    ):
        for n in sizes:
            records.append(
                synthetic_record(
                    algorithm=algorithm,
                    mode=mode,
                    n=n,
                    m=2 * n,
                    reachable=n,
                    times_ns={
                        "graph_gen": 1000,
                        "preprocess": None,
                        "sssp": multiplier * n,
                        "tree": None,
                        "end_to_end": multiplier * n,
                        "verify": 10,
                    },
                )
            )
            records.append(
                _diag(
                    n,
                    counters={
                        "contract_retained_vertices": n // 2,
                        "contract_retained_edges": n,
                    },
                )
            )
    return records


def test_compaction_preserves_all_summary_tables_and_scaling_fit_rows():
    raw = _summary_dataset()
    compact = [analysis.compact_record(r) for r in raw]
    raw_frame = analyze_results.to_frame(raw)
    compact_frame = analyze_results.to_frame(compact)
    table_calls = (
        lambda df: analyze_results.timing_summary(df),
        lambda df: analyze_results.speedup_table(df, 20, 20261127),
        analyze_results.memory_table,
        analyze_results.status_table,
        analyze_results.fallback_table,
        analyze_results.ops_table,
    )
    for make_table in table_calls:
        pd.testing.assert_frame_equal(
            make_table(raw_frame), make_table(compact_frame), check_dtype=False, check_like=True
        )
    raw_fit, _ = scaling_fit.fit_all(raw, resamples=20, seed=20261127)
    compact_fit, _ = scaling_fit.fit_all(compact, resamples=20, seed=20261127)
    pd.testing.assert_frame_equal(raw_fit, compact_fit, check_dtype=False, check_like=True)


def test_fallback_table_counts_compacted_reason_multiplicity_and_denominator_gaps():
    records = [
        _diag(
            1024,
            counters={"contract_retained_vertices": 512, "contract_retained_edges": 1024},
        ),
        _diag(2048, counters={}),
        _diag(
            4096,
            counters={"contract_retained_vertices": 0, "contract_retained_edges": 0},
        ),
    ]
    raw = analyze_results.fallback_table(analyze_results.to_frame(records)).sort_values("reason")
    compact = analyze_results.fallback_table(
        analyze_results.to_frame([analysis.compact_record(r) for r in records])
    ).sort_values("reason")
    pd.testing.assert_frame_equal(
        raw.reset_index(drop=True), compact.reset_index(drop=True), check_dtype=False
    )
    assert set(compact["fallback_count_mean"]) == {2.0}
    assert set(compact["reasons"]) == {"local x2", "outer x2"}


def test_fallback_cache_is_per_fit_ordered_identity_subset_and_holds_records(monkeypatch):
    class Record(dict):
        pass

    a = Record(_diag(1024))
    b = Record(_diag(2048))
    cache = scaling_fit.FallbackCache()
    calls = {"details": 0, "shares": 0}
    original_details = scaling_fit._fallback_details
    original_shares = scaling_fit._shares

    def counted_details(records):
        calls["details"] += 1
        return original_details(records)

    def counted_shares(records):
        calls["shares"] += 1
        return original_shares(records)

    monkeypatch.setattr(scaling_fit, "_fallback_details", counted_details)
    monkeypatch.setattr(scaling_fit, "_shares", counted_shares)
    scaling_fit.fallback_for(
        "paper-faithful", [1024, 2048], [a, b], [], used_is_diag=True, cache=cache
    )
    scaling_fit.fallback_for(
        "paper-faithful", [1024, 2048], [a, b], [], used_is_diag=True, cache=cache
    )
    assert calls == {"details": 1, "shares": 1}
    scaling_fit.fallback_for(
        "paper-faithful", [1024, 2048], [b, a], [], used_is_diag=True, cache=cache
    )
    scaling_fit.fallback_for("paper-faithful", [1024], [a], [], used_is_diag=True, cache=cache)
    assert calls == {"details": 3, "shares": 3}

    ref = weakref.ref(a)
    del a
    gc.collect()
    assert ref() is not None


def test_fit_all_uses_one_fallback_cache_for_repeated_quantities(monkeypatch):
    records = [_diag(n) for n in (1024, 4096, 16384, 131072)]
    calls = {"details": 0, "shares": 0}
    original_details = scaling_fit._fallback_details
    original_shares = scaling_fit._shares

    def counted_details(items):
        calls["details"] += 1
        return original_details(items)

    def counted_shares(items):
        calls["shares"] += 1
        return original_shares(items)

    monkeypatch.setattr(scaling_fit, "_fallback_details", counted_details)
    monkeypatch.setattr(scaling_fit, "_shares", counted_shares)
    scaling_fit.fit_all(records, resamples=1, seed=20261127)
    # The two always-generated timing quantities first cache the empty release subset and the
    # complete diagnostic subset; every repeated counter quantity then reuses the latter.
    assert calls == {"details": 2, "shares": 1}
