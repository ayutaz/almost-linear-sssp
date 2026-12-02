# P8 main multi-seed preregistered protocol

**English** | [日本語](p8-protocol.ja.md) | [简体中文](p8-protocol.zh-CN.md)

This document freezes the P8 main measurement scope after the pilot and its strict
analysis-only replay. It defines the planned experiment, accounting rules, and claim
boundaries. It contains no main-run performance result. Actual measurement and fitting
are performed on GitHub Actions; local execution is not a substitute.

## 1. Scope and claim boundary

The main study compares seven deterministic implementations with the paper-experimental
Mode B setting below on ER graphs with `uniform_int` `uint64` weights. It is an empirical
comparison under the stated hosted-VM conditions. It does not by itself establish the
paper's expected-time theorem or a global performance claim. `practical-local` remains
paper-inspired and is not the paper algorithm.

The six curves are the Cartesian product of density `d ∈ {2,16}` and graph seed
`G ∈ {1,17,1000}`. Every size, algorithm/setting, solver seed, trial, and both builds
for one curve stay on one VM. Different curves may use different VMs and are never
pooled as if they were one machine.

## 2. Frozen main configuration

| Field | Frozen value |
|---|---|
| graph type | `er` |
| densities | `2`, `16` |
| graph seeds | `1`, `17`, `1000` |
| sizes `n` | `100`, `1000`, `10000`, `100000` |
| weight distribution/type | `uniform_int` / `uint64` |
| sources | `1` |
| order seed | `20261202` |
| deterministic algorithms | `dijkstra-binary`, `dijkstra-4ary`, `dijkstra-fibonacci`, `dijkstra-radix`, `paper-faithful`, `paper-faithful-d1`, `practical-local` |
| Mode B algorithm/setting | `paper-experimental` / `q03-both-forced-b64-l4` only |
| Mode B solver seeds | `1`, `17`, `1000` |
| Release repetitions | 3 trials + 1 warm-up |
| Release-diag repetitions | 1 trial + 0 warm-up |
| process timeout | 180 seconds, whole-process deadline |
| Linux memory cap | 6000 MiB `RLIMIT_AS` |
| curve parallelism | at most 4 curves concurrently |
| explicit scan exclusions | none |

A deterministic algorithm has one planned job per size per build. Mode B has one job per
size, build, and solver seed. Thus each curve has 40 Release jobs and 40 Release-diag
jobs, 80 jobs total; six curves have 480 planned jobs. The deterministic algorithms use
the canonical null solver-seed identity. Mode B's `setting` and `solver_seed` are part of
the identity and must match exactly.

If every planned process succeeds, the record accounting is 960 Release rows: 720 timed
trial rows and 240 warm-up rows, plus 240 diagnostic rows. These are planned counts, not
observed results. Warm-ups, failures, partial prefixes, and diagnostic timing are not
mixed into the Release timing sample.

## 3. Budget and CI execution

The current runner budget is `80 * (180 + 10) + 900 = 16100` seconds per curve
(268.33 minutes), below the 350-minute per-curve limit. Six curves at max-parallel 4
require at least two matrix waves. Wall-clock completion time is not promised.

The checked `release` binary has diagnostics off and supplies primary timing. The checked
`release-diag` binary has diagnostics on and supplies operation counters, fallback records,
and retry information. Both builds use the same graph, source, order seed, and planned
identities. Actual runs, fitting, and report generation are GitHub Actions operations.
No new plot artifact is required by this protocol.

## 4. Provenance and fail-closed verification

The measured source and checked binary source SHA is `364834b58876ebe9033d77dbc357ad01438fcaa5`.
The checked binary archive SHA-256 is
`fcc324509b36650aede8c7a1ff83f5c9ab660909bbf4a5be6a83a93e26dda830`; the checked binary
manifest SHA-256 is
`ec7ac718a69c8635d50a0bda602b645935cc2e8642538ae2e8cce0b0b27681ab`.

