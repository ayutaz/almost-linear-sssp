# Correctness evidence after repairs

**English** | [日本語](correctness-review.ja.md) | [简体中文](correctness-review.zh-CN.md)

Status: in progress, 2026-12-02. This reconciles the historical independent reviews with
later regression tests, independent reference algorithms and a lead source audit. The later
repairs have not received a newly recorded review by another person. Historical review
verdicts remain attached to their original source snapshots.

The source is arXiv:2611.34911v1, Sec 2–8; its cached PDF has the pinned SHA256
`0dc54949de1f27014e25609c44146a2718142f2a97205992423e78e692d609bc`.
The PDF/text are local research inputs and are not redistributed here.

| Area | Finding or acceptance check | Current evidence | State |
|---|---|---|---|
| Sec 4 origin rule | Saturated expiry and slot end erased the integer comparison (hierarchy F-4) | 382fe33, tested cb795f8; ci 46668717385 / sanitizer 46668724620 | Repair verified |
| Sec 4 double gaps | Cancellation could produce an infeasible supplemental offer (hierarchy F-1, local F-2) | D-35 / ADR 0009, 46f8f18 tested a9560bd; 26 targeted items, ci 46681686728 / sanitizer 46681696574 | Repair verified within recorded checks |
| Sec 4 invalid inputs | Invalid root arcs and non-finite links were accepted or could hang (hierarchy F-2/F-3) | P3-NORMALIZE-INVALID, 8133b84; current base snapshot 7002050 passed ci 46704429788 / sanitizer 46704437143 | Regression checks verified |
| Sec 5 / copy distances | A constrained state copy beyond uint64 range caused rejection of a representable vertex distance (local F-1) | Q-83 / P3-EVAL-RANGE-COPIES; current base snapshot 7002050 full gates passed | Recorded vertex/copy rule verified |
| Sec 7 auxiliary arithmetic | Unrelaxable scaled edges raised overflow (owner-model F-1) | b80166f tested e2f2f61, ci 46669499057 / sanitizer 46669507887 | Earlier repair verified |
| Sec 7/8 wide keys | Scaled R/U+ and radial coordinates can exceed 64 bits while physical distances fit | d328081: both 55-item phases in 46718600103; ci 46718598483 / sanitizer 46718603875; integrated 747e769 | Repair verified at valid-AuxGraph boundary |
| Mode B | Four named Q-03 settings, all ten families, 20 seeds, two weight types, local clusters | ddb6b3e; ci 46691984229 / sanitizer 46691992397; distance/parent/branch mutants detected 3/3 | Verification task DONE |
| Sec 8.2 SC-14 | Exact distances and trees on at least 300 actual unaligned inputs | f7a91f7 / 46707293822: 395 candidates, 300 qualifying, 1185 BF/tree checks; mutants detected 2/2 | Full ci 46708286668 / sanitizer 46708293153 passed; integrated c0f9abf |
| Coverage | At least 90% of unique executable lines in src/paper; explain gaps | 2c44d5d / 46726451195: 1650 CTest passed; accounting failed. 68277c2 / 46743115824: strict HTML/DA + full mapping denominator rerun | Final percentage not accepted |

## Combined-source validation

Frozen combined C++ source 2c44d5d passed ci 46726448088 and sanitizer 46726454516.
The built-tool repair 2cf8ceb retains identical src/include/tools/build inputs and passed
ci 46733989041 and sanitizer 46733996187. Its actual Debug Python suite recorded 988
passes / 2 conditional skips; Release interoperability recorded 104 passes / no skips.
These are separate compiled modes, not additional benchmark samples.

Coverage 46726451195 on 2c44d5d passed every one of 1650 CTest items and exported its
profile. Its accounting gate failed; no final percentage is accepted. Strict HTML/DA
cross-checking and a mapping-only denominator that retains omitted profile lines are
being validated at 68277c2 / coverage 46743115824. The 90% criterion is unchanged.

