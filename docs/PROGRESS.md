# Progress

Read this first when resuming work (then `docs/TASKS.md`, then `uv run python scripts/tdd.py status`).

Last updated: 2026-11-30T11:15+0900 (work moved to another machine; resume from "Resume here").

## Current phase
Phase 3 (paper components) is complete on `main`, including the Alg 8 l.8-17 outer construction
(P3-OUTER-PIPELINE). Phase 4/5 (verification fixes, Mode B thresholds) are in progress.
Phase 6 (measurements, report) and Phase 7 (README, release) have not started, except the
report draft `docs/reports/reproduction.md` (all result cells say "not measured").

## Latest measurements
Not measured. No benchmark result is reported yet.

## CI
- `main` b9a3f76: ci 45979821820 and sanitizer 45979821739 green; d0bd0cf: green.
- `main` 8133b84 and later: pushed, CI was running when work paused; check it first.
- CI is sharded (P0-CI-SANITIZER-SHARD): sanitizer about 18 min, ci slow about 14 min on
  ubuntu (measured on run 45977998172 / 45978003463).

## Resume here (work moved to another machine on 2026-11-30)
All unfinished work is pushed to `wip/*` branches on GitHub; nothing is left only on the old
machine. Check out a branch with `git fetch <url> wip/<name> && git switch -c <name> FETCH_HEAD`
(or `git worktree add`), then continue its TDD cycle.

| Task | Branch | State | First step |
|---|---|---|---|
| P5-EXP-THRESHOLDS | merged into `main` (7214201) | done; branch CI green (ci 46333257986, sanitizer 46333261653); D-7 values and the Mode B threshold row are in PAPER_MAPPING | DONE (main 6a54f66: ci 46344555806, sanitizer 46344555763 green) |
| P3-EVAL-RANGE-COPIES | merged into `main` (e031252, from a2e8cb0) | done; branch CI green (ci 46338920667, sanitizer 46338923524) | DONE (main 6a54f66: ci 46344555806, sanitizer 46344555763 green) |
| P3-EVAL-ORIGIN-SATURATION | `wip/p3-eval-origin-saturation` 382fe33 (its RANGE-COPIES commits are already on `main`) | fix committed, evidence at GREEN (REFACTOR and done missing); CI green on the branch (ci 46338930751, sanitizer 46338933400, ubuntu); not merged because REFACTOR/done are missing | merge `main`, check `test_evaluate_invariants_property.cpp`, `tdd.py refactor`, `tdd.py done --commit <sha>`, offload |
| P3-EVAL-DOUBLE-ROUNDING | drafts on `wip/handoff` (`handoff/drafts/`) | TODO, not started; plan: root distances as [lo, hi] intervals rounded outward (TwoSum, `nextafter`) so a gap is an upper bound | `tdd.py start`, move the test drafts into `tests/` |
| P3-CALENDAR-SCALE-OVERFLOW | `wip/p3-calendar-scale-overflow` b80166f (WIP commit on `main` 8133b84) | fix + tests committed as WIP; evidence has 2 RED, no GREEN; CI green on the WIP commit (ci 46338993765, sanitizer 46338996624, ubuntu), but the GREEN evidence is not recorded yet, so it is not merged | if green: `tdd.py green P3-CALENDAR-SCALE-OVERFLOW -- bash -c 'cmake --build --preset debug -j4 && ctest --preset debug -j4 -R "calendar\|owner\|outer_forced\|D-20\|regression\|PL-\|Alg 7\|2\^52"'`, REFACTOR (`find_atoms` to use `calendar_scale_saturating`), done, merge `main`, offload |
| P4-PROPERTY-OUTER | merged into `main` (6a54f66, from 0b4d61f) | split CI-verified: longest Lemma 8 item 136.83 s on ubuntu ci (debug), 106 items passed (ci 46338982435, sanitizer 46338986132); REFACTOR/done not re-recorded after the split | DONE (main 6a54f66: ci 46344555806, sanitizer 46344555763 green) |
| P4-COVERAGE | `wip/coverage-main` f332e1f | coverage workflow committed (dispatch, and push to `wip/coverage-*`), no TDD evidence | start the TDD cycle; decide what the workflow must prove |

Notes for resuming:
- Lead helper scripts (integrate, auto-integrate, verify-push) are on `wip/handoff`
  (`handoff/tools/`, paths replaced by `SSSP_ROOT` / `SSSP_LEAD_STATE`); `handoff/README.md`
  explains them. `scripts/ci/offload.sh <name>` and `scripts/ci/wait.py` are on `main`.
