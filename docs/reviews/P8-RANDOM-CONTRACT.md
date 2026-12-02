# P8-RANDOM-CONTRACT audit

Date: 2026-12-02
Scope: the implementation at the P8 contract baseline and the cached arXiv:2611.34911v1 text. This is a source audit; no implementation, CI, or experiment was changed or run.

## Verdict

- **Q43: supported within the implementation domain `0 < t < 2^32`, with a small boundary-test gap.** The integer construction of `H`, the multiword `j`, and the radius threshold do not truncate or wrap within the declared bounds. This supports the representation/exactness claim for the auxiliary integer arithmetic; it does not by itself prove the paper's expected estimator bound.
- **Q45 / D-10: an explicit Mode B deviation, correctly bounded and observable.** The cap is absent by default (Mode A), counts consecutive rejected trials, resets after an accepted round, and emits both a counter and a fallback record when it stops. The cap changes the execution and is not evidence for the paper's uncapped expected-time theorem.
- **D-17 and `P`: parameter plumbing is correct for the shared NameRoutes call when `t` is available.** The default `P` is recomputed from the actual pivot count; an explicit `p_log2` is the declared Mode B replacement. Sample/residual factors and `P` are recorded as deviations.
- **Q88: current supported outer path has no active wrong-`H` execution.** The outer Mode B entry explicitly rejects D-9 (and also D-8/D-11), before the `name_routes_params(1)` value can be used. The `1` is nevertheless a latent propagation defect if D-9 is later enabled. The true `t` is `projected.instance.t = od.pivots.size()` and must be used after owner decomposition, at the projection/NameRoutes boundary.
- **Randomness/termination: implementation correspondence is conditional.** The paper's proof assumes independent uniform random words. `WordRng` is a deterministic SplitMix64 stream selected by a seed. Rejection sampling, shuffles, and permutations are implemented, but a finite seed sweep or fixed-seed benchmark cannot establish the paper's almost-sure termination or expected-work claim.

## Q43: multiword `H` and `j`

The source follows Sec. 6.2, Algorithm 6 lines 6--10 and the paragraph defining `H` and `j`: `H` is a power of two, each scale draws `j` in `[0,H)`, and the radius comparison uses `(H+j) Delta` against `H d`.

`paper_h_log2` builds `(16t)^5` with `WideUint` and repeated shift/add, then doubles a second `WideUint` until it reaches the target (`src/paper/pivots/estimate.cpp:49-74, 236-258`). The input guard is `t < 2^32` (`:413-416`). At the largest permitted `t`, `(16t)^5 < 2^180`, so the eight 64-bit limbs are more than sufficient for this target. The same representation also covers the scaled integer quantities used by Estimate: `tau <= 34`, `ell <= 100` at the upper domain edge, and the accepted Mode B `eta` is at most 256.

`draw_j` allocates `ceil(eta/64)` words and obtains each word through `next_bits`; `check_j` rejects nonzero bits beyond `eta` and extra words (`:210-233`). `radius_threshold` adds the selected powers of `Delta` and the `H Delta` term, without converting `j` or `H` to a narrow integer (`:184-205`). Thus `H=2^eta` and `j` retain their full word representation. The existing unit tests cover `t=2^20` (`eta=120`) and a 70-bit `j`, plus `H=1` (`tests/unit/paper/pivots/test_estimate.cpp:56-81, 86-108`), and test the Mode B `H=1` bound (`:299-312`).

The remaining evidence gap is a direct boundary test near `t=2^32-1` and, separately, a direct `eta=256` radius test. This is a test-strengthening item, not a demonstrated arithmetic defect. A minimal future test should assert the exact exponent and exercise the highest legal `j` word bits; it need not run a graph or benchmark.

For double weights, the source uses the separate `(fraction, exponent)` representation and IEEE-rounded additions; this is a numeric-model decision documented in the Estimate header. The multiword integer conclusion above must not be generalized into an exact-real claim for arbitrary doubles.

## Q45 / D-10, D-17, and `P`

The paper's Algorithm 5 uses `16t` sampling, continues while `|U| > 32t`, accepts when at least half qualify, and has no retry cap (cached paper, Sec. 6.1, Algorithm 5 lines 2--17). The implementation mirrors the loop and acceptance rule (`src/paper/pivots/name_routes.cpp:160-183, 220-255`). The shared default has `retry_cap = nullopt` (`src/paper/pivots/name_routes.hpp:53-66`), so Mode A retains the paper's uncapped stopping rule.

With D-10, `consecutive` increments only on rejected trials and resets to zero after acceptance. At `consecutive >= retry_cap`, the loop stops, increments `name_routes.retry_cap_hits`, and records the remaining residual as a self-certified fallback (`name_routes.cpp:252-273`). The residual then receives its own dictionary weight (`:276-300`), so the cap does not silently discard or mis-certify those edges. The parameter validator rejects cap zero and `residual_factor < sample_factor` (`:54-60`). `PaperParams` repeats these checks and logs D-10 (`src/experimental/paper_experimental/params.cpp:187-195, 375`).

