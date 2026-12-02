# P8-BOUNDS-AUDIT

Independent-agent static audit of the fixed baseline mapping. This is not human review and does not certify the theorem.

- Baseline: f045ecc2f5283f3a3625acb609fa111d70ddfa12
- Source contract: docs/reports/p8-claims.md; paper: arXiv:2611.34911v1, cited by section/line only
- Scope: 92 mapping rows and D-1–D-36; live module/test references, effective status, finite evidence scope, and work obligations
- Execution: no C++ build/test, CI, benchmark or measurement rerun; the JSON records static checks only

## Verdict

The mapping is internally useful but does not support a full reproduction claim. The principal unresolved work obligations are: the native-size Mode A outer branch is unreachable; D-13 saturation has property evidence but no decision-preservation proof; D-31 uses std::upper_bound in place of the paper window bound; practical LCA/LA storage and repeated validation costs need explicit accounting; and numeric/model deviations remain outside the opaque-real claim.

The audit treats estimate.cpp multi-word H/j support as live code requiring contract and expected-work reconciliation, not as absent implementation. Similarly, D-31 is an effective candidate because outer/scales.cpp contains the binary search, while D-13 is adopted in source but its universal decision-preservation argument remains open.

## Method and decision boundary

For each mapping row, the report records the paper paraphrase, live module/test references, status, path-presence check, finite-evidence scope and remaining cost obligation. A present source path is not proof that every caller uses the symbol or that the paper bound holds. The finite tests listed in the mapping were not rerun and are not promoted to theorem evidence.

The exact-rational boundary, integer/double behavior, arbitrary-real model, almost-sure termination and expected work are separate claims. A finite exact-rational or double sample can validate a bounded specialization only.

## Section-level findings

| Area | Current static finding | Bound/claim consequence |
|---|---|---|
| Sec. 1–2 | Mode A threshold and model/word-operation mappings are live; outer branch is unreachable for native N < 2^64; BlockLayout storage and one-time shift/log costs are not fully costed | C1/C7 and C9 remain scoped; no native Mode A outer run |
| Sec. 3 | Core primitives and O(1) query structures are present; practical sparse/jump tables at paper block size and sorting/caller charges need explicit ledger | Correctness evidence does not discharge the stated asymptotic bound |
| Sec. 4 | normalize/order/evaluate paths and validation are live; D-23/D-25/D-35/D-36 alter representation and range behavior | Integer/double scopes need separate model and work arguments |
| Sec. 5 | Local assembly, support grids, and shared core are live; saturation and Mode B D-8/D-11 are finite/experimental scopes | D-13 decision preservation and changed-threshold bounds remain unresolved at theorem level |
| Sec. 6 | NameRoutes/Estimate and multi-word H/j code are live; Mode B t is fixed at the outer entry and retry/expectation changes are recorded | C6 needs random-word, propagation and expected-work audit |
| Sec. 7 | calendars/OwnerDistances and UInt128 reconstruction are live; repeated validation and auxiliary work are not a proof of the paper cost | C1/C7 require explicit accounting of checks and wide-key operations |
| Sec. 8 | outer states/scales/contraction/restoration are live; unaligned Sec.8.2 end-to-end scope remains limited and D-31 changes lookup complexity | C5/C7 remain conditional on branch, numeric and bound audits |

## Limited repair/test specifications

1. D-31 / Sec.8.2 l.2100–2104, Q-67. Keep classification equality as the correctness target, but add an independent implementation of the paper window search and compare class IDs on boundary-heavy grids. Record comparisons and table length for each case. If the paper procedure cannot be implemented under the current table representation, retain D-31 as an explicit complexity blocker; do not relabel binary search as O(1 + log log(b+4)).
2. D-13 / Sec.5.2 l.1020–1055, Sec.5.4 l.1206–1243, Sec.8.2 l.2080–2104, Q-38. Use a bounded exact-integer reference around every saturation/class boundary and compare support membership, SCCs and merge plans. This can establish finite boundary behavior only. A decision-preservation proof for all supported inputs is still required.
3. Preprocessing/sorting and queries / Sec.3.1 l.336, Sec.3.4 Lemma 3.9 l.570, Sec.4.2 l.758, Sec.5.4 l.1199. Add operation counters for sorting, table construction, validation, LCA/LA preprocessing and reconstruction. Compare them with the paper charged terms; do not infer the asymptotic bound from wall-clock fits.
4. Numeric reconstruction / Sec.4.2 l.731–780, Sec.7.4 l.1843–1944, Sec.8.3 l.2145. Keep independent integer and rational/double references, and record UInt128 promotion, outward rounding, restoration and rejection paths separately. Unsupported inputs remain failures, never successful fallback substitutions.

