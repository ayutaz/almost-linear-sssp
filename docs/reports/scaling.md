# Standard suite scaling analysis

**English** | [日本語](scaling.ja.md) | [简体中文](scaling.zh-CN.md)

## P8 follow-up (2026-12-03)

P8 repairs and finite model/semantic checks are recorded in the [scoped results](p8-results.md). The registered main study and final CI/sanitizer gates succeeded on GitHub Actions: all 480 main processes completed with zero failures or missing processes. The accepted pilot and its four failed million-vertex cases remain separate. General-real correctness, termination and the complete expected-work ledger remain unresolved. This does not establish full paper reproduction.

Status: measurement collection, strict re-audit and actual analysis complete, 2026-12-02.
Measured source `2cf8ceb0dfac1eecf55f4e9b6823eb70720e557c` / [run 46740690109](https://github.com/ayutaz/almost-linear-sssp/actions/runs/46740690109), attempt 1; analysis source `de5ef23119964345ef75ea0ceb362b5e563aa913` / [run 46792837251](https://github.com/ayutaz/almost-linear-sssp/actions/runs/46792837251), attempt 1. The successful analysis-only replay verified all 32 original artifacts, inventories and checked binaries; no measurement or attempt was replaced or pooled. Full CI 46792835194 and sanitizer 46792839352 also passed. The original report failed after runner communication loss (cause unknown), and the first replay failed at import; both failures remain recorded. These are exploratory shared-VM observations conditional on graph seed 1 and solver seed 1, not a test of the expected-time theorem.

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
size exclusions remain separate. These are process-accounting results; the separately computed fits and refusals are reported below.

The retained [ER/constant/d4 inventory](../../results/summary/standard/inventory/er--constant--d4.json)
already shows why timing and diagnostics must remain separate. For `q03-outer-forced-b64`
and `q03-both-forced-b64-l4`, the Release processes at nominal n=100000 timed out;
n=1000000 failed allocation. Complete timing sizes are only 100, 1000 and 10000, so the
four-size fit gate is not met. Both diagnostics variants completed those three sizes
and 100000. Their times cannot replace the missing Release observations. The actual replay explicitly refuses their time.sssp and time.end_to_end fits; the separate diagnostics fits do not fill missing timing observations.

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

## Observed results

The complete output has 126855 `ok` model rows and 14903 `refused` rows (141758 total). These are model/quantity rows, not independent experiments or a correctness percentage. All seven CSVs, including every refusal, are preserved in the [lossless package](../../results/summary/standard/analysis/README.md). [Quoted rows](../../results/summary/standard/analysis/quoted-rows.json) give exact keys and logical CSV row references. Display values are rounded; the package retains exact emitted values. No statistics or fits were recomputed locally.

### Preselected ER / constant / degree 4, n=10000

All eleven variants are shown. Times below are medians in milliseconds from ten diagnostics-OFF records; mean, p95, stddev and all sample counts remain in timing_summary.csv. p95 is descriptive. Fallback columns are per-reason region-volume ratios, vertices / edges, from six separate diagnostics-ON records. Original denominators are 10000 / 20000; contracted means for the seven non-baseline variants are 9785 / 19993, with six positive-denominator samples for each. Ratios are not deduplicated coverage. Every Mode B row fixes rng_seed=1 and the exact named setting.

| Variant | SSSP median [ms] | end-to-end median [ms] | fallback original V / E | fallback contracted V / E |
|---|---|---|---|---|
| `dijkstra-4ary` | 0.82218 | 0.822271 | n/a (baseline) | n/a (baseline) |
| `dijkstra-binary` | 0.672199 | 0.672295 | n/a (baseline) | n/a (baseline) |
| `dijkstra-fibonacci` | 2.17251 | 2.17268 | n/a (baseline) | n/a (baseline) |
| `dijkstra-radix` | 0.578194 | 0.578279 | n/a (baseline) | n/a (baseline) |
| `q03-both-forced-b1024-l31` | 340.047 | 340.052 | 0.9776 / 0 | 0.99908 / 0 |
| `q03-both-forced-b64-l4` | 509.373 | 509.379 | 0.96295 / 0 | 0.984108 / 0 |
| `q03-outer-forced-b64` | 505.536 | 505.542 | 0.96295 / 0 | 0.984108 / 0 |
| `q03-scaled-L3-L2` | 349.503 | 349.509 | 0.97325 / 0 | 0.994635 / 0 |
| `paper-faithful` | 36.3928 | 36.3932 | 0.9785 / 0.99965 | 1 / 1 |
| `paper-faithful-d1` | 4.00578 | 4.00602 | 0.9785 / 0.99965 | 1 / 1 |
| `practical-local` | 100.958 | 100.958 | 0 / 0 | 0 / 0 |

The following reason keys apply to the matching timing rows. Occurrence rate and reason rate remain distinct from normalized volume; none means a recorded empty fallback list, not missing instrumentation.

| Variant | Reason | mean region count | fallback_rate / reason_rate | positive contracted V / E samples |
|---|---|---|---|---|
| `q03-both-forced-b1024-l31` | `local: k <= 31*L_k^0 (paper base case)` | 9776 | 1 / 1 | 6 / 6 |
| `q03-both-forced-b64-l4` | `local: k <= 31*L_k^0 (paper base case)` | 9629.5 | 1 / 1 | 6 / 6 |
| `q03-outer-forced-b64` | `local: k <= 2*L_k^4 (paper base case)` | 9629.5 | 1 / 1 | 6 / 6 |
| `q03-scaled-L3-L2` | `local: k <= 31*L_k^0 (paper base case)` | 9732.5 | 1 / 1 | 6 / 6 |
| `paper-faithful` | `outer: N <= L_N^64 (paper base case, scan Dijkstra)` | 1 | 1 / 1 | 6 / 6 |
| `paper-faithful-d1` | `outer: N <= L_N^64 (paper base case, binary-heap Dijkstra, deviation D-1)` | 1 | 1 / 1 | 6 / 6 |
| `practical-local` | `none` | 0 | 0 / 0 | 6 / 6 |

### Time model results

Each coefficient/log-RMSE pair is copied from scaling_fit.csv. Coefficients use the original nanosecond unit. Power exponents show the emitted 95% within-size bootstrap interval. Observed n values and record counts are explicit; two three-size Mode B series are refused in both timing quantities. All five models and coefficient intervals remain in the complete CSV.

#### time.sssp

| Variant | observed n | records | m: c / log RMSE | m+n logloglog n: c / log RMSE | power_m alpha [95% interval] |
|---|---|---|---|---|---|
| `dijkstra-4ary` | 100;1000;10000;100000;1000000 | 50 | 51.1163 / 0.939525 | 26.661 / 0.881903 | 1.28391 [1.25878, 1.29125] |
| `dijkstra-binary` | 100;1000;10000;100000;1000000 | 50 | 47.3153 / 0.838883 | 24.6785 / 0.785807 | 1.24766 [1.21676, 1.25405] |
| `dijkstra-fibonacci` | 100;1000;10000;100000;1000000 | 50 | 122.035 / 0.60753 | 63.6503 / 0.551171 | 1.18321 [1.17062, 1.18678] |
| `dijkstra-radix` | 100;1000;10000;100000;1000000 | 50 | 37.3512 / 1.0427 | 19.4814 / 0.986231 | 1.31578 [1.2943, 1.32158] |
| `q03-both-forced-b1024-l31` | 100;1000;10000;100000 | 40 | 14796.3 / 0.491992 | 7852.4 / 0.446503 | 1.17492 [1.17024, 1.18221] |
| `q03-both-forced-b64-l4` | 100;1000;10000 | 30 | refused: 3 sizes with n >= 16 (need >= 4) | — | — |
| `q03-outer-forced-b64` | 100;1000;10000 | 30 | refused: 3 sizes with n >= 16 (need >= 4) | — | — |
| `q03-scaled-L3-L2` | 100;1000;10000;100000 | 40 | 2246.97 / 2.3783 | 1192.47 / 2.32609 | 1.87208 [1.82006, 1.88634] |
| `paper-faithful` | 100;1000;10000;100000 | 40 | 1146.45 / 2.03913 | 608.42 / 1.9872 | 1.77188 [1.75355, 1.77561] |
| `paper-faithful-d1` | 100;1000;10000;100000;1000000 | 50 | 234.75 / 0.588656 | 122.44 / 0.53245 | 1.17734 [1.15138, 1.18356] |
| `practical-local` | 100;1000;10000;100000 | 40 | 4741.21 / 0.449349 | 2516.16 / 0.405039 | 1.15814 [1.15501, 1.16217] |

#### time.end_to_end

| Variant | observed n | records | m: c / log RMSE | m+n logloglog n: c / log RMSE | power_m alpha [95% interval] |
|---|---|---|---|---|---|
| `dijkstra-4ary` | 100;1000;10000;100000;1000000 | 50 | 51.3567 / 0.933391 | 26.7863 / 0.875908 | 1.28193 [1.25735, 1.2891] |
| `dijkstra-binary` | 100;1000;10000;100000;1000000 | 50 | 47.5165 / 0.834672 | 24.7834 / 0.781849 | 1.2459 [1.21524, 1.25245] |
| `dijkstra-fibonacci` | 100;1000;10000;100000;1000000 | 50 | 122.222 / 0.605687 | 63.7479 / 0.549414 | 1.18258 [1.17007, 1.1862] |
| `dijkstra-radix` | 100;1000;10000;100000;1000000 | 50 | 37.5782 / 1.03571 | 19.5999 / 0.979454 | 1.31326 [1.29218, 1.31893] |
| `q03-both-forced-b1024-l31` | 100;1000;10000;100000 | 40 | 14804.1 / 0.491565 | 7856.56 / 0.446124 | 1.17468 [1.16999, 1.18196] |
| `q03-both-forced-b64-l4` | 100;1000;10000 | 30 | refused: 3 sizes with n >= 16 (need >= 4) | — | — |
| `q03-outer-forced-b64` | 100;1000;10000 | 30 | refused: 3 sizes with n >= 16 (need >= 4) | — | — |
| `q03-scaled-L3-L2` | 100;1000;10000;100000 | 40 | 2278.69 / 2.36302 | 1209.3 / 2.31095 | 1.86522 [1.81489, 1.87879] |
| `paper-faithful` | 100;1000;10000;100000 | 40 | 1147.4 / 2.03825 | 608.927 / 1.98634 | 1.77147 [1.75325, 1.77523] |
| `paper-faithful-d1` | 100;1000;10000;100000;1000000 | 50 | 234.917 / 0.587821 | 122.527 / 0.531654 | 1.17705 [1.15115, 1.18323] |
| `practical-local` | 100;1000;10000;100000 | 40 | 4741.6 / 0.449286 | 2516.37 / 0.404984 | 1.1581 [1.15497, 1.16212] |

### Instrumented operation counts

The next table uses genuine ops.comparisons and ops.additions from six diagnostics records at n=10000, with their independently computed scaling fits. c/log-RMSE columns use m_plus_n_logloglog_n; power exponents retain bootstrap intervals. The two variants with refused timing fits have four diagnostic sizes and may fit counters independently. The full eight operation keys and all emitted diagnostic fields remain in the CSV. Constant parameters and branch flags are retained for compatibility, but are not evidence of operation growth.

| Variant | comparisons / additions at n=10000 | diagnostic n | comparisons c / log RMSE | comparisons alpha [95%] | additions c / log RMSE | additions alpha [95%] |
|---|---|---|---|---|---|---|
| `dijkstra-4ary` | 207264 / 39986 | 100;1000;10000;100000;1000000 | 5.20192 / 0.265654 | 1.0994 [1.09757, 1.10122] | 1.0428 / 0.062175 | 0.999969 [0.999969, 0.999969] |
| `dijkstra-binary` | 198056 / 39986 | 100;1000;10000;100000;1000000 | 5.0057 / 0.27989 | 1.10394 [1.10285, 1.10503] | 1.0428 / 0.062175 | 0.999969 [0.999969, 0.999969] |
| `dijkstra-fibonacci` | 144442 / 39986 | 100;1000;10000;100000;1000000 | 3.54616 / 0.179873 | 1.07272 [1.07157, 1.07389] | 1.0428 / 0.062175 | 0.999969 [0.999969, 0.999969] |
| `dijkstra-radix` | 49759.5 / 39986 | 100;1000;10000;100000;1000000 | 1.29422 / 0.0574822 | 1.00123 [1.00114, 1.00133] | 1.0428 / 0.062175 | 0.999969 [0.999969, 0.999969] |
| `q03-both-forced-b1024-l31` | 984610 / 515430 | 100;1000;10000;100000 | 21.0341 / 0.275747 | 1.1198 [1.11939, 1.1202] | 12.352 / 0.579237 | 1.2274 [1.22691, 1.22789] |
| `q03-both-forced-b64-l4` | 3.92991e+06 / 1.50195e+07 | 100;1000;10000;100000 | 58.8403 / 1.02146 | 1.40526 [1.40418, 1.40634] | 86.2814 / 2.0564 | 1.77928 [1.77822, 1.78032] |
| `q03-outer-forced-b64` | 3.92991e+06 / 1.50195e+07 | 100;1000;10000;100000 | 58.8403 / 1.02146 | 1.40526 [1.40418, 1.40634] | 86.2814 / 2.0564 | 1.77928 [1.77822, 1.78032] |
| `q03-scaled-L3-L2` | 1.00668e+06 / 519650 | 100;1000;10000;100000 | 31.8156 / 0.728098 | 1.18729 [1.18484, 1.18977] | 7.80305 / 1.92316 | 1.7225 [1.72167, 1.72332] |
| `paper-faithful` | 2.54141e+07 / 49770 | 100;1000;10000;100000 | 235.914 / 2.39426 | 1.95099 [1.94877, 1.95323] | 1.32013 / 0.0568297 | 1.00027 [1.00027, 1.00027] |
| `paper-faithful-d1` | 247827 / 49770 | 100;1000;10000;100000;1000000 | 6.36545 / 0.206048 | 1.08159 [1.08075, 1.08243] | 1.29761 / 0.0613814 | 1.00019 [1.00019, 1.00019] |
| `practical-local` | 493436 / 278307 | 100;1000;10000;100000 | 13.0228 / 0.0445483 | 1.00497 [1.00489, 1.00504] | 7.32869 / 0.0348094 | 1.00905 [1.00865, 1.00944] |

### Reviewed runtime figures

These two original PNGs were visually checked for readable axes, units, full parameter labels and private identifiers; their bytes and artifact hashes are unchanged. The verified artifact retains all 121 original PNGs. Some unselected residual titles and speedup tick labels overlap; their numeric CSVs remain authoritative. See [figure review](../../results/summary/standard/analysis/figure-review.json).

![ER runtime](figures/standard/runtime_vs_n__er.png)

Exploratory ER runtime by weight distribution and degree; each panel is one curve/VM.

![Grid runtime](figures/standard/runtime_vs_n__grid.png)

Exploratory grid runtime by weight distribution; each panel is one curve/VM.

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
