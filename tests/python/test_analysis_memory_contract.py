"""Independent contracts for the bounded-memory benchmark analysis path.

The fixtures in this file are synthetic.  The expected values below are calculated from the
record contract (occurrence counts, input sizes, and contracted denominators), rather than
from an implementation's intermediate data structures.
"""

from __future__ import annotations

import copy
import json

import analyze_results
import pandas as pd
import pytest
from bench import schema
from bench.analysis import compact_record
from bench_fixtures import synthetic_diag_record, write_jsonl


def _record(
    fallback_records: list[dict[str, int | str]],
    *,
    contracted_vertices: int | None = None,
    contracted_edges: int | None = None,
    **overrides,
) -> dict:
    """Build one diagnostics record with independently computed fallback totals."""
    fallback = {
        "count": len(fallback_records),
        "records": copy.deepcopy(fallback_records),
        "vertices": sum(r["vertices"] for r in fallback_records),
        "edges": sum(r["edges"] for r in fallback_records),
    }
    counters = {}
    if contracted_vertices is not None:
        counters["contract_retained_vertices"] = contracted_vertices
    if contracted_edges is not None:
        counters["contract_retained_edges"] = contracted_edges
    return synthetic_diag_record(
        algorithm="paper-faithful",
        mode="paper-faithful",
        n=100,
        m=200,
        reachable=100,
        counters=counters,
        fallback=fallback,
        **overrides,
    )


def _compact(records: list[dict]) -> list[dict]:
    return [compact_record(record) for record in records]


def test_iter_jsonl_validates_and_preserves_each_original_record(tmp_path):
    """The streaming reader yields each JSON object; compaction is a separate operation."""
    records = [
        _record(
            [
                {"reason": "R1", "vertices": 20, "edges": 40},
                {"reason": "R1", "vertices": 30, "edges": 60},
            ],
            contracted_vertices=50,
            contracted_edges=80,
        ),
        _record(
            [{"reason": "R1", "vertices": 100, "edges": 200}],
            contracted_edges=0,
        ),
    ]
    path = write_jsonl(tmp_path / "synthetic.jsonl", records)

    items = list(schema.iter_jsonl(path))

    parsed = [record for record, errors in items]
    assert parsed == records
    assert all(errors == [] for _, errors in items)
    assert all(schema.validate_record(record) == [] for record in parsed)


def test_iter_jsonl_reports_invalid_line_without_discarding_valid_lines(tmp_path):
    valid = _record([{"reason": "R1", "vertices": 2, "edges": 3}])
    invalid = copy.deepcopy(valid)
    invalid["n"] = 0
    path = write_jsonl(tmp_path / "mixed.jsonl", [valid, invalid])

    items = list(schema.iter_jsonl(path))

    assert items[0] == (valid, [])
    assert items[1][0] is None
    assert items[1][1]
    assert any("n" in error for error in items[1][1])


def test_compact_record_is_lossless_by_reason_and_does_not_mutate_input():
    records = [
        _record(
            [
                {"reason": "R1", "vertices": 20, "edges": 40},
                {"reason": "R1", "vertices": 30, "edges": 60},
                {"reason": "R2", "vertices": 70, "edges": 10},
            ],
            contracted_vertices=50,
            contracted_edges=80,
            run_id="SYNTHETIC-TEST-DATA-A",
        ),
        _record(
            [{"reason": "R1", "vertices": 100, "edges": 200}],
            contracted_edges=0,
            run_id="SYNTHETIC-TEST-DATA-B",
        ),
    ]
    before = copy.deepcopy(records)

    compacted = _compact(records)

    assert records == before
    assert [record["fallback"]["count"] for record in compacted] == [3, 1]
    assert [record["fallback"]["vertices"] for record in compacted] == [120, 100]
    assert [record["fallback"]["edges"] for record in compacted] == [110, 200]
    grouped = {
        record["run_id"]: {entry["reason"]: entry for entry in record["fallback"]["records"]}
        for record in compacted
    }
    first = grouped[compacted[0]["run_id"]]
    assert first["R1"] == {"reason": "R1", "vertices": 50, "edges": 100, "_analysis_count": 2}
    assert first["R2"] == {"reason": "R2", "vertices": 70, "edges": 10, "_analysis_count": 1}
    second = grouped[compacted[1]["run_id"]]
    assert second["R1"] == {
        "reason": "R1",
        "vertices": 100,
        "edges": 200,
        "_analysis_count": 1,
    }


