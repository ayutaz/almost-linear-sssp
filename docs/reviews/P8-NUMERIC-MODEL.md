# P8 numeric-model audit

Status: **audit complete; reproduction claims remain unresolved**, 2026-12-02.

This review is scoped to C1–C4 and C7 of `docs/reports/p8-claims.md`. It audits the live
implementation and the cached arXiv v1 text for D-13, D-15, D-19, D-21–D-30, D-35 and
D-36. It does not rerun benchmarks, CI, coverage, or the already accepted finite review
jobs. The paper is cited by section and cached-text line; its text is not reproduced here.

## Verdict by deviation

| Deviation | Live implementation | Model/correctness consequence | P8 disposition |
|---|---|---|---|
| D-13 | `src/paper/local/saturating.hpp`, local radial classification and Sec. 5.4 support construction use saturating sums/doublings. | The paper permits capping products used only in integer size tests (Sec. 2, l.367); the implementation extends this to real-valued classification/sentinel quantities. For unsigned integers, a saturated product above the finite maximum dominates every finite operand. For `double`, the product is rounded before it becomes `+inf`; the saved property tests cover finite fixtures and threshold SCCs, not an all-input proof that every later decision is unchanged. | Adopted operationally, but C1/C7 remain unresolved for the extended double and asymptotic model claim. |
| D-15 | `order_children` materializes each forest gap as one nonnegative scalar. Integer root sums use `ForestLength<uint64_t> = UInt128`; double uses outward bounds after D-35. | The paper's Sec. 2 signed-pair representation avoids cancellation. The scalar gap is exact for representable integer gaps and conservative for D-35 doubles, but it is a representation and work change. Inflated gaps can create more evaluator work, so the real-arithmetic bound is explicitly not claimed for rounded doubles. | Adopted scalar implementation; exact-real correspondence and double complexity remain unsupported. |
| D-19 | `evaluate.cpp` computes the second origin rule as successive scalar subtractions. Integer arithmetic is exact; double records `eval_origin_rounding_fallbacks` and chooses the first origin when the scalar subtraction rounds outside the slot. | This is a direct deviation from the paper's signed-pair subtraction. It changes the slot grid on affected double inputs. Existing tests establish finite tolerance behavior and the documented fallback, not exact real-weight correctness. | Candidate/limited double scope; do not promote to C3. |
| D-21 | Alg. 7 stores calendar values at scale `2^7`, returns `scaled_distance`, and `calendar_unscale` performs seven halvings before exposing `distance`; Sec. 8 consumes the wide scaled value. | The paper allows a common scale, but halving is outside the listed comparison/addition operations. Integer low bits are checked by the implementation and are exact; double halving is exact only where the representation permits it. | Adopted implementation deviation; charge the conversion separately in any work accounting. |
| D-22 | Owner family gaps are materialized as `(R_i-R_lca)+(R_j-R_lca)` in `owner_distances`; the result is an ordinary length. | Same signed-pair issue as D-15, now in Alg. 7 proposals. Integer values are exact when the wide representation fits; double values follow the documented dyadic/rounding scope. | Adopted, but C1/C3 remain conditional. |
| D-23 | `normalize`, Evaluate bookkeeping, slot ends, expiry and offers use `sat::add`; range-exceeded copies are marked and resolved by `least_value_per_vertex`. | This is a semantic extension of D-13 to quantities the paper treats as real-register sums. The implementation is conservative for integer upper bounds, but it changes the failure boundary for nonrepresentable tentative distances. | Candidate in the deviation register; integer behavior has regression evidence, but the invariant “saturation never changes a later decision” is not proved for every caller. |
| D-24 | Double slots or origin subtraction that round back to their start raise `std::domain_error`; no result is returned. | This explicitly rejects part of the paper's real-weight domain. The sufficient acceptance condition is stated in `evaluate.hpp`; it is not a theorem for all finite IEEE inputs. | Explicit rejection contract; C4 is only supported on the named accepted domain. |
| D-25 | `child_order` computes integer forest root distances and charges in `UInt128`. | This preserves finite integer gaps that overflow the input `uint64_t`, but uses a wider representation than the paper's opaque real register. Its operation cost is not one unit-cost real-register operation under a bit-cost model. | Correctness support for the tested bounded integer domain; C1/C7 require a separate bit-cost accounting. |
| D-26 | Gaps that do not fit the public weight type saturate to infinity and are not posted as supplemental offers. | This is safe only because the gap is used as an upper bound and the supplemental offer is optional under the documented evaluator contract. It must not be described as an exact path-length operation. | Conditional integer invariant; retain as an explicit candidate until caller-by-caller proof is complete. |
| D-27 | The former nearest-root-sum cancellation is superseded by D-35; infinite upper bounds produce infinity, never NaN. | D-35 repairs the recorded finite double under-estimate by using outward intervals, but conservative infinity can reject/skip work even when the exact gap would fit. | Precision repair supported by the frozen finite tests; general real-weight and complexity claims remain open. |
| D-28 | `OwnerDecomposition::root_distance` and deletion-side tree sums use `TreeLength<uint64_t>`/wide integer arithmetic. | Auxiliary root sums are preserved beyond `uint64_t`; this is outside the paper's single opaque-register abstraction and needs limb-cost accounting. | Candidate representation deviation; finite integer evidence is not a proof of the paper's model. |
| D-29 | `R_v` is saturated in the local decomposition; valid Alg. 7 uint64 inputs later reconstruct `R` from `T'` in `UInt128` under D-36. | Saturating `R_v` is safe only for the local classification uses that never need its exact value. The Sec. 7 reconstruction path is a separate wider representation. | Conditional and caller-specific; no global “all R values are exact” claim. |
| D-30 | Double deletion keeps an edge when the right side is infinite and deletes when only the left side is infinite; the finite decision uses exact expansion arithmetic. | Keeping an undecidable edge is distance-conservative but may enlarge the graph and invalidates the paper's size/work bound for that case. The policy is outside Q-06's exact opaque-real model. | Adopted finite-input policy; complexity and full real-weight correctness remain unresolved. |
| D-35 | `child_order` keeps outward-rounded root intervals using TwoSum/`nextafter` and charges toward `+infinity`. | This prevents a scalar cancellation from underestimating a physical walk. It adds arrays and constant arithmetic per forest step and can inflate gaps, so the exact double evaluator bound is not claimed. | Adopted and independently tested at the frozen finite scope; not a C3/C7 closure. |
| D-36 | `CalendarKey<uint64_t>` is `UInt128`; Alg. 7 promotes valid AuxGraphs, reconstructs exact `R`, keeps scaled metadata through Sec. 8, and narrows only the auxiliary input-unit view. | This repairs the old 64-bit scaled-key rejection for the named valid-AuxGraph boundary. It introduces wide integer storage and arithmetic, which is not an opaque real register and is not unit cost under a bit model. Upstream projected-routing limits and double rejection rules remain. | Adopted at the stated uint64 boundary; C1/C7 still need explicit cost and domain limits. |