This is a safe finite-stop rule for Mode B, but it is a changed algorithm. The paper's Lemma 6.8 expected-time argument uses a fresh uncapped trial until acceptance and the geometric tail from acceptance probability at least one half. A cap can increase terminal edges and dictionary work and cannot be used to claim that uncapped expected bound. The report must expose cap hits and fallback shares, and must not pool capped results with Mode A.

`name_routes_constants(t)` computes `u`, `g`, and the least legal paper `P` from the supplied instance count (`src/paper/pivots/name_routes.cpp:114-124`). If `p_log2` is absent, `name_routes` uses this actual-instance value; if present, the explicit `2^p_log2` is D-17 (`:131-136`). `PaperParams::name_routes_params` passes D-17 sample/residual factors, `p_log2`, and D-10 cap unchanged (`src/experimental/paper_experimental/params.cpp:329-338`). The Mode B setting log compares each value with the paper value (`:366-375`). No pooling of runs with different `P`, factors, or cap is scientifically valid.

One implementation detail worth preserving in future tests is the uniform subset path: `partial_shuffle` performs a partial Fisher--Yates draw with rejection-based `uniform_below` using one logarithm table (`src/paper/pivots/name_routes.hpp:118-142`). This supports the distributional correspondence under an ideal word source; it does not turn the seeded PRNG into independent true random words.

## Q88: outer `t`, `name_routes_params(1)`, and D-9

The true pivot count is established only after the owner decomposition. `projected_interowner_edges` sets `out.instance.t = od.pivots.size()` (`src/paper/owner/aux_metric.cpp:87-106`). `classify_interowner_edges` then passes that exact instance to shared NameRoutes (`:204-213`). This is the authoritative `t` for Algorithm 5 and Algorithm 6.

The experimental outer adapter currently prepares `p.name_routes` with `params.name_routes_params(1)` (`src/experimental/paper_experimental/sssp.cpp:35-51`). That is safe for the supported outer path because:

1. the same function rejects `outer.h_rule != HRule::kPaper` before constructing the params, so D-9 cannot reach the outer construction;
2. with paper `H`, `NameRoutesParams::estimate.h_log2` remains unset and shared `estimate_constants(actual_t)` computes H from the actual instance; and
3. D-10 and explicit D-17 factors are independent tunables, while an unset `p_log2` is recomputed from the actual instance in shared NameRoutes.

Therefore Q88 is a latent contract/API problem, not an observed wrong-H result on the current supported path. If D-9 is enabled later, `H = least power of two >= 4tT^2` must be derived after `projected.instance.t` is known, not from `1`. The minimal safe design is to defer construction of the D-9 `NameRoutesParams` until the projection/NameRoutes boundary (or pass a parameter factory that receives `projected.instance.t`). Do not derive it from original `n` or assume `od.pivots.size()` before owner decomposition.

Minimal RED specification before any repair:

- construct a Mode B outer configuration with D-9 and an input whose projected owner instance has `t > 1`;
- require either the documented current `invalid_argument` rejection, or, if D-9 is being enabled, assert that the NameRoutes/Estimate setting reports `h_log2 = estimate_constants(t).ell + 2`, not the value for `t=1`;
- assert that the same `t` reaches the shared NameRoutes call and the diagnostic parameter log.

The current D-8/D-11 checks similarly reject unsupported outer variants in `outer_construction_params`; this audit does not recommend weakening those gates.

## Seeds, independence, stopping, and expected cost

The paper's model (Sec. 2) specifies independent uniformly random words and defines uniform integer draws by unbiased bits plus rejection. The implementation's `WordRng` is a deterministic SplitMix64 state initialized from the caller's seed (`src/paper/model/random.hpp:23-48`). `uniform_below`, `random_shuffle`, `random_permutation`, and `partial_shuffle` implement the unbiased transformations (`:58-112` and `src/paper/pivots/name_routes.hpp:118-142`), and Estimate consumes fresh words sequentially for each permutation and `j` (`src/paper/pivots/estimate.cpp:679-685`).

This gives deterministic replay and a plausible pseudorandom stand-in, but the following claims must remain separate:

- **Seed reproducibility:** same seed and same call sequence reproduce the same result.
- **Finite seed evidence:** tests can measure acceptance/cap-hit frequencies and certificate validity over a declared seed set.
- **Paper theory:** almost-sure termination and expected work are statements under the ideal independent-uniform-word model, conditional on the fixed input and the uncapped algorithm. A fixed seed is one deterministic trajectory; a finite seed sweep is not a proof of almost-sure termination or an expected-cost bound.

The existing diagnostics are sufficient to report `trials`, accepted/rejected trials, maximum consecutive rejections, cap hits, and the fallback residual. They can support an explicitly labelled empirical retry-rate/cost table without changing the algorithm. They cannot justify replacing the theoretical model with the observed mean, nor justify a cap-hit-free claim from a finite sample.

## Recommended next action

No source repair is required for Q43, Q45, or the currently supported outer path. Close this audit with the scoped verdicts above. If the project chooses to resolve Q88 by enabling D-9 in the outer branch, add the minimal RED contract first, derive `t` from `projected.instance.t` after owner decomposition, then run the normal implementation and exact-SHA CI gates. Keep D-10 runs and all D-17 settings in separate named cohorts, and report retry/cap counters alongside any numerical results.
