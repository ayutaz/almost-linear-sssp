# Reproduction report

**English** | [日本語](reproduction.ja.md) | [简体中文](reproduction.zh-CN.md)

## P8 follow-up (2026-12-03)

P8 repairs and finite model/semantic checks are recorded in the [scoped results](p8-results.md). The registered main study and final CI/sanitizer gates succeeded on GitHub Actions: all 480 main processes completed with zero failures or missing processes. The accepted pilot and its four failed million-vertex cases remain separate. General-real correctness, termination and the complete expected-work ledger remain unresolved. This does not establish full paper reproduction.

## Previous standard-study assessment (2026-12-02, analysis complete)

The planned origin/calendar, outward-rounded double-gap (D-35) and wide uint64 scaled-key
(D-36) repairs are integrated locally. Measured correctness evidence and its limitations
are reconciled in [correctness-review](correctness-review.md). Combined 2c44d5d passed ci
46726448088 / sanitizer 46726454516; real-tool source 2cf8ceb passed ci 46733989041 /
sanitizer 46733996187 with identical C++/build inputs. Debug Python recorded 988 passes /
2 conditional skips, and Release interoperability 104 passes / no skips.

| Mode | Current behavior | What a result can establish |
|---|---|---|
| A | `paper-faithful` uses the recorded scan base case on feasible inputs; `paper-faithful-d1` uses its D-1 heap variant | Base-case behavior and preprocessing/restoration costs; the outer construction is unreachable at these sizes |
| B | `paper-experimental` is registered with four named Q-03 settings and recorded solver seed; it exercises the shared construction with changed thresholds | Results for those settings and accepted inputs; no reference replacement on a rejected input |
| C | `practical-local` is registered for uint64 and records its direct/trivial fallbacks | A practical algorithm, without the paper's complexity claim |
| Baselines | Four Dijkstra variants are timed; Bellman–Ford remains an oracle | A separate comparison, not a substitute for an unimplemented paper component |

### Implementation and verification scope

The live [mapping](../PAPER_MAPPING.md) retains the following classifications over its
92 component rows; the separate 16-row threshold table is excluded. There are zero TODO
rows. VERIFIED means recorded independent-oracle and property checks, with each row's
scope and deviations retained. Two VERIFIED rows cover only the base branch. GREEN does
not imply a currently unfixed counterexample: it also records incomplete verification
and numerical/model caveats. These counts are not confidence percentages or theorem proofs.

| Area | Rows | VERIFIED | GREEN | DEVIATES |
|---|---:|---:|---:|---:|
| Sec 1–2 | 6 | 1 | 5 | 0 |
| Sec 3 | 15 | 8 | 7 | 0 |
| Sec 4 | 11 | 0 | 11 | 0 |
| Sec 5 | 23 | 18 | 5 | 0 |
| Sec 6 | 12 | 7 | 5 | 0 |
| Sec 7 | 13 | 13 | 0 | 0 |
| Sec 8 | 12 | 6 | 5 | 1 |
| **total** | **92** | **53** | **38** | **1** |

The D register is separate from these status counts. Recent D-35 uses outward-rounded
double gaps; it removes the recorded underestimation counterexample but can increase
evaluator work. D-36 preserves uint64 auxiliary calendar/outer coordinates in UInt128
at the valid-AuxGraph boundary, with extra reconstruction work/storage and remaining
upstream representation limits. Both are numerical representations outside the opaque-real
model. D-1 changes the Mode A heap variant's base-case bound, and Mode B changes thresholds;
their measured behavior does not establish the original theorem. See the
[current correctness evidence](correctness-review.md) for repair checks and open questions.

### Standard measurement