## Inspected live call and cost anchors

The JSON field `referenced_paths_present` is only a static prerequisite: it checks that named files exist. It does not establish caller reachability, symbol use, comparison counts, or the paper bound. The following priority inspections were checked at the named source anchors; all other rows remain static mapping reconciliation.

- **D31** — src/paper/outer/scales.cpp:454, build_outer_scales; src/paper/outer/scales_numeric.cpp; paper Sec 8.2 l.2100–2104; Q-67. The live lookup uses std::upper_bound over the extended piece table. Classification is source-reachable; the paper window bound O(1+log log(b+4)) is not established for this replacement. Finite test specification: Reference window search and upper_bound on identical piece tables; assert class equality and record comparisons for b/classes including boundary ties. Theory/cost gap: Need a proof or explicit cost bound for the replacement; finite equality does not discharge the asymptotic obligation. Status: **open complexity audit**.
- **D13** — src/paper/local/saturating.hpp; src/paper/local/assembly_core.hpp:80-100; src/paper/local/assemble.cpp; paper Sec 5.2 l.1020–1055; Sec 5.4 l.1206–1243; Sec 8.2 l.2080–2104; Q-38. Saturating arithmetic is live in local assembly/support paths. Existing SCC/property evidence checks selected cases only; universal decision preservation at saturation boundaries is unproved. Finite test specification: Exact-integer reference around each saturation/class boundary, including support/SCC/merge comparisons and a no-saturation control. Theory/cost gap: Need a decision-preservation lemma or a bounded-domain theorem; saturation may alter comparisons outside checked domains. Status: **open correctness/theory audit**.
- **Q88** — src/experimental/paper_experimental/sssp.cpp:51, name_routes_params(1); paper Q-88 and explicit D-9 rejection; Sec 6.2 l.1491. The experimental entry point explicitly fixes the accepted D-9 parameter route. This is an API/propagation contract and not evidence of an active wrong-H implementation. Finite test specification: Assert Mode B parameter propagation and rejection/default behavior at h_log2=1 and a multiword setting. Theory/cost gap: Q-88 remains a parameter-scope/expected-work agreement item; do not classify it as a live wrong-H path. Status: **resolved route, scope caveat**.
- **Sec3-costs** — src/paper/model/word_ops.hpp:BlockLayout; src/paper/primitives/forest_queries.hpp; src/experimental/paper_experimental/local_assembly.cpp:84 std::sort; paper Sec 2 l.301–306; Sec 3.1 l.336; Sec 3.4 Lemma 3.9 l.570; Sec 5.4 l.1199. BlockLayout is a live one-scan structure with about 8 bytes*k storage per structure; the forest query tables are live and at practical B=2 require sparse/jump storage that can scale as O(k log k); the local caller at local_assembly.cpp:84 performs std::sort with O(J log J) comparison cost. The mapping does not provide an end-to-end ledger. Finite test specification: Instrument member scans, sparse/jump storage, sort comparisons, LCA/LA queries, and reconstruction counts separately by N and hierarchy level. Theory/cost gap: Need formulas tying storage/preprocessing and per-query work to paper parameters; finite counters are evidence only. Status: **open cost ledger**.
- **validation-reconstruction** — src/paper/hierarchy/normalize.cpp:101-167; src/paper/hierarchy/ordered_hierarchy.cpp:742-758; src/paper/outer/contract_restore.cpp/.hpp; paper Sec 4.1–4.2 l.674–780; Sec 8.3 l.2145. normalize.cpp:101-167 performs O(log c0) binary-expansion additions per node and one H5 comparison/link check; ordered_hierarchy.cpp:742-758 repeats hierarchy checks; contract_restore is an O(N+M)-shaped restoration path. Total cost and effects on stated bounds are not proved here. Finite test specification: Count validation comparisons, c0 additions, restoration tree/edge operations, and rejected-input paths independently. Theory/cost gap: Need a cost composition and compatibility argument for extra validation and restoration under the claimed model. Status: **open cost/model audit**.
- **ModeA-outer** — src/paper/sssp.hpp:18-26; outer::outer_construction caller; paper Sec 2 l.286–290; Algorithm 8 l.4–17. For native 64-bit N, outer_nontrivial is unreachable because N > L_N^64 cannot hold. The outer branch is source-present but not native Mode A exercised. Finite test specification: Use Mode B or direct bounded outer entry to test construction; separately record native Mode A branch selection at threshold limits. Theory/cost gap: Faithful native Mode A outer reproduction remains unavailable below the paper threshold; direct finite construction is not proof of the theorem. Status: **scope blocker**.