Q-79 now records the finite uint64 SC-14/PL-11 closure. Q-82 records the implemented
original/contracted per-reason fallback policy. Q-87 explicitly documents the double
range and rejected inputs; broader real-weight outer support remains open. Other report
caveats include Q-05/43 (word-model choices), Q-45 (small-P acceptance), Q-50
(contracted-height interpretation), Q-86 (numeric exception type), Q-88 (outer t=1),
Q-89 (test-side outer checker), Q-90 (large caller-supplied c0), Q-91 (mutated normalized
inputs), and Q-92 (large atoms are necessary, not guaranteed). See the current
[question register](../research/open-questions.md); none is silently resolved by a green CI.

## Scope of the recorded observations

The unchanged full-mantissa double property at f7a91f7 / Actions 46707293822 recorded 600
exact-reference evaluations, 13,096 vertex evaluations and maximum relative error
4.39043e-16. Every check retained the documented hop-based tolerance. This finite sample
covers hierarchy evaluation, not all real-weight inputs of the complete outer algorithm.
Mode B's PL-10 sample had 134 verified returns and 6 rejected non-dyadic inputs. Those
rejections are failures of their inputs, not successful answers or reference replacements.

SC-14 uses exact P=1 route names to isolate the Sec 8.2 pipeline. Every candidate, including
those without unaligned blocks, is checked at three sources against independently written
128-bit Bellman-Ford. Restored trees are checked for `dist[source] = 0`, arc feasibility, tight
parent edges and parent reachability. The 300 qualifying inputs come from 395 candidates;
all 1185 distance/tree checks passed. Mutations built successfully, failed real assertions
(CTest 8), and restored their original source hashes. This is separate from NameRoutes
randomized-search coverage. Fixed adversarial families in the Mode B matrix repeat topology
while varying solver RNG; they are not 20 distinct random topologies.

## Lead audit of the wide-key boundary

At d328081, the uint64 wrapper narrows only the auxiliary input-unit distance view,
with sentinel saturation. Scaled distances, calendars, atoms, families, registration,
arrival/emission records, branch metadata and scan counts retain their wide values.
The promotion reconstructs R from the original parent edges of T', checks root/order/
endpoints and the supplied finite or saturated R, and preserves vertex/edge identities.
T' contains the uncut MST edges after pivot identification, not collapsed radius spokes.

For fewer than 2^32 vertices and uint64 tree edges, R < 2^96, scaled R < 2^103,
U+ < 2^104 and the first grid point at least four times scaled R is < 2^106.
Other auxiliary sums saturate conservatively. The integer outer deletion test first
rejects deletion if any nonnegative right-hand term reaches 128w; every remaining term
is below 2^71, so adding three cannot wrap UInt128. Physical arcs remain W while outer
radial coordinates use CalendarKey<W>. Separate-grid origins are original edge weights,
so conversion to input units fits; later table doublings retain their saturation rule.

Targeted Actions 46718600103 validated d328081 in both 55-item phases; its exact source,
task scope and unchanged event prefix were checked before importing evidence. Full ci 46718598483 and sanitizer 46718603875 subsequently passed; integration 747e769
preserves that exact tested source. This audit is not a new independent-person review.
The live mapping and API comments are synchronized in the closure documentation.

## Remaining closure and limits

Combined-source gates have passed at the snapshots above. The final >=90% coverage
report remains required. D-35's outward-rounded gaps may increase evaluator work. D-36 is a
numeric-representation deviation; its valid-AuxGraph boundary does not establish every
upstream projected-routing representation limit. Existing double rejection conditions and
open questions remain explicit caveats. Finite differential samples and operation counters
do not establish the paper's expected-time theorem. Feasible Mode A public calls use the
recorded outer base case; the forced construction evidence belongs to Mode B.

Historical reports: [hierarchy](../reviews/P4-REVIEW-hierarchy.md),
[local](../reviews/P4-REVIEW-local.md), [owner/model](../reviews/P4-REVIEW-owner-model.md),
[outer](../reviews/P4-REVIEW-outer.md). Their detailed observations and original verdicts
are preserved. Current task completion and exact CI source snapshots are tracked in
[TASKS](../TASKS.md) and [PROGRESS](../PROGRESS.md).
