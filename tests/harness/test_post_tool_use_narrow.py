# ruff: noqa: F811
"""PostToolUse light check: narrow ctest to the tests named in the edited file."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import pytest
from harness_util import HOOKS_DIR
from test_post_tool_use import (  # noqa: F401  (fixtures + helpers)
    _post_check_cfg,
    calls_of,
    configured,
    fake,
    go,
    last_check,
)

sys.path.insert(0, str(HOOKS_DIR))
import post_tool_use as hook  # noqa: E402


# ------------------------------------------------------------------ extraction
def test_extract_plain_test_case_names():
    src = 'TEST_CASE("alpha beta", "[x]") {}\nTEST_CASE("gamma") {}\n'
    assert hook.extract_test_names(src) == [("alpha beta", False), ("gamma", False)]


def test_extract_skips_slow_tagged_cases():
    src = 'TEST_CASE("fast", "[a]") {}\nTEST_CASE("big", "[slow][local-large]") {}\n'
    assert hook.extract_test_names(src) == [("fast", False)]


def test_extract_handles_multiline_and_adjacent_literals():
    src = 'TEST_CASE("long "\n          "name",\n          "[tag]") {}\n'
    assert hook.extract_test_names(src) == [("long name", False)]


def test_extract_template_and_method_and_scenario():
    src = (
        'TEMPLATE_TEST_CASE("tmpl", "[t]", int, double) {}\n'
        'TEST_CASE_METHOD(Fixture, "meth", "[m]") {}\n'
        'SCENARIO("sc") {}\n'
    )
    assert hook.extract_test_names(src) == [
        ("tmpl", True),
        ("meth", False),
        ("Scenario: sc", False),
    ]


def test_extract_ignores_commented_out_cases():
    src = '// TEST_CASE("gone") {}\n/* TEST_CASE("gone2") {} */\nTEST_CASE("kept") {}\n'
    assert hook.extract_test_names(src) == [("kept", False)]


def test_extract_unsupported_macro_means_no_narrowing():
    src = 'TEST_CASE("a") {}\nTEMPLATE_LIST_TEST_CASE("b", "[t]", L) {}\n'
    assert hook.extract_test_names(src) is None


def test_extract_unparseable_name_means_no_narrowing():
    assert hook.extract_test_names("TEST_CASE(NAME_MACRO) {}\n") is None


def test_extract_escaped_quote_in_name():
    assert hook.extract_test_names(r'TEST_CASE("say \"hi\"") {}' + "\n") == [('say "hi"', False)]


# ----------------------------------------------------------------------- regex
def test_regex_escapes_metacharacters():
    rx = hook.build_test_regex("unit", [("a.b (x) [y] c+d|e*f?g^h$i\\j", False)])
    assert rx == r"^unit:(a\.b \(x\) \[y\] c\+d\|e\*f\?g\^h\$i\\j)$"


def test_regex_template_matches_suffix():
    rx = hook.build_test_regex("property", [("t", True), ("p", False)])
    assert rx == "^property:(t - .*|p)$"


def test_regex_none_when_no_names_or_too_long():
    assert hook.build_test_regex("unit", []) is None
    assert hook.build_test_regex("unit", [("x" * 9000, False)]) is None


# ----------------------------------------------------------------------- args
def test_ctest_args_use_narrow_regex_and_keep_label_and_slow_exclusion():
    args = hook.ctest_args("ctest", Path("/b"), "property", 4, "^property:(a)$")
    assert args[:3] == ["ctest", "--test-dir", "/b"]
    assert args[args.index("-L") + 1] == "^property$"
    assert args[args.index("-LE") + 1] == "bench"
    assert args[args.index("-R") + 1] == "^property:(a)$"


def test_ctest_args_without_regex_have_no_R():
    assert "-R" not in hook.ctest_args("ctest", Path("/b"), "unit", 4, None)


# ------------------------------------------------------------------ end to end
def _write_test(repo: Path, cat: str, body: str) -> str:
    d = repo / "tests" / cat
    d.mkdir(parents=True, exist_ok=True)
    (d / "t.cpp").write_text(body)
    return f"tests/{cat}/t.cpp"


def _ctest_args(fake: dict[str, Any]) -> list[str]:
    ct = calls_of(fake, "ctest")
    assert len(ct) == 1, ct
    return ct[0]


def test_editing_test_file_runs_only_its_tests(run_hook, repo, fake):
    configured(repo)
    rel = _write_test(repo, "property", 'TEST_CASE("p one") {}\nTEST_CASE("p two", "[slow]") {}\n')
    go(run_hook, repo, fake, rel)
    args = _ctest_args(fake)
    assert args[args.index("-R") + 1] == "^property:(p one)$"
    assert args[args.index("-L") + 1] == "^property$"
    assert "-R" in last_check(repo)["categories"]["property"]["command"]


def test_test_file_without_extractable_names_runs_whole_label(run_hook, repo, fake):
    configured(repo)
    rel = _write_test(repo, "property", "// nothing here\n")
    go(run_hook, repo, fake, rel)
    assert "-R" not in _ctest_args(fake)


def test_src_edit_is_not_narrowed(run_hook, repo, fake):
    configured(repo)
    go(run_hook, repo, fake, "src/core/a.cpp")
    assert "-R" not in _ctest_args(fake)


def test_narrowing_can_be_disabled_in_config(run_hook, repo, fake):
    configured(repo)
    _post_check_cfg(repo, narrow_tests=False)
    rel = _write_test(repo, "unit", 'TEST_CASE("u") {}\n')
    go(run_hook, repo, fake, rel)
    assert "-R" not in _ctest_args(fake)


def test_narrowing_is_on_by_default_without_the_key(run_hook, repo, fake):
    configured(repo)
    _post_check_cfg(repo)
    rel = _write_test(repo, "unit", 'TEST_CASE("u") {}\n')
    go(run_hook, repo, fake, rel)
    assert "-R" in _ctest_args(fake)


def test_repo_config_enables_narrow_tests_by_default():
    import json

    cfg = json.loads((Path(__file__).parents[2] / ".tdd/config.json").read_text())
    assert cfg["post_check"]["narrow_tests"] is True


@pytest.mark.parametrize("bad", ["yes", 0, None])
def test_non_bool_narrow_value_keeps_default_on(run_hook, repo, fake, bad):
    configured(repo)
    _post_check_cfg(repo, narrow_tests=bad)
    rel = _write_test(repo, "unit", 'TEST_CASE("u") {}\n')
    go(run_hook, repo, fake, rel)
    assert "-R" in _ctest_args(fake)
