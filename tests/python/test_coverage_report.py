"""Coverage accounting on fabricated LCOV, never actual coverage measurements."""

import pytest
from ci.coverage_report import main, meets_threshold, summarize


def record(name, hits):
    return (
        "SF:"
        + name
        + "\n"
        + "".join(f"DA:{line},{count}\n" for line, count in hits.items())
        + f"LF:{len(hits)}\nLH:{sum(c > 0 for c in hits.values())}\nend_of_record\n"
    )


@pytest.fixture
def repo(tmp_path):
    p = tmp_path / "src/paper/a.cpp"
    p.parent.mkdir(parents=True)
    p.write_text("// fabricated source fixture\n")
    return tmp_path


def test_duplicate_instantiations_union_lines_without_double_counting(repo):
    text = record("/runner/work/project/src/paper/a.cpp", {1: 1, 2: 0})
    text += record("src/paper/a.cpp", {1: 0, 2: 2, 3: 0})
    text += record("src/baseline/b.cpp", {1: 1})
    r = summarize(text, repo)
    assert (r["hit"], r["lines"]) == (2, 3)
    assert r["files"][0]["missed_lines"] == [3]


def test_exact_threshold_does_not_round_up():
    assert meets_threshold({"hit": 90, "lines": 100}, "90")
    assert not meets_threshold({"hit": 1799, "lines": 2000}, "90")
    assert not meets_threshold({"hit": 0, "lines": 0}, "90")


@pytest.mark.parametrize(
    "text",
    [
        "",
        "SF:src/paper/a.cpp\nDA:1,1\nLF:1\nLH:1\n",
        "SF:src/paper/a.cpp\nDA:1,-1\nLF:1\nLH:0\nend_of_record\n",
        "SF:src/paper/a.cpp\nDA:1,1\nLF:2\nLH:1\nend_of_record\n",
        "SF:src/paper/a.cpp\nDA:1,1\nLF:1\nLH:0\nend_of_record\n",
        "SF:src/paper/a.cpp\nDA:1,1\nend_of_record\n",
    ],
)
def test_incomplete_or_inconsistent_reports_are_rejected(repo, text):
    with pytest.raises(ValueError):
        summarize(text, repo)


def test_missing_translation_unit_is_not_silently_excluded(repo):
    (repo / "src/paper/b.cpp").write_text("// another fixture\n")
    with pytest.raises(ValueError, match="b.cpp"):
        summarize(record("src/paper/a.cpp", {1: 1}), repo)


def test_cli_preserves_report_and_fails_below_target(repo):
    lcov = repo / "coverage.lcov"
    lcov.write_text(record("src/paper/a.cpp", {1: 1, 2: 0}))
    out = repo / "report.json"
    md = repo / "report.md"
    assert main([str(lcov), "--root", str(repo), "--out", str(out), "--markdown", str(md)]) == 1
    assert out.is_file() and "50.00" in md.read_text()


def test_empty_profile_mapping_preserves_lines_missing_from_profile(repo):
    actual = record("src/paper/a.cpp", {1: 7, 2: 0})
    universe = record("src/paper/a.cpp", {1: 0, 2: 0, 3: 0})
    report = summarize(actual, repo, universe_text=universe)
    assert (report["hit"], report["lines"]) == (1, 3)
    assert report["files"][0]["missed_lines"] == [2, 3]
    assert report["unprofiled_lines"] == {"src/paper/a.cpp": [3]}


@pytest.mark.parametrize(
    "universe",
    [record("src/paper/a.cpp", {1: 1, 2: 0}), record("src/paper/a.cpp", {1: 0})],
)
def test_mapping_universe_must_be_zero_hit_and_contain_every_observed_line(repo, universe):
    with pytest.raises(ValueError):
        summarize(record("src/paper/a.cpp", {1: 1, 2: 0}), repo, universe_text=universe)