Standard Actions [46740690109](https://github.com/ayutaz/almost-linear-sssp/actions/runs/46740690109)
completed all 32 measurement jobs on exact gated source 2cf8ceb; the report job later failed after hosted-runner communication loss. Its planned scope is eight families, three variable
integer weight distributions plus the two families' built-in weights, and 32 distinct
family/weight/degree curves. Nominal sizes are 100, 1000, 10000, 100000 and 1000000.
Each complete curve stays on one VM with all algorithms/settings and both checked builds.
There are 3456 planned, attempted and finished processes: 3130 complete and 326 failed
(262 exit-5 allocation failures under the 6000MiB virtual-address cap, 64 exit-124 timeouts).
Partial, interrupted and missing counts are zero. The 64 explicit scan-size exclusions remain separate. The workflow override is 120s per process and 6000MiB;
partial, timed-out, interrupted and failed processes remain visible in the inventory.

Timing uses Release with diagnostics OFF: one warm-up and five trials at each of two
sources. Counters use a separate diagnostics-ON build, three trials at each source.
Graph generation and verification are outside solver time; end-to-end includes the solver's
preprocessing and tree phases. The reference runner uses binary-heap Dijkstra plus an
exact integer shortest-path-tree certificate. The independent Bellman–Ford/rational test
evidence is separate. Ten nominal timing samples do not meet the 20-sample tail criterion,
so p95 remains descriptive. RNG seed 1 conditions the solver timings; this is not an
expected-runtime experiment over randomized seeds.

Whole-standard analysis is complete. Analysis-only [run 46792837251](https://github.com/ayutaz/almost-linear-sssp/actions/runs/46792837251), attempt 1, used analysis source `de5ef23119964345ef75ea0ceb362b5e563aa913` and re-audited the exact 32 original measurement artifacts from source `2cf8ceb0dfac1eecf55f4e9b6823eb70720e557c` / run 46740690109 / attempt 1. No measurement was restarted and no attempts were pooled. All 32 fresh inventories match the originals; checked-binary ZIP/tar/member hashes and all six inner file hashes were verified without executing the binaries during replay.

The [scaling report](scaling.md) now presents the observed results, model coefficients, uncertainty and explicit refusals. All seven computed CSVs are retained losslessly in the [analysis package](../../results/summary/standard/analysis/README.md), with original byte hashes, columns, logical rows and quoted newlines preserved. Bootstrap settings remain 10000 resamples / seed 20261127. The preselected ER/constant/d4 comparison includes all eleven variants. The two small-threshold Mode B settings still have only three complete timing sizes and therefore refuse timing fits; their four diagnostics sizes do not replace Release observations.

These are exploratory GitHub shared-VM observations conditional on graph seed 1 and solver seed 1. They support no dedicated-machine performance decision or expected-time theorem claim. Feasible Mode A measurements remain base-case measurements; Mode B changes thresholds. Per-reason fallback volumes and original/contracted denominators accompany the results.

The original report job 143117586614 failed after runner communication loss; its cause remains unknown. First replay 46792118142 also failed at startup with `ModuleNotFoundError: bench`, before audit or analysis. Both failures remain recorded. The corrected analysis source passed 170 related portable tests, full CI 46792835194, sanitizer 46792839352 and the actual replay. It is integrated in `a94ae65`. The [independent-agent contract review](../../results/summary/standard/analysis/contract-review.json) is scoped to analysis/replay correctness, not human review, scientific performance certification or theorem proof.

### Verification and review

Coverage 68277c2 / 46743115824 passed all 1650 CTest items and accepted 10268/10791
unique src/paper executable lines (95.15%), retaining 523 unhit lines. The mapping-only
universe retained the full denominator; no additional paper line was absent from the
measured profile. The 214 global hash warnings remain visible. See the
[coverage gaps and provenance](correctness-review.md#accepted-unique-line-coverage).
Current caveats are in the [question register](../research/open-questions.md), including
non-dyadic double rejection, numeric/model deviations and outer t=1. The separate
[independent-agent review](../reviews/P4-REVIEW-outer-mode-b-20261202.md) records a scoped
PASS for full Sec 8.2/8.3, all four Q-03 settings and D-35/D-36 at frozen source
`eb0ae581dd6dc2228fa3c6c03cdbb53f39f4a9e0`. Task 46779867270 passed 11/11 original and
11/11 restored checks and detected 4/4 built mutations, with all original hashes restored.
Exact-source ci 46779866161 (eight jobs) and sanitizer 46779870205 (four jobs) both succeeded;
the tested source is integrated in f1bd2b0. Earlier 2/4 and 3/4 attempts remain failed mutation
checks in the dedicated report. This is agent review, not human review or an all-input proof.
Historical review verdicts remain attached to their original snapshots.

### Early curve checkpoint (historical)

`ba--constant--d16`, source 2cf8ceb / run 46740690109 / artifact 15542291977:
108 planned, attempted and finished processes; 98 complete, 10 memory-limit failures,
zero partial/interrupted/missing. The two excluded million-vertex scan jobs are separate.
The audited set has 882 successful records (including warm-ups) and 10 untimed failures;
490 non-warm-up timing observations and 294 diagnostics observations are usable.
All eleven algorithm/setting variants have both builds at four or more sizes, including
100–100000. These observations are not the completed 32-curve study or a fitted result.

At n=1000000, practical-local and all four Mode B settings failed in both builds under
the 6000MiB `ulimit -v` virtual-address-space cap. This does not measure their peak RSS
or establish a solver-only memory requirement. The VM reports AMD EPYC 7763, four logical
two physical cores, Ubuntu 26.04.1 LTS / Linux 7.0.0-1020-azure. Power/thermal fields are
unknown. Archive source/clean flags and all six build-file hashes were checked.

### Full process-accounting checkpoint

The [cohort manifest](../../results/summary/standard/cohort.json) now covers all 32 planned
curves from the same source/run/attempt: 3456 planned, attempted and finished processes,
3130 complete and 326 failed (262 exit-5 allocation failures under the virtual-address cap,
64 exit-124 timeouts), with zero partial/interrupted/missing. The 64 explicit size exclusions
remain separate. The original re-audit passed, but the report job subsequently failed; these are process/accounting
records, not fitted timings.

All 32 curve ZIP digests match GitHub's declared digests, and the archived inventory bytes
are exact. The [binary manifest](../../results/summary/standard/binary-manifest.json) retains
six checked file hashes, all independently rechecked in the saved archive without executing
the binaries locally. The completed [scaling report](scaling.md) presents the separately computed results.

## Archived draft and intermediate checkpoints

The material below preserves the original 6a54f66 snapshot and subsequent checkpoint
notes. Its pending states and empty result tables describe those earlier snapshots;
use the assessment above for current state. The snapshot body is retained unchanged.

## Important changes after the 2026-11-30 snapshot

As of 2026-12-02, origin saturation (382fe33, tested cb795f8; ci 46668717385 / sanitizer 46668724620) and calendar auxiliary overflow (b80166f, tested e2f2f61; ci 46669499057 / sanitizer 46669507887) are in remote main e7c63e8. Double gap rounding (46f8f18, tested a9560bd) passed 26 targeted items including 600 exact-reference evaluations, full ci 46681686728 and sanitizer 46681696574, and is integrated in local main 2e2fe4e (D-35, ADR 0009). Combined-main publication/validation is pending. Wider Alg 7/8 scaled keys remain open; the 128-bit primitive prerequisite 64cbc25 has passed 134 targeted items and full ci 46684272252 / sanitizer 46684279426, and is integrated locally in cbc6630. Measurement preparation 132a679 passed ci 46672965164 and sanitizer 46672974662 and is integrated locally. Mode B WIP e0c84b4 passed 95 targeted items (four settings, every family, 20 solver seeds, two weight types, clusters and existing Q-63/64 checks). The expanded test snapshot ddb6b3e passed full ci 46691984229 and sanitizer 46691992397 and is integrated locally in 7ac801d; actual temporary mutations were detected 3/3. PL-10 retained 134 verified returns and 6 rejected inputs, not 140 successes. The body below preserves the earlier snapshot. Standard benchmarks remain unmeasured; smoke 46680753730 only validates the pipeline. At the user's request, forthcoming timings will be labelled exploratory GitHub Actions shared-VM observations, not dedicated-machine performance or theoretical evidence.

Targeted checkpoints (full gates pending): 42383f2 / Actions 46707103402 passed 12 wide-key/range items, including exact representable 2^62 paths, PL-7/PL-11 and genuine physical-overflow rejection. f7a91f7 / Actions 46707293822 checked 395 candidates, of which 300 had actual unaligned blocks, and completed 1,185 exact distance/tree checks at three sources per candidate. Exact P=1 route names isolate Sec 8.2; this is not a NameRoutes random-search trial. It detected 2/2 evaluator/parent mutations with restored source hashes. The strict double property recorded 600 evaluations / 13,096 vertex evaluations and maximum relative error 4.39043e-16, with unchanged hop-based tolerance. Mode B benchmark registration (79087f9, ci 46707632965 / sanitizer 46707639532) and coverage-accounting preparation (7002050, ci 46704429788 / sanitizer 46704437143) have passed their full gates and are integrated locally. Standard timings and final project coverage remain unmeasured.

SC-14 closure: f7a91f7 passed full ci 46708286668 and sanitizer 46708293153 and was integrated locally in c0f9abf. The earlier targeted-only wording above is a prior checkpoint; combined-source validation and final coverage remain separate.

Wide-key closure: d328081 passed both 55-item phases in 46718600103, full ci 46718598483 and sanitizer 46718603875, then integrated locally in 747e769. At the valid-AuxGraph uint64 boundary, exact R is reconstructed from original T' edges and UInt128 keys/coordinates preserve scaled J and metadata through Sec 8 (D-36 / ADR 0010). The former D-20 integer calendar limit is superseded. Upstream projected-routing limits and double rejection conditions remain caveats; combined-source validation, final coverage and standard timings remain pending.

**Status: draft for task P6-REPORT.** The structure and the settled content are written; every
measured result is `not measured`. Nothing in this report is an estimate.

State: `main` at 6a54f66 (2026-11-30), which is also the last code change; the CI of that push was
still running when this was written. Sources: `docs/PAPER_MAPPING.md` (Status column and the D
table), `docs/research/open-questions.md`, `docs/TASKS.md`, `docs/PROGRESS.md`, `docs/reviews/`,
`docs/design/benchmark_protocol.md`. Statuses below are copied from `PAPER_MAPPING.md`; if they
change, regenerate the affected sections. Work that exists only on task branches is not a result
of this report; it is listed with its state in 7.3.

## 1. Subject

- Paper: "Linear Single-Source Shortest Path, Almost" (Gholami, Hajiaghayi), arXiv:2611.34911, **v1 only**.
  Scope: SSSP on undirected graphs with finite non-negative real weights; claimed expected time
  O(m + n log log log n). A later version, if one appears, needs an ADR before it is followed.
- The paper is not redistributable (arXiv non-exclusive licence; ADR 0005). It is not in the repository.
  This report cites it only by section, lemma, algorithm and line number (`l.NNN` of the local text
  extraction). It quotes no passage.
- This project implements the algorithm in three modes (ADR 0003, section 2.1). Baselines
  (Dijkstra family, Bellman–Ford oracle) are in `src/baseline/`.
- **Every component of the paper, including the outer construction (Algorithm 8 l.8–17), is on
  `main`** (P3-OUTER-PIPELINE). With the paper's own constants the outer construction is never
  reached: the outer threshold N > L_N^64 is false for every N < 2^64, so Mode A always takes the
  recorded base case (Algorithm 8 l.4–7). The outer construction is exercised only in Mode B, with
  lowered thresholds (D-7). See section 5.

## 2. What was reproduced

### 2.1 Modes and what each one runs

| Mode | Directory | What it is | Outer construction (Alg 8 l.8–17) | Benchmark name |
|---|---|---|---|---|
| A, paper-faithful | `src/paper/` | Only the paper's steps, with the paper's thresholds and constants. Deviations are recorded (section 3) | Implemented and wired with the paper's constants (Q-04), but not reached for N < 2^64; every call takes the base case and records a `FallbackRecord` | `paper-faithful` (scan base case), `paper-faithful-d1` (D-1, binary-heap base case) |
| B, paper-experimental | `src/experimental/paper_experimental/` | The same shared code as Mode A (one implementation, Q-04) with time-only constants changed through `PaperParams`: thresholds and separator size (D-7), NameRoutes factors (D-17), retry cap (D-10). Local variants D-8 and D-11. Constants that affect correctness cannot be changed | Runs when forced through `PaperParams`. The named Q-03 threshold settings (`q03_threshold_settings`, P5-EXP-THRESHOLDS) run the outer and the local radial constructions on feasible sizes; the branch taken is recorded in Diagnostics (`mode_b.branch.*`, `mode_b.local.*`). An input whose correctness cannot be established is a failure; no other search is substituted | `paper-experimental` is a reserved schema name; it is **not registered** in the benchmark runner on `main` |
| C, practical-optimized | `src/experimental/practical/` | `practical-local` (`practical::local_sssp`): a practical SSSP built on the local hierarchy and Evaluate. Not the paper's algorithm; it has no outer construction and does not claim the complexity of Theorem 1 | None | `practical-local` (uint64 only in the runner) |

Mode B results are not results of "the paper's algorithm": D-7 changes the thresholds, and the
linearity claim no longer holds under D-7 (`PAPER_MAPPING.md` D-7). Mode C contains steps the paper
does not have. Neither is called a reproduction of the paper in this report.

### 2.2 Components: summary

Status vocabulary (from `PAPER_MAPPING.md`): VERIFIED = differential test against an independent
oracle (for a full SSSP, also shortest-path-tree verification) plus property tests for components;
GREEN = unit tests pass, but the VERIFIED condition is not met (sometimes because of a known defect,
2.3); DEVIATES = implemented with a recorded deviation; TODO = not implemented. "Mode" is the mode
that contains the component ("A, B" = shared by Mode A and Mode B, ADR 0003).

Totals over the 92 rows of 2.5: VERIFIED 53 (including 2 "base branch only"), GREEN 38, DEVIATES 1,
TODO 0. The threshold table (`PAPER_MAPPING.md` section 2) is not repeated in 2.5 and is counted in
the last row of the table below: 16 rows, including the Mode B threshold-settings row added in
P5-EXP-THRESHOLDS (GREEN). One of the 16 rows has a split status (GREEN for fib_heap, VERIFIED for
mst, forest_queries and split_findmin) and is not counted in the two columns.

| Section | Rows | VERIFIED | GREEN | DEVIATES |
|---|---|---|---|---|
| Sec 1–2 | 6 | 1 (base branch only) | 5 | 0 |
| Sec 3 | 15 | 8 | 7 | 0 |
| Sec 4 | 11 | 0 | 11 | 0 |
| Sec 5 | 23 | 18 | 5 | 0 |
| Sec 6 | 12 | 7 | 5 | 0 |
| Sec 7 | 13 | 13 | 0 | 0 |
| Sec 8 | 12 | 6 (1 base branch only) | 5 | 1 |
| Threshold table (`PAPER_MAPPING.md` section 2) | 16 | 2 | 13 | 0 |

Independent reviews (verdicts as the reviewers recorded them; no re-review has been run after the
fixes):

| Section | Review report | Review verdict | Where the findings stand on `main` |
|---|---|---|---|
| Sec 1–2 | none | n/a | Sec 2 items are covered by the owner-model review below |
| Sec 3 | `docs/reviews/P4-REVIEW-owner-model.md` | FAIL (one contract violation, no wrong value found) | see Sec 6–7 |
| Sec 4 | `docs/reviews/P4-REVIEW-hierarchy.md` | FAIL | F-1 (double gaps, wrong distance) and F-4 (uint64 origin rule, `logic_error` on valid input) are open; F-2 and F-3 (invalid input only) fixed in P3-NORMALIZE-INVALID |
| Sec 5 | `docs/reviews/P4-REVIEW-local.md` | FAIL | Counterexample 1 (`overflow_error`): Q-83 decided, fixed in P3-EVAL-RANGE-COPIES (on `main`, e031252). Counterexample 2 (double Evaluate below the true distance): P3-EVAL-DOUBLE-ROUNDING not started |
| Sec 6–7 | `docs/reviews/P4-REVIEW-owner-model.md` | FAIL (same report) | F-1 (D-20 calendars throw inside the stated range): the fix P3-CALENDAR-SCALE-OVERFLOW is not on `main`. F-2: Q-81 decided. F-3 (double radius test): fixed in P3-ESTIMATE-RADIUS-DOUBLE |
| Sec 8 | `docs/reviews/P4-REVIEW-outer.md` | PASS for the public entry and the base-case path (reviewed at 552b3de) | Items 10 and 12 (Sec 8.1 double deletion test) fixed in P3-OUTER-DELETE-DOUBLE; item 16 is Q-82. The outer pipeline (Alg 8 l.8–17) and the Sec 8.2 assembly were out of scope and have not been reviewed independently |

### 2.3 Components with known defects (GREEN)

| Component | Defect | Task |
|---|---|---|
| Sec 4.2, Lemma 4.4 and Lemma 4.5 | double gap rounding gives a wrong distance (P4-REVIEW-hierarchy F-1) | P3-EVAL-DOUBLE-ROUNDING |
| Sec 4.3 (l.781–832) slots, deadlines, runs | uint64 saturated origin comparison throws `std::logic_error` on a valid input (P4-REVIEW-hierarchy F-4) | P3-EVAL-ORIGIN-SATURATION |
| Sec 4.3, Algorithm 2 Scan | suspected source of the double error of P4-REVIEW-local counterexample 2 (root cause to be confirmed); F-4 | P3-EVAL-DOUBLE-ROUNDING, P3-EVAL-ORIGIN-SATURATION |
| Sec 4.3, Algorithm 3 Evaluate | wrong value (below the true distance) for full-precision double (P4-REVIEW-local counterexample 2); F-4. The row stays GREEN for these two. (Counterexample 1, a state copy outside the range raising `overflow_error` although every d[u]+w fits, Q-83, is fixed on `main` in e031252) | P3-EVAL-DOUBLE-ROUNDING, P3-EVAL-ORIGIN-SATURATION |
| Sec 4.3, Lemma 4.6 | double gap rounding gives a wrong distance (F-1) | P3-EVAL-DOUBLE-ROUNDING |
| Sec 8.2 and Lemma 8.4 | distances on unaligned inputs are not checked end to end (Q-79, Open) | P4-SC14-UNALIGNED |
| Sec 8.3, Algorithm 8 l.8–17 outer construction | D-20 throws on auxiliary calendar quantities for inputs whose distances fit (minimal counterexample: one edge of 2^55, b = 3), against the overflow rule (Q-85) | P3-CALENDAR-SCALE-OVERFLOW; P3-WIDE-SCALED-KEYS for max R ≥ 2^56 |

Wrong values are known only for `double` (Sec 4). For uint64 no wrong value has been found; the
defects there are exceptions on valid inputs. The other GREEN rows have no known defect; their
reason is in the last column of 2.5.

### 2.4 Changes on `main` since the previous draft

| Task | Paper location | Change | Effect on the status | Task status in `docs/TASKS.md` |
|---|---|---|---|---|
| P3-OUTER-PIPELINE | Alg 8 l.8–17 | Outer construction `outer_construction` (`src/paper/outer/shortest_paths`); Mode A wired with the paper's constants (unreachable), Mode B forced through `PaperParams`; differential tests PL-4–PL-11 against Bellman–Ford and baseline Dijkstra | TODO → GREEN (D-20, 2.3) | DONE (b9a3f76; ci 45979821820, sanitizer 45979821739 green) |
| P4-SANITIZER | — | Full suite under the sanitizer preset, including the Mode B forced-outer test `tests/differential/paper_experimental/test_outer_forced_vs_dijkstra.cpp` | — | DONE (sanitizer run 45979821739 on b9a3f76: success) |
| P3-OUTER-DELETE-DOUBLE | Sec 8.1 l.1967 | Exact deletion test for double (error-free expansion), no `overflow_error`; D-32 | Sec 8.1 and Lemma 8.1: GREEN → VERIFIED | DONE (09d7e58; `main` 8133b84: ci 46333107912, sanitizer 46333107955 green) |
| P3-ESTIMATE-RADIUS-DOUBLE | Sec 6.2, Alg 6 | double radius test holds power-of-two multiples as (value, exponent) pairs; the uint64 throw at 2^64 (Q-81) is pinned by a test | Estimate stays VERIFIED | DONE (2d65d96; `main` 8133b84: ci 46333107912, sanitizer 46333107955 green) |
| P3-NORMALIZE-INVALID | Sec 4.1, Def 4.1 l.656 | `normalize` rejects invalid arc and link lengths with `std::invalid_argument`; D-33, D-34; opened Q-90, Q-91 | Lemma 4.3 stays GREEN | DONE (8133b84; ci 46333107912, sanitizer 46333107955 green) |
| P4-PROPERTY-EVAL | Sec 4.3 | Seeded property tests of the Evaluate invariants I1–I8 with shrinking and Scan-order checks (`tests/property/paper/test_evaluate_invariants_property.cpp`) | Sec 4 rows stay GREEN (defects of 2.3) | DONE (d0bd0cf; `main` 8133b84: ci 46333107912, sanitizer 46333107955 green) |
| P5-EXP-THRESHOLDS | Sec 2 l.286, Alg 4 l.2, Alg 8 l.4, Sec 5.4 l.1206 (Mode B) | Named Q-03 threshold settings (`src/experimental/paper_experimental/thresholds.hpp: q03_threshold_settings`) run the outer construction and the local radial construction in Mode B; the branch taken is recorded in Diagnostics; differential test `tests/differential/paper_experimental/test_thresholds_vs_bellman_ford.cpp` against Bellman–Ford and `verify_sssp` | New Mode B threshold-settings row in the threshold table: GREEN (no property test yet) | DONE (7214201; push ci 46338916012 success; sanitizer evidence: branch run 46333261653) |
| P3-EVAL-RANGE-COPIES | Sec 4.3, Alg 2 l.11, Alg 8 l.15 | Implements Q-83 and Q-84: a state copy that received only offers outside the range stays without a value; `overflow_error` only for a vertex none of whose copies has a value; regression test `tests/regression/test_evaluate_range_copies.cpp` (`20261127-evaluate-range-copies`) | Evaluate stays GREEN (double rounding and origin saturation remain) | IN_PROGRESS (merged in e031252; waits for the CI of the `main` push 6a54f66) |
| P4-PROPERTY-OUTER | Sec 8.1, Lemma 8.1 and Lemma 8.3 | Property tests of the Lemma 8.1 swing and of Lemma 8.3 by exhaustive SCC equality on small inputs (`tests/property/paper/test_lemma81_swing_property.cpp`, `tests/property/paper/test_lemma83_exhaustive_property.cpp`); slow cases split into items under 150 s | Lemma 8.1 and Lemma 8.3 stay VERIFIED | IN_PROGRESS (merged in 6a54f66; waits for the CI of that push) |

Also changed in `PAPER_MAPPING.md` since the previous draft: Sec 4.3 slots and Lemma 4.6 went from
VERIFIED back to GREEN (review findings F-1, F-4).

### 2.5 Component table

Generated from the rows of `PAPER_MAPPING.md` section 1. Evidence per row is in the "Tests" and
"Review" lines of each subsection and in the full row of `docs/PAPER_MAPPING.md`. "Not met" in the
last column means: the VERIFIED condition is not met yet and no defect is known.

#### Sec 1–2 Main theorem and preliminaries

Tests: unit, property, differential (Theorem 1, base branch). Review: Sec 2 items in `reviews/P4-REVIEW-owner-model.md` (PASS).

| Paper item | Mode | Status | Why GREEN, or task |
|---|---|---|---|
| Sec 1, Theorem 1 (l.91, proof l.2160) | A | VERIFIED (base branch only) | Mode A takes the base branch for every N < 2^64 |
| Sec 2, l.284: L_k and τ(k) | A | GREEN | Not met (unit tests) |
| Sec 2, l.286–290: size assumptions | A, B | GREEN | Not met (unit tests) |
| Sec 2, l.292–300: real computation model | A, B | GREEN | Not met (unit tests) |
| Sec 2, l.301–306: integer word operations | A, B | GREEN | Not met (unit tests against brute-force references) |
| Sec 2, l.307–310: randomness | A, B | GREEN | Not met (unit tests) |

#### Sec 3 Primitives

Tests: unit, differential, property (reference structures written in the tests). Review: `reviews/P4-REVIEW-owner-model.md`.

| Paper item | Mode | Status | Why GREEN, or task |
|---|---|---|---|
| Sec 3.1, Lemma 3.1 (l.336) | A, B | GREEN | Not met (unit tests against standard-library references) |
| Sec 3.1, Lemma 3.2 (l.351) | A, B | GREEN | Not met (unit tests against Floyd–Warshall) |
| Sec 3.2, Lemma 3.3 (l.409) | A, B | GREEN | Not met (unit tests) |
| Sec 3.2, Algorithm 1 (l.376) + Lemma 3.4 (l.437) | A, B | GREEN | Not met (unit tests) |
| Sec 3.2, Lemma 3.5 (l.457) | A, B | VERIFIED |  |
| (Supplement, 01-A12; not in the paper) spanning forest of a disconnected input | A (supplement) | VERIFIED |  |
| Sec 3.3 / use of Lemma 3.5: ordered merge events | A, B | GREEN | Not met (unit tests against a reference) |
| Alg 4 l.4, Alg 5 l.4, Alg 8 l.5: lightest edge per vertex pair | A, B | GREEN | Not met (unit tests against a `std::map` reference) |
| Sec 3.3, Lemma 3.6 (l.481) | A, B | VERIFIED |  |
| Sec 3.4, Lemma 3.7 (l.521) | A, B | VERIFIED |  |
| Sec 3.4, Lemma 3.8 (l.550) | A, B | VERIFIED |  |
| Sec 3.4, Lemma 3.9 (l.570) | A, B | VERIFIED |  |
| Sec 3.5, Lemma 3.10 (l.592) | A, B | VERIFIED |  |
| Sec 3.5, Lemma 3.11 (l.625) | A, B | VERIFIED |  |
| (Test support, not in the paper) reference split–findmin | A (test support) | GREEN | Test support only |

#### Sec 4 Evaluation of ordered hierarchies

Tests: unit (hand traces), differential against Dijkstra / Floyd–Warshall, property (I1–I8, Lemma 4.7 bounds), regression. Review: `reviews/P4-REVIEW-hierarchy.md` (FAIL, see 2.2 and 2.3).

| Paper item | Mode | Status | Why GREEN, or task |
|---|---|---|---|
| Sec 4, Definition 4.1 (l.646) | A, B | GREEN | Not met (validator unit tests) |
| Sec 4, Definition 4.2 (l.659) | A, B | GREEN (validation) | Test oracle `protected_states` not on `main` |
| (Supplement) Reference hierarchy: SCCs per threshold (02 §2.11) | A (test support) | GREEN | Test support only |
| Sec 4.1, Lemma 4.3 (l.674, l.690) | A, B | GREEN | Not met. Input checks D-33, D-34 (P3-NORMALIZE-INVALID); Q-90, Q-91 open |
| Sec 4.2, Lemma 4.4 (l.731) | A, B | GREEN | Known defect: double gap rounding (F-1). Task: P3-EVAL-DOUBLE-ROUNDING |
| Sec 4.2, Lemma 4.5 (l.758) | A, B | GREEN | Known defect: as Lemma 4.4. Task: P3-EVAL-DOUBLE-ROUNDING |
| Sec 4.3 (l.781–832): slots, deadlines, runs, supplemental offers | A, B | GREEN | Known defect: uint64 saturated origin comparison (F-4). Task: P3-EVAL-ORIGIN-SATURATION |
| Sec 4.3, Algorithm 2 (l.834) Scan | A, B | GREEN | Suspected source of the double error (counterexample 2); F-4. Tasks: P3-EVAL-DOUBLE-ROUNDING, P3-EVAL-ORIGIN-SATURATION |
| Sec 4.3, Algorithm 3 (l.866) Evaluate | A, B | GREEN | Known defects: double wrong value (counterexample 2); F-4. Stays GREEN for these two; copies outside the range (Q-83) fixed in e031252. Tasks: P3-EVAL-DOUBLE-ROUNDING, P3-EVAL-ORIGIN-SATURATION |
| Sec 4.3, Lemma 4.6 (l.885) | A, B | GREEN | Known defect: double gap rounding (F-1). Task: P3-EVAL-DOUBLE-ROUNDING |
| Sec 4.3, Lemma 4.7 (l.922) | A, B | GREEN | Not met (work counted, running time not measured) |

#### Sec 5 Local hierarchy

Tests: unit, differential, property, regression. Review: `reviews/P4-REVIEW-local.md` (FAIL, see 2.2).

| Paper item | Mode | Status | Why GREEN, or task |
|---|---|---|---|
| Sec 5.1 (l.960), Definition 5.1 (l.975) | A, B (outer uses b = L^64, Sec 7.1) | VERIFIED |  |
| Sec 5.1, Lemma 5.2 (l.993) | A, B | VERIFIED |  |
| Sec 5.1, Lemma 5.3 (l.1011) | A, B | VERIFIED |  |
| Sec 5.2 (l.1020–1055) edge classification, shells, windows | A, B (outer uses coordinate J and K = 16, Sec 8.1) | GREEN | Not met |
| Sec 5.2, Definition 5.4 (l.1056) | A, B | VERIFIED |  |
| Sec 5.2, Lemma 5.5 (l.1061) | A, B | VERIFIED |  |
| Sec 5.2, Lemma 5.6 (l.1074) | A, B | VERIFIED |  |
| Sec 5.2, Lemma 5.7 (l.1084) | A, B | VERIFIED |  |
| Sec 5.3 (l.1109), Lemma 5.8 (l.1131) | A, B | VERIFIED |  |
| Sec 5.3, Lemma 5.9 (l.1152) | A, B | VERIFIED |  |
| Sec 5.4 (l.1182–1243) assembly | A, B | VERIFIED |  |
| Lemma 5.10 proof, post-processing (l.1279–1293) | A, B | VERIFIED |  |
| Sec 5.4 l.1206–1243; Lemma 5.10 proof l.1265–1300 (shared core) | A (paper's rule); B when another rule is passed | VERIFIED |  |
| Sec 5.4, Algorithm 4 l.2–5 (l.1244, Sec 2 l.286–290) base case | A, B | GREEN | Not met |
| Sec 5.4, Algorithm 4 l.2 and l.6–12 + Lemma 5.10 (l.1265) | A, B | VERIFIED |  |
| Sec 5.4 l.1206–1221, Mode B (D-8) | B | VERIFIED |  |
| Sec 5.4, Mode B (D-11): exact-height assembly | B | VERIFIED |  |
| Alg 4 l.2–12, Mode B entry point | B | GREEN | Not met: no property test calls the entry point |
| Sec 5.5, Definition 5.11 (l.1303) | A, B | GREEN | Input validation only |
| Sec 5.5, Definition 5.12 (l.1308) | A, B | GREEN | Input validation only |
| Sec 5.5, Lemma 5.13 (l.1320) | A, B | VERIFIED |  |
| Sec 5.5, Lemma 5.14 (l.1342) | A, B | VERIFIED |  |
| Sec 5.5, Lemma 5.15 (l.1355) | A, B | VERIFIED |  |

#### Sec 6 Pivot route certificates

Tests: unit, property (Las Vegas), differential. Review: `reviews/P4-REVIEW-owner-model.md`.

| Paper item | Mode | Status | Why GREEN, or task |
|---|---|---|---|
| Sec 6, Definition 6.1 (l.1368) | A, B | VERIFIED |  |
| Sec 6.1 (l.1382–1392) preprocessing and median narrowing | A, B | GREEN | Not met |
| Sec 6.1, Algorithm 5 (l.1394) NameRoutes | A, B | VERIFIED |  |
| Sec 6.1 Algorithm 5, Sec 6.2 l.1491, Lemma 6.8: Mode B entry point | B | VERIFIED |  |
| Sec 6.1, Lemma 6.2 (l.1424) | A | GREEN | Not met |
| Sec 6.1, Lemma 6.3 (l.1439) | A | GREEN | Not met |
| Sec 6.2, Algorithm 6 (l.1454) Estimate | A, B | VERIFIED |  |
| Sec 6.2, Lemma 6.4 (l.1509) | A, B | VERIFIED |  |
| Sec 6.2, Lemma 6.5 (l.1530) | A, B | GREEN | Not met |
| Sec 6.2, Lemma 6.6 (l.1542) | A, B | VERIFIED |  |
| Sec 6.2, Lemma 6.7 (l.1560) | A, B | VERIFIED |  |
| Sec 6.3, Lemma 6.8 (l.1605) | A, B | GREEN | Not met (expected O(M+N) time not measured) |

#### Sec 7 Auxiliary distances to owner pivots

Tests: unit, property, differential. Review: `reviews/P4-REVIEW-owner-model.md` (FAIL on the overflow contract, see 2.2).

| Paper item | Mode | Status | Why GREEN, or task |
|---|---|---|---|
| Sec 7.1 (l.1642–1652) edge classification | A, B | VERIFIED |  |
| Sec 7.1, Lemma 7.1 (l.1653) | A, B | VERIFIED |  |
| Sec 7.2 (l.1662–1667), Lemma 7.2 (l.1668) | A, B | VERIFIED |  |
| Sec 7.3 (l.1692–1710) pieces, grids, calendars, atoms | A, B | VERIFIED | D-20 range (review F-1, 7.1) |
| Sec 7.3, Lemma 7.3 (l.1711) | A, B | VERIFIED |  |
| Sec 7.3, Lemma 7.4 (l.1736) | A, B | VERIFIED |  |
| Sec 7.3, Lemma 7.5 (l.1751) | A, B | VERIFIED |  |
| Sec 7.3, Lemma 7.6 (l.1762) | A, B | VERIFIED |  |
| Sec 7.4 (l.1780–1841) families, runs, atom visits | A, B | VERIFIED |  |
| Sec 7.4, Algorithm 7 (l.1843) OwnerDistances | A, B | VERIFIED |  |
| Sec 7.4, Lemma 7.7 (l.1871) | A, B | VERIFIED |  |
| Sec 7.4, Lemma 7.8 (l.1919) | A, B | VERIFIED |  |
| Sec 7.4, Lemma 7.9 (l.1944) | A, B | VERIFIED |  |

#### Sec 8 Outer hierarchy and single-source algorithm

Tests: unit, property, differential, integration, regression. Review: `reviews/P4-REVIEW-outer.md` (PASS for the public entry and the base-case path; the outer pipeline was not in its scope).

| Paper item | Mode | Status | Why GREEN, or task |
|---|---|---|---|
| Sec 8.1 (l.1966–2001) outer state graph | A, B | VERIFIED | D-32 (P3-OUTER-DELETE-DOUBLE) |
| Sec 8.1, Lemma 8.1 (l.2002) | A, B | VERIFIED |  |
| Sec 8.1, Lemma 8.2 (l.2027) | A, B | VERIFIED |  |
| Sec 8.1, Lemma 8.3 (l.2053) | A, B | VERIFIED |  |
| Sec 8.2 (l.2076–2104) numerical scales and atom substitution | A | GREEN | Unaligned inputs not checked end to end (Q-79, Open). Task: P4-SC14-UNALIGNED |
| Sec 8.2, Lemma 8.4 (l.2105) | A | GREEN | Same as the Sec 8.2 row. Task: P4-SC14-UNALIGNED |
| Sec 8.3, Algorithm 8 l.2 contraction of zero-length edges | A, B | GREEN | Not met (unit and differential tests) |
| Sec 8.3, Lemma 8.5 (l.2145) | A, B | GREEN | Not met (unit and differential tests) |
| Sec 8.3, Algorithm 8 l.4–7 base case (Sec 2 l.286–288, Lemma 3.2) | A | VERIFIED |  |
| Sec 8.3, Algorithm 8 l.4–7 base case, binary-heap variant | A (D-1) | DEVIATES | Deviation D-1 (ADR 0008): binary heap instead of the scan |
| Sec 8.3, Algorithm 8 l.8–17 outer construction | A by direct call only (not reached from `paper_sssp` for N < 2^64, Q-04); B forced through `PaperParams` | GREEN | Known defect: D-20 throws on auxiliary calendar quantities (Q-85). Task: P3-CALENDAR-SCALE-OVERFLOW |
| Sec 8.3, Algorithm 8 l.2–7 (l.2167) ShortestPaths entry point | A | VERIFIED (base branch only) |  |

## 3. Deviations from the paper

Full list with descriptions, status and related questions: `docs/PAPER_MAPPING.md` section 3. Decisions
that constrain future work are ADRs in `docs/adr/`; the only ADR on a structural deviation so far is
[ADR 0008](../adr/0008-mode-a-outer-base-case-variants.md) (D-1). Related: [ADR 0003](../adr/0003-three-implementation-modes.md)
(modes), [ADR 0007](../adr/0007-no-fast-math.md).

| ID | Summary | Status | Applies to |
|---|---|---|---|
| D-1 | Base case of Alg 8 l.5 by binary-heap Dijkstra (`paper-faithful-d1`) instead of the scan version | Adopted (ADR 0008) | A |
| D-2 | `std::bit_width` instead of the paper's logarithm table | Candidate (ADR required); not used | A, B |
| D-3 – D-6 | Simpler structures (segment-tree split–findmin, binary-lifting LCA/LA, binary search for the tour start, binary/4-ary heap for the Fibonacci heap) | Candidates; none is used on the paper path | A, B |
| D-7 – D-11, D-17 | Mode B parameters: thresholds and separator size, Sec 5.4 constants, H, NameRoutes retry cap and factors, exact-height assembly | Mode B (D-8 and D-11 implemented; D-10 needs agreement) | B |
| D-12 | −0.0 normalised to +0.0 | Candidate (in effect in `Len::finite`) | A, B |
| D-13 | Polynomial multiples of reals saturate instead of overflowing | Adopted (Q-38) | A, B |
| D-14, D-16 | Test-only switches (supplemental offers off; explicit block size) | Test-only | tests |
| D-15, D-19, D-22 | Signed pairs of sums materialised as one real | D-15, D-19 candidates; D-22 adopted | A, B |
| D-18 | Block index by integer division | Resolved in P3-WORD-OPS | A, B |
| D-20, D-21 | uint64 calendar range condition; Alg 7 runs in 2^7-scaled units | Adopted (D-20 conflicts with the overflow rule, Q-85) | A, B |
| D-23 – D-27 | Saturation, 128-bit exact forest lengths, double rejection rules for Sec 4 | Candidates | A, B |
| D-28 – D-30 | Same ideas for Sec 5.1 (128-bit root distances, saturated R_v, double deletion test) | D-30 adopted; D-28, D-29 candidates | A, B |
| D-31 | Class of a block MST edge by binary search over the piece table | Candidate | A, B |
| D-32 | Sec 8.1 deletion test (l.1967): an infinite right side keeps the edge, also when w = +inf | Adopted (2026-11-30) | A, B |
| D-33 | [Supplement] `normalize` checks arc and link lengths (finite, non-negative, link ≤ c0·h) and raises `std::invalid_argument` | Adopted (2026-11-30) | A, B |
| D-34 | For double, c0·h is formed by its binary expansion and rounds; exact for c0 = 2^k or 3·2^k, and every current caller has c0 ≤ 2 | Adopted (2026-11-30) | A, B |

"Candidate" means recorded in `PAPER_MAPPING.md` and not yet accepted by an ADR. Where a deviation is in
effect it is listed in the Deviations column of the component table there.

## 4. How correctness was checked

Rules: `CLAUDE.md` (correctness rules, TDD), `.claude/skills/correctness-review/SKILL.md`.

- **Differential tests** (`tests/differential/`). Each SSSP implementation is compared with an
  independent oracle (Bellman–Ford, Floyd–Warshall for small hierarchies, exact reference).
  Integer weights: exact equality. `double`: a documented tolerance
  (`Tolerance::for_path_hops`, `docs/design/numerics.md`); no tolerance was loosened to pass.
  The outer construction is compared with Bellman–Ford and baseline Dijkstra in Mode B
  (`tests/differential/paper_experimental/test_outer_forced_vs_dijkstra.cpp`, PL-4–PL-11).
- **`verify_sssp`** (`include/sssp/verify.hpp`, `src/verify/verify.cpp`). Shortest-path-tree
  verification: `dist[s] = 0`; every arc satisfies `dist[v] <= dist[u] + w`; every tree arc is tight;
  parents reach `s`; unreachable vertices are infinite. It is also applied to every benchmark trial
  (`docs/design/benchmark_protocol.md` section 5).
- **Property tests** (`tests/property/`). Used for components: invariants stated by the lemmas
  (e.g. I1–I8 of Evaluate, now also as seeded tests with shrinking in P4-PROPERTY-EVAL; Lemma 4.7
  bounds; Las Vegas behaviour of Estimate; calendar properties; Lemmas 8.1–8.3, with the Lemma 8.1 swing and an exhaustive Lemma 8.3 check on
  small inputs added in P4-PROPERTY-OUTER). Work bounds are
  counted with diagnostics on; running times are not measured here.
- **Regression tests** (`tests/regression/`). Every minimised counterexample is added before its fix,
  with a record in `tests/regression/cases/` (for example `20261127-outer-delete-double`,
  `20261127-normalize-invalid-lengths`, `20261127-evaluate-range-copies`).
- **Sanitizers.** `make sanitizer` (preset `sanitizer`) and the `sanitizer` GitHub Actions workflow.
  P4-SANITIZER: sanitizer run 45979821739 on `main` b9a3f76 succeeded on the full suite, including
  the Mode B forced-outer test. `main` 8133b84 (with 09d7e58, 2d65d96 and d0bd0cf): ci 46333107912 and
  sanitizer 46333107955 green. 7214201: push ci 46338916012 succeeded; its sanitizer evidence is the branch
  run 46333261653 (the push sanitizer run was cancelled by a later push). The CI of the push 6a54f66
  (with e031252) is still running.
- **Independent review.** Four reviews by a correctness reviewer who did not write the code
  (`docs/reviews/`, verdicts in 2.2). Not yet reviewed independently: the outer pipeline
  (Alg 8 l.8–17), the Sec 8.2 assembly, and the full Mode B differential check (P4-REVIEW and
  P4-DIFF-MODE-B are TODO). Review fuzz counts are in the reports; they are not repeated here.
- **Overflow contract** (`include/sssp/paper.hpp`; uint64 weights). A result is either exact or the call
  throws; a wrong value is never returned.
  - **Q-81** (decided): in the Estimate sample search, a path length d + w reaching 2^64 throws
    `std::overflow_error`; it is the length of an actual path, so the contract allows it. Pinned by a
    test in P3-ESTIMATE-RADIUS-DOUBLE.
  - **Q-83, Q-84** (decided): the d[u] + w of the contract is a tentative path length to the vertex
    itself. The constrained distance of a state copy is an auxiliary quantity; `overflow_error` is
    thrown only for a vertex none of whose copies has a value. Implemented in P3-EVAL-RANGE-COPIES,
    merged into `main` in e031252 (regression case `20261127-evaluate-range-copies`).
  - **Q-85** (decided): the D-20 calendar quantities are auxiliary and must not throw. The
    implementation (P3-CALENDAR-SCALE-OVERFLOW) is not on `main` yet.
- **No fast-math.** `cmake/Warnings.cmake` forces `-fno-fast-math` (ADR 0007).

## 5. Fallback handling

Rule (`CLAUDE.md`): whenever Mode A or B handles a region by direct search instead of the paper's
construction, a `FallbackRecord{reason, vertices, edges}` is pushed. Silent fallbacks are bugs.

- **Mode A, outer.** The outer threshold N > L_N^64 (Sec 2 l.286, Alg 8 l.4) first holds at
  N = 589^64 + 1, and it is false for every N < 2^64. So every `paper_sssp` call takes the base
  case (Alg 8 l.4–7) and records exactly one `FallbackRecord` with the contracted sizes (N, m'):
  `outer: N <= L_N^64 (paper base case, scan Dijkstra)` for `paper-faithful`, or
  `outer: N <= L_N^64 (paper base case, binary-heap Dijkstra, deviation D-1)` for
  `paper-faithful-d1`. This is the paper's own base case and is legal, but **a time measured on
  `paper-faithful` is the time of the zero-edge contraction, the base-case Dijkstra and the
  restoration, not of the paper's outer construction.** The outer construction is wired with the
  paper's constants (Q-04) and is unreachable at these sizes.
- **Mode A, local.** The local threshold k > 2·L_k^4 (Alg 4 l.2) first holds at k = 209,953. Smaller
  instances take the local base case and record `local: k <= 2*L_k^4 (paper base case)`. In Mode A
  this happens only when the local components are called directly, because the outer construction
  is never reached.
- **Mode B.** The outer branch records what its components record: the Alg 4 base case of each
  atom, and NameRoutes' D-10 record when the retry cap is hit. A parameter choice is not a fallback;
  it is logged as `params.*` counters (also with `SSSP_DIAGNOSTICS=0`). An unsupported parameter set
  raises `std::invalid_argument`, and exceptions of the construction propagate; no other search is
  substituted. The single-pivot run (t = 1) is the paper's construction, not a fallback (Q-72).
- **Mode C.** `practical-local` records a fallback for a one-vertex contracted source component and
  when the contracted vertex count is at most `direct_search_max_vertices` (default 16).
- **How the share is reported (Q-69).** Per reason: (sum of `vertices`) / N and (sum of `edges`) / m,
  side by side, with no total across reasons (one vertex can be in several atoms). The
  representative value is the share of the local base-case (Alg 4) reason. **A time is always
  reported together with the fallback share, in the column next to it.**
- **The denominator is not decided (Q-82, Open).** The record stores the contracted (N, m'), but
  `scripts/analyze_results.py` divides by the original n and m, so an input with many zero-length
  edges or unreachable parts shows a share far below 1 although no part ran the outer construction.
  The fix is P6-FALLBACK-SHARE-DENOM (TODO). Until then the tables show both the contracted and the
  original sizes, and shares are not compared across inputs.

## 6. Measurements

### 6.1 Method

The full procedure is `docs/design/benchmark_protocol.md` (with the schema in
`docs/design/benchmark_schema.md` and the runner in `docs/design/benchmark_runner_cli.md`). Summary:

- `release` preset only (`SSSP_DIAGNOSTICS=OFF`); counters come from a separate `release-diag` run and
  are never mixed with times.
- Same `CsrGraph`, same sources (chosen from a seed), same warm-up and repetitions for every algorithm;
  job order shuffled with a fixed seed; one process per job (peak RSS).
- Times are separated into preprocess / sssp / tree / end-to-end; graph generation and I/O are excluded.
- Warm-up: 1 (standard), 2 (full). Repetitions: 5 for development, 20 or more for published numbers.
- Every trial is verified (`verify_sssp`); a failed verification is recorded as a failure, not dropped.
- Statistics: median, mean, p95, standard deviation and n.
- Machine conditions (AC power, thermal check, load recorded before and after) and the environment
  metadata saved next to the results: protocol section 7 and the `benchmark` skill.
- GitHub-hosted runners are not used for numbers in this report.
- Algorithms registered in the runner on `main`: `dijkstra-binary`, `dijkstra-4ary`,
  `dijkstra-fibonacci`, `dijkstra-radix` (uint64 only), `bellman-ford` (oracle), `paper-faithful`,
  `paper-faithful-d1`, `practical-local` (uint64 only). `paper-experimental` (Mode B), `paper` and
  `paper-optimized` are reserved names and are not registered, so the outer construction cannot be
  run by the benchmark runner yet.

### 6.2 Results (frame only)

Environment (machine, OS, compiler, git SHA, run id): `not measured`.

Times in nanoseconds, median [p95] over n trials. Cells marked `not measured` wait for task
P6-BENCH-STANDARD (and P6-SCALING for the fits).

| Graph type / weights | n | m | Algorithm | n trials | median | mean | p95 | stddev | Fallback share, contracted (N/m') | Fallback share, original (N/n, m'/m) |
|---|---|---|---|---|---|---|---|---|---|---|
| not measured | not measured | not measured | `dijkstra-binary` | not measured | not measured | not measured | not measured | not measured | not applicable | not applicable |
| not measured | not measured | not measured | `paper-faithful` | not measured | not measured | not measured | not measured | not measured | not measured | not measured |
| not measured | not measured | not measured | `paper-faithful-d1` | not measured | not measured | not measured | not measured | not measured | not measured | not measured |
| not measured | not measured | not measured | `paper-experimental` | not measured | not measured | not measured | not measured | not measured | not measured | not measured |
| not measured | not measured | not measured | `practical-local` | not measured | not measured | not measured | not measured | not measured | not measured | not measured |

The `paper-experimental` row stays `not measured` until the name is registered in the runner.

Peak RSS: `not measured`.

Scaling fit (task P6-SCALING, tool `scripts/scaling_fit.py`, `make scaling`): at least 4 sizes over at
least 2 orders of magnitude; fitted exponent and the comparison of operation counts with
m + n log log log n: `not measured`. A fit over `paper-faithful` would describe the base case (scan or
heap Dijkstra), not the paper's bound; this must be stated beside any such result.

Speedup relative to `dijkstra-binary`: `not measured`.

No statement about the speed of the paper's algorithm is made in this draft.

## 7. Known limitations and open questions

### 7.1 Limitations

Facts of `main` today:

- The claimed O(m + n log log log n) is **not reproduced** and not measured. With the paper's
  constants the outer construction never runs on a feasible input; it runs only in Mode B, where
  D-7 lowers the thresholds and the linearity claim no longer holds.
- Known defects that keep rows GREEN are listed in 2.3. Wrong values are known only for `double` in
  Sec 4 (F-1, counterexample 2); the uint64 defects are exceptions on valid inputs (F-4, D-20).
- uint64 range: the Sec 7.3 calendars need 2^10·max R < 2^64 as a sufficient condition (D-20);
  larger inputs can raise `std::overflow_error` although their distances fit (Q-85;
  P3-CALENDAR-SCALE-OVERFLOW and P3-WIDE-SCALED-KEYS are not on `main`).
- double range: correctness is established for integer and dyadic weights only (Q-55 option A,
  Q-63). Non-dyadic doubles are mostly rejected by the outer construction (Q-87: implementer's
  report, 78 of 140 runs rejected by the equality check of Lemma 8.5).
- The unaligned blocks of Sec 8.2 are not run end to end (Q-79; P4-SC14-UNALIGNED).
- Mode B: the outer branch does not support D-8, D-11 or D-9 (Q-88); the full Mode B differential
  check (P4-DIFF-MODE-B) and the coverage report (P4-COVERAGE) are TODO.
- `practical-local` is registered for uint64 only.

### 7.2 Open questions

From `docs/research/open-questions.md` on `main`.

| ID | Subject | State |
|---|---|---|
| Q-79 | Sec 8.2 unaligned blocks cannot be run end to end (uint64 and double both blocked) | Open (P4-SC14-UNALIGNED) |
| Q-81 | Estimate sample search: d + w reaching 2^64 throws | Decided: allowed (path length) |
| Q-82 | Denominator of the fallback share | Open (P6-FALLBACK-SHARE-DENOM) |
| Q-83 | Does d[u] + w of the overflow rule include constrained distances of state copies? | Decided: no (implemented in P3-EVAL-RANGE-COPIES, e031252) |
| Q-84 | Vertices without a value when the minimum over copies is taken | Decided |
| Q-85 | D-20 calendar quantities: path lengths or auxiliary quantities? | Decided: auxiliary, must not throw (implementation not on `main`) |
| Q-86 | Numeric violations of Lemma 7.9 as `std::logic_error` or `std::domain_error` | Open |
| Q-87 | Should the double range of Mode B be stated in the documents? | Open |
| Q-88 | Mode B fixes t = 1 for NameRoutes, so D-9 cannot be used in the outer branch | Open |
| Q-89 | No library-side checker `check_outer_states` for Sec 8.1 | Open |
| Q-90 | Upper bound on the accepted c0 (Evaluate does not return for c0 = 2^30) | Open |
| Q-91 | `evaluate_normalized` and `PortionedEvaluator` do not check a hand-built `NormalizedHierarchy` | Open |
| Q-92 | Atom size versus the outer b. From the paper: every atom has fewer than b vertices (Sec 7.3 l.1708, Lemma 7.5) and Alg 4's radial branch needs N ≥ 32 (Sec 5.4 l.1206), so a radial atom needs outer b ≥ 33. How often radial atoms occur at b ≥ 64 cannot be predicted from the paper. Source: an observation in P5-EXP-THRESHOLDS (Mode B with lowered thresholds; `main` 7214201) | Open |
| Q-05 | Integer log table or `bit_width` (D-2) | Needs agreement |
| Q-43 | Multi-word integers H and j in Estimate | Needs agreement |
| Q-45 | Capping NameRoutes in Mode B (D-10) | Needs agreement |
| Q-50 | Height of a contracted node after normalisation | Needs agreement |

### 7.3 Unmerged work (not results)

These tasks have work on `wip/*` branches that is not on `main` (`docs/PROGRESS.md`, "Resume
here"). None of it is a result of this report; only the state is listed.

| Task | Branch | State |
|---|---|---|
| P3-EVAL-ORIGIN-SATURATION | `wip/p3-eval-origin-saturation` | Fix committed; evidence at GREEN (REFACTOR and done missing); CI dispatched |
| P3-CALENDAR-SCALE-OVERFLOW | `wip/p3-calendar-scale-overflow` | Fix and tests committed as WIP; evidence has RED events and no GREEN; CI dispatched |
| P3-EVAL-DOUBLE-ROUNDING | `wip/handoff` (drafts only) | Not started (TODO) |
| P4-COVERAGE | `wip/coverage-main` | Coverage workflow (dispatch only) committed; no TDD evidence (TODO) |

## 8. How to reproduce

Prerequisites: C++20 compiler, CMake, Ninja, `uv`. The paper is fetched locally (not committed).

```sh
make bootstrap                 # toolchain / dependencies check
make fetch-paper               # paper text into .cache/paper/ (git-ignored)

# build and test (preset ci: -Werror)
make PRESET=ci build
ctest --preset ci
make test-differential PRESET=ci
make test-property PRESET=ci
make test-regression PRESET=ci
make sanitizer                 # ASan/UBSan preset

# full local gate
make verify

# benchmarks (release preset, idle machine; see the protocol)
cmake --preset release && cmake --build --preset release -j
make benchmark-smoke           # quick sanity
make benchmark                 # standard suite
make benchmark-full            # large graphs
make report                    # aggregation and figures
make scaling                   # scaling fit
```

A benchmark run is valid only under the conditions of `docs/design/benchmark_protocol.md` section 7
(idle machine, AC power, no thermal limit). Run ids and the commit SHA of the measured build go with
the results.
