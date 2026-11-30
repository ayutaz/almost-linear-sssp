# Handoff (branch `wip/handoff`, not for `main`)

Material that lived only in the lead agent's scratch directory when work moved to another
machine on 2026-11-30. Do not merge this branch into `main`; copy what you need.

## `tools/`: lead-side integration helpers (untested scripts, not part of the quality gate)
Local paths were replaced by environment variables:
`SSSP_ROOT` (repository root, default `git rev-parse --show-toplevel`) and `SSSP_LEAD_STATE`
(state directory for the lock and logs, default `$TMPDIR/sssp-lead`).

- `ci_offload.sh <agent-id>`: older wrapper; prefer `scripts/ci/offload.sh <name>` (in `main`).
- `ci_wait.py <sha>`: wait for the ci and sanitizer runs of a commit.
- `auto_integrate.sh "<id>=<sha>=<msg>"`: wait for CI, then run `integrate.sh` under the lock
  `$SSSP_LEAD_STATE/integrate.lock` (taken with `mkdir`). Set `CI_WAIT_SINCE=<ISO time>`.
- `integrate.sh <agent-id> "<merge message>"`: `--no-ff` merge of `worktree-agent-<id>` (or of
  `MERGE_SHA`, the CI-tested commit) into `main`; public-safety audit first. With `CI_GREEN=1`
  the slow local re-run is skipped. Expects worktrees under `.claude/worktrees/agent-<id>`.
- `verify_push.sh <sha>`: local checks, push `main`, wait for the push CI.
  `clang-tidy` is taken from `/opt/homebrew/opt/llvm/bin` (macOS); adjust on other machines.

Rule kept from the session: integrate the CI-tested SHA, not a later branch tip.

## `drafts/P3-EVAL-DOUBLE-ROUNDING/`: unstarted task, drafts only (not compiled, not tested)
- `child_order_patch.py`: patch draft for `src/paper/hierarchy/child_order.*` (review finding F-1).
- `test_evaluate_double_gap_rounding.cpp`, `test_evaluate_double_exact_property.cpp`: test drafts.
Planned fix: keep root distances as `[lo, hi]` intervals rounded outward (TwoSum, `nextafter`)
so that a gap is an upper bound. Start the TDD cycle (`tdd.py start P3-EVAL-DOUBLE-ROUNDING`)
and move the tests into `tests/` only then.
