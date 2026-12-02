# Standard suite scaling analysis

**English** | [日本語](scaling.ja.md) | [简体中文](scaling.zh-CN.md)

Status: collection complete and re-audit passed; the Actions report job failed after hosted-runner communication loss, 2026-12-02.
The standard suite used source `2cf8ceb0dfac1eecf55f4e9b6823eb70720e557c`,
[run 46740690109](https://github.com/ayutaz/almost-linear-sssp/actions/runs/46740690109),
attempt 1. Whole-suite fitted coefficients, comparisons and plots remain pending while
analysis-only recovery completes. The cause of the communication loss is unknown; report logs were unavailable and no report artifact was produced. The original 32 artifacts remain intact. Recovery validates and reuses those same measurements, with measured and analysis source SHAs recorded separately. This study describes accepted observations on shared VMs,
conditioned on graph seed 1 and solver seed 1.
It cannot establish the paper's expected-time bound.

## Inputs and execution

The planned cohort is 32 curves over eight graph families: `er`, `regular`, `ba`,
`chung_lu`, `grid`, `road`, `tree`, and `adversarial_long_path`. The variable integer
weight distributions are `constant`, `uniform_int`, and `wide_range`; `road` and
`adversarial_long_path` use their built-in weights. The first four families use degrees
4 and 16; the others use fixed shape parameters. This is not a full Cartesian product.

Nominal sizes are 100, 1000, 10000, 100000 and 1000000. Grid and road generators use
`isqrt(nominal_n)^2` vertices, so fitted sizes come from the observed `n`, not the
plan's nominal value. The eleven algorithm/setting variants include four baselines,
two Mode A variants, four named Mode B settings and Mode C `practical-local`.
The million-vertex scan variant is explicitly excluded: 3456 runnable processes plus
64 exclusions across both builds.

Each curve runs all its sizes, variants and builds on one VM. Both binaries come from
the same checked archive; file hashes are verified on each VM. The preflight passed
1638 Release and 1658 diagnostics CTest items, plus 104 real Release Python checks.
Runtime environment metadata is recorded separately for each VM and build.

| Purpose | Build | Trials per source | Sources | Warm-ups per source |
|---|---|---:|---:|---:|
| Timing | Release, diagnostics OFF | 5 | 2 | 1 |
| Operation counts and fallback denominators | Release, diagnostics ON | 3 | 2 | 0 |

Graph generation and reference verification are outside solver time. `time.sssp` and
`time.end_to_end` are fitted separately; end-to-end includes solver preprocessing and
tree work. Recorded results must match binary-heap Dijkstra and an exact integer
shortest-path-tree certificate. Bellman–Ford and rational-oracle tests are separate
correctness evidence, not the reference used for every large benchmark trial.

## Process accounting

The process limit is 120 seconds with a 10-second kill grace; `ulimit -v` limits virtual
address space to 6000MiB. An allocation failure under this cap is not a measurement of
peak RSS and does not isolate the solver's memory requirement.
The process budget includes generation, verification, warm-ups and all trials; a timeout
does not establish the duration of one solver call.

Each curve has 108 runnable plan rows. Receipts and inventory distinguish planned,
attempted, finished, complete, failed, partial, interrupted and missing processes.
All successful prefixes of incomplete or failed processes are excluded from timing.
Explicit size exclusions are reported separately. A green measurement job can therefore
contain correctly recorded resource failures; it does not mean every process succeeded.
The report re-audits the exact 32-curve universe before analysis.

The completed [cohort manifest](../../results/summary/standard/cohort.json) records all 32
curves and 3456 planned, attempted and finished processes: 3130 complete and 326 failed
(262 exit-5 allocation failures under the 6000MiB virtual-address cap and 64 exit-124
process timeouts). Partial, interrupted and missing counts are all zero. The 64 explicit
size exclusions remain separate. These are process-accounting results; actual fits and
whole-suite timing totals remain pending from Actions analysis.

The retained [ER/constant/d4 inventory](../../results/summary/standard/inventory/er--constant--d4.json)
already shows why timing and diagnostics must remain separate. For `q03-outer-forced-b64`
and `q03-both-forced-b64-l4`, the Release processes at nominal n=100000 timed out;
n=1000000 failed allocation. Complete timing sizes are only 100, 1000 and 10000, so the
four-size fit gate is not met. Both diagnostics variants completed those three sizes
and 100000. Their times cannot replace the missing Release observations. This checkpoint
is process eligibility evidence, not a computed fit or the whole-suite result.

## Models and acceptance conditions

One fitted series fixes family, degree, weight distribution/type, algorithm, mode and
full parameter dictionary. At each observed size, `y` is the median of accepted records
and `m` the mean recorded edge count. Timing and diagnostics records are never pooled.

| Model | Regressor |
|---|---|
| `m` | `m` |
| `m_plus_n_logloglog_n` | `m + n * log2(log2(log2(n)))` |
| `m_plus_n_log_n` | `m + n * log2(n)` |
| `m_log_n` | `m * log2(n)` |
| `power_m` | `m^alpha`, with fitted exponent `alpha` |

The first four models fit one multiplicative coefficient in log space. `power_m` fits
both coefficient and exponent. Fits require at least four observed sizes spanning at
least 100× in `n`; sizes below 16 are excluded consistently. Non-positive medians or
edge counts, missing fallback records, insufficient sizes, and mixed timing machines
or builds produce explicit `refused` rows. These rules are not relaxed after failures.
Models are evaluated only at measured sizes, without interpolation or extrapolation.

The CSV reports log RMSE and relative RMSE. Its 95% percentile bootstrap resamples
records within each size, using 10000 resamples and seed 20261127. These intervals
describe conditional resampling variability, not model error, independent graph
replications, independent solver seeds or uncertainty across machines. With only ten
timing samples per complete configuration, p95 is descriptive only.

Fallback quantities are kept per reason, with original and contracted sizes and
positive-denominator sample counts. Missing contraction counters and zero denominators
remain undefined. Different reasons are never added into one coverage share.
Even within one reason, region sizes are summed without deduplicating repeated regions
or state copies. These normalized volumes can exceed 1 (Q-69); they are not unique
physical-input coverage or the occurrence fractions `fallback_rate`/`reason_rate`.
Operation counters measure specific instrumented work; constant parameter fields and
branch flags are not work estimates. Zero counters cannot support a multiplicative fit.

## Interpretation

On sparse fixed-degree inputs, `m` and `m + n log log log n` can have similar shape.
A lower residual over four or five finite sizes cannot distinguish asymptotic bounds.
Ratios must be assessed over the actual observed `n,m` range rather than copying a
percentage from an older size range. Resource-censored large sizes remain visible next
to the retained fit, which describes only the accepted sizes.

Mode A always executes its recorded base case at feasible sizes. Mode B changes the
thresholds; Mode C is a practical algorithm without the paper's bound. Shared-VM timing,
finite correctness tests and unique-line coverage do not establish exact real arithmetic,
all randomized paths or the paper's theorem. See the [reproduction report](reproduction.md)
and [correctness evidence](correctness-review.md) for those separate scopes.
