# ADR 0010: Wide owner-calendar keys

**English** | [日本語](0010-wide-owner-calendar-keys.ja.md) | [简体中文](0010-wide-owner-calendar-keys.zh-CN.md)

Date: 2026-12-02. Status: accepted; recorded implementation checks passed.
Task: P3-WIDE-SCALED-KEYS. Extends D-36; supersedes the integer calendar range limit of D-20.

RED on 302d808 (Actions 46695929215) built six regression items: five representable-input
cases fail from scaled R / U+ overflow, while the genuine physical-overflow case passes.
The initial 7822769 run stopped on test-only constant-comparison warnings and is not RED.

Use CalendarKey<W> = UInt128 for unsigned integer inputs and W for floating point. Calendar,
atom and family key storage uses that type. The uint64 component boundary promotes G' with
its original vertex/edge IDs and tree, recovers exact R from T' instead of copying a possibly
saturated uint64 value, and runs the same Alg 7/evaluator/local-hierarchy implementation on
wide integers. Retain every registration, arrival, emission and branch record. The auxiliary
input-unit distance view saturates if needed; scaled_distance remains wide for Sec 8.

A tree on fewer than 2^32 vertices with 64-bit edge weights has root lengths below 2^96;
seven scaled doublings fit below 2^103. Unrelated auxiliary sums still saturate rather than
wrap. Validate tree order and endpoints before reconstructing R, and check supplied finite
or saturated R against its tree meaning. A valid promoted integer input therefore needs
no calendar range rejection. Existing floating-point rejection rules remain separately stated.

RadialStateGraph<W, C = W> separates physical arc weights from vertex coordinates. Local
callers keep C = W; the outer graph uses C = CalendarKey<W>. Shell powers/anchors use C,
while arcs, joins and physical output distances use W. Thus Sec 8 consumes wide J without
narrowing it or changing local callers' coordinate representation. Separate-scale tables
still use input units and their existing saturation rule.

Promotion and reconstruction add O(N+M) work/storage; count actual added tree arithmetic.
This is a numeric-representation deviation from opaque reals, not a reference fallback or
a theorem proof. The boundary starts at a valid AuxGraph; projected routing-instance
representation limits are recorded separately. Acceptance requires the range regressions,
PL-7/PL-11 strengthened to zero violations, component checks, unchanged physical-overflow
rejection and full CI/sanitizer. No success is claimed before those checks.

Validation: final d328081 passed both 55-item phases in Actions 46718600103, full ci 46718598483 and sanitizer 46718603875; integrated locally in 747e769. This closes the valid-AuxGraph integer calendar range defect; combined-source validation remains separate.