## Current acceptance domain

The live `Len`/`LenOps` API accepts finite nonnegative values; `uint64_t` reserves
`2^64-1` as the infinity sentinel, while `double` rejects NaN, infinities and negatives.
Integer physical distances remain exact when every required tentative path value fits the
sentinel contract. Auxiliary values may use saturation or `UInt128`; that must not be
reported as exact physical-distance arithmetic. A tentative physical path that reaches the
sentinel can still raise `std::overflow_error`.

The double path is IEEE rounded arithmetic. The documented exactness/correctness scope is
integer and dyadic inputs for the Sec. 7/8 pipeline, plus the finite tolerance checks already
recorded for other double probes. D-24 rejects slot grids that cannot advance; D-19/D-22 and
D-35 bound or shift intermediate values. Non-dyadic outer inputs can be rejected by the
Lemma 8.5 equality check. No current evidence supports exact correctness for every finite
real input in C3.

Mode B changes thresholds, scale constants, retry parameters and sometimes `t`; its
certificate checks and finite differential tests do not establish Mode A or the paper's
expected-time theorem. Native Mode A sizes do not satisfy the original outer threshold, so
D-36/Mode B component evidence cannot close C9.

## Saturation and materialization audit

The cached paper's model (Sec. 2, l.355–369) permits copying, comparing, adding, signed
pairs of nonnegative sums, and multiplication by `2^j` as `j` doublings. It does not make a
real register an address, integer, logarithm or bit. The paper permits capping products used
solely in integer size tests, but it does not supply a blanket proof for all of the live
saturation sites. The implementation therefore needs a caller-level invariant for every
saturated quantity:

