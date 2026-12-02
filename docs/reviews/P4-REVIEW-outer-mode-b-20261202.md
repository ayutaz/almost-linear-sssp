# P4-REVIEW-OUTER-B: independent outer Mode B review

## Verdict

**Scoped independent-agent PASS** for source
`eb0ae581dd6dc2228fa3c6c03cdbb53f39f4a9e0`, recorded on 2026-12-02.
The exact-source [full CI](https://github.com/ayutaz/almost-linear-sssp/actions/runs/46779866161)
succeeded with all eight jobs, and [sanitizer](https://github.com/ayutaz/almost-linear-sssp/actions/runs/46779870205)
succeeded with all four jobs. The [targeted evidence](https://github.com/ayutaz/almost-linear-sssp/actions/runs/46779867270)
passed 11/11 original and 11/11 restored tests, detecting all four built mutations.
The separate reviewing agent issued this scoped verdict after those exact gates passed.
This assessment is finite; its limits are stated below.

| Attempt | Evidence | Result | Interpretation |
| --- | --- | --- | --- |
| `46774126822` | [task](https://github.com/ayutaz/almost-linear-sssp/actions/runs/46774126822) | 8/10; 2 scaled cases failed fixture eligibility at N=1040 | Setup/fixture failure before solver; no mutation phase |
| `46775753756` | [task](https://github.com/ayutaz/almost-linear-sssp/actions/runs/46775753756), archive `15552779999`, SHA `aeb6586da329e8a92a4628ca390a7da1469e0e20be3cad642defb48e7bf5f399` | 10/10 GREEN + 10/10 restored; 2/4 detected | Workflow FAIL; numeric mutation survivors retained |
| `46777658894` | [task](https://github.com/ayutaz/almost-linear-sssp/actions/runs/46777658894), archive `15555194394`, SHA `6d04fe9e8d427c29de534318959e78222d3fff1a59d08acc969dd41baf41e67b` | 10/10 GREEN + 10/10 restored; 3/4 detected | Workflow FAIL; numeric mutation survivors retained |
| `46778607613` | [task](https://github.com/ayutaz/almost-linear-sssp/actions/runs/46778607613), archive `15554494755`, SHA `fc12d21ffeff9e5b3dee4ec6814a9d294b384b2e51e5ec6bd15a95e5dea70d8a` | 11/11 GREEN + 11/11 restored; 3/4 detected | Workflow FAIL; numeric mutation survivors retained |
| `46779867270` | [task](https://github.com/ayutaz/almost-linear-sssp/actions/runs/46779867270), archive `15555762854`, SHA `3b897946f79dcb94a339c90b12940b2085688d7ad1a8f9dda9256579bbaa5d6b` | 11/11 GREEN + 11/11 restored; 4/4 detected | Final targeted EB evidence; source `eb0ae581dd6dc2228fa3c6c03cdbb53f39f4a9e0` |

Prior failed whole-workflow checkout/setup attempts remain separate evidence and are not relabelled
as solver failures or mutation results.

The targeted task-evidence run `46779867270` passed 11/11 original GREEN tests and 11/11 restored
REFACTOR tests. All four source mutations built successfully, were restored to their exact original
hashes, and produced real Catch2 assertion failures: discard outer distances, drop a restored
parent edge, ordinary D-35 subtraction, and inverted D-36 radial deletion. The archived evidence
source SHA and CRC are verified (`15555762854`, archive SHA
`3b897946f79dcb94a339c90b12940b2085688d7ad1a8f9dda9256579bbaa5d6b`).

## Independent scope and evidence

The review derived expectations independently from pinned arXiv 2611.34911 v1, Sec. 8.2/8.3,
Lemmas 8.1–8.5 and Algorithm 8 l.8–17, plus the repository contracts. The eight outer cases cover
all four registered Q-03 Mode B settings crossed with `uint64_t` and `double`; each uses endpoint
sources and seeds 0 and 7. The scaled fixture is N=1020 with exact `L_N=10`, so `1020 > 10^3`.

The oracle is an independently implemented binary-heap Dijkstra with wide intermediate sums for
`uint64_t`. Each result is checked for exact distances, `verify_sssp` certification, outer-branch
selection, local branch counters, and documented base-case fallback reasons. This exercises the
complete Alg. 8 outer path through owner construction, NameRoutes, OwnerDistances, radial deletion,
outer states, scales, atoms, Evaluate, and predecessor restoration as reached by `paper_sssp`.

D-35 has both the original path probe and a direct three-leaf F-star contract probe. The star has
certificate-only links of lengths `2^53` and `1`, no state arcs, and an explicit physical star.
The independent Sec. 4.2 upper-bound expectation is finite gap `>= nextafter(2^53,+infinity)`;
ordinary nearest addition returns `2^53`. D-36 has direct strict/equality widened-calendar
deletion checks and a forced outer path of four `2^62` edges for three sources.

## Mutation history

The first scaled-fixture attempt failed before solver execution because N=1040 did not satisfy the
exact integer threshold; it is retained as a fixture eligibility/setup failure, not a solver result.
The later attempts remain separate historical evidence: `e050` detected 2/4, `bbae` detected 3/4,
and the first F-star version `b71` detected 3/4. The corrected certificate-only F-star source
`eb0ae581dd6dc2228fa3c6c03cdbb53f39f4a9e0` detected 4/4. No survivor was reclassified or hidden.

## Limits

This is an independent agent review, not a human review, theorem certification, or all-input proof.
The evidence is finite and does not establish behavior for arbitrary non-dyadic doubles, invalid
inputs, disconnected or zero-edge contraction cases, all random NameRoutes outcomes, performance
scaling, or the paper's asymptotic theorem. The direct D-35/D-36 probes establish their numeric
contracts; they do not replace full arbitrary-input coverage.