Registration records a protocol commit SHA separately from the workflow/source commit;
the value is supplied by CI at registration and must not be a self-reference. Before
measuring, Actions verifies the provider artifact digest, original job artifacts, checked
source/binaries, clean environment, saved canonical plan, and source/run/curve/VM nonce
identities. Any mismatch fails closed. The original pilot archive is reused unchanged;
it is not rebuilt locally or silently replaced.

## 5. Records, failures, and audit

Every planned attempt has start and finish receipts, logs, stderr, and its raw records.
Exit-zero partial prefixes are retained but are not successes. A process with
`memory_limit`, timeout, interruption, missing receipt, invalid source/build identity, or
partial trial identity remains an explicit failure or censored process. Audit may report
that all attempts are accounted for while `all_complete` is false; those properties are
separate.

The report must preserve expected job/size/graph-seed/solver-seed identities and failure
counts. It must refuse a timing fit when any required size, graph seed, solver seed,
source, build, or trial/warm-up identity is missing or duplicated. A failed process is
never replaced by zero, interpolation, or an assumed elapsed time.

Fallbacks are reported per reason with original `(n,m)` and contracted `(N,m')`
denominators. Positive recorded volumes are not capped; a zero or missing denominator is
`undefined`. Genuine operation counters and retry records retain their raw solver-seed
identity. Construction time is `not measured` unless an independent schema field exists.

## 6. Analysis and uncertainty

Primary scaling fits use only successful Release trial rows and require all four sizes and
all planned graph/solver/trial/source identities. Statistics report median, mean, p95,
standard deviation (population `ddof=0`), `n`, minimum, and maximum; p95 is linear
interpolation of order statistics and is reference-only for small samples. Warm-up,
failed, partial, and diagnostic rows are excluded from these timing statistics.

Aggregation is nested: trial medians are taken within each solver seed, then solver-seed
medians within each graph seed, then the graph-seed curve is fitted. Solver seeds are
nested, and graph and solver axes are never pooled. The graph-seed bootstrap has the
three graph seeds as independent clusters and is exploratory because each curve is
measured on a hosted VM; VM effects are therefore confounded with the graph cluster.
A fit or bootstrap with insufficient complete clusters is explicitly refused.

`release-diag` timing is never a Release performance sample. Its timing, if shown, is
observational only; diagnostics are summarized separately as full operation counters,
fallback-by-reason, and retry records. No diagnostic timing is used in the primary fit.

## 7. Pilot evidence and bounds

The original pilot was workflow run `46914954660`. Its measurement completed with 48
planned/attempted/finished jobs, 44 complete and 4 failed. All four failures were the
Mode B setting at `n=1000000`, graph seed 1, solver seeds 1 and 17, in both Release and
Release-diag; they were allocation failures with null timing. The original report failed
because `inventory.curve` was missing.

Strict analysis-only replay `46926710245` succeeded with analysis source
`f48c7f95b49d9cdf54d0df66cf0d775969ae7b12`, preserved 114 raw and 114 usable records,
and preserved the four failure records. The original and replay inventory files have the
same SHA-256
`AEBB35733907711D72C5C85F1B34B537A2AC5747B78CCBFF4D462B4EA376C1E7`.
The replay is not a new measurement. With one graph seed, every eligible graph-cluster
bootstrap was correctly refused; the Mode B Release fit was refused because `n=1000000`
was incomplete; diagnostic timing fits were refused by design.

The three other Mode B settings (`q03-outer-forced-b64`, `q03-both-forced-b1024-l31`,
`q03-scaled-L3-L2`) remain in the codebase but are outside this study; they are not
silently relabelled as failures or deleted. The `n=1000000` pilot failures remain in the
pilot archive and are outside the preregistered main scope. No result here is a claim of
complete paper reproduction.

## 8. Registration and completion gates

Before measurement, require the accepted pilot/replay, exact binary-source CI/sanitizer,
registered plan, provider-byte reuse verification and per-curve budget check. The new
orchestration's full gates may run alongside measurement; integration waits for both
CI and sanitizer on that exact orchestration checkpoint. The six main curves are audited
after execution. All actual fits run on Actions, with raw artifacts, receipts, inventories,
failure/refusal summaries and provenance retained.
