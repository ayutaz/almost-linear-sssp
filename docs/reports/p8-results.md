# P8 scoped results

**English** | [日本語](p8-results.ja.md) | [简体中文](p8-results.zh-CN.md)

Status: the main cohort is accepted for this scoped analysis; the theorem/model verdict remains scoped and the independent artifact review is scoped PASS (8 artifacts, 1,299 members, 18 raw-to-report bridges).
Measured source checkpoint: 364834b58876ebe9033d77dbc357ad01438fcaa5. Exact binary provenance
is recorded separately with the accepted gate runs.

This report records the bounded investigation around arXiv:2611.34911v1. It separates
finite implementation evidence from the paper’s abstract model, expected-work claims,
and measured cohort results. It does not claim a full theorem reproduction.

## Static and semantic outcomes

The current green-scope index records 38 rows with a GREEN-prefixed status.
Those rows preserve their finite source/test scope and remaining gaps. The index is a
static reconciliation in [results/summary/p8/green-scope-review.json](../../results/summary/p8/green-scope-review.json), based on
[results/summary/p8/mapping-audit.json](../../results/summary/p8/mapping-audit.json) and [docs/PAPER_MAPPING.md](../PAPER_MAPPING.md);
it is not proof that every caller reaches the symbol, nor proof of every paper bound.

The semantic contract review records:

- Q-50: normalization uses contracted height nu and connection constant 2*c0, with the
  original height retained separately. This is a representation contract; the general
  real-weight proof obligation remains separate.
- Q-86: algorithmic missing emission and numeric input rejection retain distinct
  exception classes. A finite fixture does not prove emission for every caller.
- Q-89: outer-state checking remains test-only; finite property/differential checks do
  not justify adding uncharged production validation.
- Q-90: large finite c0 values may be impractical but are not mathematical
  nontermination; no arbitrary cap is claimed.
- Q-91: evaluate is the safe normalization/order entry point, while normalized and
  portioned entry points are trusted normalized-IR APIs. The safe entry does not validate
  H1/H3/H6 or the protected-state caller assumptions for every external hierarchy.
- Q-92: radial construction keeps its atom-size and projected-routing preconditions;
  missing smaller fixtures are a coverage boundary, not a theorem counterexample.
- Protected states are an input obligation. The independent tight-arc oracle and I1–I8
  checks test named fixtures but do not synthesize the obligation for every external
  hierarchy.

## Numeric and model outcomes

D-13 saturation has finite integer/dyadic property evidence around selected support,
grid, SCC and sentinel boundaries. A caller-level proof that saturation preserves every
later decision, especially for rounded double and all D-23/D-26/D-29 callers, remains
unresolved.

The scalar materialization, outward-rounded double, multiword, UInt128 and restoration
paths are documented deviations or scoped representations. ExactOps is an isolated
finite-register prototype with a bounded exact-rational adapter. It is not an arbitrary
real implementation and does not replace the existing SSSP API. The current scoped
evidence has ExactOps 8 tests, Estimate 3 tests, separate-search 4 tests, and core 12
tests with 3/3 built mutations. Target 46911208866 is a whole-workflow formatting
failure in the record, not evidence of a passing gate; these are scoped evidence only.

D-31 has two separate obligations. Finite local-window tests compare classifications
and counters with an independent reference on bounded cases. The lookup bound is
analytically conditional on valid Calendar and caller invariants. CI gates can validate
implementation behavior but cannot prove that premise; the total caller cost ledger
remains unresolved.

Q-43 multiword H and j, including eta/t boundary checks, has finite boundary evidence.
Uniform-randomness assumptions and expected-work propagation remain conditional on the
model contract and are not established by those boundary tests.

## Scoped C1–C9 matrix