def test_fallback_table_uses_multiplicity_occurrence_and_positive_denominators():
    """Per-reason means use compact multiplicity while ratios use their stated denominators."""
    records = [
        _record(
            [
                {"reason": "R1", "vertices": 20, "edges": 40},
                {"reason": "R1", "vertices": 30, "edges": 60},
                {"reason": "R2", "vertices": 70, "edges": 10},
            ],
            contracted_vertices=50,
            contracted_edges=80,
        ),
        _record(
            [{"reason": "R1", "vertices": 100, "edges": 200}],
            contracted_edges=0,
        ),
    ]
    table = analyze_results.fallback_table(analyze_results.to_frame(_compact(records))).set_index(
        "reason"
    )

    r1 = table.loc["R1"]
    assert r1["samples"] == 2
    assert r1["fallback_rate"] == 1
    assert r1["reason_rate"] == 1
    assert r1["fallback_count_mean"] == pytest.approx(1.5)
    assert r1["fallback_vertex_share"] == pytest.approx(0.75)
    assert r1["fallback_edge_share"] == pytest.approx(0.75)
    assert r1["fallback_vertex_share_contracted"] == pytest.approx(1)
    assert r1["fallback_edge_share_contracted"] == pytest.approx(1.25)
    assert r1["contracted_vertex_samples"] == 1
    assert r1["contracted_edge_samples"] == 1
    assert "R1 x3" in r1["reasons"]

    r2 = table.loc["R2"]
    assert r2["samples"] == 2
    assert r2["fallback_rate"] == 1
    assert r2["reason_rate"] == pytest.approx(0.5)
    assert r2["fallback_count_mean"] == pytest.approx(0.5)
    assert r2["fallback_vertex_share"] == pytest.approx(0.35)
    assert r2["fallback_edge_share"] == pytest.approx(0.025)
    assert r2["fallback_vertex_share_contracted"] == pytest.approx(1.4)
    assert r2["fallback_edge_share_contracted"] == pytest.approx(0.125)
    assert r2["contracted_vertex_samples"] == 1
    assert r2["contracted_edge_samples"] == 1
    assert "R2 x1" in r2["reasons"]
    assert r1["contracted_vertices_mean"] == pytest.approx(50)
    # Means include a measured zero; only ratio denominators require strict positivity.
    assert r1["contracted_edges_mean"] == pytest.approx(40)

    unknown = _record(
        [{"reason": "R1", "vertices": 3, "edges": 4}],
        contracted_edges=0,
        run_id="SYNTHETIC-TEST-DATA-UNKNOWN",
    )
    unknown_row = analyze_results.fallback_table(
        analyze_results.to_frame(_compact([unknown]))
    ).iloc[0]
    assert pd.isna(unknown_row["fallback_vertex_share_contracted"])
    assert pd.isna(unknown_row["fallback_edge_share_contracted"])
    assert unknown_row["contracted_vertex_samples"] == 0
    assert unknown_row["contracted_edge_samples"] == 0


def test_fallback_table_excludes_warmup_and_failed_records_without_clipping_or_dedup():
    warmup = _record(
        [{"reason": "R1", "vertices": 10, "edges": 20}],
        contracted_vertices=10,
        contracted_edges=20,
        warmup=True,
    )
    failed = synthetic_diag_record(
        algorithm="paper-faithful",
        mode="paper-faithful",
        status="timeout",
        error="synthetic timeout",
        m=None,
        source=None,
        reachable=None,
        trial=None,
        times_ns=dict.fromkeys(("graph_gen", "preprocess", "sssp", "tree", "end_to_end", "verify")),
        peak_rss_bytes=None,
        rss_after_graph_bytes=None,
        correctness={"verified": False, "ok": None, "method": None},
        fallback=None,
    )
    measured = _record(
        [
            {"reason": "R1", "vertices": 10**30, "edges": 10**30 + 1},
            {"reason": "R1", "vertices": 10**30 + 2, "edges": 10**30 + 3},
            {"reason": "R1", "vertices": 10**30 + 4, "edges": 10**30 + 5},
        ],
        contracted_vertices=10**30 + 6,
        contracted_edges=10**30 + 7,
    )
    before = copy.deepcopy(measured)

    compacted = _compact([warmup, failed, measured])
    table = analyze_results.fallback_table(analyze_results.to_frame(compacted)).set_index("reason")
    row = table.loc["R1"]

    assert measured == before
    assert row["samples"] == 1
    assert row["reason_rate"] == 1
    assert row["fallback_count_mean"] == 3
    assert compacted[2]["fallback"]["records"] == [
        {
            "reason": "R1",
            "vertices": 3 * 10**30 + 6,
            "edges": 3 * 10**30 + 9,
            "_analysis_count": 3,
        }
    ]


def test_compaction_keeps_original_json_values_serializable(tmp_path):
    """Private analysis metadata is internal; raw JSONL remains the unmodified public schema."""
    record = _record([{"reason": "R1", "vertices": 20, "edges": 40}])
    original = json.loads(json.dumps(record))
    compact_record(record)
    assert record == original
    assert schema.validate_record(record) == []
