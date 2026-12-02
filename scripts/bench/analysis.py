"""Shared streaming and memory-bounded preparation for benchmark analysis."""

from __future__ import annotations

import copy
from collections import OrderedDict
from pathlib import Path
from typing import Any

from bench import schema


def compact_record(record: dict[str, Any]) -> dict[str, Any]:
    """Copy a validated record while compacting repeated fallback records by reason.

    The raw record remains untouched.  Top-level fallback totals retain their original
    values; only the analysis copy's per-region list is reduced.  ``_analysis_count`` is
    private analysis metadata recording how many raw regions contributed to each row.
    """
    compact = copy.deepcopy(record)
    fallback = compact.get("fallback")
    if not fallback or not fallback.get("records"):
        return compact

    grouped: OrderedDict[str, dict[str, Any]] = OrderedDict()
    for item in fallback["records"]:
        reason = item["reason"]
        row = grouped.get(reason)
        if row is None:
            row = {
                "reason": reason,
                "vertices": 0,
                "edges": 0,
                "_analysis_count": 0,
            }
            grouped[reason] = row
        row["vertices"] += item["vertices"]
        row["edges"] += item["edges"]
        row["_analysis_count"] += 1
    fallback["records"] = list(grouped.values())
    return compact


def load_records(raw_dir: Path) -> tuple[list[dict[str, Any]], list[str]]:
    """Stream, validate, and compact every JSONL file in a raw-results directory."""
    records: list[dict[str, Any]] = []
    errors: list[str] = []
    for path in sorted(raw_dir.glob("*.jsonl")) if raw_dir.is_dir() else []:
        for record, line_errors in schema.iter_jsonl(path):
            errors.extend(line_errors)
            if record is not None:
                records.append(compact_record(record))
    return records, errors
