# P8 semantic contracts

This note records the bounded audit of Q-50, Q-86, Q-89, Q-90, Q-91, Q-92, and the
protected-state obligation. It is a contract review, not new correctness evidence.
No CI or PASS result was measured for this note.

## Findings

- **Q-50 — normalized height is `nu`, connection constant is `2*c0`.**
  `src/paper/hierarchy/normalize.hpp:44-52` gives the derivation
  `len <= c0*h(D) < 2*c0*nu(D)`. `src/paper/hierarchy/normalize.cpp:254,267-270`
  stores exactly that representation and preserves the original height separately.
  Keeping the old height after contraction would admit light arcs in `[nu,h)` and
  could reintroduce a quotient cycle. Existing checks in
  `tests/unit/paper/hierarchy/test_normalize.cpp:310-344,431-436` cover `nu`,
  `original_height`, `2*c0`, and the normalized H1-H6 validation. This is a settled
  representation contract, not a live runtime defect.

- **Q-86 — exception classification is subordinate to the numeric input contract.**
  `src/paper/owner/owner_distances.cpp:163-168` reports a nonroot vertex with no
  emission as `std::logic_error` (Lemma 7.9). The owner API documents that invariant
  failure and separately documents `std::domain_error` for D-24 slot/origin rounding
  in `src/paper/owner/owner_distances.hpp:80-95,192-200`. Integer and dyadic inputs
  are the correctness scope; non-dyadic doubles are outside that guarantee. Thus a
  missing emission on an integer/dyadic case is an algorithmic failure, while the
  same symptom on a non-dyadic double is an input-scope failure. Changing every
  missing-emission exception to `domain_error` would conflate these cases.

- **Q-89 — retain test-only outer-state checking.** There is no production
  `check_outer_states`; the independent checks are in
  `tests/unit/paper/outer/outer_states_test_support.hpp` and the property/differential
  tests. They cover deletion, swing, SCC/acyclicity, I0/O0/I*/O*, and special states
  (`tests/property/paper/test_outer_states_property.cpp:94-125,257-372,532-589`;
  `tests/differential/paper/test_outer_states_vs_dijkstra.cpp:1-18,63-75,255-280`).
  `three_pivot_corridor` is the discriminating fixture. A production checker would
  add uncharged validation work to the algorithm without fixing an observed runtime
  defect. If reuse is needed, share test support only.

- **Q-90 — finite large constant, not nontermination.** `normalize` rejects only
  `c0 == 0` and values too large to form `2*c0`
  (`src/paper/hierarchy/normalize.cpp:101-106`). Therefore `c0 = 2^30` is accepted;
  with `h=1` it may cause roughly `2^30` finite root slots, which is impractical but
  not mathematically nonterminating. Do not add an arbitrary cap: the paper treats
  `c0` as an absolute constant, and a cap would silently change the accepted model.
  A safe boundary test may inspect normalization and `2*c0` representation without
  running the huge evaluation.

- **Q-91 — separate safe construction from trusted normalized IR.** `evaluate()`
  performs `normalize` and `order_children` before calling the lower-level entry
  (`src/paper/hierarchy/evaluate.cpp:1082-1098`).
  `evaluate_normalized()` and `PortionedEvaluator` require only the normalized,
  ordered markers (`src/paper/hierarchy/evaluate.cpp:1069-1078,1171-1178`; public
  contract `src/paper/hierarchy/evaluate.hpp:251-257,259-325`). The formal contract
  should call these APIs trusted normalized-IR entry points and require immutable IR
  produced by `normalize` and `order_children`; callers needing input rejection use
  `evaluate()` (or the explicit validators). “Safe evaluate” still does not validate
  H1/H3/H6 or the protected-state obligation; those remain caller obligations.

- **Q-92 — atom size is a precondition/coverage issue.** The paper bound is
  atom size `< outer b`; the radial local branch additionally needs `k >= 32` and
  `k >= b_local + 1`. The implementation exposes these distinctions through
  `src/experimental/paper_experimental/thresholds.hpp:15-24,42-52` and
  `src/experimental/paper_experimental/thresholds.cpp:70-98`, rejecting an
  unsupported radial setting before construction. Consequently a radial atom implies
  at least `outer b >= 33`; observing no radial atom at `b=16` does not establish a
  theorem or indicate a bug. Existing radial fixtures use 37–50 vertex clusters in
  `tests/differential/paper/test_owner_distances_vs_dijkstra.cpp:136-180,294-305`.

- **Protected-state obligation — caller/test contract.** Definition 4.2 explicitly
  makes “a protected state for each requested finite target” an input obligation and
  says the checker does not test it (`src/paper/hierarchy/ordered_hierarchy.hpp:134-142`).
  The independent tight-arc BFS is in `tests/support/paper/eval_oracle.hpp:128-171`;
  boundary and multi-copy cases are in `tests/unit/paper/hierarchy/test_eval_oracle.cpp:133-216`,
  while emission obligations and I1-I8 are checked by
  `tests/unit/paper/hierarchy/test_eval_invariants.cpp:330-410,553-605`.
  Adding this oracle to production would impose physical-Dijkstra-like work and is
  unnecessary for the current API contract.

## Suggested CI test selection

These existing test-name regexes are sufficient for a focused contract gate:

```text
normalize: (hand examples of contraction|light arcs are assigned|inter-root arcs|a cyclic root quotient)
eval oracle: (protected set boundary cases|tight-arc BFS|physical minima and served targets)
eval invariants: (Evaluate reproduces|correct hand traces|I2 detects|a state-graph Dijkstra trace)
portioned: (preconditions are checked|cut child slot|one cell|external offers)
Alg 7: (J equals Dijkstra|J equals the oracles|invariants)
(outer states|Lemmas 8\.1-8\.3|three-pivot corridor)
```

These selections preserve the current test-only oracle/checker boundary. They are
test selection guidance only; no source, production checker, new `c0` cap, or CI
configuration was changed here.