- Keep the machine awake during local runs; a sleep invalidates timings.
- Run only the task's own tests locally; the full gate runs on GitHub Actions.
- Integrate the CI-tested SHA, not a later branch tip.
- Local-only files are not in git by design: `.claude/settings.local.json`, the Japanese reply
  hook under `.claude/local-hooks/`, `.tdd/runtime/`, `.cache/paper/` (fetch with
  `scripts/fetch_paper.sh`).

## Next tasks (after the branches above)
1. P4-DIFF-MODE-B (P5-EXP-THRESHOLDS is on `main`) with the four `q03_threshold_settings()` (hand-off in the P5-EXP-THRESHOLDS
   evidence and report: use `clustered()` inputs with >= 32-vertex clusters).
2. New task needed: run Alg 7 keys and Sec 8 `scaled_distance` in a wide integer so that
   uint64 inputs with max R >= 2^56 do not throw (Q-85 is only partly met by P3-CALENDAR-SCALE-OVERFLOW);
   the task branches still have `scaled_double` in `outer_states.cpp`, which throws when 2^7 w is not
   finite; `main` removed it in 2d13ec0 (exact deletion test), so re-check after integrating.
3. P3-OUTER-DEDUP (also replace the two `D-?` notes in `src/paper/outer/outer_states.hpp`
   with D-32), P4-SC14-UNALIGNED, P4-COVERAGE.
4. P6-BENCH-STANDARD and P6-SCALING on an idle local machine (Release preset), then
   P6-FALLBACK-SHARE-DENOM (Q-82), P6-REPORT (fill `docs/reports/reproduction.md`), P7-README,
   P7-RELEASE.

## Known issues
- Mode A outer threshold `N > L_N^64` is false for every `N < 2^64`; Mode A always takes the
  recorded outer base case on feasible inputs. Mode B is used to run the outer construction.
- Rows still GREEN because of known defects (see PAPER_MAPPING): Evaluate, Scan, Lemma 4.6,
  Sec 4.3 slot/origin (double rounding, origin saturation), Alg 8 l.8-17 (D-20 calendars throw
  on inputs whose distances fit).
- Open questions that affect the report: Q-82 (fallback share denominator), Q-86, Q-87,
  Q-88, Q-89, Q-90, Q-91.

<!-- AUTO:precompact -->
## Automatic snapshot (PreCompact)

- Generated: 2026-11-30T12:07:36+09:00
- trigger: auto

### Completed tasks

- 123 tasks (last 10: P4-RANDOMIZED, P4-SLOW-LABELS, P5-EXP-LOCAL, P5-EXP-NAMEROUTES, P5-EXP-PARAMS, P5-EXP-THRESHOLDS, P5-LOCAL-UNIFY, P5-PRACTICAL-LOCAL-BENCH, P5-PRACTICAL-LOCAL, P6-SCALING-TOOL)

### Active tasks

- none

### Open problems

- Stop gate left unresolved issues: see .tdd/runtime/stop_gate_unresolved.md

### Inconclusive checks (timed out; not a test failure)

- `unit` (ctest exceeded the remaining time of 120s); re-run to get a verdict: `ctest --test-dir build/debug -L '^unit$' -LE bench --output-on-failure --timeout 60`

### TDD state and next commands

- Finally run `make verify`

### Last commit

- 5b8e86c docs(tasks): close P5-EXP-THRESHOLDS (main 7214201 ci 46338916012, branch sanitizer 46333261653); record three merges and the branch CI of the unmerged tasks (3 minutes ago)

### PAPER_MAPPING.md excerpt

```
# Mapping Table Between the Paper and the Implementation (arXiv 2611.34911v1)
English | [日本語](PAPER_MAPPING.ja.md)
Maps each item of the paper (definitions, lemmas, theorems, algorithms, key constants) to modules, tests, Mode, status and deviations.
The table format follows `.claude/skills/paper-reproduction/SKILL.md`. Line numbers `l.NNN` refer to `.cache/paper/2611.34911v1.txt` (pdftotext). The paper text is not reproduced; everything is written as paraphrase.
- Source documents: `docs/research/01_preliminaries_primitives.md` (hereafter 01), `02_ordered_hierarchy_local.md` (02), `03_pivots_aux_outer.md` (03), `thresholds.md`.
- Ambiguous points are collected in `docs/research/open-questions.md` (Q-xx). The "Deviations" in this table are D-xx (listed below the tables).
- Status: TODO / RED / GREEN / VERIFIED / DEVIATES (as defined in the SKILL). In addition, rows that have been started but whose RED evidence is not yet complete are marked **IN_PROGRESS** (a provisional value, replaced once the row reaches RED).
- Mode: A = `src/paper/`, B = `src/experimental/paper_experimental/`. "A, B" means that Mode B uses the same component with different parameters (ADR 0003: components are shared through explicit common components).
## 0. Naming unification
Where the module proposals in the three analysis documents disagreed on names or locations, they were unified as follows.
```
<!-- /AUTO -->
