# P8 reproduction claim contract

**English** | [日本語](p8-claims.ja.md) | [简体中文](p8-claims.zh-CN.md)

Status: acceptance contract fixed on 2026-12-02; current scoped assessment and separate experiment status: [P8 results](p8-results.md).
Baseline: `f045ecc2f5283f3a3625acb609fa111d70ddfa12`.
Source specification: arXiv:2611.34911v1 only; the privately cached paper is not redistributed.

The previous six-stage milestone delivered implementation, finite verification and an
experimental report. This contract separates the claims that the next work must assess.
An audit may conclude that a claim is unresolved or unsupported; a completed investigation
does not turn that claim into a successful reproduction.

| ID | Claim | Evidence required | Evidence that does not suffice |
|---|---|---|---|
| C1 | Correspondence to the paper's abstract comparison/addition model | Trace each effective operation, representation, caller and assumption to Sec 2–8; discharge effective deviation and work obligations | Integer/double output agreement alone; an exact-rational prototype alone |
| C2 | Correctness on the documented bounded-integer domain | Independent exact oracle and tree certificates, boundary/regression/property checks, plus invariant and range arguments | CI success, line coverage or a reference-algorithm substitution for a rejected input |
| C3 | Exact correctness for every input in the paper's real-weight model | An abstract operation interface and justified algorithm/invariant correspondence for all permitted operations and inputs | Floating-point tolerance, finite rational examples, or accepted double inputs only |
| C4 | IEEE-754 behavior on an explicitly stated domain | Unchanged-tolerance rational-reference checks, exact acceptance/rejection rules and error/range analysis | Calling rounded results exact real distances or silently excluding failures |
| C5 | Correctness of changed-threshold Mode B | Derive parameter-dependent assumptions, certify every returned result, document altered constants and retry rules | Relabeling Mode B measurements as faithful Mode A execution |
| C6 | Almost-sure termination and expected work | Audit the random-word abstraction, rejection probabilities, independence assumptions and expected/amortized work through the dependency chain | A finite seed sample, a deterministic PRNG sequence, or a retry cap |
| C7 | The implementation has the paper's expected asymptotic bound | Account for all effective preprocessing, data structures, validation, numeric and per-step work under the stated model; resolve any extra factor | Runtime fits, a low operation-count slope, or importing the paper's theorem without checking implementation differences |
| C8 | Observed performance and resource behavior | Preregistered same-VM curves, exact source/binary/run provenance, separate Release/diagnostics, graph/solver seed uncertainty and complete failure accounting | Dedicated-machine claims from hosted VMs, pooled changed-source cohorts, or success-only distributions |
| C9 | Faithful Mode A outer construction was executed end to end | An actual run satisfying the original outer size condition and unchanged constants | Native-size Mode A base cases, direct component calls or Mode B |

## Decision rules

- Verdicts are **supported within a named scope**, **failed** (counterexample or incompatible
  implementation), or **unresolved** (missing argument/evidence). Scope and source are mandatory.
- Native vertex sizes cannot satisfy the original outer threshold. Preserve that condition;
  C9 cannot be established by buying more hosted-runner capacity. Component and Mode B
  evidence remain useful but separate. A mathematical correspondence review is not a run.
- The exact-rational prototype is a testable specialization of a length-operation boundary.
  Its bit complexity is separate from abstract real-register operation counts, and it does
  not represent arbitrary real inputs. Existing integer/double APIs remain available.
- The 92 mapping rows and all deviation candidates must be reconciled against live source.
  Inactive references are not effective gaps. GREEN/VERIFIED counts are not proof percentages.
- Every code repair has an observable specification, honest RED/GREEN/REFACTOR evidence,
  exact-SHA Linux CI and sanitizer gates before integration. Every new rejection is a failure
  for that input and needs an explicit contract; no successful substitute solver is allowed.
- Close the model/correctness review before waiting for new measurements. Close the
  experimental verdict after the separate multiseed cohort and its analysis are accepted.
- A full reproduction claim requires all relevant original-model correctness, termination
  and work obligations to be supported, with no effective core deviation left open. If that
  is not achieved, report the concrete partial result and blockers instead.

Linux execution and actual fits/timings run on GitHub Actions. Frozen original measurements
and archived report bodies remain intact. Publication, privacy-history remediation and
release tagging are separate from acceptance of this contract.