1. identify whether the value is a physical path length, an upper bound/window end, a
   classification threshold, or a sentinel;
2. prove that every comparison made after saturation has a finite operand on the relevant
   side, or conservatively preserves the required result;
3. prove that a saturated value is never later subtracted, copied into a physical result, or
   used as an index; and
4. account for `UInt128`, expansion arithmetic, `nextafter`, and seven halvings separately
   from the abstract comparison/addition count.

The current source comments document these invariants for many call sites, and the finite
integer/double tests cover important boundaries. They do not form a single proof for all
D-13/D-23/D-26/D-29 callers, and they do not establish the real-register expected-work bound.

## Complexity ledger

The live implementation has the following first-order costs, separate from the paper's
comparison-addition count:

| Change | Direct cost | Unresolved effect |
|---|---|---|
| D-13 | Binary-expansion products and saturating doublings remain `O(log n)` additions where the factor is an integer size parameter. | For rounded double products, no all-input proof shows that saturation preserves every classification and support decision. |
| D-15 / D-35 | Outward root bounds add `O(N)` storage and constant work per forest step. | Inflated gaps can increase the number of evaluator visits; the exact rounded-double evaluator bound is not established. |
| D-19 | The scalar origin path performs successive subtractions indexed by the slot offset `j`. | The paper's signed-pair operation and the live scalar path are not cost-equivalent until the `j`-dependent work is charged explicitly. |
| D-21 / D-22 | Seven unscale halvings per returned Alg. 7 coordinate, plus scalar gap subtraction/addition work for each family adjacency. | These are outside the listed abstract operations or use a different representation; their cost is absent from the paper-style counters. |
| D-23 / D-26 / D-29 | Saturation checks are linear in the visited nodes/edges and can stop posting or slot advancement at the sentinel. | The resulting control-flow changes need a caller-level work proof, especially when a saturated value is later used as an upper bound. |
| D-25 / D-28 | `UInt128` forest/tree sums are constant two-limb operations for uint64 inputs on current targets. | They are not unit-cost opaque-real operations; a bit-cost ledger is required for C1/C7. |
| D-30 | Double deletion uses error-free expansions whose length depends on the magnitudes and cancellation pattern. | No bound relating expansion length and the paper's word model is recorded. Keeping undecidable edges can also enlarge later work. |
| D-36 | Promotion and reconstruction add `O(N+M)` storage/work before Alg. 7/Sec. 8, with wide-key arithmetic thereafter. | The fixed-width implementation cost is not the paper's real-register cost, and the valid-AuxGraph boundary does not cover upstream projected-routing rejection. |

Thus finite output agreement and operation-counter slopes cannot establish C7. A C7 review
must first specify whether `UInt128`, expansion arithmetic, `nextafter`, rational limbs and
the seven halvings are unit-cost abstractions or charged by bit/limb work, then account for
the extra visits caused by conservative materialization.

## Q-50/Q-90/Q-91 reconciliation

- **Q-50 is stale in the issue register.** Live `normalize` contracts a linked group with
  `height = nu(C)` and output `c0 = 2 * input c0`; `normalize.hpp` documents this as the
  contracted-forest contract, and the source paper's normalization proof (Sec. 4.1,
  l.774–780) keeps the topmost mass while proving unit growth. The register still says
  “Needs agreement”. Before accepting C1, either record this as a dated decision with the
  Def. 4.1/H3 proof obligation, or keep it explicitly provisional.
