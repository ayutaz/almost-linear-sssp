# ADR 0011: P8 model boundary and hierarchy input contracts

**English** | [日本語](0011-p8-model-and-input-contracts.ja.md) | [简体中文](0011-p8-model-and-input-contracts.zh-CN.md)

Status: accepted contract, 2026-12-02. Execution evidence remains separate.
Related: [P8 claims](../reports/p8-claims.md), ADR 0009/0010, Q-43/45/50/86/88–92.

## Decision

1. Add an isolated generic exact-operation prototype, without replacing `Len`, graph types,
   public integer/double APIs or the SSSP pipeline. Its finite backend supplies copy, add,
   compare and equality; the generic layer owns separate infinity, repeated doubling and
   signed pairs. Signed comparisons use cross-addition; no scalar difference, real bits,
   logarithm or address operation is exposed. The bounded rational test backend and abstract
   operation ledger are separate from numerator/denominator bit-cost metadata. This is a
   prototype boundary, not an arbitrary-real implementation or a new full-reproduction claim.
2. Adopt the existing Q-50 normalized representation: contracted heights are units nu,
   original heights remain metadata, and the connection constant becomes 2*c0. An original
   attached link obeys length <= c0*h < 2*c0*nu. Unit-height light arcs therefore have the
   required quotient acyclicity. This does not change source or remove numeric restrictions.
3. `evaluate_normalized` and `PortionedEvaluator` consume trusted IR produced by `normalize`
   and `order_children`, with their invariants preserved by the caller. The public struct is
   mutable; this precondition is not enforced by its C++ type. Arbitrarily hand-built or
   subsequently modified IR has no validation guarantee. `evaluate` constructs the IR itself,
   but H1/H3/H6 and protected-target assumptions still belong to the input/caller contract;
   it is not a complete verifier of every mathematical premise.
4. Keep c0 as the documented fixed connection constant. A very large finite c0 may cause
   impractically many slots; this is not evidence of mathematical nontermination. Do not
   invent a small rejection cap and call it a paper condition. Charge the c0 dependence
   when treating it as caller-variable; existing builders retain their small fixed values.
5. Keep protected-state and Sec 8.1 invariant oracles in tests. Do not introduce physical
   shortest-path computations or repeated full checks into production as uncharged work.
   Keep explicit detected numeric-domain rejections distinct from internal invariant errors;
   changing every missing-output `logic_error` to `domain_error` would hide possible bugs.
6. Reconcile Q-43 with the existing multi-word implementation. Q-88's `t=1` construction is
   not an active wrong-H result while the outer adapter rejects D-9. Enabling D-9 later
   requires deriving H after `projected.instance.t` is known. Keep D-10 retry-capped Mode B
   separate from the original uncapped random-word argument. No new outer variant is enabled.

## Consequences and acceptance

The operation prototype, focused search repair and new tests require their own actual TDD
evidence and exact-source CI/sanitizer before algorithmic integration. Existing Q-50 tests,
protected-state oracle and state-graph tests are reused; no new CI result is asserted here.
Q-92's atom-size condition is necessary, not a guarantee that a generated input reaches the
radial branch. Branch witnesses remain explicit finite evidence.

Saturation, rounded gap/origin behavior, wide-key costs, full dependency-chain work and the
ideal random-word assumptions remain separate model/proof obligations. This ADR settles
API and investigation choices; it does not discharge those obligations or supersede
ADR 0009/0010. Future changes to these decisions require a new ADR.
