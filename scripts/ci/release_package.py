"""Package and inspect release bytes; run extracted tools only on Actions runners."""

from __future__ import annotations

import argparse
import gzip
import hashlib
import io
import json
import re
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path, PurePosixPath

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from check_public_safety import EMAIL, EMAIL_ALLOW, LINE_RULES  # noqa: E402

TOOLS = ("sssp_bench_runner", "sssp_gen", "sssp_run")
PLATFORMS = ("linux-x86_64", "macos-arm64")
MAX_MEMBER = 256 * 1024 * 1024
MAX_TOTAL = 512 * 1024 * 1024


def _identity(version: str, commit: str, platform: str) -> str:
    if not re.fullmatch(r"v\d+\.\d+\.\d+(?:-[0-9A-Za-z]+(?:[.-][0-9A-Za-z]+)*)?", version):
        raise ValueError("invalid version")
    if not re.fullmatch(r"[0-9a-f]{40}", commit) or platform not in PLATFORMS:
        raise ValueError("invalid identity")
    return f"almost-linear-sssp-{version}-{platform}"


def _digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _audit(data: bytes, name: str) -> None:
    # Check binary strings too; do not print any matching private value.
    text = data.decode("utf-8", "replace")
    if re.search(r"[A-Za-z]:[\\/](?:Users|Documents and Settings)[\\/]", text):
        raise ValueError(f"private home path in {name}")
    if any(pattern.search(text) for _, pattern in LINE_RULES):
        raise ValueError(f"private path or credential pattern in {name}")
    if b"\0" not in data[:4096] and any(
        not EMAIL_ALLOW.search(match.group()) for match in EMAIL.finditer(text)
    ):
        raise ValueError(f"private email in {name}")


def _required() -> set[str]:
    return {
        *(f"bin/{tool}" for tool in TOOLS),
        "README.md",
        "LICENSE",
        "CITATION.cff",
        "RELEASE_NOTES.md",
        "RELEASE_NOTES.ja.md",
        "RELEASE_NOTES.zh-CN.md",
        "BUILD_INFO.json",
        "BUILD_INFO.txt",
        "DEPENDENCIES.txt",
        "RUNTIME_DEPENDENCIES.txt",
    }