- **Q-90 remains an effective gap.** `normalize` rejects `c0=0` and values too large to
  double in `uint32_t`, but accepts values such as `c0=2^30` with `h=1`; the source comment
  acknowledges that a huge accepted `c0` can make the root loop impractical. No live upper
  bound tied to a termination budget is present. The issue register's “Open” status is
  accurate; D-33's input checks do not close it.
- **Q-91 remains an effective API gap.** `evaluate()` goes through `normalize`, but
  `evaluate_normalized()` and `PortionedEvaluator` only check `children_ordered` and
  `queries.has_value()`. A caller can construct or mutate a `NormalizedHierarchy` carrying
  those flags without re-running the full Def. 4.1 validation. The issue register's “Open”
  status is accurate. A separate validation contract is needed for direct normalized APIs;
  `validate_ordered_hierarchy` currently validates the pre-normalized form and is not a
  drop-in check for every derived normalized field.

## D-30 correction: reduced-graph test versus outer deletion

The old deviation-register wording is still accurate for **D-30's actual live site**:
`src/paper/local/owner_decomposition.cpp:93-100`, `within_tree_distance`. For `double`,
`TreeLength<double>` is the native rounded type. The code forms
`lhs = w + 2*rd(lca)` and `rhs = rd(u) + rd(v)` and returns `!(rhs < lhs)`. Consequently:

- finite `rhs=+infinity` keeps the edge, including when `lhs=+infinity`;
- finite `rhs` with `lhs=+infinity` omits the edge; and
- this site has no expansion arithmetic or per-operation numeric counter.

The apparent change comes from a different predicate: **Sec. 8.1 outer radial deletion**
at `src/paper/outer/outer_states.cpp:71-95` (`exact_deleted`) and
`:101-115` (`outer_radial_deleted`). It compares the four calendar-unit terms exactly
for finite doubles with a fixed four-term expansion. `exact_sum_sign` has an expansion of
at most four components and, for four input terms, at most six `two_sum` calls; Range 1
uses four `ldexp` calls and Range 2 uses four scaled `ldexp` calls plus the same bounded
expansion. This is fixed `O(1)` arithmetic per radial edge, but it is not counted as one
paper-model addition/comparison. The only live `Diagnostics` counters at the enclosing
builder (`outer_states.cpp:264-272`) are `calls`, `edges_scanned`,
`deleted_radial_edges`, `special_states`, `special_arcs`, `states` and `arcs`; there is no
expansion-length or floating-operation counter.

The old `“infinity keeps”` D-30 policy therefore applies to the Sec. 5.1 reduced-graph
prefilter. The Sec. 8.1 expansion predicate is a separate, newer numerical implementation
choice (documented in `outer_states.hpp` and tested by
`tests/regression/test_outer_delete_double.cpp` and
`tests/property/paper/test_outer_delete_double_property.cpp`). The two must not be merged
into one D-30 claim. Its complexity is bounded for the current four-term implementation,
but its exact-expansion cost and infinite-value policy still need their own deviation entry
if P8 requires every non-opaque operation to be registered.

## `src/paper/model/exact_ops.hpp` design assessment

Adding a production-neutral boundary in `src/paper/model/exact_ops.hpp` is appropriate,
provided it does not replace or make `Len` accept rationals. The header should define only a
C++20 concept/traits contract and semantic result categories, for example:

```text
LengthOperationBoundary<Ops>
  value_type, signed_type
  copy(value), add(a,b), compare(a,b), equal(a,b)
  double_pow2(value, j)
  signed_add(x,y), compare_signed(x,y)
  materialize_gap(root_a, root_lca, root_b)
```

The contract should expose whether each result is `exact`, `outward_bound`,
`saturated_upper_bound` or `rounded_rejection`, and should not mention `CsrGraph`, public
weight types or a particular big-integer library. The existing `LenOps` can later receive a
thin adapter in tests; no production algorithm should depend on the new header until a
separate contract is accepted.

