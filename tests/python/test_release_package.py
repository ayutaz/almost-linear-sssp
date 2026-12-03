"""Synthetic archive safety tests; never execute a local compiled binary."""

import importlib.util
import io
import json
import tarfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location(
    "release_package", ROOT / "scripts/ci/release_package.py"
)
release = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(release)
SHA = "a" * 40
TAG = "v0.1.0-rc.1"


def fixture_tree(tmp_path):
    source = tmp_path / "source"
    build = tmp_path / "build"
    build.mkdir()
    source.mkdir()
    for name in ("README.md", "LICENSE", "CITATION.cff"):
        (source / name).write_text("SYNTHETIC-TEST-DATA\n", encoding="utf-8")
    notes = source / "docs/releases"
    notes.mkdir(parents=True)
    for suffix in ("", ".ja", ".zh-CN"):
        (notes / f"{TAG}{suffix}.md").write_text("SYNTHETIC-TEST-DATA\n", encoding="utf-8")
    tools = source / "tools"
    tools.mkdir()
    for name in ("sssp_gen", "sssp_run", "sssp_bench_runner"):
        (tools / f"{name}.cpp").write_text("// SYNTHETIC-TEST-DATA", encoding="utf-8")
        (build / name).write_bytes(b"SYNTHETIC-TEST-DATA; NOT EXECUTABLE\n")
    return source, build


def make_package(tmp_path, **kwargs):
    source, build = fixture_tree(tmp_path)
    return release.package(
        source, build, tmp_path / "dist", TAG, SHA, "linux-x86_64", "SYNTHETIC compiler", **kwargs
    )


def test_package_manifest_and_extracted_bytes_match(tmp_path):
    archive = make_package(tmp_path)
    extracted = release.verify_package(archive, SHA, TAG, "linux-x86_64", tmp_path / "extract")
    manifest = json.loads((extracted / "MANIFEST.json").read_text())
    assert manifest["source_sha"] == SHA
    assert manifest["diagnostics_enabled"] is False
    assert len([p for p in manifest["files"] if p.startswith("bin/")]) == 3
    assert (extracted / "bin/sssp_run").read_bytes().startswith(b"SYNTHETIC")
    assert (archive.with_name(archive.name + ".sha256")).is_file()


@pytest.mark.parametrize(
    "sha,version,platform",
    [
        ("b" * 40, TAG, "linux-x86_64"),
        (SHA, "v0.1.0-rc.2", "linux-x86_64"),
        (SHA, TAG, "macos-arm64"),
    ],
)
def test_wrong_identity_is_rejected_before_extraction(tmp_path, sha, version, platform):
    archive = make_package(tmp_path)
    dest = tmp_path / "extract"
    with pytest.raises(ValueError, match="identity"):
        release.verify_package(archive, sha, version, platform, dest)
    assert not dest.exists()


def test_missing_binary_is_not_a_partial_success(tmp_path):
    source, build = fixture_tree(tmp_path)
    (build / "sssp_run").unlink()
    with pytest.raises(ValueError, match="missing"):
        release.package(source, build, tmp_path / "dist", TAG, SHA, "linux-x86_64", "SYNTHETIC")
    assert not list((tmp_path / "dist").glob("*.tar.gz"))


def test_existing_archive_and_extraction_are_not_overwritten(tmp_path):
    archive = make_package(tmp_path)
    source, build = tmp_path / "source", tmp_path / "build"
    with pytest.raises(FileExistsError):
        release.package(source, build, tmp_path / "dist", TAG, SHA, "linux-x86_64", "SYNTHETIC")
    dest = tmp_path / "existing"
    dest.mkdir()
    with pytest.raises(FileExistsError):
        release.verify_package(archive, SHA, TAG, "linux-x86_64", dest)


def rewrite_archive(archive, alter):
    with tarfile.open(archive, "r:gz") as tar:
        entries = [(m, tar.extractfile(m).read()) for m in tar.getmembers()]
    with tarfile.open(archive, "w:gz") as tar:
        for member, data in entries:
            member, data = alter(member, data)
            member.size = len(data)
            tar.addfile(member, io.BytesIO(data))


def test_tampered_binary_is_rejected(tmp_path):
    archive = make_package(tmp_path)
    rewrite_archive(
        archive, lambda m, b: (m, b + b"tampered") if m.name.endswith("bin/sssp_run") else (m, b)
    )
    with pytest.raises(ValueError, match="hash|size"):
        release.verify_package(archive, SHA, TAG, "linux-x86_64", tmp_path / "extract")


@pytest.mark.parametrize("kind", ["traversal", "symlink", "duplicate", "unexpected"])
def test_unsafe_members_are_rejected(tmp_path, kind):
    archive = make_package(tmp_path)
    with tarfile.open(archive, "r:gz") as tar:
        entries = [(m, tar.extractfile(m).read()) for m in tar.getmembers()]
    member = tarfile.TarInfo(
        {
            "traversal": "../escape",
            "symlink": "link",
            "duplicate": entries[0][0].name,
            "unexpected": "unexpected",
        }[kind]
    )
    if kind == "symlink":
        member.type = tarfile.SYMTYPE
        member.linkname = "outside"
    with tarfile.open(archive, "w:gz") as tar:
        for m, data in entries:
            tar.addfile(m, io.BytesIO(data))
        tar.addfile(member, io.BytesIO(b""))
    with pytest.raises(ValueError):
        release.verify_package(archive, SHA, TAG, "linux-x86_64", tmp_path / "extract")


@pytest.mark.parametrize("tag", ["latest", "v0.1", "../v0.1.0", "v0.1.0-rc.1\nextra"])
def test_invalid_version_never_creates_a_package(tmp_path, tag):
    source, build = fixture_tree(tmp_path)
    with pytest.raises(ValueError, match="version"):
        release.package(source, build, tmp_path / "dist", tag, SHA, "linux-x86_64", "SYNTHETIC")
