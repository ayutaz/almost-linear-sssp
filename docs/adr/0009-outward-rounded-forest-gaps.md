# ADR 0009: Outward-rounded double forest gaps

**English** | [日本語](0009-outward-rounded-forest-gaps.ja.md) | [简体中文](0009-outward-rounded-forest-gaps.zh-CN.md)

Date: 2026-12-02. Status: accepted; implementation verified for the recorded checks.
Task: P3-EVAL-DOUBLE-ROUNDING. Deviation: D-35. Paper: Sec 4.2, Lemmas 4.4–4.5;
Sec 4.3, Alg 2 l.6, Lemma 4.6. Supersedes D-27's permission for gaps to round below a walk.

The F-root sum formula can cancel small connector lengths after a large prefix. The review's
path with weights 2^53, 2, 3 returns 4 instead of 5 from source 1. CI run 46670505823 on
843f729 confirms both regressions and 704 exact-reference property assertion failures.

Keep the existing nearest-rounded root sums for compatibility, and add lower/upper root-sum
bounds for double only. Extend these bounds by directed addition. For finite sums, TwoSum
recovers the rounding residual; nextafter changes a result by one representable step only
when the residual points outside the required bound. A positive overflow has lower bound
DBL_MAX and upper bound infinity. Assume IEEE round-to-nearest and no fast-math, as in the
existing double numeric contract. This does not change the floating-point environment.

For a forest move a–b with LCA l, compute (hi[a]−lo[l])+(hi[b]−lo[l]) towards +infinity.
Each difference bounds its exact root-sum difference, and their sum bounds the forest walk.
Accumulate traversal charges towards +infinity too. Thus a materialised gap cannot fall
below its certified walk because of cancellation. Infinite upper bounds remain conservative
and suppress supplemental offers; protected witnesses still use the original state arcs.
Exactly representable operations remain exact; uint64 arithmetic and ordering are unchanged.

The extra arrays use O(N) space and arithmetic uses a constant number of operations per
forest step. Counters include the added length additions and residual comparisons. nextafter
is a numeric operation outside the paper's opaque-real model. Inflated gaps may increase
evaluator work, so the paper's exact real-arithmetic work bound is not claimed for rounded
inputs. Never loosen the documented shortest-path tolerance to accept the repair.

Acceptance requires the minimal regressions, the 600 full-mantissa exact-reference runs,
existing exact-arithmetic/range tests, and full ci/sanitizer gates. This ADR does not itself
certify the implementation or resolve other double rejection conditions (D-24, Q-87).

Validation: implementation 46f8f18 tested as a9560bd. Targeted Actions 46681686666 passed all 26 CTest items, including 600 exact-reference evaluations, both regressions, exact-integer/range cases and overflow/subnormal bounds. Full ci 46681686728 and sanitizer 46681696574 succeeded. The hop-based tolerance was unchanged. The original successful log did not capture the maximum error. A later targeted run on f7a91f7 (Actions 46707293822) retained the same strict 600 evaluations / 13,096 vertex evaluations and observed maximum relative error 4.39043e-16; no tolerance was changed. This is a finite-sample observation, not a universal-input guarantee; that test-only snapshot passed full ci 46708286668 and sanitizer 46708293153. Integrated locally in 2e2fe4e; combined-main validation is separate.
