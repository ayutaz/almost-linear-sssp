# Documentation guide

**English** | [日本語](README.ja.md) | [简体中文](README.zh-CN.md)

## P8 follow-up (2026-12-03)

P8 repairs and finite model/semantic checks are recorded in the [scoped results](reports/p8-results.md). The registered main study and final CI/sanitizer gates succeeded on GitHub Actions: all 480 main processes completed with zero failures or missing processes. The accepted pilot and its four failed million-vertex cases remain separate. General-real correctness, termination and the complete expected-work ledger remain unresolved. This does not establish full paper reproduction. The earlier 95.15% line-coverage result belongs to its original snapshot; P8 coverage was not remeasured.

This page explains what lives under `docs/`, who each part is for, and the order to read it in.
For the project overview, see the [top-level README](../README.md).

Most documents exist in three languages, side by side: English (`<name>.md`), Japanese
(`<name>.ja.md`) and Simplified Chinese (`<name>.zh-CN.md`). The [Languages](#languages) section
lists which documents are in English only. File names, section numbers, commands and identifiers
are the same in every language.

## Where to start

| If you want to… | Read, in this order |
|---|---|
| understand what the project found so far | [../README.md](../README.md) → [research/thresholds.md](research/thresholds.md) §2–§3 → [ADR 0003](adr/0003-three-implementation-modes.md) → [ADR 0008](adr/0008-mode-a-outer-base-case-variants.md) |
| see what was reproduced and how well it is checked | [PAPER_MAPPING.md](PAPER_MAPPING.md) → [reviews/](reviews/) → [reports/reproduction.md](reports/reproduction.md) |
| see what is done and what is next | [PROGRESS.md](PROGRESS.md) → [TASKS.md](TASKS.md) |
| implement a part of the paper | [research/README.md](research/README.md) → the note for your section → [PAPER_MAPPING.md](PAPER_MAPPING.md) → [research/open-questions.md](research/open-questions.md) → [tdd/README.md](tdd/README.md) |
| work on graphs, baselines or verification | [design/graph_library.md](design/graph_library.md), [design/baselines.md](design/baselines.md), [design/numerics.md](design/numerics.md) |
| run or review benchmarks | [design/benchmark_protocol.md](design/benchmark_protocol.md) → [design/benchmark_schema.md](design/benchmark_schema.md) → [design/benchmark_runner_cli.md](design/benchmark_runner_cli.md) → [research/prior_work_and_oss.md](research/prior_work_and_oss.md) |
| change CI or tooling | [design/ci.md](design/ci.md), [design/harness.md](design/harness.md), then the ADRs they refer to |
| contribute code | [../CONTRIBUTING.md](../CONTRIBUTING.md) → [tdd/README.md](tdd/README.md) → [TASKS.md](TASKS.md) |

## What each part is

### `research/` — reading the paper

Notes that explain the paper (arXiv 2611.34911v1) section by section, in our own words: the
definitions, lemmas, algorithms and constants, what they depend on, and what an implementation
has to watch out for. The paper itself is not stored in the repository; run `make fetch-paper`
to read it locally. Line numbers such as `l.284` refer to the text extracted by that script.

- **Who reads it:** anyone implementing or reviewing a paper component, and anyone who wants to
  check our claims about the paper.
- **Index and reading order:** [research/README.md](research/README.md).
- **Most important note:** [research/thresholds.md](research/thresholds.md) — the exact sizes at
  which the paper's constructions start, and which constants affect correctness versus only
  running time.
- **Prior work:** [research/prior_work_and_oss.md](research/prior_work_and_oss.md) — related
  algorithms and existing open-source implementations, with licences.

| Note | Scope | Other languages |
|---|---|---|
| [01_preliminaries_primitives.md](research/01_preliminaries_primitives.md) | Sec 1–3 | [日本語](research/01_preliminaries_primitives.ja.md) · [简体中文](research/01_preliminaries_primitives.zh-CN.md) |
| [02_ordered_hierarchy_local.md](research/02_ordered_hierarchy_local.md) | Sec 4–5 | [日本語](research/02_ordered_hierarchy_local.ja.md) · [简体中文](research/02_ordered_hierarchy_local.zh-CN.md) |
| [03_pivots_aux_outer.md](research/03_pivots_aux_outer.md) | Sec 6–8 | [日本語](research/03_pivots_aux_outer.ja.md) · [简体中文](research/03_pivots_aux_outer.zh-CN.md) |
| [04_outer_scales_pipeline.md](research/04_outer_scales_pipeline.md) | Sec 8.2–8.3 | [日本語](research/04_outer_scales_pipeline.ja.md) · [简体中文](research/04_outer_scales_pipeline.zh-CN.md) |
| [thresholds.md](research/thresholds.md) | Thresholds and constants | [日本語](research/thresholds.ja.md) · [简体中文](research/thresholds.zh-CN.md) |
| [prior_work_and_oss.md](research/prior_work_and_oss.md) | Prior work and existing OSS | [日本語](research/prior_work_and_oss.ja.md) · [简体中文](research/prior_work_and_oss.zh-CN.md) |
| [open-questions.md](research/open-questions.md) | Ambiguities of the whole paper (`Q-<n>`) | [日本語](research/open-questions.ja.md) · [简体中文](research/open-questions.zh-CN.md) |

### `PAPER_MAPPING.md` — paper ↔ code

One row per definition, lemma, algorithm and key constant of the paper, with the module that
implements it, its tests, its mode (A or B) and its status (TODO, RED, GREEN, VERIFIED,
DEVIATES). It also lists every **deviation** from the paper (`D-<n>`). Read it before touching
`src/paper/` or `src/experimental/paper_experimental/`, and update it with every change there.

### `design/` — how the code is built

Design documents for the parts that are not taken from the paper.

| Document | Topic | Other languages |
|---|---|---|
| [graph_library.md](design/graph_library.md) | Graph representations, text formats, reproducible generators, `sssp_gen` | [日本語](design/graph_library.ja.md) · [简体中文](design/graph_library.zh-CN.md) |
| [baselines.md](design/baselines.md) | Dijkstra variants and heaps, tie-breaking, operation counters | [日本語](design/baselines.ja.md) · [简体中文](design/baselines.zh-CN.md) |
| [numerics.md](design/numerics.md) | Comparison–addition model versus IEEE-754 `double`; the tolerance used for `double` results and why | [日本語](design/numerics.ja.md) · [简体中文](design/numerics.zh-CN.md) |
| [benchmark_protocol.md](design/benchmark_protocol.md) | How benchmarks are run: builds, repetitions, timing boundaries, verification, statistics, suites | [日本語](design/benchmark_protocol.ja.md) · [简体中文](design/benchmark_protocol.zh-CN.md) |
| [benchmark_schema.md](design/benchmark_schema.md) | The format of benchmark result records | [日本語](design/benchmark_schema.ja.md) · [简体中文](design/benchmark_schema.zh-CN.md) |
| [benchmark_runner_cli.md](design/benchmark_runner_cli.md) | Command-line interface of the C++ benchmark runner | [日本語](design/benchmark_runner_cli.ja.md) · [简体中文](design/benchmark_runner_cli.zh-CN.md) |
| [ci.md](design/ci.md) | GitHub Actions workflows (including the shards) and the setup scripts | [日本語](design/ci.ja.md) · [简体中文](design/ci.zh-CN.md) |
| [harness.md](design/harness.md) | Development harness: the Claude Code hooks and `scripts/tdd.py` | [日本語](design/harness.ja.md) · [简体中文](design/harness.zh-CN.md) |

- **Who reads it:** contributors changing that area, and reviewers.

### `adr/` — decisions

Architecture Decision Records: one short file per decision that constrains future work, with its
context and consequences. A decision is never edited away; it is replaced by a new ADR. The index
is [adr/README.md](adr/README.md) ([日本語](adr/README.ja.md) · [简体中文](adr/README.zh-CN.md));
every ADR has its `.ja.md` and `.zh-CN.md` versions next to it. Start with
[0003](adr/0003-three-implementation-modes.md) (the three modes) and
[0008](adr/0008-mode-a-outer-base-case-variants.md) (the paper-faithful base case).

- **Who reads it:** anyone who wonders "why is it done this way?" before proposing a change.

### `reviews/` — independent correctness reviews

Reports by reviewers who did not write the code they review. Each one tries to break a group of
Mode A components against oracles written for the review, and records a verdict per item. The
defects found are turned into tasks in [TASKS.md](TASKS.md).

| Report | Scope | Overall verdict |
|---|---|---|
| [P4-REVIEW-hierarchy.md](reviews/P4-REVIEW-hierarchy.md) | Sec 4: ordered hierarchies and their evaluation | FAIL (wrong `double` distances and a `uint64_t` origin rule; fixes in progress) |
| [P4-REVIEW-local.md](reviews/P4-REVIEW-local.md) | Sec 5: local hierarchy | FAIL (an `overflow_error` near 2^62 on valid input) |
| [P4-REVIEW-owner-model.md](reviews/P4-REVIEW-owner-model.md) | Sec 2–3 and 6–7: model, primitives, pivots, owner distances | FAIL (one overflow contract violation; no wrong value found) |
| [P4-REVIEW-outer.md](reviews/P4-REVIEW-outer.md) | Sec 8 components and the public entry point | PASS for the public entry point and the base-case path |

- **Who reads it:** anyone who wants to know how far the implementation can be trusted.
- These historical verdicts describe the fixed commit named in each report; later fixes are tracked in
  [TASKS.md](TASKS.md).

### `TASKS.md` and `PROGRESS.md` — tracking

- [TASKS.md](TASKS.md) is the single list of work items: ID, priority, status, dependencies,
  acceptance criteria, test evidence and closing commit.
- [PROGRESS.md](PROGRESS.md) is a short snapshot: current phase, CI state, unfinished branches,
  known issues and next tasks. Read it first when resuming work.

Both are maintained by the coordinating maintainer; other contributors propose changes rather
than editing them in parallel.

### `tdd/` and `TDD_LOG.md` — test-first evidence

Every feature or bug fix has a task file `tdd/tasks/<ID>.json` that records the failing test run
(RED), the passing run (GREEN) and the refactoring run, with commands, exit codes and output.
The format is described in [tdd/README.md](tdd/README.md). `TDD_LOG.md` is a log generated from
these files by `scripts/tdd.py log`; it is not edited by hand.

- **Who reads it:** reviewers checking that a change was really test-first.

### `reports/` — results

[reports/reproduction.md](reports/reproduction.md) is the completed current reproduction report:
what was reproduced, deviations, review verdicts and the measured study. Its current assessment
precedes an explicitly archived draft; archived pending states are not the current status.
The standard suite collection and re-audit are complete for all 32 curves: 3456 planned,
attempted and finished processes, 3130 complete and 326 failed (262 exit-5 allocation failures
under the 6000MiB virtual-address cap and 64 exit-124 process timeouts), with partial,
interrupted and missing counts all zero; 64 explicit exclusions remain separate. The original
[Actions run 46740690109](https://github.com/ayutaz/almost-linear-sssp/actions/runs/46740690109)
failed in the report job after hosted-runner communication loss. The cause is unknown; no report artifact was produced. Analysis-only recovery [46792837251](https://github.com/ayutaz/almost-linear-sssp/actions/runs/46792837251) succeeded on `de5ef23` using those same 32 original artifacts. Full CI and sanitizer passed for that source. The [lossless analysis package](../results/summary/standard/analysis/README.md) retains all seven computed CSVs, provenance and selected reviewed figures.
[reports/scaling.md](reports/scaling.md) records the actual fits, operation counts, refusals, cohort and criteria;
[reports/correctness-review.md](reports/correctness-review.md) records repairs, accepted
95.15% unique-line coverage and remaining review limits. The [scoped independent AGENT review](reviews/P4-REVIEW-outer-mode-b-20261202.md)
passed its finite outer/Mode B and D-35/D-36 scope with full CI and sanitizer gates successful;
it is neither a human review nor an all-input proof. Every measured number must come from a saved run.

## Languages

| Document | English | 日本語 | 简体中文 |
|---|---|---|---|
| Top-level README | [README.md](../README.md) | [README.ja.md](../README.ja.md) | [README.zh-CN.md](../README.zh-CN.md) |
| This guide | [README.md](README.md) | [README.ja.md](README.ja.md) | [README.zh-CN.md](README.zh-CN.md) |
| Contributing | [CONTRIBUTING.md](../CONTRIBUTING.md) | [CONTRIBUTING.ja.md](../CONTRIBUTING.ja.md) | [CONTRIBUTING.zh-CN.md](../CONTRIBUTING.zh-CN.md) |
| Research notes (index) | [research/README.md](research/README.md) | [research/README.ja.md](research/README.ja.md) | [research/README.zh-CN.md](research/README.zh-CN.md) |
| Paper ↔ code mapping | [PAPER_MAPPING.md](PAPER_MAPPING.md) | [PAPER_MAPPING.ja.md](PAPER_MAPPING.ja.md) | not available yet |
| Decisions (index) | [adr/README.md](adr/README.md) | [adr/README.ja.md](adr/README.ja.md) | [adr/README.zh-CN.md](adr/README.zh-CN.md) |
| Design documents | [design/](design/) | see the table above | see the table above |
| Reproduction report | [reports/reproduction.md](reports/reproduction.md) | [reports/reproduction.ja.md](reports/reproduction.ja.md) | [reports/reproduction.zh-CN.md](reports/reproduction.zh-CN.md) |
| Correctness evidence | [reports/correctness-review.md](reports/correctness-review.md) | [reports/correctness-review.ja.md](reports/correctness-review.ja.md) | [reports/correctness-review.zh-CN.md](reports/correctness-review.zh-CN.md) |
| Scaling study | [reports/scaling.md](reports/scaling.md) | [reports/scaling.ja.md](reports/scaling.ja.md) | [reports/scaling.zh-CN.md](reports/scaling.zh-CN.md) |
| Original reviews, `TASKS.md`, `PROGRESS.md`, `TDD_LOG.md`, `tdd/README.md` | English only | — | — |

## Conventions

- The paper is cited by section, lemma, algorithm and line number, never quoted at length.
- Measured and estimated numbers are never mixed; anything not measured is written as
  "not measured".
- No absolute local paths or personal information: this is a public repository. Run
  `make public-safety` before publishing changes.
