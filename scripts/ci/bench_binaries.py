#!/usr/bin/env python3
"""Pin the benchmark binaries that passed CTest and retain their actual build metadata."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path

PRESETS = ("release", "release-diag")
FILES = tuple(
    f"build/{preset}/{name}"
    for preset in PRESETS
    for name in ("sssp_bench_runner", "CMakeCache.txt", "compile_commands.json")
)
STATIC = ("compiler", "build_type", "build_flags", "diagnostics_enabled")


def _file(root: Path, name: str) -> Path:
    path = (root / name).resolve()
    if not path.is_relative_to(root.resolve()) or not path.is_file():
        raise ValueError(f"missing or escaped benchmark artifact: {name}")
    return path


def _digest(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def create_manifest(root: Path, source_sha: str, metadata: dict) -> dict:
    if re.fullmatch(r"[0-9a-f]{40}", source_sha) is None:
        raise ValueError("expected an exact source SHA")
    builds = {}
    for preset in PRESETS:
        info = metadata[preset]
        if any(not isinstance(info[k], str) or not info[k] for k in STATIC[:3]):
            raise ValueError("build provenance must be present")
        if info["build_type"] != "Release" or info["diagnostics_enabled"] is not (
            preset == "release-diag"
        ):
            raise ValueError("wrong benchmark build/diagnostics mode")
        flags = info["build_flags"]
        if "-fno-fast-math" not in flags or "-ffast-math" in flags or "-Ofast" in flags:
            raise ValueError("benchmark flags violate the numeric contract")
        builds[preset] = {k: info[k] for k in STATIC}
    return {
        "version": 1,
        "source_sha": source_sha,
        "files": {name: _digest(_file(root, name)) for name in FILES},
        "builds": builds,
    }


def verify_manifest(root: Path, manifest: dict, source_sha: str) -> None:
    if manifest.get("version") != 1 or manifest.get("source_sha") != source_sha:
        raise ValueError("binary/source manifest mismatch")
    if set(manifest["files"]) != set(FILES):
        raise ValueError("unexpected artifact paths")
    for name, expected in manifest["files"].items():
        if _digest(_file(root, name)) != expected:
            raise ValueError(f"checked binary/build metadata changed: {name}")


def stamp_env(runtime: dict, manifest: dict, preset: str) -> dict:
    if runtime["git_sha"] != manifest["source_sha"] or runtime["git_dirty"] is not False:
        raise ValueError("measurement checkout differs from the checked binary source")
    if preset not in PRESETS:
        raise ValueError("unknown archived build")
    # CPU/OS/load/power belong to this measuring VM; compiler/flags belong to the archive.
    return {**runtime, **{k: manifest["builds"][preset][k] for k in STATIC}}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("create", "verify", "stamp-env"))
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--source", required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--preset", choices=PRESETS)
    parser.add_argument("--env", type=Path)
    args = parser.parse_args(argv)
    try:
        if args.command == "create":
            from bench.envinfo import collect

            actual = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=args.root, text=True)
            dirty = subprocess.check_output(
                ["git", "status", "--porcelain"], cwd=args.root, text=True
            )
            if actual.strip() != args.source or dirty.strip():
                raise ValueError("archive needs the exact clean checked-out source")
            manifest = create_manifest(
                args.root, args.source, {p: collect(args.root / "build" / p) for p in PRESETS}
            )
            args.manifest.parent.mkdir(parents=True, exist_ok=True)
            args.manifest.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        else:
            manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
            if args.command == "verify":
                verify_manifest(args.root, manifest, args.source)
            else:
                if args.env is None or args.preset is None:
                    raise ValueError("stamp-env needs --env and --preset")
                runtime = json.loads(args.env.read_text(encoding="utf-8"))
                stamped = stamp_env(runtime, manifest, args.preset)
                args.env.write_text(json.dumps(stamped, indent=2) + "\n", encoding="utf-8")
        return 0
    except (OSError, ValueError, KeyError) as error:
        print(f"invalid benchmark binary provenance: {error}")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
