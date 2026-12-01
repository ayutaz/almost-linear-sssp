"""Synthetic LLVM report fixtures; these are not project coverage measurements."""

import hashlib

import pytest
from ci import coverage_normalize as norm
from ci.coverage_report import summarize


def lcov(name="src/paper/a.cpp", *, hits=None, total=2, covered=1):
    hits = {1: 1, 2: 0, 3: 1} if hits is None else hits
    return (
        f"SF:{name}\n"
        + "".join(f"DA:{line},{count}\n" for line, count in hits.items())
        + f"LF:{total}\nLH:{covered}\nend_of_record\n"
    )


def html_source(name, *, hits=None):
    hits = {1: True, 2: False, 3: True, 4: None} if hits is None else hits
    rows = []
    for line, hit in hits.items():
        style = "skipped-line" if hit is None else "covered-line" if hit else "uncovered-line"
        # The nested instantiation deliberately disagrees with the primary source row.
        nested = (
            "<table><tr><td class='line-number'><a name='L2'>2</a></td>"
            "<td class='covered-line'>99</td></tr></table>"
            if line == 2
            else ""
        )
        rows.append(
            f"<tr><td class='line-number'><a name='L{line}'>{line}</a></td>"
            f"<td class='{style}'>{'' if hit is None else int(hit)}</td>"
            f"<td class='code'>{nested}source</td></tr>"
        )
    return (
        f"<html><body><table><div class='source-name-title'><pre>/runner/{name}</pre></div>"
        + "".join(rows)
        + "</table></body></html>"
    )


def write_html(html, name="src/paper/a.cpp", *, total=2, covered=1, hits=None):
    path = html / "coverage" / (name + ".html")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(html_source(name, hits=hits))
    index = html / "index.html"
    existing = index.read_text() if index.exists() else ""
    row = (
        f"<tr><td><a href='coverage/{name}.html'>{name}</a></td>"
        f"<td>100.00% (1/1)</td><td>50.00% ({covered}/{total})</td>"
        "<td>100.00% (1/1)</td><td>- (0/0)</td></tr>"
    )
    index.write_text(existing + "<table>" + row + "</table>")
    return path


@pytest.fixture
def fixture(tmp_path, monkeypatch):
    root = tmp_path / "repo"
    source = root / "src/paper/a.cpp"
    source.parent.mkdir(parents=True)
    source.write_text("a\nb\nc\nd\n")
    html = tmp_path / "html"
    write_html(html)
    monkeypatch.setattr(norm, "INLINE_ONLY_UNITS", {})
    return root, html


def test_llvm_aggregate_summary_is_separate_from_unique_primary_source_lines(fixture):
    root, html = fixture
    with pytest.raises(ValueError, match="LF/LH/DA"):
        summarize(lcov(), root)
    normalized, audit = norm.normalize(lcov(), html, root)
    report = summarize(normalized, root)
    assert (report["lines"], report["hit"]) == (3, 2)
    assert report["files"][0]["missed_lines"] == [2]
    assert audit["summary_adjustments"] == [
        {
            "file": "src/paper/a.cpp",
            "llvm_lines": 2,
            "llvm_hit": 1,
            "unique_lines": 3,
            "unique_hit": 2,
        }
    ]


@pytest.mark.parametrize(
    "text",
    [
        lcov(total=3),  # Original LF/LH must still match LLVM's index summary.
        lcov(covered=2),
        lcov(hits={1: 1, 3: 1}),  # Dropping an uncovered line must not improve coverage.
        lcov(hits={1: 1, 2: 1, 3: 1}),
        lcov(hits={1: 1, 2: -1, 3: 1}),
        lcov().replace("end_of_record\n", ""),
        lcov().replace("LH:1\n", ""),
        lcov().replace("DA:2,0\n", "DA:2,0\nDA:2,0\n"),
    ],
)
def test_incomplete_or_inconsistent_llvm_data_is_rejected(fixture, text):
    root, html = fixture
    with pytest.raises(ValueError):
        norm.normalize(text, html, root)


def test_missing_html_or_primary_source_rows_are_not_waived(fixture):
    root, html = fixture
    path = html / "coverage/src/paper/a.cpp.html"
    path.write_text(html_source("src/paper/a.cpp", hits={1: True, 2: False, 3: True}))
    with pytest.raises(ValueError):
        norm.normalize(lcov(), html, root)
    path.unlink()
    with pytest.raises(ValueError):
        norm.normalize(lcov(), html, root)


def test_missing_executable_translation_unit_is_never_waived(fixture):
    root, html = fixture
    (root / "src/paper/b.cpp").write_text("void f() {}\n")
    with pytest.raises(ValueError, match="b.cpp"):
        norm.normalize(lcov(), html, root)


def test_inline_only_units_require_pinned_source_and_mapped_header(fixture, monkeypatch):
    root, html = fixture
    unit = root / "src/paper/inline.cpp"
    unit.write_bytes(b'#include "inline.hpp"\ntemplate class Example<int>;\n')
    header = root / "src/paper/inline.hpp"
    header.write_text("a\nb\nc\nd\n")
    name = "src/paper/inline.cpp"
    monkeypatch.setattr(
        norm,
        "INLINE_ONLY_UNITS",
        {name: (hashlib.sha256(unit.read_bytes()).hexdigest(), "src/paper/inline.hpp")},
    )
    with pytest.raises(ValueError):
        norm.normalize(lcov(), html, root)
    write_html(html, "src/paper/inline.hpp")
    text = lcov() + lcov("src/paper/inline.hpp")
    normalized, audit = norm.normalize(text, html, root)
    report = summarize(normalized, root)
    assert (report["lines"], report["hit"]) == (6, 4)
    assert audit["inline_only_units"] == [name]
    unit.write_text(unit.read_text() + "void executable_code() {}\n")
    with pytest.raises(ValueError, match="hash"):
        norm.normalize(text, html, root)


def test_html_index_path_cannot_escape_report(fixture):
    root, html = fixture
    p = html / "index.html"
    p.write_text(p.read_text().replace("coverage/src/paper/a.cpp.html", "../outside.html"))
    with pytest.raises(ValueError):
        norm.normalize(lcov(), html, root)


def test_llvm_no_function_expansion_section_still_cross_checks_mapped_lines(fixture):
    root, html = fixture
    row = (
        "<table><tr><td><a href='coverage/src/paper/a.cpp.html'>"
        "src/paper/a.cpp</a></td></tr></table>"
    )
    p = html / "index.html"
    p.write_text("<p>Files which contain no functions. (Preprocessor expansions.)</p>" + row)
    normalized, _ = norm.normalize(lcov(total=0, covered=0), html, root)
    assert (summarize(normalized, root)["lines"], summarize(normalized, root)["hit"]) == (3, 2)
    p.write_text(row)
    with pytest.raises(ValueError):
        norm.normalize(lcov(total=0, covered=0), html, root)