| Claim | Scoped assessment | Boundary retained |
|---|---|---|
| C1 | Unresolved | Finite traces and ExactOps do not discharge the abstract comparison/addition model or its full work ledger. |
| C2 | Supported only within the named bounded-integer finite scope, subject to accepted exact-source gates | Independent oracles, tree checks and boundary tests do not extend to every real input. |
| C3 | Unresolved | No proof covers every input in the paper’s real-weight model. |
| C4 | Supported only within the named finite IEEE-754 domain | Global IEEE-754 behavior remains unresolved; non-dyadic rejection is an input failure and rounded results are not exact real distances. |
| C5 | Supported only within the named finite Mode B scope | Global Mode B correctness remains unresolved; changed thresholds and retry rules are not faithful Mode A execution. |
| C6 | Unresolved | Finite seeds, deterministic PRNG traces and retry limits do not prove almost-sure termination or expected work. |
| C7 | Unresolved | Validation, storage, numeric work, D-13 caller effects and D-31 cost remain outside a complete paper-bound proof. |
| C8 | Supported conditionally by the accepted same-VM main cohort | The cohort is not a dedicated-machine performance certification or a theorem proof; the independent artifact review is scoped PASS, with that boundary retained. |
| C9 | Unresolved by the native execution plan | Native vertex sizes cannot satisfy the original outer threshold; direct components and Mode B do not close C9. |

## Experimental results

The accepted main cohort is run 46928530795, attempt 1, with measured source
364834b58876ebe9033d77dbc357ad01438fcaa5 and analysis/protocol source
1b6a6cfc64f262144e51f2d9fb35ea5e9653ce47; code checkpoint D (`84f29361d4a0ac9cb158412ce4f337f15ed9a0ae`). The six curves had 480 planned, attempted,
finished and complete processes, with 0 failed, missing, partial or interrupted processes.
The report contains 1,200 raw and 1,200 usable records: 960 Release records, 720 timed
records, 240 warmup records and 240 diagnostic records. The preregistered sizes were
100, 1,000, 10,000 and 100,000, with d=2/16, graph seeds 1/17/1000, order seed 20261202,
180-second process limit and 6,000 MiB virtual-address allocation limit. The four pilot allocation
failures belong to the pilot and are not pooled into this main cohort; the main cohort has
zero failures.

The main publisher report is artifact 15632428130 (21,449,990 bytes, 24 members),
with archive SHA-256
`abbece06e2487bd549c0f9346d42ab9bee33f86b94cfd06aa46a9a3a8270aa4b` recorded in the
run receipt. The six curve inventories, raw records and receipt metadata are retained;
the full analysis is compressed into 3,773,481 bytes from the 695,272,525-byte analysis
member. The report is analysis-only and does not remeasure the solver.

Every complete curve stays on one VM; different curves can use different hosted VMs.
Solver seeds 1/17/1000 are nested within each graph seed for Mode B; deterministic
algorithms have no solver-seed axis. Three graph clusters give exploratory uncertainty
that is confounded with VM variation, rather than dedicated-machine performance.

The main `fits.json` contains the preregistered `times_ns.sssp` power fits. Each Release
row uses four sizes, three graph seeds, 12 fitted observations. The fit inventory records 108 raw trials for Mode B and 36 for each other fitted series. The
reported 95% interval is an exploratory bootstrap over the three per-graph-seed exponents;
alpha is their mean, not a pooled alpha fit.
All 16 diagnostic rows are refused because diagnostic timings are not Release
performance samples.

| d | Release algorithm | alpha | 95% graph-seed CI | release-diag |
|---:|---|---:|---|---|
| 2 | dijkstra-4ary | 1.3263156281 | [1.0295350431, 1.6585431904] | refused |
| 2 | dijkstra-binary | 1.3766403467 | [1.0515710085, 1.6675153958] | refused |
| 2 | dijkstra-fibonacci | 1.3600268934 | [0.9517565260, 1.7720049529] | refused |
| 2 | dijkstra-radix | 1.2900289241 | [1.0098107720, 1.5494210067] | refused |
| 2 | paper-experimental | 1.2815248587 | [0.7773315276, 1.7220683345] | refused |
| 2 | paper-faithful | 1.7001857694 | [1.3484655059, 1.9915774939] | refused |
| 2 | paper-faithful-d1 | 1.1832474762 | [0.9068279693, 1.4205195144] | refused |
| 2 | practical-local | 1.3885145388 | [0.7697751551, 2.0066323556] | refused |
| 16 | dijkstra-4ary | 1.2727596598 | [1.1988670569, 1.3188200780] | refused |
| 16 | dijkstra-binary | 1.2252199466 | [1.1547042831, 1.2837766867] | refused |
| 16 | dijkstra-fibonacci | 1.2009934035 | [1.1878221746, 1.2108479472] | refused |
| 16 | dijkstra-radix | 1.2474813596 | [1.1955321896, 1.2786699969] | refused |
| 16 | paper-experimental | 1.2431096137 | [1.2244597931, 1.2612018718] | refused |
| 16 | paper-faithful | 1.7274062362 | [1.7205954947, 1.7310084226] | refused |
| 16 | paper-faithful-d1 | 1.1714634773 | [1.1088223573, 1.2089377816] | refused |
| 16 | practical-local | 1.1975749490 | [1.1648023181, 1.2146185933] | refused |

