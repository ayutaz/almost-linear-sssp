"""Pin failures observed in the old tag-only publication workflow."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_release_uses_actual_built_tools_and_empty_tests_fail():
    text = (ROOT / ".github/workflows/release.yml").read_text()
    assert "SSSP_BUILD_DIR: build/ci-release" in text
    assert "--no-tests=error" in text
    assert '"$rc" -eq 5' not in text
    assert "uv run pytest tests/harness tests/python" in text


def test_prepare_and_tag_make_a_draft_without_clobber():
    text = (ROOT / ".github/workflows/release.yml").read_text()
    assert "workflow_dispatch:" in text
    assert '"wip/release-*"' in text
    assert "--draft" in text
    assert "--clobber" not in text
    assert "--generate-notes" not in text
    assert "--notes-file" in text


def test_packages_are_extracted_verified_and_smoked_on_each_platform():
    text = (ROOT / ".github/workflows/release.yml").read_text()
    assert "linux-x86_64" in text and "macos-arm64" in text
    assert "release_package.py verify" in text
    assert "release_package.py smoke" in text
    assert "release_package.py package" in text
    assert "startsWith(github.ref, 'refs/tags/v')" in text