def package(
    root: Path,
    build: Path,
    out: Path,
    version: str,
    commit: str,
    platform: str,
    compiler: str,
    *,
    runtime_file: Path | None = None,
) -> Path:
    name = _identity(version, commit, platform)
    archive = out / f"{name}.tar.gz"
    if archive.exists() or archive.with_name(archive.name + ".sha256").exists():
        raise FileExistsError("release files already exist")
    source_tools = {p.stem for p in (root / "tools").glob("*.cpp")}
    if source_tools != set(TOOLS):
        raise ValueError("unexpected or missing source tools")
    files = {}
    for tool in TOOLS:
        path = build / tool
        if not path.is_file() or path.is_symlink():
            raise ValueError(f"missing regular binary: {tool}")
        files[f"bin/{tool}"] = path.read_bytes()
    for filename in ("README.md", "LICENSE", "CITATION.cff"):
        files[filename] = (root / filename).read_bytes()
    for suffix in ("", ".ja", ".zh-CN"):
        files[f"RELEASE_NOTES{suffix}.md"] = (
            root / "docs/releases" / f"{version}{suffix}.md"
        ).read_bytes()
    info = {
        "version": version,
        "source_sha": commit,
        "platform": platform,
        "preset": "ci-release",
        "diagnostics_enabled": False,
        "compiler": compiler,
    }
    files["BUILD_INFO.json"] = (json.dumps(info, indent=2, sort_keys=True) + "\n").encode()
    files["BUILD_INFO.txt"] = "".join(f"{k}: {v}\n" for k, v in info.items()).encode()
    files["DEPENDENCIES.txt"] = (
        b"Project code: MIT; see LICENSE.\n"
        b"These three tools link the project sssp library and the platform C++ runtime.\n"
        b"Catch2 and Google Benchmark are build/test dependencies; their libraries and\n"
        b"separate benchmark executables are not included in this tools-only package.\n"
        b"See RUNTIME_DEPENDENCIES.txt for the actual platform linker inspection.\n"
    )
    files["RUNTIME_DEPENDENCIES.txt"] = (
        runtime_file.read_bytes() if runtime_file else b"SYNTHETIC adapter; runtime not executed\n"
    )
    assert set(files) == _required()
    for path, data in files.items():
        _audit(data, path)
    manifest = {
        **info,
        "files": {p: {"bytes": len(b), "sha256": _digest(b)} for p, b in sorted(files.items())},
    }
    files["MANIFEST.json"] = (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode()
    out.mkdir(parents=True, exist_ok=True)
    with (
        archive.open("xb") as raw,
        gzip.GzipFile(fileobj=raw, mode="wb", mtime=0, filename="") as gz,
        tarfile.open(fileobj=gz, mode="w") as tar,
    ):
        for path, data in sorted(files.items()):
            member = tarfile.TarInfo(f"{name}/{path}")
            member.size = len(data)
            member.mode = 0o755 if path.startswith("bin/") else 0o644
            tar.addfile(member, io.BytesIO(data))
    archive.with_name(archive.name + ".sha256").write_bytes(
        f"{_digest(archive.read_bytes())}  {archive.name}\n".encode()
    )
    return archive


def verify_package(
    archive: Path,
    commit: str,
    version: str,
    platform: str,
    destination: Path,
) -> Path:
    name = _identity(version, commit, platform)
    if destination.exists():
        raise FileExistsError("extraction destination already exists")
    entries = {}
    with tarfile.open(archive, "r:gz") as tar:
        members = tar.getmembers()
        if len(members) != len(_required()) + 1 or sum(m.size for m in members) > MAX_TOTAL:
            raise ValueError("unexpected archive members or size")
        for member in members:
            parts = PurePosixPath(member.name).parts
            if (
                not member.isfile()
                or member.size > MAX_MEMBER
                or member.size < 0
                or not parts
                or parts[0] != name
                or ".." in parts
                or "\\" in member.name
            ):
                raise ValueError("unsafe archive member identity or path")
            relative = "/".join(parts[1:])
            if relative not in _required() | {"MANIFEST.json"} or relative in entries:
                raise ValueError("unexpected or duplicate archive member")
            data = tar.extractfile(member).read()
            if len(data) != member.size:
                raise ValueError("member size mismatch")
            _audit(data, relative)
            entries[relative] = data
    manifest = json.loads(entries.pop("MANIFEST.json"))
    if (
        manifest.get("source_sha"),
        manifest.get("version"),
        manifest.get("platform"),
        manifest.get("diagnostics_enabled"),
    ) != (commit, version, platform, False):
        raise ValueError("manifest identity mismatch")
    if set(manifest.get("files", {})) != _required() or set(entries) != _required():
        raise ValueError("manifest member set mismatch")
    for path, data in entries.items():
        if manifest["files"][path] != {"bytes": len(data), "sha256": _digest(data)}:
            raise ValueError("member hash or size mismatch")
    info = json.loads(entries["BUILD_INFO.json"])
    if any(
        info.get(key) != manifest.get(key)
        for key in ("source_sha", "version", "platform", "diagnostics_enabled", "preset")
    ):
        raise ValueError("build identity mismatch")
    extracted = destination / name
    extracted.mkdir(parents=True)
    entries["MANIFEST.json"] = (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode()
    for path, data in entries.items():
        target = extracted / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        target.chmod(0o755 if path.startswith("bin/") else 0o644)
    return extracted


def smoke(extracted: Path) -> dict:
    def run(tool, *args):
        return subprocess.run(
            [str((extracted / "bin" / tool).resolve()), *args],
            check=True,
            text=True,
            capture_output=True,
            timeout=60,
        )

    for tool in ("sssp_gen", "sssp_bench_runner"):
        if not run(tool, "--list").stdout.strip():
            raise ValueError("empty CLI list")
    with tempfile.TemporaryDirectory(prefix="release-smoke-") as temporary:
        graph = Path(temporary) / "graph.txt"
        graph.write_text("4 3\n0 1 2\n1 2 3\n0 2 8\n", encoding="utf-8")
        for algorithm in ("bellman_ford", "dijkstra_binary", "paper-faithful", "paper-faithful-d1"):
            result = run(
                "sssp_run",
                "--graph",
                str(graph),
                "--algorithm",
                algorithm,
                "--source",
                "0",
                "--verify",
            )
            if json.loads(result.stdout)["dist"] != [0, 2, 5, None]:
                raise ValueError("extracted solver differs from independent hand-derived oracle")
            if "verify: OK" not in result.stderr:
                raise ValueError("missing tree certificate confirmation")
        generated = Path(temporary) / "generated.txt"
        run(
            "sssp_gen",
            "--type",
            "er",
            "--n",
            "16",
            "--avg-degree",
            "4",
            "--weights",
            "uniform_int",
            "--seed",
            "1",
            "--out",
            str(generated),
        )
        run(
            "sssp_run",
            "--graph",
            str(generated),
            "--algorithm",
            "dijkstra_binary",
            "--source",
            "0",
            "--verify",
        )
    return {
        "status": "success",
        "extracted_binary_smoke": True,
        "hand_derived_oracle_algorithms": 4,
        "tree_certificates": True,
        "generator_solver_round_trip": True,
        "not_performance_measurement": True,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for command in ("package", "verify"):
        p = commands.add_parser(command)
        p.add_argument("--version", required=True)
        p.add_argument("--commit", required=True)
        p.add_argument("--platform", required=True, choices=PLATFORMS)
        if command == "package":
            p.add_argument("--root", type=Path, default=Path.cwd())
            p.add_argument("--build", type=Path, default=Path("build/ci-release"))
            p.add_argument("--out", type=Path, default=Path("dist"))
            p.add_argument("--compiler", required=True)
            p.add_argument("--runtime-file", type=Path, required=True)
        else:
            p.add_argument("--archive", type=Path, required=True)
            p.add_argument("--destination", type=Path, required=True)
    p = commands.add_parser("smoke")
    p.add_argument("--extracted", type=Path, required=True)
    args = parser.parse_args()
    if args.command == "package":
        print(
            package(
                args.root,
                args.build,
                args.out,
                args.version,
                args.commit,
                args.platform,
                args.compiler,
                runtime_file=args.runtime_file,
            )
        )
    elif args.command == "verify":
        print(
            verify_package(args.archive, args.commit, args.version, args.platform, args.destination)
        )
    else:
        print(json.dumps(smoke(args.extracted), sort_keys=True))


if __name__ == "__main__":
    main()
