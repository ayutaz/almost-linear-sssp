#!/usr/bin/env python3
"""Validate LCOV, report unique src/paper lines, and enforce an exact coverage threshold."""

from __future__ import annotations

import argparse
import json
from decimal import Decimal
from pathlib import Path


def _source_name(value: str) -> str | None:
    value = value.replace("\\", "/")
    marker = "src/paper/"
    if not (value.startswith(marker) or "/" + marker in value):
        return None
    suffix = value[value.index(marker) :]
    if ".." in suffix.split("/"):
        raise ValueError("source path escapes src/paper")
    return suffix


def _parse(text: str) -> dict[str, dict[int, bool]]:
    """Union hits by source and line; LF/LH must agree with every complete record's DA data."""
    files: dict[str, dict[int, bool]] = {}
    current: str | None = None
    data: dict[int, bool] = {}
    totals: dict[str, int] = {}
    for number, line in enumerate(text.splitlines(), 1):
        if line.startswith("SF:"):
            if current is not None:
                raise ValueError(f"nested source record at LCOV line {number}")
            current, data, totals = line[3:], {}, {}
        elif line.startswith("DA:"):
            if current is None:
                raise ValueError("DA outside source record")
            values = line[3:].split(",")
            source_line, hits = int(values[0]), int(values[1])
            if source_line <= 0 or hits < 0 or source_line in data:
                raise ValueError("invalid or duplicate DA line")
            data[source_line] = hits > 0
        elif line.startswith(("LF:", "LH:")):
            key, value = line.split(":", 1)
            if current is None or key in totals or int(value) < 0:
                raise ValueError("invalid LF/LH")
            totals[key] = int(value)
        elif line == "end_of_record":
            if current is None or totals != {"LF": len(data), "LH": sum(data.values())}:
                raise ValueError("missing or inconsistent LF/LH/DA")
            name = _source_name(current)
            if name is not None:
                dest = files.setdefault(name, {})
                for source_line, hit in data.items():
                    dest[source_line] = dest.get(source_line, False) or hit
            current = None
    if current is not None:
        raise ValueError("truncated LCOV source record")
    if not files or not any(files.values()):
        raise ValueError("no executable src/paper lines in report")
    return files


def summarize(text: str, root: Path, *, universe_text: str | None = None) -> dict:
    files = _parse(text)
    unprofiled = {}
    if universe_text is not None:
        universe = _parse(universe_text)
        if any(hit for lines in universe.values() for hit in lines.values()):
            raise ValueError("mapping-only universe must contain no hits")
        for name, lines in files.items():
            if name not in universe or not lines.keys() <= universe[name].keys():
                raise ValueError(f"observed line missing from mapping-only universe: {name}")
        for name, lines in universe.items():
            missing = sorted(lines.keys() - files.get(name, {}).keys())
            if missing:
                unprofiled[name] = missing
            lines.update(files.get(name, {}))
        files = universe
    required = {p.relative_to(root).as_posix() for p in (root / "src/paper").rglob("*.cpp")}
    if not required:
        raise ValueError("no src/paper translation units found for inventory check")
    missing = sorted(required - files.keys())
    if missing:
        raise ValueError("missing translation units: " + ", ".join(missing))
    rows = [
        {
            "file": name,
            "lines": len(lines),
            "hit": sum(lines.values()),
            "missed_lines": sorted(n for n, hit in lines.items() if not hit),
        }
        for name, lines in sorted(files.items())
    ]
    lines, hit = sum(r["lines"] for r in rows), sum(r["hit"] for r in rows)
    return {
        "lines": lines,
        "hit": hit,
        "percent": 100 * hit / lines,
        "files": rows,
        "unprofiled_lines": unprofiled,
        "mapping_universe_checked": universe_text is not None,
    }


def meets_threshold(report: dict, minimum: str) -> bool:
    target = Decimal(minimum)
    if not target.is_finite() or not 0 <= target <= 100:
        raise ValueError("coverage threshold must be between 0 and 100")
    return report["lines"] > 0 and report["hit"] * 100 >= target * report["lines"]


def markdown(report: dict, minimum: str) -> str:
    rows = [
        "# Line coverage of src/paper",
        "",
        "Unique executable lines; duplicate source records are unioned. "
        "Tests include Mode B callers.",
        "",
        "| File | Lines | Hit | Missed | Coverage |",
        "|---|---:|---:|---:|---:|",
    ]
    for row in report["files"]:
        n, hit = row["lines"], row["hit"]
        pct = f"{100 * hit / n:.2f}%" if n else "n/a (no executable lines)"
        rows.append(f"| `{row['file']}` | {n} | {hit} | {n - hit} | {pct} |")
    rows.append(
        f"| **total** | **{report['lines']}** | **{report['hit']}** | "
        f"**{report['lines'] - report['hit']}** | **{report['percent']:.2f}%** |"
    )
    rows += [
        "",
        f"Required: at least {minimum}%, checked before rounding. Missed line IDs are in JSON.",
        (
            "Mapping-only lines absent from the measured profile are retained as uncovered: "
            f"{sum(map(len, report.get('unprofiled_lines', {}).values()))}."
            if report.get("mapping_universe_checked")
            else "Mapping-only universe not supplied: denominator completeness is not established."
        ),
    ]
    return "\n".join(rows) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lcov", type=Path)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--markdown", type=Path, required=True)
    parser.add_argument("--minimum", default="90")
    parser.add_argument("--universe", type=Path, help="normalized mapping-only empty-profile LCOV")
    args = parser.parse_args(argv)
    try:
        report = summarize(
            args.lcov.read_text(encoding="utf-8"),
            args.root,
            universe_text=args.universe.read_text(encoding="utf-8") if args.universe else None,
        )
        passed = meets_threshold(report, args.minimum)
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.markdown.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        rendered = markdown(report, args.minimum)
        args.markdown.write_text(rendered, encoding="utf-8")
        print(rendered)
        return 0 if passed else 1
    except (OSError, ValueError, IndexError) as error:
        print(f"invalid coverage report: {error}")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
