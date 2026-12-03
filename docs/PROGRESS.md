# Progress

Read this first when resuming work (then `docs/TASKS.md`, then `uv run python scripts/tdd.py status`).

Last updated: 2026-12-03 (research prerelease published and verified; full reproduction unresolved).

## Current execution state

Research prerelease [v0.1.0-rc.1](https://github.com/ayutaz/almost-linear-sssp/releases/tag/v0.1.0-rc.1) was published and verified on 2026-12-03.
Tag/source is `d23dea0d004f39b91085cc30eb3e7a09fa105578`; candidate `052a2fa0ad7a16a00f37170ff205487b3b70388e` has the identical source tree.
Main CI 47005571578, sanitizer 47005571407, benchmark smoke 47005571357 and tag release 47005565685
all succeeded. Each OS passed Debug 1,684, Release 1,664 and sanitizer 1,676 unique contiguous
CTest IDs with no shard duplicates; real Release interoperability 104 passed per OS.
Main and package Python suites each passed 1,145 with 2 skips on Linux and passed 1,147 on macOS.
All 7 published attachments were downloaded anonymously and matched the reviewed draft bytes,
GitHub digests, sidecar/SHA256SUMS and internal manifests. Both 14-member archives match the
tag SHA, version, architecture, diagnostics-off build and source documents; extracted CLI
smoke passed on Actions. Actual upload bytes passed path/credential and binary email-pattern
checks. Independent draft-artifact review records scoped PASS. See
[release validation](releases/v0.1.0-rc.1-validation.json) for actual hashes, runs and skip reasons.
The candidate's first macOS attempt failed to acquire a runner; its unchanged-source retry
succeeded. The original infrastructure failure is retained. Existing accepted identities
need no history rewrite. Original P8/standard data remain separate from this release and its
benchmark smoke. No local C++ build, native solver execution or real-data fitting was performed.
P7-RELEASE and P7-RELEASE-PIPELINE are DONE. Full paper reproduction remains unresolved.

P8 measured/binary source is `364834b58876ebe9033d77dbc357ad01438fcaa5` (A). Its
CI46914953514 and sanitizer46914961405 succeeded: Debug1684, Release1664 and sanitizer1676
unique contiguous test IDs. That old-main workflow's Python976 passed/18 skipped is not
full built-tool coverage. Orchestration checkpoint `62c75dc3fb889745cba922a4c4d605b0fb183b74`
(C) subsequently passed corrected-definition CI46923403547 and sanitizer46923413930 with
identical C++/build/benchmark inputs: Python1114 passed/2 skipped and real Release
interoperability104 passed. The two skips are not passes.

Pilot46914954660 measured48 planned/attempted/finished processes:44 complete,4 allocation
failures,0 missing/partial/interrupted. All4 failures were Mode B at1,000,000 vertices,
G1/S1 or17, both builds, under6000MiB virtual-address cap. The original report failed
because it required an inventory field the producer does not emit. Original run remains
failure. Strict analysis-only replay46926710245 on `f48c7f95b49d9cdf54d0df66cf0d775969ae7b12`
succeeded without restarting measurement. Its provider ZIP15629244947 (2672608 bytes,
11 regular members) and every member were verified; original inventory bytes match.
There are114 raw/usable records including4 failure records. Mode B Release fit is refused
for the missing million-vertex size; one-graph-seed bootstraps and diagnostic fits remain
refused. Full lossless derived analysis and metadata are retained under
`results/summary/p8/multiseed/pilot/`; no raw benchmark JSONL is committed.

Final orchestration code is `84f29361d4a0ac9cb158412ce4f337f15ed9a0ae` (D). Its
CI46928189148 and sanitizer46928191764 both succeeded. Actual Debug1684, Release1664 and
sanitizer1676 unique contiguous test IDs passed. Python1127 passed/2 skipped and real
Release interoperability104 passed; skips are not successes.84 combined synthetic/mock tests passed;
161 official task records validated. Actual provider/API/ZIP pre-registration verification
also passed, without executing local binaries or fitting real data. The earlier
c531dbd runs46919186265/46919193661 were cancelled and are not successes. An additional
analysis-only replay46928189095 was automatically triggered by D's WIP branch name;
it is separate from the accepted replay frozen above and is not another measurement.

Main workflow46928530795 uses registered workflow/protocol head
`1b6a6cfc64f262144e51f2d9fb35ea5e9653ce47`, with unchanged measured source A.
Prepare and checked-binaries jobs succeeded, including actual replay-bound reuse.
All six curves and report succeeded.480 planned/attempted/finished/complete processes,
0 failed/missing/partial/interrupted;1200 raw/usable records (720 timed Release,240 warmup
Release,240 diagnostic).16 Release fits were accepted and16 diagnostic timing fits refused.
All8 provider ZIPs/1299 regular members and18 original raw/receipt/inventory bridges were
verified; the inner checked archive/manifest remain byte-identical to the pilot. Independent
artifact review records scoped PASS, not mathematical or human certification. Lossless
Actions-derived outputs and exact manifests are retained in results/summary/p8/multiseed/main/.

The main plan is frozen in `docs/design/p8-protocol.json` and the three-language protocol:
ER uniform_int uint64, densities2/16, G1/17/1000, S1/17/1000, n100/1000/10000/100000,
7 deterministic algorithms plus q03-both-forced-b64-l4.6 curves/480 processes,0 exclusions,
180sec whole-process timeout,6000MiB virtual-address cap. Observed record counts are
Release960 (720 timed/240 warmup), diagnostics240. Each complete curve stays
on one VM;3-graph-seed uncertainty is exploratory and confounded with VM variation.
The original million-vertex failures and other3 Mode B settings remain explicit outside
this main scope. Main reuses the exact pilot archive only after original checked/measure
job success, bound strict replay and all provider/archive/manifest/six-file checks pass.
Final code gates and actual main/report acceptance are complete; local integration is
recorded in Git history. The remote main branch and release remain unchanged. Full-model
correctness, termination and expected-work obligations remain unresolved; this is not a
full reproduction claim. No actual local benchmark or real-data fit has been run.

### Final scoped verdict and remaining work

The [three-language final report](reports/p8-results.md) records all C1-C9 verdicts;
[validation.json](../results/summary/p8/validation.json) records exact gate/log identities.
Seven scoped implementation/tool tasks are officially DONE at tested executable source D.
P8-SEMANTIC-VERIFY and P8-FINAL-AUDIT close their finite audit/reporting scope. The broader
P8-BOUNDS-REPAIR remains IN_PROGRESS: caller-level saturation preservation, complete
operation/storage/validation/restoration costs, production abstract-real correspondence,
and independent-random-word termination/expectation arguments are still open. Original
Mode A's native-size outer-construction feasibility boundary is unchanged. These are
explicit remaining research obligations, not unrun routine CI jobs. C1/C3/C6/C7 and C9
are unresolved; C2/C4/C5 have finite-domain evidence only, and C8 is conditional exploratory
observation. P8 coverage, peak RSS, per-process elapsed/timestamps and independently timed
construction were not measured. No full reproduction, release or remote-main publication
is claimed. The frozen registration and historical snapshots retain their original states.

### Previously accepted baseline

The checkpoints below retain their original dates and pending states; use this section
for the current state. All planned algorithm repairs, the Mode B differential matrix,
SC-14 checks and measurement preparation are integrated locally. Frozen combined source
2c44d5d passed ci 46726448088 and sanitizer 46726454516.

Coverage 46726451195 passed all 1650 CTest items but failed accounting. Replacement
68277c2 / coverage 46743115824 passed all 1650 items, strict normalization and the full
mapping-universe gate: 10268/10791 unique executable src/paper lines, 95.15%. All 523 unhit
lines remain in the denominator and are explained in the three-language correctness
report. No additional paper line was missing from the actual profile; the 214 global hash
warnings remain visible. P4-COVERAGE is DONE; standard suite analysis is now complete.

An additional verification repair, P0-CI-BUILT-TOOLS at 2cf8ceb, directs Python to the
actually built CI preset. Its real Debug suite reported 988 passed / 2 skipped in job
142952746362; its real Release interoperability suite reported 104 passed / no skips in
142952746283. The two Debug skips are the Apple Silicon query on Linux and the existing
harness policy test when its temporary directory is under /tmp. They are not counted as
passes. Full ci 46733989041 and sanitizer 46733996187 both succeeded. P0-CI-BUILT-TOOLS
is DONE and integrated locally. All C++ algorithm/build inputs remain identical to frozen
2c44d5d. Standard measurement 46740690109 was started on that exact gated 2cf8ceb; it
verifies its own archived Release and diagnostics binaries before any timing.

All 32 original curve artifacts have been retained and audited: 3456 planned, attempted and
finished processes, 3130 complete and 326 failed (262 exit-5 allocation failures under the
6000MiB virtual-address cap, 64 exit-124 timeouts). There are no missing, partial or
interrupted processes. These are process counts, not individual trial records; 64 explicit
scan-size exclusions are separate. The original run's report job 143117586614 passed the entire-cohort re-audit, then failed during analysis after hosted-runner communication loss (completed 2026-12-02T01:36:48Z). The cause is unknown. Logs were unavailable and no standard report artifact was produced; analysis-only recovery46792837251 subsequently succeeded and the complete outputs are retained below.
`results/summary/standard/cohort.json` names all 32 source artifacts, whose archive SHA256s
match GitHub's declared digests. All inventory members retain their original bytes. The
checked binary manifest is retained too, with all six inner hashes independently reverified
locally without running the binaries. Process-cohort provenance is now `complete`; this
does not mean every process returned successfully. The separate analysis completion is recorded below.
ER/constant/d4 has only three complete timing sizes for q03-outer-forced-b64 and
q03-both-forced-b64-l4: nominal100000 timed out and1000000 failed allocation. Their
diagnostics have four sizes, but cannot fill Release timings. The scaling report preserves
this actual censoring; the actual Actions output explicitly refuses both timing quantities for these two settings.
All three README versions now describe the integrated repairs, accepted coverage and
measurement protocol. Their completed results sections link the whole-suite report and full lossless CSV package.
The three-language scaling report presents actual coefficients/refusals and genuine operation counts with observed-size gates, bootstrap scope,
per-reason fallback denominators and resource censoring.
The English/Japanese paper-mapping rows now replace stale repair-in-progress notes for
slots/Scan/Evaluate, OwnerDistances and the outer construction with the recorded repairs
and tests. Broader GREEN scopes and historical review verdicts remain unchanged.
The current reproduction assessment now includes freshly recounted mapping classifications:
92 component rows, 53 VERIFIED, 38 GREEN, 1 DEVIATES and 0 TODO, excluding the separate
16-row threshold table. The two base-branch-only rows and numeric/model limits are explicit;
these labels are not percentages of the theorem proved. Historical report bodies are retained.
The protocol and scaling report now state Q-69's fallback-size units explicitly: sums of
recorded region sizes are not deduplicated unique-input coverage and can exceed the
normalizing denominator. Occurrence rates remain distinct; reported size ratios are not clipped.

The user authorized parallel agent work on 2026-12-02. The separate independent-agent
review of full Sec 8.2/8.3, all four Q-03 Mode B settings and D-35/D-36 is now complete.
Frozen source eb0ae581dd6dc2228fa3c6c03cdbb53f39f4a9e0 passed full ci46779866161
(all8 jobs) and sanitizer46779870205 (all4 jobs). Targeted task46779867270 passed11/11
original GREEN and11/11 restored REFACTOR checks, detecting4/4 built mutations through
real Catch2 assertions and restoring every original hash. Artifact15555762854 matches
SHA2563b897946f79dcb94a339c90b12940b2085688d7ad1a8f9dda9256579bbaa5d6b and ZIP CRC.
The exact tested source is merged in f1bd2b0. Its unchanged eight passing evidence events
were imported after source/scope/six-event-prefix checks, then the official helper recorded
DONE and regenerated TDD_LOG. P4-REVIEW-OUTER-B and P4-REVIEW are DONE with a scoped
PASS and explicit numeric/input limits. This is independent-agent review, not human review
or an all-input proof. Historical review verdicts and failed mutation attempts remain intact.
README, correctness evidence and the current reproduction prefixes are synchronized in
three languages. The three archived reproduction bodies retain their exact saved LF hashes.
Standard Actions aggregation originally failed after runner communication loss; its cause remains unknown. Analysis-only recovery46792837251 succeeded on exact source de5ef23119964345ef75ea0ceb362b5e563aa913. It reused all32 original measurement artifacts/run46740690109attempt1/source2cf8ceb without remeasurement or attempt pooling. Fresh inventories match the originals and all checked-binary hashes match. Full ci46792835194 and sanitizer46792839352 succeeded; exact source is integrated in a94ae6573ea6698654bf45184d3cd0adca7148b0. P6-ANALYSIS-MEMORY and P6-BENCH-STANDARD are officially DONE. Eight analysis-task events (including the unchanged original six-event prefix) and six standard-task events retain actual gate/replay observations.

First replay source7b5e39d /46792118142 failed before audit with ModuleNotFoundError for bench. A regression RED preceded the explicit PYTHONPATH fix. Superseded ci46792116124 and sanitizer46792120062 were cancelled, not passed. No failed run is relabelled successful. The original audited input totals22307616123bytes; retaining lossless per-reason counts/volumes bounds the retained fallback representation, but does not prove the cause of the original runner failure. Independent-agent analysis/replay review records scoped PASS, not human, theorem or scientific-performance certification.

## P8 execution (2026-12-02)

Frozen source A is `364834b58876ebe9033d77dbc357ad01438fcaa5`. Linux full CI
[46914953514](https://github.com/ayutaz/almost-linear-sssp/actions/runs/46914953514), sanitizer
[46914961405](https://github.com/ayutaz/almost-linear-sssp/actions/runs/46914961405), and pilot
[46914954660](https://github.com/ayutaz/almost-linear-sssp/actions/runs/46914954660) were dispatched;
all are pending at this checkpoint. Measurement waits for same-source correctness gates.
The [independent source checkpoint](reviews/P8-SOURCE-CHECKPOINT.md) precedes performance
results and keeps C1/C3/C6/C7 and C9 unresolved/unsupported in their stated senses.
Report bootstrap/provider ZIP-root and end-environment retention fixes passed37 combined
synthetic/mock tests. The earlier cache-initialization RED attempt is infrastructure failure,
not behavioral evidence; the later genuine artifact-root RED and its GREEN/REFACTOR remain
in the unchanged official event history. No actual local benchmark or real-data fit was run.

The user authorized execution of the complete next plan. P8-CLAIM-CONTRACT is accepted in
[the C1-C9 claim contract](reports/p8-claims.md). P8-BOUNDS-AUDIT, P8-NUMERIC-MODEL and
P8-RANDOM-CONTRACT were completed in parallel under separate review-file ownership. The
lead owns shared documents, Git integration and workflow dispatch. The static audits
are available: [bounds](reviews/P8-BOUNDS-AUDIT.md), [numeric model](reviews/P8-NUMERIC-MODEL.md),
[randomness](reviews/P8-RANDOM-CONTRACT.md), plus the [semantic contracts](reviews/P8-SEMANTIC-CONTRACTS.md).
The 92-row/36-deviation inventory is an index with priority source inspections, not a proof
of every caller or theorem. D-31 repair, an isolated generic exact-operation prototype,
Estimate boundary tests and separate multiseed tools are in progress in work/p8-repairs.
First Actions46897380617 on8fb6588 failed formatting before C++ setup/RED; no TDD phase was
accepted from that run. Four generated format outputs were source/digest/member verified
and applied as code formatting in e3f29b3. Actions46897940184 on e3f29b3 completed the
configured evidence workflow: ExactOps has its intended capability RED; Estimate passed
3 tests/11 assertions and detected both built mutations with source restoration verified.
Separate-search tests reached intended missing-counter RED, but one saturation fixture
failed its own witness precondition (the final intended exponent was unused); that fixture
must be corrected and rechecked before accepting the complete test scope. Workflow success
at this RED stage is not implementation success. CI-generated task JSON was imported
unchanged after source/spec/files/event-prefix checks.
Actions46902080223 on84a5782 stopped at clang-format before tests. Verified formatter output
was applied. Actions46902756109 on8b488a2 retained a formatting failure and attempted actual
compilation; a doubling parameter shadowed the ledger counter member, so setup failed before
any new TDD phase. This is not an intended RED or GREEN. Source4bf93a4 corrects that compiler
error and applies the verified clang-format output. Actions46903783523 succeeded: ExactOps
passed7 selected tests in both phases and Estimate passed3. The second saturation fixture still
failed its own witness condition, separately from the valid L4/long-tail counter RED; no D31
GREEN was accepted. The source-versioned CI task JSON was copied unchanged after checks.
A pending concept compile assertion was explicitly kept outside that accepted snapshot.
Synthetic P8 tools passed20 tests in official GREEN/REFACTOR, then new provenance safeguards
were requested before source freeze. Report assembly's first25-test combined run found a
metadata validation gap; no report output or actual measurement has been accepted.
Current P8 snapshot6cd4fac includes the D31 local-window implementation (f60a896), a third
saturation fixture with two high nonpivot/root path edges, exact signed-order mutation probes
(601f2b0), and separate multiseed/report tools. Its targeted Actions result is pending.
The local portable checks used fabricated data and mocked processes only:25 multiseed tests
plus10 report tests passed, and Ruff passed. No local actual benchmark or real-data fit ran.
A subsequent workflow-entry review found that the report attempted to read its plan before
fetching the checked artifact, and that the upload glob omitted end-environment JSON; these
operational gaps are being fixed before source freeze and any actual pilot.
Pre-freeze test review also reconciled the new diagnostic assertions with ADR0006: timed
Release builds compile counters out. The Debug comparison/candidate assertions are retained;
Release now explicitly requires zero counters while still running every event/reference,
local-width and saturated-sentinel assertion. This is a build-contract correction, not a
counter-based classification bypass. Both build modes require the final same-source gate.
Actions46911208866 on6cd4fac failed only the format step; the configured real task step
succeeded. ExactOps8, Estimate3 and separate-search4 selected tests passed their phases;
the separate-search fixture now actually passed its truncating-sentinel witness. The combined
12-test core selection passed before and after3 real mutations. All3 mutants built, each
failed by a test assertion (exit8), and each original file SHA was restored exactly. The
full-piece-search mutant was detected by the long-tail work bound. All184 artifact members
and provider ZIP digest/size were verified before unchanged task-JSON import. Seven generated
formatter outputs were source-checked and applied as code; full same-source gates remain due.
No new correctness, performance or full reproduction verdict is claimed yet. The planning text below records the
accepted work order; its original planning-only introduction is a historical checkpoint.

## Next reproduction plan (2026-12-02; planning only)

The completed six-stage work is an implementation, finite verification and experimental
reporting milestone. It is not acceptance of the paper's full correctness, almost-sure
termination or expected-time claims. The next baseline is local main
`f045ecc2f5283f3a3625acb609fa111d70ddfa12`. All P8 tasks below are TODO; recording this
plan starts no implementation, workflow, benchmark, publication or release.

### Acceptance and order

1. **P8-CLAIM-CONTRACT: define the claim before extending the code.** Separate faithful
   abstract-model correspondence, bounded integer implementation, IEEE-754 implementation,
   changed-threshold Mode B and measured performance. Define correctness, termination and
   complexity obligations separately. Keep Mode A's original thresholds: the native-size
   outer branch is infeasible, so component execution and Mode B cannot be called a faithful
   Mode A end-to-end construction run. This feasibility boundary is a reportable outcome,
   not something that more Actions machines can remove.
2. **Audit three independent areas in parallel after the contract is fixed.**
   P8-BOUNDS-AUDIT checks all 92 mapping rows and the deviation ledger against live callers,
   paper assumptions and source, including preprocessing, repeated validation, sorting,
   data structures, word widths and amortization. It distinguishes inactive/test-only
   candidates from effective deviations. D-31's binary search in `outer/scales.cpp` is a
   concrete complexity audit target. P8-NUMERIC-MODEL examines signed-pair operations,
   saturation and scalar gaps (including D-13/D-15/D-19/D-21 through D-30/D-35/D-36),
   exact comparisons and distance restoration. P8-RANDOM-CONTRACT checks the paper's
   independent random-word abstraction, actual multi-word H/j comparison, Q-45 retry policy,
   D-10/D-17 and Q-88's outer `name_routes_params(1)` propagation. Q-43 is a reconciliation
   target, not a claim that multi-word support is absent: implementation already exists in
   `pivots/estimate.cpp`. Each audit produces paper location, live symbol, obligation,
   evidence, unresolved issue and proposed repair; tests alone do not discharge a proof.
3. **P8-BOUNDS-REPAIR: close effective model and bound gaps found by the audits.** Repair
   a gap through its own RED/GREEN task when a paper-conforming algorithm is established;
   D-31 must have either the specified search and bound, or an explicit remaining complexity
   gap. Give every saturation/rounding replacement a decision-preservation and work argument.
   Prototype an exact length-operations boundary, using independent exact rational inputs
   to test comparisons/additions and signed pairs. Rational bit complexity is accounted
   separately from abstract unit-cost operations; a rational backend does not implement
   every arbitrary real or prove the theorem. Choose the backend design after feasibility
   review; retain the existing integer/double APIs and classify their limitations. Do not
   silently change Mode A constants, weaken tolerances or replace failures with an oracle.
4. **P8-SEMANTIC-VERIFY: verify the resulting contracts, not just more source lines.**
   Prioritize protected-state obligations, normalized hierarchy height/c0 (Q-50), valid
   versus hand-built evaluator inputs (Q-90/Q-91), exact and rejected numeric cases (Q-87),
   parameter propagation and retry behavior, and real local/radial branch execution (Q-92).
   Check Q-86 exception classification and whether Q-89 needs a reusable checker without
   uncharged production overhead. Large-c0 behavior must be justified against the paper's
   fixed-constant assumption before adding a rejection limit. Use independent Bellman-Ford
   and rational references, shortest-path-tree certificates, minimized regressions and built
   mutations. Arbitrary random streams, almost-sure termination and all inputs require
   analytical arguments; finite fuzzing cannot prove them. Reconcile all 38 GREEN rows
   individually and retain any unresolved classification. Do not target 100% line coverage
   as a substitute for these obligations.
5. **P8-MULTISEED-PROTOCOL, then P8-MULTISEED-RUN: measure only after the model/branch
   contract and source are fixed.** A bounded Actions pilot establishes resource feasibility;
   before the main experiment, freeze graph and solver seed sets, configurations, sizes,
   repetitions, resource limits and failure accounting. Vary graph seeds and solver seeds
   separately; repeated trials of one graph/seed are not independent graph samples. Design
   multiple density regimes to separate m from n-dependent terms, collect actual structural
   operation counts, construction/fallback shares and retry tails. Require at least four
   completed sizes spanning 100x for a fit, otherwise retain refusal. Compare all applicable
   variants and baselines of a curve on the same VM and binaries. Use Release for timing,
   separate diagnostics, and uncertainty at the graph/seed level. Preserve timeouts,
   allocation failures, rejections and censored tails. No fit can certify an asymptotic
   expected-time theorem. Commit the pilot-derived budget and protocol before this run;
   do not pre-promise a feasible maximum n or a favorable result.
6. **P8-FINAL-AUDIT: decide the claim from the evidence in two checkpoints.** Issue the
   model/correctness/termination/work verdict after P8-SEMANTIC-VERIFY without waiting for
   performance measurements; the experimental verdict follows P8-MULTISEED-RUN. Independently review the
   dependency chain, effective deviations, exact-model correspondence, termination/work
   arguments and same-source CI/artifacts. Give separate supported, failed or unresolved
   verdicts for each claim, with the remaining blockers. A scoped agent review is not human
   peer review. If a core obligation remains open, publish a conditional/partial result,
   not a full reproduction claim. Synchronize EN/JA/ZH current reports and navigation;
   preserve the existing frozen measurements and historical report bodies. Main push,
   privacy-history remediation and release tagging remain separate work.

### Actions execution and parallel ownership

Linux compilation, C++ tests, sanitizer, mutation execution, exact-backend execution and all
actual timings/fits run on GitHub Actions. Local work is limited to inspection, editing and
lightweight document/evidence integrity checks. Use separate task branches/worktrees and
non-overlapping file ownership; the lead alone edits TASKS, PROGRESS and shared contracts.
The three audits can proceed concurrently; implementation that touches shared length/model
interfaces waits for the accepted design. Verification shards can run concurrently with
independent review after the exact implementation SHA is frozen.

Run targeted failing/passing tests first, reuse compatible dependency/build caches, and
build each preset once per exact SHA where safe before distributing test shards. A changed
source, compiler or build option invalidates incompatible binaries. Keep Debug/Release and
sanitizer binaries distinct. Full CI and sanitizer must both pass on the integrated task
head before an algorithmic merge; targeted checks do not replace these gates. Share one
run-status poller, cap concurrency and predeclare timeouts so extra parallel work does not
turn into runner queueing or uncontrolled CI spend.

Reuse the accepted 32-curve/7-CSV evidence as its original baseline. Do not rerun its roughly
52-minute aggregation, the entire standard suite, SC-14 or coverage without a changed-source
or unresolved-evidence reason. New code gets its own exact-SHA tests; old coverage numbers
do not automatically transfer. Changed-algorithm measurements form a new cohort and are
never pooled with the old source. Record actual source/run/attempt/artifact hashes and
TDD events; do not create prospective PASS evidence or close tasks during planning.

The immediate milestone is P8-CLAIM-CONTRACT followed by the three audit findings and a
bounded repair list. Estimate implementation/CI duration after those findings and the
pilot; the current plan makes no unsupported completion-time promise.

## Latest accepted measurements (2026-12-02)

The authorised six-stage continuation is complete: correctness repairs, finite differential/property evidence, coverage and scoped review, standard measurements, actual scaling analysis, reproduction report and README synchronization. P6-SCALING, P6-REPORT and P7-README are DONE. P7-RELEASE remains a separate TODO. Result commit `f7df3844a4a3b6ac5c002791e7f71b5291291fd1` retains the complete analysis package, reports and evidence. Main publication is pending; no tag or release was created.

All32 curves/3456planned-attempted-finished processes are accounted for:3130complete,326failed (262exit5 allocation failures under the6000MiB virtual-address cap,64exit124 whole-process timeouts),0partial/interrupted/missing;64explicit exclusions are separate. Actual analysis emitted126855ok and14903refused model/quantity rows,141758total. These counts are not independent experiments or proof percentages. All seven CSVs are retained byte-exact under results/summary/standard/analysis, with all rows, columns, refusals and quoted newlines independently reconstructed and privacy checked. The332593311byte scaling CSV uses64deterministic gzip byte-parts; each stored file is below5MiB. No actual fitting or benchmarking ran locally.

Replay artifact15565985953 is101348051bytes, SHA256c8b07e11019a0a82efa50def1af36a9dd0df19b665d020680a85adad42953f24, matching GitHub. All196members passed CRC/source/inventory checks;121original PNGs remain in the verified artifact, with two readable original runtime figures retained in the repository. Some unselected residual titles/speedup tick labels overlap; numeric CSVs remain authoritative. The pipeline resource record is51:41.23wall/maxRSS5160820KiB/exit0, not a solver benchmark measurement. Source-cohort SHA035956993dac5141ba5961fef6198afb5ed41c24c9d0c3921d16f8792bc6a0b6 matches the exact Git/LF blob; the Windows working copy differs only by932CRLF line endings.

The preselected ER/constant/d4 report shows all11variants, both timing quantities, per-reason original/contracted fallback and genuine comparisons/additions. Two small-threshold Mode B timing series have only3sizes and remain refused despite4diagnostic sizes. Bootstrap remains10000/20261127. Observations are exploratory shared-VM data conditional on graph/solver seed1, not expected-time or dedicated-machine performance evidence. Three current reproduction assessments and README/index versions are synchronized; all three archived reproduction suffix hashes remain unchanged.

Earlier attempts remain failures in their own scopes. Initial ci46774125597 and
sanitizer46774130901 failed checkout because the lead supplied a short ref; no C++ test
ran. Target46774126822 passed eight items, while two scaled fixtures failed applicability
before invoking the solver:1040 vertices gives L_N=11 and does not exceed11^3. The corrected
fixture has1020 vertices,L_N=10 and1020>10^3. This was not a solver counterexample.
Sourcee050c94 / task46775753756 passed10/10 original and restored items, but detected2/4
built mutants:distance discard and parent-edge removal. D-35 subtraction and D-36 deletion
survived. Sourcebbaed7d / task46777658894 still passed10/10 both phases and detected3/4
with direct D-36 inequalities; D-35 survived. Sourceb71d5df / task46778607613 passed11/11
both phases but also detected3/4: its first F-star used backing state arcs, allowing light
crossings that avoided the mutated F-distance operation. The final certificate-only F-star
has no state arcs and independently requires a finite sibling gap bounding2^53+1; all4/4
mutants are now detected. No earlier survivor or failed workflow is relabelled successful.

## Continuation plan (2026-12-01)

The requested end state includes correctness repairs, verification, measurements,
scaling analysis, the reproduction report and README updates. It does not stop at CI or a
benchmark smoke run. Release tagging is a subsequent task.

1. Use GitHub Actions for Linux builds and verification; reconcile CI and evidence records.
2. Complete and integrate P3-EVAL-ORIGIN-SATURATION, then P3-CALENDAR-SCALE-OVERFLOW.
3. Fix P3-EVAL-DOUBLE-ROUNDING and P3-WIDE-SCALED-KEYS with regression evidence.
4. Complete P4-DIFF-MODE-B (four settings, all families, at least 20 seeds),
   P4-SC14-UNALIGNED (at least 300 inputs), coverage measurement and correctness review.
5. Fix P6-FALLBACK-SHARE-DENOM and P6-BENCH-PLAN-PRACTICAL before the standard run;
   add the missing Mode B runner registration (P6-BENCH-MODE-B), then smoke-test generation,
   execution, failure recording and analysis.
6. Run the standard suite on GitHub Actions, collect separate operation counts,
   analyse at least four sizes spanning two orders of magnitude, and synchronise the
   reproduction report and README language variants.

Every algorithmic change retains the TDD cycle and independent checks. Record the exact
tested SHA for CI/sanitizers; timing and diagnostics builds are separate. A rejected input,
timeout or unmeasured configuration is never counted as a correct result or a timing sample.
P3-OUTER-DEDUP and additional practical optimisations are deferred until after the first report.

Execution preference (user, 2026-12-01): use GitHub Actions for Linux environments and minimise
local work. The WSL toolchain installation was stopped at apt metadata download; no C++
packages were installed by that attempt. Local work is editing, lightweight checks and CI
evidence retrieval. Hosted-runner timings will be labelled exploratory shared-VM measurements,
with machine metadata and failures; they cannot establish dedicated-machine performance or
the paper's theoretical bound. This explicitly replaces the idle-local-machine measurement
step of the original plan, without reducing the required suite or scaling-size coverage.

Initial environment: Windows checkout was clean at 49ac792; GitHub main was independently
confirmed at the same SHA. TDD check: 137 files, zero invalid; status: 123 DONE, 14 REFACTOR,
no active task. The 14 legacy REFACTOR records need reconciliation with TASKS' DONE rows,
not fabricated historical events. Windows Python dependencies were installed from uv.lock
in an ignored dedicated environment; the 14 existing benchmark-plan tests passed. A separate
LF checkout contains the origin-saturation repair plus main, with no merge conflicts.
No local C++ build or benchmark has passed on this machine yet.

### Historical continuation checkpoints

- `work/p3-eval-origin-saturation` (`.cache/work-origin`), SHA cb795f8, is the
  conflict-free merge of public origin repair 382fe33 with main. Public safety: 643 files,
  zero findings; TDD check: 138 files, zero invalid. Pushed as
  `wip/resume-origin-saturation`; ci 46668717385 and sanitizer 46668724620 are running.
- `work/p3-calendar-scale-overflow` (`.cache/work-calendar`), SHA e2f2f61, merges b80166f
  with main. One comment conflict was resolved preserving the calendar range change and
  main's Q-83 copy-distance semantics. Public safety: 644 files, zero findings; TDD check:
  138 files, zero invalid. Pushed as `wip/resume-calendar-scale-overflow`; ci 46669499057
  and sanitizer 46669507887 are queued/running. GREEN evidence is still pending.
- `work/p3-eval-double-rounding` (`.cache/work-rounding`), SHA 843f729, contains the
  imported handoff regression/property tests, a minimised case record and the started TDD
  task, with no implementation change. Formatted with clang-format 22.1.2. Public safety:
  644 files, zero findings. Pushed as `wip/resume-eval-double-rounding`; ci 46670505823
  is the intended RED reproduction and must be inspected for the actual failure reason
  before recording RED or changing implementation.
- `work/p6-bench-plan-practical` (`.cache/work-bench-plan`), SHA 99890af (implementation
  6df64ec), adds practical-local to every default profile for uint64 and keeps double
  excluded. TDD RED/GREEN/REFACTOR recorded, related Python tests 115 passed, Ruff check
  and format passed. Three language versions of the protocol are updated. Not pushed or
  DONE yet; full CI remains pending. Windows-generated evidence line endings were
  normalised through Git without editing the recorded events.
- The initial uncommitted origin merge made the commit-reachability check fail because
  main was not in HEAD yet; after the merge commit, all 138 files passed. Initial Python
  refactor runs hit sandbox temporary-directory errors; the passing run uses an ignored
  repository-local basetemp. Neither failure was recorded as a passing TDD event.
- The v1 PDF checksum matches the pinned value; text was extracted into ignored
  `.cache/paper/`. No paper copy is staged. An unused clean worktree
  `.cache/work-ci-evidence` exists; no CI infrastructure change has been made there.
- `work/p6-fallback-share-denom` (`.cache/work-fallback`) now includes the practical-plan
  branch. Combined SHA 132a679 (fallback implementation 10ef2c8, practical implementation
  6df64ec) is pushed as `wip/resume-measurement-preparation`, with CI dispatches requested.
  Fallback and scaling CSVs distinguish original/contracted denominators and separate reasons,
  expose missing-denominator sample counts, and preserve per-size details beside every fit.
  Related Python tests: 130 passed; Ruff check/format passed; public safety: 642 files,
  zero findings; TDD check: 139 files, zero invalid. Both tasks remain pending full CI.
- Last live check: sanitizer 46668724620 on cb795f8 succeeded; ci 46668717385 still
  runs its Debug slow shards. Calendar runs 46669499057 / 46669507887 and double RED
  run 46670505823 are in progress. Measurement-preparation runs 46672965164 /
  46672974662 are queued. These are existing live runs; do not redispatch them merely
  because observation timed out. No repair has been marked DONE or merged into main.
- The double-rounding task's file scope was corrected through `tdd.py start` after the
  test commit (repeatable flags in argparse replace earlier values). The work-rounding
  tree therefore has an uncommitted evidence-scope update; it now lists both child_order
  files and all three new regression/property data files. No implementation was changed.
- Newly confirmed measurement prerequisite: `paper-experimental` exists only in the schema
  table, not the C++ solver registry; no registered algorithm accepts params yet. Added
  P6-BENCH-MODE-B rather than silently omitting Mode B from the requested measurements.

## Historical phase checkpoint
Origin saturation and calendar auxiliary-overflow repairs are integrated in local main (a0cc26b / 523a3d5). Both task branches passed ci and sanitizer; their missing TDD phases are now recorded. Combined-main verification/publication remains pending. Double gap rounding and wide scaled keys remain required before verification and measurement.

Phase 3 (paper components) is complete on `main`, including the Alg 8 l.8-17 outer construction
(P3-OUTER-PIPELINE). Phase 4/5 (verification fixes, Mode B thresholds) are in progress.
Phase 6 (measurements, report) and Phase 7 (README, release) have not started, except the
report draft `docs/reports/reproduction.md` (all result cells say "not measured").

## Historical measurement checkpoint
Not measured. No benchmark result is reported yet.

## Historical CI checkpoint
- Last code change `main` 6a54f66: ci 46344555806 and sanitizer 46344555763 succeeded
  (live GitHub verification on 2026-12-01). Later main commits through 49ac792 change docs only.
- Subsequent scheduled sanitizer 46458809926 on 49ac792 failed: macos-26 slow-3 timed out
  on `practical-local equals Bellman-Ford and Dijkstra on larger generated graphs` (uint64).
  The other jobs succeeded. This is not a successful full gate and not a wrong-answer
  counterexample; preserve the complete test coverage when resolving the timeout.
- Scheduled benchmark 46468266860 was cancelled; it provides no published measurement.
- CI is sharded (P0-CI-SANITIZER-SHARD): sanitizer about 18 min, ci slow about 14 min on
  ubuntu (measured on run 45977998172 / 45978003463).

## Historical resume checkpoint (work moved to another machine on 2026-11-30)
All unfinished work is pushed to `wip/*` branches on GitHub; nothing is left only on the old
machine. Check out a branch with `git fetch <url> wip/<name> && git switch -c <name> FETCH_HEAD`
(or `git worktree add`), then continue its TDD cycle.

| Task | Branch | State | First step |
|---|---|---|---|
| P5-EXP-THRESHOLDS | merged into `main` (7214201) | done; branch CI green (ci 46333257986, sanitizer 46333261653); D-7 values and the Mode B threshold row are in PAPER_MAPPING | DONE (main 6a54f66: ci 46344555806, sanitizer 46344555763 green) |
| P3-EVAL-RANGE-COPIES | merged into `main` (e031252, from a2e8cb0) | done; branch CI green (ci 46338920667, sanitizer 46338923524) | DONE (main 6a54f66: ci 46344555806, sanitizer 46344555763 green) |
| P3-EVAL-ORIGIN-SATURATION | integrated into local main (implementation 382fe33) | DONE; tested cb795f8, ci 46668717385 and sanitizer 46668724620 succeeded | Combined-main verification/publication pending |
| P3-EVAL-DOUBLE-ROUNDING | drafts on `wip/handoff` (`handoff/drafts/`) | TODO, not started; plan: root distances as [lo, hi] intervals rounded outward (TwoSum, `nextafter`) so a gap is an upper bound | `tdd.py start`, move the test drafts into `tests/` |
| P3-CALENDAR-SCALE-OVERFLOW | integrated into local main (implementation b80166f) | DONE; tested e2f2f61, ci 46669499057 and sanitizer 46669507887 succeeded | Combined-main verification/publication pending |
| P4-PROPERTY-OUTER | merged into `main` (6a54f66, from 0b4d61f) | split CI-verified: longest Lemma 8 item 136.83 s on ubuntu ci (debug), 106 items passed (ci 46338982435, sanitizer 46338986132); REFACTOR/done not re-recorded after the split | DONE (main 6a54f66: ci 46344555806, sanitizer 46344555763 green) |
| P4-COVERAGE | `wip/coverage-main` f332e1f | coverage workflow committed (dispatch, and push to `wip/coverage-*`), no TDD evidence | start the TDD cycle; decide what the workflow must prove |

Notes for resuming:
- Lead helper scripts (integrate, auto-integrate, verify-push) are on `wip/handoff`
  (`handoff/tools/`, paths replaced by `SSSP_ROOT` / `SSSP_LEAD_STATE`); `handoff/README.md`
  explains them. `scripts/ci/offload.sh <name>` and `scripts/ci/wait.py` are on `main`.
- Keep the machine awake during local runs; a sleep invalidates timings.
- Run only the task's own tests locally; the full gate runs on GitHub Actions.
- Integrate the CI-tested SHA, not a later branch tip.
- Local-only files are not in git by design: `.claude/settings.local.json`, the Japanese reply
  hook under `.claude/local-hooks/`, `.tdd/runtime/`, `.cache/paper/` (fetch with
  `scripts/fetch_paper.sh`).

## Historical next tasks (after the branches above)
1. P4-DIFF-MODE-B (P5-EXP-THRESHOLDS is on `main`) with the four `q03_threshold_settings()` (hand-off in the P5-EXP-THRESHOLDS
   evidence and report: use `clustered()` inputs with >= 32-vertex clusters).
2. New task needed: run Alg 7 keys and Sec 8 `scaled_distance` in a wide integer so that
   uint64 inputs with max R >= 2^56 do not throw (Q-85 is only partly met by P3-CALENDAR-SCALE-OVERFLOW);
   the task branches still have `scaled_double` in `outer_states.cpp`, which throws when 2^7 w is not
   finite; `main` removed it in 2d13ec0 (exact deletion test), so re-check after integrating.
3. P3-OUTER-DEDUP (also replace the two `D-?` notes in `src/paper/outer/outer_states.hpp`
   with D-32), P4-SC14-UNALIGNED, P4-COVERAGE.
4. P6-BENCH-STANDARD and P6-SCALING on an idle local machine (Release preset), then
   P6-FALLBACK-SHARE-DENOM (Q-82), P6-REPORT (fill `docs/reports/reproduction.md`), P7-README,
   P7-RELEASE.

## Known issues
- Mode A outer threshold `N > L_N^64` is false for every `N < 2^64`; Mode A always takes the
  recorded outer base case on feasible inputs. Mode B is used to run the outer construction.
- Rows still GREEN because of known defects (see PAPER_MAPPING): Evaluate, Scan, Lemma 4.6,
  Sec 4.3 floating-point rounding, and Alg 8 l.8-17 (wide scaled keys remain
  necessary for high-R inputs even after the calendar auxiliary-overflow repair).
- Open questions that affect the report: Q-82 (fallback share denominator), Q-86, Q-87,
  Q-88, Q-89, Q-90, Q-91.

<!-- AUTO:precompact -->
## Automatic snapshot (PreCompact)

- Generated: 2026-11-30T12:07:36+09:00
- trigger: auto

### Completed tasks

- 123 tasks (last 10: P4-RANDOMIZED, P4-SLOW-LABELS, P5-EXP-LOCAL, P5-EXP-NAMEROUTES, P5-EXP-PARAMS, P5-EXP-THRESHOLDS, P5-LOCAL-UNIFY, P5-PRACTICAL-LOCAL-BENCH, P5-PRACTICAL-LOCAL, P6-SCALING-TOOL)

### Active tasks

- none

### Open problems

- Stop gate left unresolved issues: see .tdd/runtime/stop_gate_unresolved.md

### Inconclusive checks (timed out; not a test failure)

- `unit` (ctest exceeded the remaining time of 120s); re-run to get a verdict: `ctest --test-dir build/debug -L '^unit$' -LE bench --output-on-failure --timeout 60`

### TDD state and next commands

- Finally run `make verify`

### Last commit

- 5b8e86c docs(tasks): close P5-EXP-THRESHOLDS (main 7214201 ci 46338916012, branch sanitizer 46333261653); record three merges and the branch CI of the unmerged tasks (3 minutes ago)

### PAPER_MAPPING.md excerpt

```
# Mapping Table Between the Paper and the Implementation (arXiv 2611.34911v1)
English | [日本語](PAPER_MAPPING.ja.md)
Maps each item of the paper (definitions, lemmas, theorems, algorithms, key constants) to modules, tests, Mode, status and deviations.
The table format follows `.claude/skills/paper-reproduction/SKILL.md`. Line numbers `l.NNN` refer to `.cache/paper/2611.34911v1.txt` (pdftotext). The paper text is not reproduced; everything is written as paraphrase.
- Source documents: `docs/research/01_preliminaries_primitives.md` (hereafter 01), `02_ordered_hierarchy_local.md` (02), `03_pivots_aux_outer.md` (03), `thresholds.md`.
- Ambiguous points are collected in `docs/research/open-questions.md` (Q-xx). The "Deviations" in this table are D-xx (listed below the tables).
- Status: TODO / RED / GREEN / VERIFIED / DEVIATES (as defined in the SKILL). In addition, rows that have been started but whose RED evidence is not yet complete are marked **IN_PROGRESS** (a provisional value, replaced once the row reaches RED).
- Mode: A = `src/paper/`, B = `src/experimental/paper_experimental/`. "A, B" means that Mode B uses the same component with different parameters (ADR 0003: components are shared through explicit common components).
## 0. Naming unification
Where the module proposals in the three analysis documents disagreed on names or locations, they were unified as follows.
```
<!-- /AUTO -->

## Important changes after the initial continuation checkpoints (2026-12-02)

- Origin saturation: tested cb795f8, ci 46668717385 and sanitizer 46668724620 succeeded; integrated locally in a0cc26b; TDD DONE references implementation 382fe33.
- Calendar overflow: tested e2f2f61, ci 46669499057 and sanitizer 46669507887 succeeded; integrated locally in 523a3d5; TDD DONE references implementation b80166f. The remote CI verification commands record existing runs and do not represent duplicate test executions.
- The first attempt to record calendar GREEN hit Windows console encoding; no GREEN was recorded from that attempt. Subsequent evidence commands use PYTHONUTF8=1.
- Double RED: completed Ubuntu Debug labels job 142724160662 of run 46670505823 shows 704 property assertion failures and both regression cases fail, including actual distance 4 instead of exact 5. Full run is still being tracked; no implementation change yet.
- Task-specific CI infrastructure: work/p0-ci-task-evidence in .cache/work-ci-evidence, implementation 117fafa. It validates configure/build/nonempty discovery before calling tdd.py and uploads the unchanged generated evidence plus exact source SHA and logs. Related checks: 39 tests passed; targeted Windows encoding/temp checks also pass with UTF-8 and an ignored TMPDIR. A broader Windows harness run had 100 passed and 2 environment failures, which were not recorded as REFACTOR. Full CI will run on Linux.
- The same infrastructure fixes escaped Windows path redaction and adds audited redact-task for text-only privacy cleanup. Phases, outcomes and timestamps are preserved. New evidence was sanitised before committing; raw local logs remain ignored.

## Important changes after measurement-preparation CI (2026-12-02)

- Remote main e7c63e8 contains the origin/calendar repairs. Combined-main ci 46680753611 and sanitizer 46680754107 are queued; benchmark smoke 46680753730 is running, not a standard measurement.
- Measurement preparation 132a679: ci 46672965164 and sanitizer 46672974662 succeeded; integrated locally in b12b6a8. P6-FALLBACK-SHARE-DENOM and P6-BENCH-PLAN-PRACTICAL are DONE via the official CLI. The wait commands observe existing runs, not additional executions. Standard measurements remain unmeasured.
- Double implementation 46f8f18 with CI infrastructure is a9560bd on wip/task-evidence-rounding. Targeted Linux run 46681686666 succeeded: 26 CTest items, including 600 full-mantissa exact-reference evaluations, both regressions and overflow/subnormal interval bounds, GREEN then REFACTOR. Unchanged artifact evidence and source SHA were checked and imported into the worktree. Full ci 46681686728 and sanitizer 46681696574 remain pending; no DONE or main merge yet.
- CI infrastructure 117fafa: targeted bootstrap 46678029246 and sanitizer 46678043293 succeeded; full ci 46678033270 has all test/lint jobs green and its result job queued. Do not treat this as a final success until the result completes.
- Wide-key prerequisite P3-WIDE-KEY-PRIMITIVES is test-only a771766 on wip/task-evidence-wide-primitives (.cache/work-wide). It pins exact keys above 2^64, LenOps, split-findmin and sentinel semantics; targeted RED run 46682633634 is queued. No primitive implementation changed before RED. Alg 7 integration remains a separate pending step.

- Legacy evidence reconciliation (2026-12-02): all 14 REFACTOR records whose TASKS rows were already DONE were closed with tdd.py done. Each selected historical implementation commit is an ancestor of main and actually changes the declared implementation scope. Existing RED/GREEN/REFACTOR event values, timestamps and outcomes are unchanged; no historical test run was fabricated or claimed as new. These older components are covered by the already successful complete CI/sanitizer suites. Regenerated TDD_LOG.

- CI infrastructure 117fafa is now fully verified: ci 46678033270, sanitizer 46678043293, and bootstrap 46678029246 succeeded. Imported unchanged generated bootstrap evidence, observed the existing complete gates, recorded official DONE, and integrated the tested SHA into local main.
- Wide primitive implementation 64cbc25 has targeted GREEN/REFACTOR in run 46684275153; full ci 46684272252 and sanitizer 46684279426 are pending. This does not yet implement Alg 7/8 wide keys.
- Mode B expanded verification is being prepared on work/p4-diff-mode-b (.cache/work-mode-b), based on rounding source a9560bd: four Q-03 settings x every catalog family x 20 RNG seeds x uint64/dyadic double, plus >=32-vertex clusters. Fixed adversaries ignore generator seeds, so do not claim 20 distinct topologies there. No PASS/DONE until actual CI and mutation checks.

## Double repair closure and expanded Mode B checks (2026-12-02)

- P3-EVAL-DOUBLE-ROUNDING is DONE: implementation 46f8f18, tested a9560bd; full ci 46681686728 and sanitizer 46681696574 succeeded, in addition to the 26 targeted items / 600 exact-reference runs. Integrated locally in 2e2fe4e; imported the exact generated evidence and observed existing gates through tdd.py. D-35 / ADR 0009 and numerics/report translations now match. The successful property log does not publish max_rel, so do not invent a maximum-error statistic.
- Mode B e0c84b4: run 46686338889 passed GREEN and REFACTOR with 95 CTest items: 80 family/setting/weight items, 8 cluster items, catalog coverage, existing PL-10 and five Q-64 items. The added matrix executes 1600 solver runs plus 160 cluster runs per pass; fixed adversaries vary RNG rather than topology. Its unchanged evidence/source SHA were retrieved after one transient HTTP 503; retain this as the e0 snapshot, without manually merging events into the newer run.
- Actual mutation checks now run on ddb6b3e (run 46688446487). It combines verified source repairs with mutation infrastructure 9e70302. Definitions only are committed; the workflow temporarily changes distances, parents and branch accounting, records actual assertion failures and hashes, restores exact bytes and rebuilds before REFACTOR. No mutation score or DONE is claimed yet.
- Mutation infrastructure 9e70302: 37 related Python tests and Ruff passed; bootstrap run 46687855150 succeeded. Full ci 46687854798 and sanitizer 46687861515 are pending, as is the real C++ mutation proof. The first local RED used a child python without pytest, was retained as an environment failure, and the next RED correctly reproduced missing mutation support through explicit uv.
- Wide primitive 64cbc25: targeted 134 items passed (46684275153); sanitizer 46684279426 succeeded. Full ci 46684272252 is still running slow shards; do not close the prerequisite or start Alg 7 integration before its gate completes. A tentative integration design is in ignored .cache/wide-integration-plan.md and is not implemented.

- Wide primitive 64cbc25 is now DONE: targeted 134 items, ci 46684272252 and sanitizer 46684279426 succeeded. Official existing-run observation and DONE were recorded; exact evidence copied to main, tested source integrated in cbc6630. D-36 is adopted for primitives only. This clears the dependency of P3-WIDE-SCALED-KEYS; no Alg 7/8 implementation has changed yet.
- Mode B ddb6b3e mutation run 46688446487 succeeded: 3/3 mutations detected as actual Catch2 assertion failures (incorrect distance, parent certificate, branch accounting); each built successfully, CTest returned 8, original/restored hashes match, then the original source was rebuilt and all 95 items passed again. Exact generated evidence imported into its worktree; the older e0c84b4 snapshot remains separate. LastTest.log records non-dyadic PL-10: 134 verified returns and 6 thrown failures (140 inputs), not 140 successful solver results. Full ci 46691984229 / sanitizer 46691992397 are now running.

## Wide-key integration started after its prerequisite (2026-12-02)

- P0-CI-MUTATION-EVIDENCE is DONE on 9e70302, integrated locally in da52660. Full ci 46687854798 / sanitizer 46687861515 succeeded; real 3/3 C++ detection and byte-exact restoration are in ddb6b3e run 46688446487. Imported unchanged bootstrap evidence and recorded only observations of existing runs.
- P3-WIDE-SCALED-KEYS started from 061e6d6 after both dependencies were DONE, on work/p3-wide-scaled-integration (.cache/work-wide-integration). Test-only source 7822769 / run 46694956324 stopped during compilation because the old uint64 fields were compared directly to out-of-range constants under Werror; the helper correctly recorded no RED. Source 302d808 adds a runtime-wide assertion helper with the same exact expected integers and is pushed to wip/task-evidence-wide-scaled for retry. Six regression cases include 2^56..2^62, the four-edge 2^62 path, 2^60 ratio, direct Alg 7 scaled metadata, largest finite distance and genuine physical overflow. No Alg 7/8 implementation change before intended RED.
- Integration draft remains ignored at .cache/wide-integration-plan.md. Benchmark follow-through notes are in ignored .cache/benchmark-integration-plan.md: per-job Mode B settings, params-separated analysis, same-VM curves and complete-plan accounting. Current standard planner has 1728 runnable jobs, 64 explicit exclusions, 32 input curve groups, before the missing four Mode B settings are added. These are plan counts, not measured timings.

- P4-DIFF-MODE-B is DONE after exact-source ddb6b3e passed ci 46691984229 and
  sanitizer 46691992397. Integrated locally in 7ac801d. Official CI-generated
  GREEN/REFACTOR evidence and the final gate observation were imported unchanged.
  The 95-item selection passed both original runs and detected 3/3 temporary mutations
  (wrong distance, wrong parent certificate, incorrect branch accounting); each original
  source hash was restored. Its family/setting matrix has 1,600 solver runs and clustered
  tests add 160 per pass. The fixed adversarial families repeat topology across graph seeds,
  so this is not 20 distinct random topologies for every family. PL-10 recorded 134 verified
  returns and 6 rejected non-dyadic inputs (3 invalid_argument, 3 logic_error); these rejects
  remain failures of that input, never replacement successes. Standard benchmarking,
  coverage, SC-14 end-to-end expansion and the wide-key integration remain pending.

- Active isolated tasks after Mode B differential closure: wide-key integration in
  `.cache/work-wide-integration` has actual RED 302d808 / 46695929215 and now uses UInt128
  calendar/atom/family/evaluator keys plus separately typed outer radial coordinates.
  Library compilation succeeded; all-target Linux builds found test type/diagnostic
  adaptations and one leftover obsolete enum reference. Those setup failures were not
  recorded as GREEN or additional RED. The latest task run is pending; physical exact
  distances and true-overflow rejection remain required. No local C++ build was run.
- `.cache/work-bench-mode-b` implements actual Mode B runner registration, canonical named
  Q-03 setting/rng_seed, strict options and four per-job variants. Synthetic plan/analysis/
  scaling/schema checks: 149 passed, Ruff clean. The first Linux target run exposed an
  unsafe test lookup of an absent (unselected) sparse branch counter, corrected at 682aa85;
  targeted and full ci/sanitizer verification remain pending. Failure records retain the
  job's parameters; global BENCH_PARAMS cannot silently collapse the four named variants.
- `.cache/work-coverage` 7002050 adds strict unique-line LCOV accounting (10 fixture tests),
  an exact unrounded 90% gate, missed-line JSON and checked-source SHA. ci 46704429788 and
  sanitizer 46704437143 are in progress. This is infrastructure preparation only, not an
  actual project coverage measurement; P4-COVERAGE remains IN_PROGRESS until final-source
  measurement and gap explanation. Final reports and standard benchmarks remain pending.

- P4-SC14-UNALIGNED started as a test-only task at f7a91f7, isolated in `.cache/work-sc14`.
  Every candidate is checked against independent 128-bit Bellman-Ford and exact tree
  verification at three sources; only inputs with actual unaligned blocks count towards
  300 (bounded at 3,000 candidates). Test setup retains exact P=1 route names to isolate
  the Sec 8.2 pipeline; this is not a NameRoutes randomized-search trial. Two temporary
  evaluator/parent mutants are configured. The existing strict 600-run double property
  now emits its maximum relative error via WARN so successful logs retain that statistic.
  Targeted run 46707293822 is in progress; no measured count, mutation score or DONE yet.
- Mode B benchmark target 682aa85 passed in 46704790532 and official generated G/REF
  events were imported after SHA/scope/prefix validation. Full labels found the legacy
  registry-size assertion still expecting 8 entries after the ninth was registered;
  completed failed-job log was saved. The count is now 9 with explicit Mode B capabilities
  checked at 79087f9. Superseded full gates 46704790385 / 46704799030 were cancelled
  after saving that failure; their cancellations are not passing gates. Corrected-source
  targeted/full ci/sanitizer runs were dispatched. No local C++ build or measurement.
- Wide-key setup corrections remain under the same actual-RED task. c187e13 compiled
  through unit/differential sources but the Lemma 8.3 independent theta oracle still took
  RadialStateGraph<W,W>; 42383f2 permits its independent coordinate type while computing
  the same physical-weight minimax values. Latest target 46707103402 is running.
  Superseded queued c28b89d run 46705189768 was cancelled for its known narrowing issue;
  current selection still builds every affected executable and preserves all assertions.

- Targeted verified outcomes: wide-key 42383f2 passed all 12 selected items in 46707103402.
  SC-14 f7a91f7 passed both selected items in 46707293822: 395 candidate inputs, 300 with
  actual unaligned blocks, 1,185 exact distance/tree checks (three sources per candidate),
  954 unaligned blocks and 166 unaligned atoms in aggregate. Exact P=1 route names isolate
  Sec 8.2; this is not a NameRoutes randomized-search trial. Two temporary defects built,
  failed real assertions (CTest 8), and restored original SHA256: detected 2/2. The same
  strict double property logged 600 evaluations, 13,096 vertex evaluations and maximum
  relative error 4.39043e-16, without tolerance changes. Original task JSONs were imported
  byte-for-byte after exact SHA/scope/event-prefix and mutation-hash validation. Full gates
  for both source snapshots were dispatched; neither task is DONE or integrated yet.

- P4-COVERAGE accounting preparation: a strict LCOV reader now unions duplicate source/line
  hits, validates each LF/LH against DA, rejects truncation or missing src/paper translation
  units, retains missed line IDs, and checks 90% before rounding. Ten synthetic-fixture
  tests passed through official RED/GREEN/REFACTOR; this is not measured project coverage.
  The Linux coverage workflow preserves exact source SHA, uses four CTest processes,
  keeps Werror, and permits no empty suite. Final coverage must be measured after the
  wide-key and other test changes; no project percentage or DONE claim exists yet.

- Coverage preparation 7002050 passed full ci 46704429788 and sanitizer 46704437143;
  integrated locally after both succeeded. The official full-gate observation was appended
  with tdd.py, then copied unchanged. This does not measure final project coverage or close
  P4-COVERAGE: the 90% threshold and gap explanation still need the final integrated source.

- P4-REVIEW reconciliation is IN_PROGRESS in three language versions of
  docs/reports/correctness-review.md. Historical independent reports keep their snapshot
  verdicts; subsequent repairs are assessed by lead source audit and independent oracles,
  with no claim of a newly recorded independent-person review. The report links each
  historical failure to source/gate evidence and keeps wide-key full gates, final coverage
  and combined-source checks explicitly open.

- P6-BENCH-MODE-B is DONE: tested source 79087f9 passed ci 46707632965 and sanitizer
  46707639532, then integrated locally in 2635fbf. Official full-gate observation and DONE
  metadata were imported unchanged after scope/prefix validation. The supplemental
  46707633799 setup matched an unbuilt integration executable; it was not a valid GREEN.
  Full CI built and passed the integration test and all benchmark unit/Python checks.
  The configuration now anchors ^unit:bench to its declared unit executable. Three-language
  CLI/protocol notes document defaults, strict settings/seeds, four variants and parameter
  separation. This verifies measurement capability, not standard performance results.

- SC-14 f7a91f7 passed full ci 46708286668 and sanitizer 46708293153, integrated in c0f9abf. Official test-only REFACTOR/DONE evidence was imported unchanged; 149 task files validate. P4-SC14-UNALIGNED is DONE.
- Wide-key a4fed1e passed all Debug/Release test shards and sanitizer 46711722314; ci 46711715051 failed one clang-tidy macro-parentheses warning. Refactor d328081 spells out both mixed-coordinate instantiations without suppressing the warning; new full gates and targeted tests are running.

- P6-BENCH-STANDARD infrastructure f86c1c9 is on wip/standard-actions for Linux full gates (not a measurement trigger). Official RED/GREEN/REFACTOR retained: 164 portable related Python checks passed, 34 task/plan checks repeated, Ruff and all C++ format checks passed. The broader Windows check exposed the existing os.getloadavg unavailability; Linux environment/Bash tests are offloaded, not counted as locally passing.
- Standard plan proposal adds n=100 so the scan Mode A has four feasible sizes spanning 1000x. There are 32 complete input curves and 3456 runnable processes plus 64 explicit scan-size exclusions. A curve keeps all algorithms/settings/sizes and timing/counter builds on one VM, with a shared CTest-verified binary archive, exact source/executable hashes, 120s per-process override and hard-kill grace. These are planned counts and caps, not timings. Exit-zero partial prefixes remain raw but are excluded from audited distributions.

- P3-WIDE-SCALED-KEYS is DONE: final d328081 passed both 55-item phases in 46718600103, full ci 46718598483 and sanitizer 46718603875. Exact tested source merged in 747e769, official final REFACTOR/DONE bytes imported unchanged. Closure synchronizes ADR 0010, D-20/D-36, numeric limits, Q-85 and stale API comments; final combined-source verification remains required.
- Standard infrastructure latest d9bcbe4 adds Actions-side re-audit/analysis/plots. Full ci 46720369927 passed; sanitizer 46720375761 remains pending. The superseded f86c1c9 runs were cancelled to avoid duplicate compute, not counted as successes. Standard profile inputs are uint64 only; no double timing claim is planned.

- Standard orchestration d9bcbe4 passed ci 46720369927 and sanitizer 46720375761, then integrated in 0d259f3. The generated full-gate observation is imported unchanged; P6-BENCH-STANDARD stays REFACTOR until actual measurements/reporting. All intended algorithmic changes are now integrated. Next freeze the combined source, run its full Linux gates and actual coverage in parallel, then start standard measurement only after exact-source gates succeed.

- Combined 2c44d5d normal Debug labels passed 1452 CTest items (1101 unit, 7 integration, 131 differential, 153 property, 60 regression), then Python reported 880 passed / 16 skipped (job 142925675988). Inspection found 13 runner cases and the cross-language module reference unbuilt build/debug instead of build/ci. These are not counted as successful real-tool verification. P0-CI-BUILT-TOOLS now has real selection/missing-build/ref-filter RED, 21 portable GREEN and 55 related REFACTOR checks; Linux execution is pending. It also adds explicit real release interoperability checks before standard measurement. Algorithm sources remain unchanged from 2c44d5d.

- P0-CI-BUILT-TOOLS also runs real CLI/schema and cross-language checks in ci-release. The original fixture assumed diagnostics ON; it now strictly checks both compiled modes (ON requires ops/counters, OFF requires null) against the captured environment. ENV_FIELDS equality is preserved, no existing input or tolerance removed. Algorithm C++ sources remain identical to 2c44d5d, whose ci 46726448088 and sanitizer 46726454516 have both succeeded.

- Question-register reconciliation: Q-79 now records the actual SC-14/large-uint64 closure instead of leaving the old blocker current; Q-82 records the implemented original/contracted per-reason denominator policy. Q-87 documents the supported/rejected double range and preserves broader real-weight support as an open limitation. EN/JA/ZH updated together; historical descriptions remain attached to their original observations. No new algorithmic change or new benchmark number is claimed.

- Current review reconciliation now records successful combined-source gates (2c44d5d and real-tool 2cf8ceb), the actual 1650-test coverage export with failed accounting, and the strict rerun 68277c2 / 46743115824. It enumerates outstanding numerical/model caveats and retains the explicit absence of a fresh independent-person review of later repairs/full outer construction. P4-REVIEW remains IN_PROGRESS; no new independent review is claimed. TASKS now reflects the running standard workflow rather than treating its exact-source gates as pending.

- The reproduction report now starts with a current 2026-12-02 assessment (EN/JA/ZH): implemented modes, actual combined gates, planned standard cohort, timing/counter distinction and remaining evidence limits. The complete previous draft/checkpoint body is preserved unchanged below an explicit archive heading; LF-normalized preservation hashes are saved locally. Standard values and final coverage remain pending and are not filled from estimates.

- First standard curve ba--constant--d16 (2cf8ceb, run 46740690109, job142991823152, artifact15542291977) completed: 108 planned/attempted/finished, 98 complete, 10 memory_limit (exit5), zero partial/interrupted/missing. Its audit has 882 successful records including98 warm-ups, plus10 untimed failures: 490 usable timing and294 diagnostics observations. All11 variants have at least four sizes including100..100000 in both builds; at1m, practical-local and4ModeB settings hit the6000MiB virtual-address cap in both builds. This is not the full32-curve result or a solver-only memory/RSS measurement. Source/clean flags and untimed failures were checked. Compiler archive6 hashes match; first VM AMD EPYC7763 logical4/physical2, Ubuntu26.04.1/Linux7.0.0-1020-azure. New coverage-fix Debug Python at68277c2 passed1005 / skipped2 (job142985363431).

- P4-COVERAGE actual run 46726451195 on 2c44d5d passed all 1650 CTest items (3780.61s), then failed strict LCOV accounting. Raw artifact 15539010189/source SHA were retained and checked. LLVM emits aggregate LF/LH separately from unique DA rows; 105 source HTML maps cross-check locally, but no final percentage is accepted. A further 214 profile-hash mismatch warning requires an empty-profile mapping universe from the same binaries so omitted functions cannot shrink the denominator. The repair retains the exact 90% target, pins four inline-only CPP bodies with required executable headers, and passed 48 related portable tests. Fresh full CI/sanitizer and coverage measurement remain required. Standard run 46740690109 is preparing its own verified binaries on gated source 2cf8ceb; algorithm C++ sources remain unchanged.

- Coverage accounting repair 68277c2 passed full ci 46743114683 and sanitizer 46743120428; integrated after both completed. The official full-gate REFACTOR is retained. Coverage46743115824 is still measuring and P4-COVERAGE is not DONE; no final percentage is accepted. Three standard curves have been collected:324 planned/attempted/finished,296 complete,28 failed (26 exit5 allocation failures and2 exit124 timeouts),0partial/interrupted/missing. Their entire 108-job plans and exact source/attempt identity were matched before accepting inventory counts.

- P4-COVERAGE is DONE: source 68277c2, coverage 46743115824, job 142985354481 and
  artifact 15542394307. All 1650 CTest items passed (2733.83s); unique executable line
  coverage is 10268/10791 = 95.15%. Actual and empty-profile maps cross-check 105 and
  106 HTML source files. No additional src/paper line was missing; 214 global hash
  warnings remain visible. All 523 unhit lines in 27 files remain counted and are
  explained by area, with exact IDs and provenance under results/summary. Four pinned
  instantiation-only CPP files require executable paired headers; zero lines are n/a.
  Mode A cannot reach the outer construction for native N < 2^64; shared Mode B line
  coverage is not evidence of Mode A construction. Both full gates passed, integration
  326d382 retains the tested code, and official REFACTOR/DONE bytes were imported unchanged.

## Superseded release preparation snapshot (2026-12-03)

Important change: the publication and actual-download verification above supersede the pending state below. The original preparation record is retained.

Release continuation authorized on 2026-12-03: prepare and publish v0.1.0-rc.1, reflecting
the existing P8 result into GitHub main first. Work is isolated in work/release-rc.
The release pipeline now has genuine RED/GREEN evidence for built-tool selection,
empty-test failures, package identity/hash/safe extraction and draft-only tag behavior.
18 synthetic checks and22 related checks passed; full Actions gates and actual distribution
checks are pending. No local C++ build, solver execution or real-data fitting was performed.
The user initially stopped publication for an identity audit, then explicitly accepted
the existing public author/email identities and authorized release continuation if no other
issue was found. Read-only audit verified34 hosted branches/595 unique ancestor commits,
including469 main commits, plus3 publicly accessible deleted-WIP commits: all identities
are within the accepted scope.2191 historical blobs were inspected;21 text-pattern findings
were synthetic fixtures or redaction rules, not additional private data. Hosted Actions
contents and third-party copies are not globally certified by that source audit. No history
rewrite is needed or performed. Required P8 provider ZIP backups are verified; historical
standard originals and replay are retained separately. Full release gates remain pending;
no main push, tag or release is claimed yet. Audit details stay in the private working cache.
