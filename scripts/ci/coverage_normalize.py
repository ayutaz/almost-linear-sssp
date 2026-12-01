#!/usr/bin/env python3
"""Cross-check LLVM LCOV against its HTML, then emit unique-line LF/LH totals.

LLVM 22 renders DA with LineCoverageIterator but LF/LH from FileCoverageSummary.
Those totals can differ for template instantiations and expansions. Preserve the raw
export: normalization requires both the original index totals and every primary HTML
line to agree. Nested expansion/instantiation tables are not primary source lines.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from html.parser import HTMLParser
from pathlib import Path

# Audited explicit-instantiation-only files. LF-normalized SHA256 pins the reviewed
# bodies; their actual executable template lines MUST exist in the paired header.
# Adding a statement invalidates the exemption rather than silently excluding it.
INLINE_ONLY_UNITS = {
    "src/paper/model/length.cpp": (
        "6e6f970f3ca8dfd200d59a7b5f2978e803131a0cf64780ce6211d99bdcff5f7f",
        "src/paper/model/length.hpp",
    ),
    "src/paper/model/random.cpp": (
        "153eb52f81caedc3e757cf039d730769aad036f3e98391c087f9a414ef932bb1",
        "src/paper/model/random.hpp",
    ),
    "src/paper/primitives/dijkstra.cpp": (
        "8d0f13d9305b67a3c4968d126278eae959d590b1923e80c235cfb186c6258b01",
        "src/paper/primitives/dijkstra.hpp",
    ),
    "src/paper/primitives/split_findmin.cpp": (
        "7c19e3c85bd429a7f3a2fe1b2c37f7ebebd400ac27c3dba1b71c43653059be80",
        "src/paper/primitives/split_findmin.hpp",
    ),
}


class Index(HTMLParser):
    def __init__(self):
        super().__init__()
        self.rows: dict[str, tuple[str, int, int]] = {}
        self.cells: list[str] = []
        self.cell: list[str] | None = None
        self.href: str | None = None
        self.no_functions = False

    def handle_starttag(self, tag, attrs):
        if tag == "tr":
            self.cells, self.href = [], None
        elif tag == "td":
            self.cell = []
        elif tag == "a" and self.cell is not None:
            self.href = dict(attrs).get("href")

    def handle_data(self, data):
        if self.cell is not None:
            self.cell.append(data)
        elif data.strip().startswith("Files which contain no functions."):
            self.no_functions = True

    def handle_endtag(self, tag):
        if tag == "td" and self.cell is not None:
            self.cells.append("".join(self.cell).strip())
            self.cell = None
        elif tag == "tr" and self.href is not None:
            empty = len(self.cells) == 1 and self.no_functions
            if len(self.cells) != 5 and not empty:
                raise ValueError(
                    f"unexpected LLVM index columns ({len(self.cells)}): {self.cells[:1]}"
                )
            name = self.cells[0]
            match = re.search(r"\((\d+)/(\d+)\)$", "(0/0)" if empty else self.cells[2])
            if name in self.rows or not match:
                raise ValueError("duplicate file or invalid LLVM index line summary")
            hit, total = map(int, match.groups())
            if not 0 <= hit <= total:
                raise ValueError("invalid LLVM index line totals")
            self.rows[name] = self.href, total, hit


class PrimaryLines(HTMLParser):
    def __init__(self):
        super().__init__()
        self.depth = 0
        self.line: int | None = None
        self.style: str | None = None
        self.number_cell = False
        self.lines: dict[int, bool | None] = {}

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "table":
            self.depth += 1
        if self.depth != 1:
            return
        if tag == "tr":
            self.line, self.style = None, None
        elif tag == "td":
            style = attrs.get("class")
            self.number_cell = style == "line-number"
            if style in {"covered-line", "uncovered-line", "skipped-line"}:
                if self.style is not None:
                    raise ValueError("duplicate primary line count")
                self.style = style
        elif tag == "a" and self.number_cell:
            match = re.fullmatch(r"L([1-9]\d*)", attrs.get("name", ""))
            if match:
                self.line = int(match[1])

    def handle_endtag(self, tag):
        if self.depth == 1:
            if tag == "td":
                self.number_cell = False
            elif tag == "tr" and self.line is not None:
                if self.style is None or self.line in self.lines:
                    raise ValueError("missing count or duplicate primary source line")
                self.lines[self.line] = {
                    "covered-line": True,
                    "uncovered-line": False,
                    "skipped-line": None,
                }[self.style]
        if tag == "table":
            self.depth -= 1
            if self.depth < 0:
                raise ValueError("invalid HTML table nesting")


def _html_lines(html: Path, href: str, source: Path) -> dict[int, bool]:
    path = (html / href).resolve()
    if not path.is_relative_to(html.resolve()):
        raise ValueError("HTML link escapes the report")
    parser = PrimaryLines()
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as error:
        raise ValueError(f"missing primary HTML source: {source.name}") from error
    parser.feed(text)
    parser.close()
    expected = set(range(1, len(source.read_text(encoding="utf-8").splitlines()) + 1))
    if parser.depth != 0 or set(parser.lines) != expected:
        raise ValueError(f"incomplete primary HTML source rows: {source.name}")
    return {line: hit for line, hit in parser.lines.items() if hit is not None}


def normalize(text: str, html: Path, root: Path) -> tuple[str, dict]:
    index = Index()
    index.feed((html / "index.html").read_text(encoding="utf-8"))
    index.close()
    result: list[str] = []
    adjustments: list[dict] = []
    mapped: dict[str, dict[int, bool]] = {}
    block: list[str] | None = None
    for row in text.splitlines():
        if row.startswith("SF:"):
            if block is not None:
                raise ValueError("nested LCOV source record")
            block = [row]
            continue
        if block is None:
            if row.strip() and not row.startswith("TN:"):
                raise ValueError("LCOV data outside a source record")
            continue
        block.append(row)
        if row != "end_of_record":
            continue
        sf = block[0][3:].replace("\\", "/")
        names = [name for name in index.rows if sf == name or sf.endswith("/" + name)]
        if len(names) != 1:
            raise ValueError("missing or ambiguous LLVM index source")
        name = names[0]
        if name in mapped or Path(name).is_absolute() or ".." in Path(name).parts:
            raise ValueError("duplicate or invalid LLVM source path")
        da: dict[int, bool] = {}
        totals: dict[str, int] = {}
        for entry in block[1:-1]:
            if entry.startswith("DA:"):
                values = entry[3:].split(",")
                if len(values) not in {2, 3}:
                    raise ValueError("invalid DA fields")
                line, count = map(int, values[:2])
                if line <= 0 or count < 0 or line in da:
                    raise ValueError("invalid or duplicate DA line")
                da[line] = count > 0
            elif entry.startswith(("LF:", "LH:")):
                key, value = entry.split(":", 1)
                if key in totals or int(value) < 0:
                    raise ValueError("invalid aggregate LF/LH")
                totals[key] = int(value)
        href, llvm_lines, llvm_hit = index.rows[name]
        if totals != {"LF": llvm_lines, "LH": llvm_hit}:
            raise ValueError("LCOV aggregates disagree with LLVM HTML index")
        if da != _html_lines(html, href, root / name):
            raise ValueError(f"LCOV DA disagrees with primary HTML lines: {name}")
        mapped[name] = da
        if totals != {"LF": len(da), "LH": sum(da.values())}:
            adjustments.append(
                dict(
                    file=name,
                    llvm_lines=llvm_lines,
                    llvm_hit=llvm_hit,
                    unique_lines=len(da),
                    unique_hit=sum(da.values()),
                )
            )
        result += [r for r in block[:-1] if not r.startswith(("LF:", "LH:"))]
        result += [f"LF:{len(da)}", f"LH:{sum(da.values())}", "end_of_record"]
        block = None
    if block is not None or not mapped or set(mapped) != set(index.rows):
        raise ValueError("truncated LCOV or missing LLVM index records")
    inline_only = []
    for path in sorted((root / "src/paper").rglob("*.cpp")):
        name = path.relative_to(root).as_posix()
        if name in mapped:
            continue
        if name not in INLINE_ONLY_UNITS:
            raise ValueError(f"missing translation unit: {name}")
        digest, header = INLINE_ONLY_UNITS[name]
        if hashlib.sha256(path.read_text(encoding="utf-8").encode()).hexdigest() != digest:
            raise ValueError(f"inline-only source hash changed: {name}")
        if not mapped.get(header):
            raise ValueError(f"missing executable paired header: {header}")
        inline_only.append(name)
        result += [f"SF:{name}", "LF:0", "LH:0", "end_of_record"]
    return "\n".join(result) + "\n", {
        "summary_adjustments": adjustments,
        "inline_only_units": inline_only,
        "html_cross_checked_files": len(mapped),
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lcov", type=Path)
    parser.add_argument("--html", type=Path, required=True)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--audit", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        text, audit = normalize(args.lcov.read_text(encoding="utf-8"), args.html, args.root)
        args.out.write_text(text, encoding="utf-8")
        args.audit.write_text(json.dumps(audit, indent=2) + "\n", encoding="utf-8")
        print(f"Cross-checked {audit['html_cross_checked_files']} source files against LLVM HTML.")
        return 0
    except (OSError, ValueError, IndexError) as error:
        print(f"invalid LLVM coverage export: {error}")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
