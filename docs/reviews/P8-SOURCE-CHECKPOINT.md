# P8 model checkpoint — source A

Date: 2026-12-03  
Frozen source: `364834b58876ebe9033d77dbc357ad01438fcaa5`  
Review kind: independent-agent checkpoint; not human review, theorem certification, or performance certification.

Post-checkpoint update: final measured results and accepted gates are recorded in
[the scoped P8 result](../reports/p8-results.md). The checkpoint body below is historical
and retains its original pending states.

## Evidence status

- The existing GREEN evidence remains **38 rows** within its recorded finite source/domain scope.
- Exact-source Linux CI `46914953514`, sanitizer `46914961405`, and pilot `46914954660` are **pending** at this checkpoint. No result is promoted before the recorded conclusion is available.
- C8 evidence is not yet available from this checkpoint: no new P8 artifact, timing, fit, or resource result is accepted here.

## C1–C9 checkpoint

| Claim | Provisional status | Boundary at this checkpoint |
|---|---|---|
| C1 model correspondence | unresolved | Finite source/path audits and GREEN rows support named operations only. Caller-level preservation for saturation, scalar materialization, validation, and restoration remains open. |
| C2 bounded-integer correctness | finite-scope support; global unresolved | Exact finite integer/property/tree evidence remains bounded evidence, not an all-input invariant proof. Saturated callers and large-constant behavior still need caller arguments. |
| C3 all paper real weights | unsupported | The implementation and tests do not constitute an arbitrary-real operation interface or correspondence proof. Exact-rational prototypes do not close this claim. |
| C4 IEEE-754 domain | finite-domain support; otherwise unresolved | Named dyadic/tolerance and outward-bound cases are bounded evidence. Non-dyadic, near-range, rejection, and conservative-infinity behavior still need a complete domain/error argument. |
| C5 changed-threshold Mode B | finite-setting support; globally unresolved | The four settings and finite certificates/tests are scoped evidence. Parameter-dependent assumptions, retry/cap effects, and generalization remain open. |
| C6 termination/expected work | unresolved | Seeded finite runs, deterministic replay, rejection counters, and cap/fallback records do not prove the paper's independent-word almost-sure or expected-work claims. |
| C7 expected asymptotic work | unresolved | A complete ledger is still missing for validation, sorting/storage, wide-word and expansion work, saturation, restoration, and all caller-level costs. |
| C8 observed performance/resources | pending | No new P8 cohort or fit is accepted at this checkpoint; retain provenance and failure records when the pilot/report arrives. |
| C9 faithful Mode A end-to-end | not established | Native finite runs and Mode B/component calls cannot satisfy the original outer size condition `N > L_N^64`. |

## Focused model obligations

**D31.** The bounded separate-grid search is valid for Calendar objects produced by the current `build_calendars` contract: `i_r` is the floor index of `2^7 r_v`, `i_R` is the first strict grid point above `2^7 R_v`, and the paper's `R_v <= h r_v` plus `w <= 4K^2 R_v` invariant gives the window
`j_r .. j_R + 10` (inclusive), hence at most `ceil(log2(2h)) + 11` candidate points. The implementation uses a bounded `upper_bound`, finite `w`, and an infinity sentinel when the table saturates. This closes the lookup behavior only under the valid-Calendar/caller invariants; it is not a general proof for malformed direct inputs, and the explicit `i_R > i_r` guard remains a contract-hardening gap.

**ExactOps.** The bounded-rational `ExactOps` prototype checks an explicit operation boundary and overflow refusal. It does not represent arbitrary real registers, does not connect the production SSSP pipeline, and does not discharge bit/limb complexity or C1/C3 for the full implementation.

**Estimate and random work.** The current model remains scoped by `t < 2^32` and `eta <= 256` in the implemented random/word paths. This is a finite implementation contract, not the paper's unrestricted random-word or almost-sure termination theorem. Retry caps and fallback branches must remain visible in C6/C7 accounting.

**Q-90/Q-91.** `c0=2^30` is a finite but potentially impractical accepted constant; no arbitrary cap or finite test converts it into a general complexity result. Normalized/protected evaluation APIs remain caller obligations: trusted immutable normalized IR is required for Q-91, and H1/H3/H6/protected-state conditions are not certified merely by the safe entry point or finite property tests.

**D13 and caller ledgers.** Saturation-based decision preservation is still unresolved across all callers. The full caller operation ledger, including validation, sorting/reconstruction, scalar conversions, restoration, and D13 effects, is also unresolved. These are C1/C2/C5/C7 blockers even if the pending CI is green.

This checkpoint preserves the previous historical model verdict and narrows its status to the frozen source-A execution state. It does not relabel finite GREEN rows as a proof, and it does not make any C8 or full-reproduction claim before the pending gates and report are independently accepted.