Fallback volume must be read next to each non-baseline timing row. The complete
per-reason fallback and timing records are retained in the accepted main compressed
analysis member [analysis.json.gz.part-0001](../../results/summary/p8/multiseed/main/analysis.json.gz.part-0001); same-cohort timing/fallback totals and per-reason aggregates are in [summaries.json](../../results/summary/p8/multiseed/main/summaries.json),
with [data-manifest.json](../../results/summary/p8/multiseed/main/data-manifest.json) and the
[report/provenance package](../../results/summary/p8/multiseed/main/). Baseline rows are not
assigned a fallback share. These records support accounting and censoring interpretation,
not an absolute performance ranking or a theorem claim.

Fallback records come from the companion diagnostic build, not Release timing
instrumentation. Match density, graph/solver seed, size and source before reading them
with timings. Reason counts are occurrences; region vertex/edge sums are not deduplicated
input coverage. Their input-normalized ratios can exceed one and are not clipped.
The [archive instructions](../../results/summary/p8/multiseed/README.md) describe byte-exact reconstruction.

The accepted pilot accounting remains 48 planned/attempted/finished, 44 complete and 4
failed, with zero partial/missing/interrupted; its report outcome remains failure. The
analysis-only pilot replay is run 46926710245, using analysis source
`f48c7f95b49d9cdf54d0df66cf0d775969ae7b12`, and verified ZIP artifact 15629244947
(2,672,608 bytes, 11 members; digest recorded in its provenance). Its replay report contains
114 raw and 114 usable rows including 4 failure records; Mode B is refused for missing
million-scale data, and G1 bootstrap is refused. Pilot data remain separate from the
accepted main cohort.

The 6,000 MiB setting is a virtual-address allocation limit, not a peak-RSS measurement.
Peak RSS was not measured here; process receipt timestamps and elapsed fields were not
recorded, so they cannot establish whole-process timing or independently timed construction.
The four pilot allocation failures are recorded under the limit; their physical-memory
cause is not established.

Gate provenance: binary/source A C++ [CI 46914953514](https://github.com/ayutaz/almost-linear-sssp/actions/runs/46914953514)
(Debug 1684, Release 1664) and [sanitizer 46914961405](https://github.com/ayutaz/almost-linear-sssp/actions/runs/46914961405)
(1676) succeeded. Orchestration checkpoint C [CI 46923403547](https://github.com/ayutaz/almost-linear-sssp/actions/runs/46923403547)
succeeded (Python 1114 passed, 2 skipped; Release interoperability 104 passed);
[source sanitizer 46923413930](https://github.com/ayutaz/almost-linear-sssp/actions/runs/46923413930)
also succeeded. Final executable checkpoint D gates [CI 46928189148](https://github.com/ayutaz/almost-linear-sssp/actions/runs/46928189148)
and [sanitizer 46928191764](https://github.com/ayutaz/almost-linear-sssp/actions/runs/46928191764)
succeeded: Debug 1684, Release 1664, Python 1127 passed/2 skipped, Release interoperability 104 passed,
and sanitizer 1676. Their log SHA-256 values are recorded in [validation.json](../../results/summary/p8/validation.json).

The measured C++/build/benchmark inputs are identical between A and D/E. D and E
have identical executable inputs; E adds registered documents/data and Git attributes.
The later report and integration commits are not labelled as separately CI-tested SHAs.

## Source boundaries

The acceptance contract is [p8-claims.md](p8-claims.md). Static reviews are
[P8-BOUNDS-AUDIT.md](../reviews/P8-BOUNDS-AUDIT.md),
[P8-NUMERIC-MODEL.md](../reviews/P8-NUMERIC-MODEL.md), and
[P8-SEMANTIC-CONTRACTS.md](../reviews/P8-SEMANTIC-CONTRACTS.md). The complete main
fit/provenance package is retained under `results/summary/p8/multiseed/main/`, including
`fits.json`, `report.json`, `provenance.json`, and `data-manifest.json`; full per-reason
analysis is linked above. Historical report bodies remain preserved; later
evidence belongs in the current prefix.