The concrete rational implementation belongs in
`tests/support/exact_rational_length.hpp` and should instantiate this boundary in
`tests/unit/paper/model/test_exact_rational_length.cpp` and a small property test. This
keeps arbitrary-precision numerators/denominators, gcd work and independent shortest-path
oracles out of the production ABI while allowing the same operation surface to be compared
against `LenOps`, `UInt128`, expansion arithmetic and scalar materialization. The filename
`exact_ops.hpp` is acceptable for the boundary, but its documentation must say that the
header is an abstract operation contract, not proof that every adapter is exact.

## Minimal exact-length prototype

Do not change the existing `Len`, `LenOps`, `SignedPair` or public input APIs first. Build a
rational test specialization that makes the operation boundary observable:

```text
// tests/support/exact_rational_length.hpp
Rational { BigInt numerator; BigInt denominator > 0; normalize(); }
ExactLength { Rational value; bool infinite; }
ExactSignedPair { ExactLength positive; ExactLength negative; }
ExactLengthOps {
  copy(x); add(x,y); compare(x,y); equal(x,y);
  double_pow2(x, unsigned j);          // repeated exact doubling
  add_signed(x,y); compare_signed(x,y); // componentwise / cross-sum rule
  materialize_gap(root_a, root_lca, root_b);
}
```

The first implementation can use a test-only arbitrary-precision rational type (for example,
`boost::multiprecision::cpp_int` if dependency policy permits); it must not become a new graph
weight type or alter `CsrGraph`. Add
`tests/unit/paper/model/test_exact_rational_length.cpp` for algebraic laws and
`tests/property/paper/test_exact_rational_length_property.cpp` for independent oracle checks.
The oracle should compare against a separately written rational shortest-path/reference
hierarchy evaluator, not reuse `LenOps` or the production evaluator.

The first useful comparisons are:

- exact signed-pair subtraction versus D-15/D-19/D-22 scalar materialization;
- exact `2^7` scaling and division versus D-21;
- exact polynomial products versus D-13 saturation decisions;
- exact forest/tree sums versus D-25/D-28/D-36 wide paths; and
- exact outer deletion predicates versus D-30 expansion arithmetic.

Keep the prototype at the test boundary first. If it exposes a live mismatch, then introduce
an internal concept in `src/paper/model/exact_length_ops.hpp` with adapters for `LenOps` and
`SignedPair`; do not replace the existing API. Every adapter must declare whether it is
`exact`, `outward_bound`, `saturated_upper_bound`, or `rounded_rejection`.

### Cost accounting for the prototype

Report two ledgers separately:

- **Abstract model ledger:** copy, compare, add, signed-pair cross-add, and each doubling as
  one real-register operation, matching Sec. 2.
- **Bit-cost ledger:** rational numerator/denominator limb counts, gcd/normalization work,
  `UInt128` limb operations, expansion length, `nextafter`, and seven halvings. A rational
  oracle is therefore evidence about decisions and invariants, not evidence for the paper's
  unit-cost or expected-time theorem.

The prototype should record operation counts and maximum numerator/denominator bits per
fixture. It should include cancellation-heavy, near-sentinel, dyadic, non-dyadic and
infinite/saturated cases, while keeping graph sizes small enough for deterministic CI.

## Early implementation order

1. First resolve the contract-only gaps Q-50/Q-90/Q-91 and record the decision before using
   them as evidence for C1–C4.
2. Add the rational model tests and independent oracle without changing production code.
3. Use targeted fixtures for D-13/D-15/D-19/D-21–D-30/D-35/D-36; do not rerun the standard
   cohort or coverage export.
4. Run one Linux build job, then parallel targeted unit/property jobs and a sanitizer job only
   when numeric source changes. Keep all jobs bounded and archive failure diagnostics.

Until these steps close, the honest P8 verdict is **partial finite support with unresolved
comparison-addition correspondence, arbitrary-real correctness, and expected-work proof**.
