# almost-linear-sssp

**English** | [日本語](README.ja.md) | [简体中文](README.zh-CN.md)

## Research prerelease (2026-12-03)

[v0.1.0-rc.1](https://github.com/ayutaz/almost-linear-sssp/releases/tag/v0.1.0-rc.1) is published with verified Linux x86_64 and macOS arm64 tools. The [release validation record](docs/releases/v0.1.0-rc.1-validation.json) records the exact source, CI/sanitizer results, package hashes and anonymous public downloads. Full paper reproduction remains unresolved; see the release notes and P8 report.

## P8 follow-up (2026-12-03)

P8 repairs and finite model/semantic checks are recorded in the [scoped results](docs/reports/p8-results.md). The registered main study and final CI/sanitizer gates succeeded on GitHub Actions: all 480 main processes completed with zero failures or missing processes. The accepted pilot and its four failed million-vertex cases remain separate. General-real correctness, termination and the complete expected-work ledger remain unresolved. This does not establish full paper reproduction. The earlier 95.15% line-coverage result belongs to its original snapshot; P8 coverage was not remeasured.

An independent reproduction, verification and benchmark project for the paper
**"Linear Single-Source Shortest Path, Almost"** by Iman Gholami and MohammadTaghi Hajiaghayi
([arXiv:2611.34911v1](https://arxiv.org/abs/2611.34911)).

We implement the paper in C++20, check results against independent oracles, and compare
accepted runs with Dijkstra baselines. This project is not affiliated with the
authors.

> **Status: correctness repairs, scoped review and standard study analysis complete.**
> Sections 2–8, including the outer construction, are implemented. The repaired source passes
> Linux CI and sanitizers; unique executable-line coverage of `src/paper` is 10268/10791
> (95.15%). All 32 standard curves have been measured and analysed, with failed processes and refused fits retained.
> Exploratory timing/scaling outputs are available in the reports and lossless CSV package. The separate independent-agent review of
> the post-repair outer/Mode B scope records a scoped PASS with full CI/sanitizers successful.

## Contents

- [Status](#status)
- [The paper in one paragraph](#the-paper-in-one-paragraph)
- [Why the thresholds matter](#why-the-thresholds-matter)
- [Quick start](#quick-start)
- [Algorithms](#algorithms)
- [How correctness is checked](#how-correctness-is-checked)
- [Benchmarks](#benchmarks)
- [Repository layout](#repository-layout)
- [Documentation](#documentation)
- [Related work](#related-work)
- [Citing](#citing)
- [License](#license)
- [Disclaimer](#disclaimer)

## Status

Local integrated state on 2026-12-02. Tested source SHAs below identify the evidence;
they do not imply that the remote `main` already contains every local change.

| Area | State |
|---|---|
| Graph library: CSR, adjacency list, edge list; edge-list and DIMACS `.gr` IO | done |
| Reproducible graph generators and the `sssp_gen` command-line tool | done |
| Baselines: Bellman–Ford; Dijkstra with binary, 4-ary, Fibonacci and radix heaps | done |
| Verification: shortest-path-tree checker, exact rational reference, `Counted<W>` operation counter | done |
| Differential test harness, benchmark runner (`sssp_bench_runner`, `sssp_bench`) and scaling-fit tool | done |
| Mode A (paper-faithful), Sections 2–8, including the outer construction (Algorithm 8 l.8–17) | implemented |
| Verification of the Mode A components | planned origin/calendar, double-gap and wide-key repairs integrated; scoped evidence and remaining caveats in [correctness-review](docs/reports/correctness-review.md) |
| Independent correctness reviews of the Mode A components | four historical reports in [docs/reviews/](docs/reviews/); findings reconciled after repair. The [post-repair independent-agent review](docs/reviews/P4-REVIEW-outer-mode-b-20261202.md) records a scoped PASS for outer/Mode B and D-35/D-36 at `eb0ae58`; full CI/sanitizers passed |
| Mode B (paper-experimental): configurable thresholds | four named Q-03 settings registered; differential matrix covers all ten generator families and at least 20 solver seeds; SC-14 checks include 300 actual unaligned inputs |
| Mode C (practical-optimized) | first version: `practical-local` (see [Algorithms](#algorithms)) |
| CI (GitHub Actions `ci` and `sanitizer`, run in shards) | both passed on measurement source `2cf8ceb`, coverage repair `68277c2` and review source `eb0ae58`; algorithm/build inputs match |
| Paper executable-line coverage | 10268/10791 (95.15%), 523 unhit lines retained; [summary and provenance](results/summary/paper_line_coverage_provenance.json) |
| Benchmark results | standard measurement [46740690109](https://github.com/ayutaz/almost-linear-sssp/actions/runs/46740690109): 3456 attempted/finished, 3130 complete, 326 failed; analysis-only [46792837251](https://github.com/ayutaz/almost-linear-sssp/actions/runs/46792837251) succeeded; [results and refusals](docs/reports/scaling.md) |

The detailed task list is [docs/TASKS.md](docs/TASKS.md); the current summary is
[docs/PROGRESS.md](docs/PROGRESS.md). The per-item state of the paper is in
[docs/PAPER_MAPPING.md](docs/PAPER_MAPPING.md).

## The paper in one paragraph

Given an undirected graph with `n` vertices, `m` edges and non-negative real edge lengths, the
single-source shortest path (SSSP) problem asks for the distance from one source vertex to every
other vertex. Dijkstra's algorithm with a Fibonacci heap takes `O(m + n log n)` time. The paper
claims an expected running time of **`O(m + n log log log n)`** in the *comparison–addition
model*, where edge lengths may only be compared and added (no rounding, no bit tricks). That is
linear whenever `m` is at least `n log log log n`. The algorithm is randomised but *Las Vegas*:
every run that terminates returns exact distances, and randomness only affects the running time.
It combines a minimum-spanning-tree based decomposition into regions with one "pivot" each,
random sampling to certify short routes between pivots, auxiliary per-vertex coordinates, and a
procedure that evaluates distances along an ordered hierarchy of strongly connected components.

## Why the thresholds matter

This is the most important finding so far, and it shapes the whole project.

The paper uses its full construction only on inputs that are large enough. With
`L_N = ⌈log2(N + 2)⌉` for an input with `N` vertices (Section 2), it requires:

- **outer construction:** `N > L_N^64`; smaller inputs go to a base case that runs Dijkstra;
- **local construction** (run on small pieces): `N > 2 · L_N^4`; smaller pieces go to a simple
  Kruskal-style base case.

We computed the exact boundaries with arbitrary-precision integers
([docs/research/thresholds.md](docs/research/thresholds.md)):

| Condition | First `N` where it holds |
|---|---|
| outer, `N > L_N^64` | `589^64 + 1` ≈ 1.9 × 10^177 (it fails again on a short interval just above; it holds for every `N ≥ 590^64 + 1` ≈ 2.2 × 10^177) |
| local, `N > 2 · L_N^4` | 209,953 (`2 · 18^4 = 209,952`) |

| `N` | `L_N` | outer construction runs? | local condition holds? |
|---|---|---|---|
| 10^3 | 10 | no (`L_N^64` ≈ 2^213) | no (needs `N > 20,000`) |
| 10^5 | 17 | no (≈ 2^262) | no (needs `N > 167,042`) |
| 10^6 | 20 | no (≈ 2^277) | yes (`N > 320,000`) |
| 10^8 | 27 | no (≈ 2^304) | yes (`N > 1,062,882`) |
| any `N < 2^64` | ≤ 65 | **no**, because `L_N^64 ≥ 2^64 > N` | — |

So the paper-faithful implementation runs **only its base case (Dijkstra) on every input that
fits in memory**, and records that in its diagnostics. The local construction is invoked only from
inside the outer one, so it never runs either. The outer construction is implemented, but with the
paper's thresholds it is reached only by calling it directly. Timing the paper-faithful entry point
measures Dijkstra plus some preprocessing, not the paper's new ideas.

To study the construction honestly, the project keeps three modes apart
([ADR 0003](docs/adr/0003-three-implementation-modes.md)):

| Mode | Directory | What it is | What it is for |
|---|---|---|---|
| **A** paper-faithful | `src/paper/` | Thresholds exactly as written, checked with overflow-safe integer arithmetic. Every entry into a base case is recorded. | Reproducing the paper as written. On real inputs this is the base case; the variant `paper-faithful-d1` swaps the scan-based base-case Dijkstra for a binary-heap one (deviation D-1, [ADR 0008](docs/adr/0008-mode-a-outer-base-case-variants.md)). |
| **B** paper-experimental | `src/experimental/paper_experimental/` | The paper's structure and the same shared components, with smaller, configurable size thresholds. Constants that the correctness proofs depend on are kept, or re-derived from the new sizes ([thresholds.md §6](docs/research/thresholds.md)). | Running the paper's construction (Sections 5–8) on sizes that fit in memory, with every result verified. An input whose correctness cannot be established counts as a failure. |
| **C** practical-optimized | `src/experimental/practical/` | Any optimisation, as long as it is correct and labelled. Not the paper's algorithm. | Practical speed. |

Only Mode A is ever called "the paper's algorithm". Every reported timing will show the share of
vertices and edges handled by a base case next to it.

## Quick start

Requirements: macOS or Linux, a C++20 compiler (developed and tested with Apple Clang and LLVM
Clang), CMake ≥ 3.24, Ninja, and [uv](https://docs.astral.sh/uv/) for Python ≥ 3.12. CI and
contributors also need clang-format and clang-tidy.

```bash
make bootstrap                 # check the toolchain, install what is missing, run `uv sync`, configure the debug preset
                               # (./scripts/bootstrap.sh --check only reports, installs nothing)
make build                     # configure and build the debug preset into build/debug/
make test                      # run the C++ tests (ctest) and the Python tests (pytest)

./build/debug/sssp_gen --list  # list graph generators and weight distributions
./build/debug/sssp_gen --type er --n 1000 --avg-degree 4 --weights uniform_int --seed 1 --out g.txt
./build/debug/sssp_run --graph g.txt --algorithm dijkstra_binary --source 0 --verify

make fetch-paper               # download the paper into .cache/paper/ (never committed)
```

The same seed always produces the same graph on every platform. `sssp_run` runs one algorithm on
a graph and, with `--verify`, checks the result with the shortest-path-tree verifier. Other build
presets (`release`, `sanitizer`, `coverage`, `ci`, …) are listed in
[CMakePresets.json](CMakePresets.json); for example `make build PRESET=release`. Before
contributing, run `make verify` (see [CONTRIBUTING.md](CONTRIBUTING.md)).

## Algorithms

| Algorithm | Function / location | Weights | State |
|---|---|---|---|
| Bellman–Ford (round-based; used as an oracle) | `sssp::baseline::bellman_ford` | `uint64_t`, `double` | done |
| Dijkstra, binary heap (lazy deletion) | `sssp::baseline::dijkstra_binary_heap` | `uint64_t`, `double` | done |
| Dijkstra, 4-ary heap (decrease-key) | `sssp::baseline::dijkstra_4ary_heap` | `uint64_t`, `double` | done |
| Dijkstra, Fibonacci heap | `sssp::baseline::dijkstra_fibonacci_heap` | `uint64_t`, `double` | done |
| Dijkstra, radix heap | `sssp::baseline::dijkstra_radix_heap` | `uint64_t` only | done |
| Paper, Sec 1–3: model, word operations, primitives (MST, ordered union–find, LCA / level ancestor, split–findmin) | `src/paper/model/`, `src/paper/primitives/` (Mode A) | `uint64_t`, `double` | implemented; partly VERIFIED |
| Paper, Sec 4: evaluation of an ordered hierarchy | `src/paper/hierarchy/` (Mode A) | `uint64_t`, `double` | implemented; origin and outward-rounded gap repairs integrated (D-35), tested with unchanged tolerance |
| Paper, Sec 5: local hierarchy | `src/paper/local/` (Mode A) | `uint64_t`, `double` | implemented; mostly VERIFIED |
| Paper, Sec 6: pivot route certificates | `src/paper/pivots/` (Mode A) | `uint64_t`, `double` | implemented; partly VERIFIED |
| Paper, Sec 7: auxiliary distances to owner pivots | `src/paper/owner/` (Mode A) | `uint64_t`, `double` | implemented; VERIFIED |
| Paper, Sec 8: outer hierarchy and the main algorithm (`paper-faithful`, `paper-faithful-d1`) | `src/paper/outer/`, `sssp::paper::paper_sssp` (Mode A) | `uint64_t`, `double` | implemented; base-case path VERIFIED; wide uint64 auxiliary keys integrated (D-36), with upstream and double limitations retained |
| Paper with configurable thresholds | `sssp::paper_experimental::paper_sssp` (Mode B) | `uint64_t`, `double` | four named settings registered and differentially tested; general real-weight acceptance is limited |
| `practical-local`: a paper-inspired SSSP built on the local hierarchy and the hierarchy evaluation; no outer construction, no claim of the paper's running time | `sssp::practical::local_sssp` (Mode C) | `uint64_t` (the benchmark runner accepts `uint64_t` only) | done |
| Other practical optimisations | Mode C | — | planned |

Status words follow [docs/PAPER_MAPPING.md](docs/PAPER_MAPPING.md): **VERIFIED** means checked
against an independent oracle (and, for a full SSSP, by the shortest-path-tree verifier) plus
property tests; **GREEN** means the unit tests pass but that condition is not met yet, or a known
defect keeps the row there. Every deviation from the paper is listed there as `D-<n>`.

All baselines share one scan loop, use heaps written in this repository and count the same
operations ([docs/design/baselines.md](docs/design/baselines.md)).

## How correctness is checked

Correctness comes before speed. Every implementation is checked by tools that do not share its
code:

- **Independent oracle.** Bellman–Ford, itself compared with Floyd–Warshall on *every* small
  weighted simple graph from every source (exhaustive enumeration).
- **Shortest-path-tree verifier** (`sssp::verify_sssp`). It checks `dist[source] = 0`, that no
  edge can still shorten a distance, that every tree edge is tight, that parents lead back to
  the source, and that exactly the unreachable vertices are at infinity. This proves a result
  correct without trusting the algorithm.
- **Exact rational reference.** A Python oracle using exact fractions
  (`tests/python/reference/`) for floating-point inputs.
- **Exact versus tolerant comparison.** Integer weights must match exactly. `double` results are
  compared with a rounding-error bound derived in
  [docs/design/numerics.md](docs/design/numerics.md); tolerances are never loosened to make a
  test pass, and fast-math is disabled in every build.
- **Operation counting.** `Counted<W>` wraps a weight type and counts comparisons and additions,
  so that the comparison–addition model can be checked.
- **Regression tests.** Every counterexample found is minimised and kept in `tests/regression/`.
- **Independent reviews.** Reviewers who did not write the code try to break each group of
  components and record their verdicts in [docs/reviews/](docs/reviews/).
- **No silent fallbacks.** Whenever an implementation handles part of the input by a direct
  search instead of the paper's construction, it records that in `Diagnostics.fallbacks`.

Code is written test-first, and the failing and passing test runs are recorded per task in
`docs/tdd/tasks/`.

## Benchmarks

The standard study ran all 32 family/weight/degree curves on GitHub Actions using exact
gated source `2cf8ceb`, with nominal sizes 100–1000000. All 3456 planned processes were
attempted and finished: 3130 complete, 326 failed (262 allocation failures under the
6000MiB virtual-address cap, 64 process timeouts). There are no partial, interrupted or
missing processes; 64 explicit million-vertex scan exclusions are separate. Each curve
kept all algorithms, settings, sizes and both checked builds on one VM. The full re-audit
passed; analysis-only recovery 46792837251 succeeded on `de5ef23`, with measured source kept separate. Exact artifact hashes and
process inventories are retained in [the cohort manifest](results/summary/standard/cohort.json).

The [scaling report](docs/reports/scaling.md) gives actual fits, genuine operation counts and refusals; the [analysis package](results/summary/standard/analysis/README.md) preserves all seven CSVs byte for byte. The original report runner lost communication (cause unknown); the successful replay re-audited the same 32 artifacts without remeasurement. Full CI 46792835194 and sanitizer 46792839352 passed for the analysis source. The preselected ER/constant/d4 comparison retains all eleven variants; two Mode B timing series have only three complete sizes and remain refused.

The protocol is fixed in advance ([docs/design/benchmark_protocol.md](docs/design/benchmark_protocol.md)):
Release build with diagnostics compiled out; the same CSR graph, inputs, machine, warm-up and
repetitions for every algorithm; graph construction excluded from timing; every result verified
before it counts; environment metadata saved with the results; median, mean, p95, standard
deviation and sample count reported; speedups relative to binary-heap Dijkstra; and the base-case
share shown next to every timing of the paper's algorithm.

Timing uses a diagnostics-OFF Release build (one warm-up plus five trials per source,
two sources); operation counts use a separate diagnostics-ON build (three trials per
source). Graph seed and solver seed are both fixed at 1. Ten timing samples make p95
descriptive only. Per-process limits are 120s and 6000MiB of virtual address space;
failures and incomplete processes are inventoried separately from accepted samples.
Fallback shares are reported per reason with original and contracted denominators.

Hosted-runner observations are exploratory shared-VM measurements. They cannot establish
dedicated-machine performance, expected runtime over randomized inputs/seeds or the paper's
complexity bound. Mode A always uses its recorded base case at these sizes. See the
[current reproduction assessment](docs/reports/reproduction.md#current-assessment-2026-12-02-analysis-complete)
for checked artifacts, failure boundaries and progress.

The suites can also be run with `make benchmark-smoke`, `make benchmark` and
`make benchmark-full`, summarised with `make report`, and fitted with `make scaling`.
This continuation uses Actions for Linux builds, tests, measurement and analysis.

## Repository layout

| Path | Contents |
|---|---|
| `include/sssp/` | Public headers: graph types (`CsrGraph`), results (`SsspResult`, `Diagnostics`), baselines, the paper entry point, generators, IO, verification, benchmark runner |
| `src/baseline/` | Bellman–Ford and the Dijkstra variants, with their heaps |
| `src/graph/`, `src/verify/` | Graph IO and generators; shortest-path verification |
| `src/paper/` | Mode A, paper-faithful: `model/`, `primitives/`, `hierarchy/`, `local/`, `pivots/`, `owner/`, `outer/` |
| `src/experimental/` | Mode B (`paper_experimental/`) and Mode C (`practical/`) |
| `src/bench_runner/` | The benchmark runner library behind `sssp_bench_runner` |
| `tools/` | Command-line tools (`sssp_gen`, `sssp_run`, `sssp_bench_runner`) |
| `tests/` | C++ tests (Catch2: unit, integration, differential, property, regression) and Python tests (pytest) |
| `benchmarks/`, `scripts/` | Benchmark drivers and scripts (setup, paper download, benchmark runs, analysis, scaling fits) |
| `docs/` | Research notes, paper-to-code mapping, design documents, decisions, reviews, reports, task tracking |

## Documentation

Start with [docs/README.md](docs/README.md), which explains every document under `docs/`, who it
is for, and the order to read it in. Most documents exist in English, Japanese (`.ja.md`) and
Simplified Chinese (`.zh-CN.md`), side by side. The working files (task list, progress notes),
and original reviewer reports are in English only. The current correctness and reproduction
reports have all three language versions.

## Related work

The previous best bounds for this problem setting (undirected, non-negative real weights,
comparison–addition model) include Duan, Mao, Shu and Yin (FOCS 2023,
`O(m √(log n · log log n))`, randomised), its derandomisation by Yan (SOSA 2026), and a 2026
preprint by Kadria and Roditty. Classic reference points are Dijkstra with Fibonacci heaps,
Thorup's linear-time algorithm for integer weights (1999), and Pettie and Ramachandran (2005).
At least one other public implementation of the same paper exists.
[docs/research/prior_work_and_oss.md](docs/research/prior_work_and_oss.md) lists these works and
existing open-source code, with licences and notes on how comparable they are.

## Citing

If you use this software, please cite the original paper and, where relevant, this software.

```bibtex
@misc{gholami2026linear,
  title         = {Linear Single-Source Shortest Path, Almost},
  author        = {Gholami, Iman and Hajiaghayi, MohammadTaghi},
  year          = {2026},
  eprint        = {2611.34911},
  archivePrefix = {arXiv},
  note          = {Version 1}
}
```

Citation metadata for the software itself is in [CITATION.cff](CITATION.cff).

## License

The code and documentation in this repository are released under the [MIT License](LICENSE).

The paper is **not** included. arXiv distributes it under a licence that does not allow
redistribution, so `make fetch-paper` downloads it into `.cache/paper/`, which is git-ignored
([ADR 0005](docs/adr/0005-paper-not-redistributed.md)). The documents here cite the paper by
section, lemma and algorithm number instead of quoting it.

## Disclaimer

This is an independent reproduction. It is not affiliated with or endorsed by the authors of the
paper. Any mistakes in the implementation or in our reading of the paper are ours. When a result
here disagrees with the paper, that is a question about our reproduction first; we record such
issues and deviations openly in [docs/PAPER_MAPPING.md](docs/PAPER_MAPPING.md) and
[docs/adr/](docs/adr/).
