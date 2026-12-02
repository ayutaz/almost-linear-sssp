# P4-REVIEW-OUTER-B: independent outer Mode B review

## Verdict

**INCONCLUSIVE pending stronger targeted checks and the full CI/sanitizer gates.** The first
corrected-fixture source `e050c943518e176bd63abdf3c72ea97143190336`, task run `46775753756`, passed its
10/10 GREEN and 10/10 restored REFACTOR checks, and all four mutations built, restored the exact
original source hashes, and produced archived evidence. The distance-discard and parent-edge
mutations were detected by Catch2 assertions; the D-35 ordinary-subtraction and D-36 inverted-
deletion mutations survived. Those two survivors are retained as actual mutation results, not
reclassified as passes. No Linux/C++ execution was performed in this Windows worktree: `clang++`
is unavailable and the prescribed offline `uv` environment could not be created because its cached
packages do not include `numpy==2.5.5`. A PASS requires the full `ci` and `sanitizer` workflows on
the final test source. The second targeted source `bbaed7d8594dcfe29b6b77c2cadf2be6561651b3`,
run `46777658894`, also passed 10/10 original and restored tests. Its direct D-36 checks
detected the inverted-deletion mutant, improving the score to 3/4; D-35 still survived.
The original 2/4 and later 3/4 outcomes remain distinct failed mutation attempts.

## Independent contract

The pinned arXiv 2611.34911 v1 source was read directly. The review derives its expectations from
Sec. 8.2 (Lemmas 8.1–8.4) and Sec. 8.3 (Algorithm 8 l.8–17 and Lemma 8.5): after contraction, the
outer branch must execute the MST/owner-cell construction, NameRoutes, the projected graph and
OwnerDistances, radial deletion, outer states and threshold joins, scale/grid construction and
atom substitution, source seeding, Evaluate, and predecessor-tree restoration. A Mode B run must
return an oracle-verified result or throw; a reference search substituted for an unverifiable
construction is not an accepted result.

The review expects exact `uint64_t` distances and uses integral-valued doubles (therefore dyadic
and exact on these fixtures). Every returned result is checked against a heap-Dijkstra oracle
implemented in the new test file, then checked by `verify_sssp` for the source label, every arc
inequality, tight parent edges, parent reachability, and unreachable labels. The tests also check
the outer-branch and local-call counters and require every fallback record to be the documented
local Alg. 4 base-case reason.

## Tests prepared

`tests/differential/paper_experimental/test_independent_outer_review.cpp` contains eight distinct
CTest items, one for each of the four registered Q-03 settings crossed with `uint64_t` and
`double`: `q03-outer-forced-b64`, `q03-both-forced-b64-l4`,
`q03-both-forced-b1024-l31`, and `q03-scaled-L3-L2`. Each item uses a deterministic clustered
graph, both endpoint sources, and solver seeds 0 and 7. The scaled setting uses 24 light
40-vertex clusters plus a 60-vertex tail (N=1020), where the exact integer threshold remains
`L_N=10` and 1020 > 10^3; the other settings use four clusters (N=160).

`tests/property/paper/test_independent_numeric_review.cpp` probes the two post-review numeric
changes independently:

- D-35: a `2^53, 2, 3` path from source 1 must emit `{2^53, 0, 2, 5}` through both the local
  one-state and independently built threshold-SCC hierarchies; a rounded shared-prefix gap that
  emits 4 is a failure.
- D-36: the direct Sec. 8.1 deletion inequality is checked in the widened calendar-key domain,
  including strict and equality cases, and a four-edge path of `2^62` weights must preserve every
  representable physical distance through the forced outer construction for sources 1, 2, and 3.

These are finite observations, not an all-input proof. The independent matrix does not claim
coverage of non-dyadic double rejection, invalid inputs, disconnected/zero-edge contraction, or
performance scaling; those remain separate acceptance areas.

## Mutation plan

`.tdd/ci-task.json` requests four bounded source mutations, each starting from the same original
bytes and followed by restoration and an original-source REFACTOR run:

| Mutation | Independent check |
| --- | --- |
| discard outer distances before restoration | exact distance vector in all outer items |
| drop a restored parent edge | `verify_sssp` tree certificate |
| restore the pre-repair rounded root-distance subtraction for D-35 | exact D-35 emissions |
| invert the D-36 radial-deletion predicate | exact `2^62` distances and tree |

The first task-evidence run detected 2/4 mutations and recorded 2/4 survivors. A detected mutation is
valid only when the built test exits with Catch2 assertion failures; configuration, compile,
timeout, or missing-test failures do not count. The archive
`15552779999` contains the verified CRC/source manifest and extracted mutation logs.

The second archive `15555194394` matches SHA256
`6d04fe9e8d427c29de534318959e78222d3fff1a59d08acc969dd41baf41e67b` and its ZIP CRC/source.
All four mutations built and their original hashes were restored. Distance discard, missing
parent edges and inverted D-36 deletion were detected; D-35 ordinary subtraction survived.
The exact original GREEN/REFACTOR events from both attempts are retained unchanged.

An additional three-leaf F-star property now targets D-35 directly. Its link lengths are
2^53 and 1, and a physical star certifies its H5/H6 certificate-only links. It has no state
arcs: H1/H3/H4 are vacuous, and successive DFS roots must be connected along F. The sibling
gap must bound the exact physical walk 2^53+1; the least representable upper value is
nextafter(2^53,+infinity). The test requires a finite gap at least that large, without
pinning an implementation-derived distance. Ordinary nearest addition returns 2^53 and
violates the upper-bound contract. The two outer leaves are selected by their input mapping
and adjacent ranks, without pinning which one appears first.

The initial F-star version at b71d5df / task 46778607613 passed 11/11 original/restored
checks but still detected only 3/4 mutations. Its backing state arcs allowed charged light
crossings, so it did not isolate the mutated F-distance operation. Its archive 15554494755
matches SHA256 `fc12d21ffeff9e5b3dee4ec6814a9d294b384b2e51e5ec6bd15a95e5dea70d8a` and CRC/source.
All four mutations built and their source hashes were restored. The corrected certificate-only
version keeps the same physical graph and upper-bound assertion; its outcome is pending Actions.

## Required Actions evidence

The task-evidence workflow should run the configured test regex
`independent outer|independent numeric review` against `sssp_differential_tests` and
`sssp_property_tests`, then run GREEN and REFACTOR mutation phases. The full `ci` and
`sanitizer` workflows must also be dispatched against the same final test commit. The
final verdict will be updated only from those exact run IDs and their uploaded logs; no local run
or source inspection alone can establish PASS.

## Counterexamples

No solver counterexample was observed in the 10/10 GREEN matrix. The two surviving mutation
probes are numeric coverage limitations: the existing D-35 hierarchy fixture did not make the
ordinary-subtraction mutant fail, and the end-to-end D-36 path did not make the inverted deletion
mutant fail. Direct D-36 contract checks and a threshold-SCC D-35 fixture have now been added;
their full-gate outcome remains pending.
