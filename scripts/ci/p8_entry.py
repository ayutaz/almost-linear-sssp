"""Resolve the immutable source/protocol identity for a P8 workflow entry."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

SHA40 = re.compile(r"[0-9a-f]{40}\Z")


def _sha(value: str | None, label: str) -> str:
    if not isinstance(value, str) or SHA40.fullmatch(value) is None:
        raise ValueError(f"{label} must be an exact lowercase 40-character SHA")
    return value


def _optional(value: str | None) -> str | None:
    if value is None or not value.strip():
        return None
    return value.strip()


def _protocol_source(path: Path) -> str:
    try:
        data: Any = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError("main push protocol file is not readable JSON") from exc
    if not isinstance(data, dict):
        raise ValueError("main push protocol file must contain an object")
    return _sha(data.get("source_sha"), "protocol source_sha")


def resolve_entry(
    *,
    event_name: str,
    ref_name: str,
    github_sha: str,
    phase_input: str | None = None,
    source_sha_input: str | None = None,
    protocol_ref_input: str | None = None,
    protocol_file: Path | None = None,
) -> dict[str, str]:
    """Return the source A and workflow/protocol identities for one trigger."""
    workflow_sha = _sha(github_sha, "workflow head SHA")
    if not isinstance(ref_name, str) or not ref_name.strip():
        raise ValueError("ref_name must be non-empty")
    phase = _optional(phase_input)
    source_input = _optional(source_sha_input)
    protocol_input = _optional(protocol_ref_input)

    if event_name == "push":
        if ref_name.startswith("wip/p8-pilot-") and ref_name != "wip/p8-pilot-":
            if phase or source_input or protocol_input:
                raise ValueError("push entries cannot provide workflow_dispatch inputs")
            return {
                "phase": "pilot",
                "source_sha": workflow_sha,
                "protocol_ref": "",
                "workflow_head_sha": workflow_sha,
            }
        if ref_name.startswith("wip/p8-main-") and ref_name != "wip/p8-main-":
            if phase or source_input or protocol_input:
                raise ValueError("push entries cannot provide workflow_dispatch inputs")
            if protocol_file is None:
                raise ValueError("main push requires the tracked protocol file")
            return {
                "phase": "main",
                "source_sha": _protocol_source(protocol_file),
                "protocol_ref": workflow_sha,
                "workflow_head_sha": workflow_sha,
            }
        raise ValueError("push ref is not an allowed P8 pilot or main branch")

    if event_name != "workflow_dispatch":
        raise ValueError("unsupported workflow event")
    if phase not in {"pilot", "main"}:
        raise ValueError("workflow_dispatch phase must be pilot or main")
    source = _sha(source_input, "source_sha input")
    if phase == "main":
        protocol = _sha(protocol_input, "protocol_ref input")
    else:
        if protocol_input is not None:
            raise ValueError("pilot dispatch must not provide protocol_ref")
        protocol = ""
    return {
        "phase": phase,
        "source_sha": source,
        "protocol_ref": protocol,
        "workflow_head_sha": workflow_sha,
    }


def _write_outputs(values: dict[str, str], output: Path) -> None:
    with output.open("a", encoding="utf-8", newline="\n") as stream:
        for key in ("phase", "source_sha", "protocol_ref", "workflow_head_sha"):
            stream.write(f"{key}={values[key]}\n")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)
    resolve = subparsers.add_parser("resolve")
    resolve.add_argument("--event", dest="event_name", required=True)
    resolve.add_argument("--ref-name", required=True)
    resolve.add_argument("--github-sha", required=True)
    resolve.add_argument("--phase-input")
    resolve.add_argument("--source-sha-input")
    resolve.add_argument("--protocol-ref-input")
    resolve.add_argument("--protocol-file", type=Path)
    resolve.add_argument("--output", type=Path)
    args = parser.parse_args(argv)
    try:
        values = resolve_entry(
            event_name=args.event_name,
            ref_name=args.ref_name,
            github_sha=args.github_sha,
            phase_input=args.phase_input,
            source_sha_input=args.source_sha_input,
            protocol_ref_input=args.protocol_ref_input,
            protocol_file=args.protocol_file,
        )
    except ValueError as exc:
        print(f"invalid P8 workflow entry: {exc}", file=sys.stderr)
        return 2
    if args.output is None:
        print(json.dumps(values, sort_keys=True))
    else:
        _write_outputs(values, args.output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