## Row-level audit

| ID | Paper item | Mode/status | Static path prerequisite (not caller proof) | Finite scope | Remaining cost/gap |
|---|---|---|---|---|---|
| M01 | Sec 1, Theorem 1 (l.91, proof l.2160) | A / VERIFIED (base branch only) | all-referenced-paths-present | finite differential/property scope; no theorem or asymptotic proof | retain mapping limitation/deviation; no promotion from finite evidence |
| M02 | Sec 2, l.284: L_k and τ(k) | A / GREEN | all-referenced-paths-present | finite unit/property scope; broader correctness/work open | theory obligation remains separate |
| M03 | Sec 2, l.286–290: size assumptions | A, B / GREEN | all-referenced-paths-present | finite unit/property scope; broader correctness/work open | retain mapping limitation/deviation; no promotion from finite evidence |
| M04 | Sec 2, l.292–300: real computation model | A, B / GREEN | all-referenced-paths-present | finite unit/property scope; broader correctness/work open | retain mapping limitation/deviation; no promotion from finite evidence |
| M05 | Sec 2, l.301–306: integer word operations | A, B / GREEN | all-referenced-paths-present | finite unit/property scope; broader correctness/work open | retain mapping limitation/deviation; no promotion from finite evidence |
| M06 | Sec 2, l.307–310: randomness | A, B / GREEN | all-referenced-paths-present | finite unit/property scope; broader correctness/work open | retain mapping limitation/deviation; no promotion from finite evidence |
| M07 | Sec 3.1, Lemma 3.1 (l.336) | A, B / GREEN | all-referenced-paths-present | finite unit/property scope; broader correctness/work open | theory obligation remains separate |
| M08 | Sec 3.1, Lemma 3.2 (l.351) | A, B / GREEN | all-referenced-paths-present | finite unit/property scope; broader correctness/work open | theory obligation remains separate |
| M09 | Sec 3.2, Lemma 3.3 (l.409) | A, B / GREEN | all-referenced-paths-present | finite unit/property scope; broader correctness/work open | retain mapping limitation/deviation; no promotion from finite evidence |
| M10 | Sec 3.2, Algorithm 1 (l.376) + Lemma 3.4 (l.437) | A, B / GREEN | all-referenced-paths-present | finite unit/property scope; broader correctness/work open | theory obligation remains separate |
| M11 | Sec 3.2, Lemma 3.5 (l.457) | A, B / VERIFIED | all-referenced-paths-present | finite differential/property scope; no theorem or asymptotic proof | theory obligation remains separate |
| M12 | (Supplement, 01-A12; not in the paper) spanning forest of a disconnected input | A (supplement) / VERIFIED | all-referenced-paths-present | finite differential/property scope; no theorem or asymptotic proof | theory obligation remains separate |
| M13 | Sec 3.3 / use of Lemma 3.5: ordered merge events | A, B / GREEN | all-referenced-paths-present | finite unit/property scope; broader correctness/work open | theory obligation remains separate |
| M14 | Alg 4 l.4, Alg 5 l.4, Alg 8 l.5: lightest edge per vertex pair | A, B / GREEN | all-referenced-paths-present | finite unit/property scope; broader correctness/work open | retain mapping limitation/deviation; no promotion from finite evidence |
| M15 | Sec 3.3, Lemma 3.6 (l.481) | A, B / VERIFIED | all-referenced-paths-present | finite differential/property scope; no theorem or asymptotic proof | theory obligation remains separate |
| M16 | Sec 3.4, Lemma 3.7 (l.521) | A, B / VERIFIED | all-referenced-paths-present | finite differential/property scope; no theorem or asymptotic proof | retain mapping limitation/deviation; no promotion from finite evidence |
| M17 | Sec 3.4, Lemma 3.8 (l.550) | A, B / VERIFIED | all-referenced-paths-present | finite differential/property scope; no theorem or asymptotic proof | retain mapping limitation/deviation; no promotion from finite evidence |
| M18 | Sec 3.4, Lemma 3.9 (l.570) | A, B / VERIFIED | all-referenced-paths-present | finite differential/property scope; no theorem or asymptotic proof | retain mapping limitation/deviation; no promotion from finite evidence |
| M19 | Sec 3.5, Lemma 3.10 (l.592) | A, B / VERIFIED | all-referenced-paths-present | finite differential/property scope; no theorem or asymptotic proof | retain mapping limitation/deviation; no promotion from finite evidence |
| M20 | Sec 3.5, Lemma 3.11 (l.625) | A, B / VERIFIED | all-referenced-paths-present | finite differential/property scope; no theorem or asymptotic proof | retain mapping limitation/deviation; no promotion from finite evidence |
| M21 | (Test support, not in the paper) reference split–findmin | A (test support) / GREEN | all-referenced-paths-present | finite unit/property scope; broader correctness/work open | retain mapping limitation/deviation; no promotion from finite evidence |
| M22 | Sec 4, Definition 4.1 (l.646) | A, B / GREEN | all-referenced-paths-present | finite unit/property scope; broader correctness/work open | theory obligation remains separate |
| M23 | Sec 4, Definition 4.2 (l.659) | A, B / GREEN (validation) | all-referenced-paths-present | finite unit/property scope; broader correctness/work open | theory obligation remains separate |
| M24 | (Supplement) Reference hierarchy: SCCs per threshold (02 §2.11) | A (test support) / GREEN | all-referenced-paths-present | finite unit/property scope; broader correctness/work open | theory obligation remains separate |
| M25 | Sec 4.1, Lemma 4.3 (l.674, l.690) | A, B / GREEN | all-referenced-paths-present | finite unit/property scope; broader correctness/work open | retain mapping limitation/deviation; no promotion from finite evidence |
| M26 | Sec 4.2, Lemma 4.4 (l.731) | A, B / GREEN | all-referenced-paths-present | finite unit/property scope; broader correctness/work open | retain mapping limitation/deviation; no promotion from finite evidence |
| M27 | Sec 4.2, Lemma 4.5 (l.758) | A, B / GREEN | all-referenced-paths-present | finite unit/property scope; broader correctness/work open | retain mapping limitation/deviation; no promotion from finite evidence |
| M28 | Sec 4.3 (l.781–832): slots, deadlines, runs, supplemental offers | A, B / GREEN (origin and double-gap repairs verified in recorded tests; broader numeric/model caveats remain) | all-referenced-paths-present | finite differential/property scope; no theorem or asymptotic proof | retain mapping limitation/deviation; no promotion from finite evidence |
| M29 | Sec 4.3, Algorithm 2 (l.834) Scan | A, B / GREEN (origin and double-gap repairs verified in recorded tests; broader numeric/model caveats remain) | all-referenced-paths-present | finite differential/property scope; no theorem or asymptotic proof | retain mapping limitation/deviation; no promotion from finite evidence |
| M30 | Sec 4.3, Algorithm 3 (l.866) Evaluate | A, B / GREEN (origin and double-gap repairs verified in recorded tests; broader numeric/model caveats remain) | all-referenced-paths-present | finite differential/property scope; no theorem or asymptotic proof | retain mapping limitation/deviation; no promotion from finite evidence |
| M31 | Sec 4.3, Lemma 4.6 (l.885) | A, B / GREEN (former double gap error repaired by D-35 / 46f8f18; full a9560bd gates passed) | all-referenced-paths-present | finite unit/property scope; broader correctness/work open | retain mapping limitation/deviation; no promotion from finite evidence |
| M32 | Sec 4.3, Lemma 4.7 (l.922) | A, B / GREEN | all-referenced-paths-present | finite unit/property scope; broader correctness/work open | retain mapping limitation/deviation; no promotion from finite evidence |
| M33 | Sec 5.1 (l.960), Definition 5.1 (l.975) | A, B (outer uses b = L^64, Sec 7.1) / VERIFIED | all-referenced-paths-present | finite differential/property scope; no theorem or asymptotic proof | retain mapping limitation/deviation; no promotion from finite evidence |
| M34 | Sec 5.1, Lemma 5.2 (l.993) | A, B / VERIFIED | all-referenced-paths-present | finite differential/property scope; no theorem or asymptotic proof | retain mapping limitation/deviation; no promotion from finite evidence |
| M35 | Sec 5.1, Lemma 5.3 (l.1011) | A, B / VERIFIED | all-referenced-paths-present | finite differential/property scope; no theorem or asymptotic proof | retain mapping limitation/deviation; no promotion from finite evidence |
| M36 | Sec 5.2 (l.1020–1055) edge classification, shells, windows | A, B (outer uses coordinate J and K = 16, Sec 8.1) / GREEN | all-referenced-paths-present | finite unit/property scope; broader correctness/work open | retain mapping limitation/deviation; no promotion from finite evidence |
| M37 | Sec 5.2, Definition 5.4 (l.1056) | A, B / VERIFIED | all-referenced-paths-present | finite differential/property scope; no theorem or asymptotic proof | retain mapping limitation/deviation; no promotion from finite evidence |
| M38 | Sec 5.2, Lemma 5.5 (l.1061) | A, B / VERIFIED | all-referenced-paths-present | finite differential/property scope; no theorem or asymptotic proof | retain mapping limitation/deviation; no promotion from finite evidence |
| M39 | Sec 5.2, Lemma 5.6 (l.1074) | A, B / VERIFIED | all-referenced-paths-present | finite differential/property scope; no theorem or asymptotic proof | retain mapping limitation/deviation; no promotion from finite evidence |
| M40 | Sec 5.2, Lemma 5.7 (l.1084) | A, B / VERIFIED | all-referenced-paths-present | finite differential/property scope; no theorem or asymptotic proof | retain mapping limitation/deviation; no promotion from finite evidence |
| M41 | Sec 5.3 (l.1109), Lemma 5.8 (l.1131) | A, B / VERIFIED | all-referenced-paths-present | finite differential/property scope; no theorem or asymptotic proof | retain mapping limitation/deviation; no promotion from finite evidence |
| M42 | Sec 5.3, Lemma 5.9 (l.1152) | A, B / VERIFIED | all-referenced-paths-present | finite differential/property scope; no theorem or asymptotic proof | retain mapping limitation/deviation; no promotion from finite evidence |
| M43 | Sec 5.4 (l.1182–1243) assembly | A, B / VERIFIED | all-referenced-paths-present | scoped interpretation required; finite evidence is not proof | retain mapping limitation/deviation; no promotion from finite evidence |
| M44 | Lemma 5.10 proof, post-processing (l.1279–1293) | A, B / VERIFIED | all-referenced-paths-present | finite differential/property scope; no theorem or asymptotic proof | theory obligation remains separate |
| M45 | Sec 5.4 l.1206–1243; Lemma 5.10 proof l.1265–1300 (shared core) | A (the shared core with the paper's rule); B when another rule is passed / VERIFIED | all-referenced-paths-present | finite differential/property scope; no theorem or asymptotic proof | retain mapping limitation/deviation; no promotion from finite evidence |
| M46 | Sec 5.4, Algorithm 4 l.2–5 (l.1244, Sec 2 l.286–290) base case | A, B / GREEN | all-referenced-paths-present | finite unit/property scope; broader correctness/work open | theory obligation remains separate |
| M47 | Sec 5.4, Algorithm 4 l.2 and l.6–12 + Lemma 5.10 (l.1265) | A, B / VERIFIED | all-referenced-paths-present | finite differential/property scope; no theorem or asymptotic proof | retain mapping limitation/deviation; no promotion from finite evidence |
| M48 | Sec 5.4 l.1206–1221, Mode B (D-8) | B / VERIFIED | all-referenced-paths-present | finite differential/property scope; no theorem or asymptotic proof | retain mapping limitation/deviation; no promotion from finite evidence |
| M49 | Sec 5.4, Mode B (D-11): exact-height assembly | B / VERIFIED | all-referenced-paths-present | finite differential/property scope; no theorem or asymptotic proof | retain mapping limitation/deviation; no promotion from finite evidence |
| M50 | Alg 4 l.2–12, Mode B entry point | B / GREEN | all-referenced-paths-present | finite unit/property scope; broader correctness/work open | retain mapping limitation/deviation; no promotion from finite evidence |
| M51 | Sec 5.5, Definition 5.11 (l.1303) | A, B / GREEN | all-referenced-paths-present | finite unit/property scope; broader correctness/work open | theory obligation remains separate |
| M52 | Sec 5.5, Definition 5.12 (l.1308) | A, B / GREEN | all-referenced-paths-present | finite unit/property scope; broader correctness/work open | retain mapping limitation/deviation; no promotion from finite evidence |
| M53 | Sec 5.5, Lemma 5.13 (l.1320) | A, B / VERIFIED | all-referenced-paths-present | finite differential/property scope; no theorem or asymptotic proof | retain mapping limitation/deviation; no promotion from finite evidence |
| M54 | Sec 5.5, Lemma 5.14 (l.1342) | A, B / VERIFIED | all-referenced-paths-present | finite differential/property scope; no theorem or asymptotic proof | retain mapping limitation/deviation; no promotion from finite evidence |
| M55 | Sec 5.5, Lemma 5.15 (l.1355) | A, B / VERIFIED | all-referenced-paths-present | finite differential/property scope; no theorem or asymptotic proof | retain mapping limitation/deviation; no promotion from finite evidence |
| M56 | Sec 6, Definition 6.1 (l.1368) | A, B / VERIFIED | all-referenced-paths-present | finite differential/property scope; no theorem or asymptotic proof | theory obligation remains separate |
| M57 | Sec 6.1 (l.1382–1392) preprocessing and median narrowing | A, B / GREEN | all-referenced-paths-present | finite unit/property scope; broader correctness/work open | theory obligation remains separate |
| M58 | Sec 6.1, Algorithm 5 (l.1394) NameRoutes | A, B / VERIFIED | all-referenced-paths-present | scoped interpretation required; finite evidence is not proof | retain mapping limitation/deviation; no promotion from finite evidence |
| M59 | Sec 6.1 Algorithm 5, Sec 6.2 l.1491, Lemma 6.8: Mode B entry point | B / VERIFIED | all-referenced-paths-present | finite differential/property scope; no theorem or asymptotic proof | retain mapping limitation/deviation; no promotion from finite evidence |
| M60 | Sec 6.1, Lemma 6.2 (l.1424) | A / GREEN | all-referenced-paths-present | finite unit/property scope; broader correctness/work open | theory obligation remains separate |
| M61 | Sec 6.1, Lemma 6.3 (l.1439) | A / GREEN | all-referenced-paths-present | finite unit/property scope; broader correctness/work open | retain mapping limitation/deviation; no promotion from finite evidence |
| M62 | Sec 6.2, Algorithm 6 (l.1454) Estimate | A, B / VERIFIED | all-referenced-paths-present | scoped interpretation required; finite evidence is not proof | retain mapping limitation/deviation; no promotion from finite evidence |
| M63 | Sec 6.2, Lemma 6.4 (l.1509) | A, B / VERIFIED | all-referenced-paths-present | finite differential/property scope; no theorem or asymptotic proof | theory obligation remains separate |
| M64 | Sec 6.2, Lemma 6.5 (l.1530) | A, B / GREEN | all-referenced-paths-present | finite unit/property scope; broader correctness/work open | theory obligation remains separate |
| M65 | Sec 6.2, Lemma 6.6 (l.1542) | A, B / VERIFIED | all-referenced-paths-present | finite differential/property scope; no theorem or asymptotic proof | theory obligation remains separate |
| M66 | Sec 6.2, Lemma 6.7 (l.1560) | A, B / VERIFIED | all-referenced-paths-present | finite differential/property scope; no theorem or asymptotic proof | retain mapping limitation/deviation; no promotion from finite evidence |
| M67 | Sec 6.3, Lemma 6.8 (l.1605) | A, B / GREEN | all-referenced-paths-present | finite unit/property scope; broader correctness/work open | retain mapping limitation/deviation; no promotion from finite evidence |
| M68 | Sec 7.1 (l.1642–1652) edge classification | A, B / VERIFIED | all-referenced-paths-present | finite differential/property scope; no theorem or asymptotic proof | retain mapping limitation/deviation; no promotion from finite evidence |
| M69 | Sec 7.1, Lemma 7.1 (l.1653) | A, B / VERIFIED | all-referenced-paths-present | finite differential/property scope; no theorem or asymptotic proof | retain mapping limitation/deviation; no promotion from finite evidence |
| M70 | Sec 7.2 (l.1662–1667), Lemma 7.2 (l.1668) | A, B / VERIFIED | all-referenced-paths-present | finite differential/property scope; no theorem or asymptotic proof | retain mapping limitation/deviation; no promotion from finite evidence |
| M71 | Sec 7.3 (l.1692–1710) pieces, grids, calendars, atoms | A, B / VERIFIED | all-referenced-paths-present | scoped interpretation required; finite evidence is not proof | retain mapping limitation/deviation; no promotion from finite evidence |
| M72 | Sec 7.3, Lemma 7.3 (l.1711) | A, B / VERIFIED | all-referenced-paths-present | finite differential/property scope; no theorem or asymptotic proof | retain mapping limitation/deviation; no promotion from finite evidence |
| M73 | Sec 7.3, Lemma 7.4 (l.1736) | A, B / VERIFIED | all-referenced-paths-present | finite differential/property scope; no theorem or asymptotic proof | theory obligation remains separate |
| M74 | Sec 7.3, Lemma 7.5 (l.1751) | A, B / VERIFIED | all-referenced-paths-present | finite differential/property scope; no theorem or asymptotic proof | theory obligation remains separate |
| M75 | Sec 7.3, Lemma 7.6 (l.1762) | A, B / VERIFIED | all-referenced-paths-present | finite differential/property scope; no theorem or asymptotic proof | retain mapping limitation/deviation; no promotion from finite evidence |
| M76 | Sec 7.4 (l.1780–1841) families, runs, atom visits | A, B / VERIFIED | all-referenced-paths-present | finite differential/property scope; no theorem or asymptotic proof | retain mapping limitation/deviation; no promotion from finite evidence |
| M77 | Sec 7.4, Algorithm 7 (l.1843) OwnerDistances | A, B / VERIFIED | all-referenced-paths-present | finite differential/property scope; no theorem or asymptotic proof | retain mapping limitation/deviation; no promotion from finite evidence |
| M78 | Sec 7.4, Lemma 7.7 (l.1871) | A, B / VERIFIED | all-referenced-paths-present | finite differential/property scope; no theorem or asymptotic proof | retain mapping limitation/deviation; no promotion from finite evidence |
| M79 | Sec 7.4, Lemma 7.8 (l.1919) | A, B / VERIFIED | all-referenced-paths-present | finite differential/property scope; no theorem or asymptotic proof | theory obligation remains separate |
| M80 | Sec 7.4, Lemma 7.9 (l.1944) | A, B / VERIFIED | all-referenced-paths-present | finite differential/property scope; no theorem or asymptotic proof | retain mapping limitation/deviation; no promotion from finite evidence |
| M81 | Sec 8.1 (l.1966–2001) outer state graph | A, B / VERIFIED | all-referenced-paths-present | finite differential/property scope; no theorem or asymptotic proof | retain mapping limitation/deviation; no promotion from finite evidence |
| M82 | Sec 8.1, Lemma 8.1 (l.2002) | A, B / VERIFIED | all-referenced-paths-present | finite differential/property scope; no theorem or asymptotic proof | theory obligation remains separate |
| M83 | Sec 8.1, Lemma 8.2 (l.2027) | A, B / VERIFIED | all-referenced-paths-present | finite differential/property scope; no theorem or asymptotic proof | retain mapping limitation/deviation; no promotion from finite evidence |
| M84 | Sec 8.1, Lemma 8.3 (l.2053) | A, B / VERIFIED | all-referenced-paths-present | finite differential/property scope; no theorem or asymptotic proof | theory obligation remains separate |
| M85 | Sec 8.2 (l.2076–2104) numerical scales and atom substitution | A / GREEN (on unaligned inputs the distances are not checked end to end, Q-79) | all-referenced-paths-present | finite unit/property scope; broader correctness/work open | retain mapping limitation/deviation; no promotion from finite evidence |
| M86 | Sec 8.2, Lemma 8.4 (l.2105) | A / GREEN (on unaligned inputs the distances are not checked end to end, Q-79) | all-referenced-paths-present | finite unit/property scope; broader correctness/work open | retain mapping limitation/deviation; no promotion from finite evidence |
| M87 | Sec 8.3, Algorithm 8 l.2 contraction of zero-length edges | A, B / GREEN | all-referenced-paths-present | finite unit/property scope; broader correctness/work open | theory obligation remains separate |
| M88 | Sec 8.3, Lemma 8.5 (l.2145) | A, B / GREEN | all-referenced-paths-present | finite unit/property scope; broader correctness/work open | retain mapping limitation/deviation; no promotion from finite evidence |
| M89 | Sec 8.3, Algorithm 8 l.4–7 base case (Sec 2 l.286–288, Lemma 3.2) | A / VERIFIED | all-referenced-paths-present | finite differential/property scope; no theorem or asymptotic proof | theory obligation remains separate |
| M90 | Sec 8.3, Algorithm 8 l.4–7 base case, binary-heap variant | A (D-1) / DEVIATES | all-referenced-paths-present | effective deviation; faithful-paper claim excluded | retain mapping limitation/deviation; no promotion from finite evidence |
| M91 | Sec 8.3, Algorithm 8 l.8–17 outer construction | A by direct call only (from `paper_sssp` it is not reached for N < 2^64, Q-04); B forced through `PaperParams` / GREEN (calendar/wide-key repairs and finite Mode B/SC-14 checks passed; wider real-weight/model and independent-review scope remains) | all-referenced-paths-present | finite unit/property scope; broader correctness/work open | retain mapping limitation/deviation; no promotion from finite evidence |
| M92 | Sec 8.3, Algorithm 8 l.2–7 (l.2167) ShortestPaths entry point | A / VERIFIED (base branch only) | all-referenced-paths-present | finite differential/property scope; no theorem or asymptotic proof | retain mapping limitation/deviation; no promotion from finite evidence |

## Deviation ledger audit

| ID | Effective status | Static path prerequisite (not caller proof) | Scope consequence |
|---|---|---|---|
| D-1 | Adopted (ADR 0008) | symbol-level-review-needed | finite behavior and source accounting; no automatic theorem proof |
| D-2 | Candidate (ADR required) | symbol-level-review-needed | not adopted; cannot discharge paper claim |
| D-3 | Candidate (provisional; removed once replaced by the full implementation) | symbol-level-review-needed | not adopted; cannot discharge paper claim |
| D-4 | Candidate (not used: `child_order` builds the O(1) table) | symbol-level-review-needed | not adopted; cannot discharge paper claim |
| D-5 | Candidate (provisional; not used by `forest_queries` or `child_order`, which implement Lemma 3.7–3.9) | symbol-level-review-needed | not adopted; cannot discharge paper claim |
| D-6 | Candidate (not used: `FibHeap` implements Lemma 3.3) | symbol-level-review-needed | not adopted; cannot discharge paper claim |
| D-7 | Mode B | all-referenced-paths-present | experimental/test scope only |
| D-8 | Mode B (Q-03 decided; implemented in P5-EXP-LOCAL) | symbol-level-review-needed | experimental/test scope only |
| D-9 | Mode B | symbol-level-review-needed | experimental/test scope only |
| D-10 | Mode B (agreement required) | symbol-level-review-needed | experimental/test scope only |
| D-11 | Mode B (selectable variant and test reference) | symbol-level-review-needed | experimental/test scope only |
| D-12 | Candidate | symbol-level-review-needed | not adopted; cannot discharge paper claim |
| D-13 | Adopted (lead, 2026-11-27, Q-38: saturating arithmetic; in effect through `src/paper/local/saturating.hpp` in Sec 5.2 and in `src/paper/local/assemble.cpp` in Sec 5.4, where a saturated support end merges with every later support; the evidence is the threshold-SCC property test, not a proof) | all-referenced-paths-present | finite behavior and source accounting; no automatic theorem proof |
| D-14 | Test-only | symbol-level-review-needed | experimental/test scope only |
| D-15 | Adopted scalar representation; double corrected by D-35 / 46f8f18 | symbol-level-review-needed | finite behavior and source accounting; no automatic theorem proof |
| D-16 | Test-only | symbol-level-review-needed | experimental/test scope only |
| D-17 | Mode B | symbol-level-review-needed | experimental/test scope only |
| D-18 | Resolved in P3-WORD-OPS (ab6a8ec) | symbol-level-review-needed | finite behavior and source accounting; no automatic theorem proof |
| D-19 | Candidate | symbol-level-review-needed | not adopted; cannot discharge paper claim |
| D-20 | Adopted; integer range restriction superseded in d328081 | symbol-level-review-needed | finite behavior and source accounting; no automatic theorem proof |
| D-21 | Adopted (lead, 2026-11-27) | symbol-level-review-needed | finite behavior and source accounting; no automatic theorem proof |
| D-22 | Adopted (lead, 2026-11-27) | symbol-level-review-needed | finite behavior and source accounting; no automatic theorem proof |
| D-23 | Candidate | all-referenced-paths-present | not adopted; cannot discharge paper claim |
| D-24 | Candidate | symbol-level-review-needed | not adopted; cannot discharge paper claim |
| D-25 | Candidate | symbol-level-review-needed | not adopted; cannot discharge paper claim |
| D-26 | Candidate | all-referenced-paths-present | not adopted; cannot discharge paper claim |
| D-27 | Precision superseded by adopted D-35 | symbol-level-review-needed | finite behavior and source accounting; no automatic theorem proof |
| D-28 | Candidate | symbol-level-review-needed | not adopted; cannot discharge paper claim |
| D-29 | Candidate | all-referenced-paths-present | not adopted; cannot discharge paper claim |
| D-30 | Adopted (lead, 2026-11-27; P4-REVIEW-local: PASS as documented) | symbol-level-review-needed | finite behavior and source accounting; no automatic theorem proof |
| D-31 | Candidate | all-referenced-paths-present | not adopted; cannot discharge paper claim |
| D-32 | Adopted (lead, 2026-11-30) | symbol-level-review-needed | finite behavior and source accounting; no automatic theorem proof |
| D-33 | Adopted (lead, 2026-11-30) | symbol-level-review-needed | finite behavior and source accounting; no automatic theorem proof |
| D-34 | Adopted (lead, 2026-11-30) | symbol-level-review-needed | finite behavior and source accounting; no automatic theorem proof |
| D-35 | Adopted; a9560bd ci/sanitizer and 600 exact-reference runs passed | all-referenced-paths-present | finite behavior and source accounting; no automatic theorem proof |
| D-36 | Adopted; d328081 targeted 55-item phases and full ci/sanitizer passed; integrated 747e769 | all-referenced-paths-present | finite behavior and source accounting; no automatic theorem proof |

The machine-readable row details, including all module/test references, source-path flags, and priority inspections, are in `results/summary/p8/mapping-audit.json`. This is a scoped independent-agent review; it is not human peer review, theorem certification, or a performance certification. No C++ build/test, CI, benchmark, or measurement rerun was performed.
