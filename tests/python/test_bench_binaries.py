"""Verified benchmark artifact metadata using fake SYNTHETIC bytes, not executables."""

import copy

import pytest
from bench_fixtures import synthetic_record
from ci.bench_binaries import FILES, create_manifest, stamp_env, verify_manifest

SHA = "0" * 40


@pytest.fixture
def artifact(tmp_path):
    for name in FILES:
        p = tmp_path / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(("SYNTHETIC-TEST-DATA-" + name).encode())
    metadata = {
        preset: dict(
            compiler="SYNTHETIC-CC",
            build_type="Release",
            build_flags="-O3 -fno-fast-math",
            diagnostics_enabled=preset == "release-diag",
        )
        for preset in ("release", "release-diag")
    }
    return tmp_path, create_manifest(tmp_path, SHA, metadata)


def test_same_checked_binaries_and_source_are_verified(artifact):
    root, manifest = artifact
    verify_manifest(root, manifest, SHA)
    with pytest.raises(ValueError):
        verify_manifest(root, manifest, "1" * 40)
    (root / FILES[0]).write_bytes(b"SYNTHETIC-TAMPERING")
    with pytest.raises(ValueError):
        verify_manifest(root, manifest, SHA)


def test_manifest_cannot_read_an_arbitrary_path(artifact):
    root, manifest = artifact
    changed = copy.deepcopy(manifest)
    changed["files"]["../outside"] = changed["files"].pop(FILES[0])
    with pytest.raises(ValueError):
        verify_manifest(root, changed, SHA)


def test_runtime_cpu_is_preserved_while_build_metadata_comes_from_archive(artifact):
    _, manifest = artifact
    runtime = synthetic_record()
    runtime["cpu"]["brand"] = "SYNTHETIC-MEASURING-VM"
    runtime["compiler"] = "SYNTHETIC-DIFFERENT-INSTALLED-COMPILER"
    stamped = stamp_env(runtime, manifest, "release")
    assert stamped["cpu"] == runtime["cpu"]
    assert stamped["compiler"] == "SYNTHETIC-CC"
    assert stamped["build_flags"] == "-O3 -fno-fast-math"
    runtime["git_dirty"] = True
    with pytest.raises(ValueError):
        stamp_env(runtime, manifest, "release")
