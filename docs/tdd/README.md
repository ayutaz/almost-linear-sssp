# TDD evidence format

Every feature or bug fix has one evidence file `docs/tdd/tasks/<TASK-ID>.json`
(one file per task so that parallel work never conflicts). `docs/TDD_LOG.md` is
generated from these files by `uv run python scripts/tdd.py log`.

```json
{
  "id": "P2-DIJKSTRA-BINARY",
  "spec": "what behaviour is being specified",
  "paper_ref": "Sec 3.2, Lemma 3.5 (or null for non-paper work)",
  "files": {"impl": ["src/baseline/dijkstra_binary.cpp"], "tests": ["tests/unit/baseline/test_dijkstra.cpp"]},
  "phase": "RED | GREEN | REFACTOR | DONE",
  "events": [
    {"phase": "RED", "tests": ["test case name"], "command": "ctest --preset debug -R ...",
     "exit_code": 8, "reason": "why it failed (must be the intended reason)",
     "timestamp": "2026-11-27T10:30:00+09:00", "output_tail": "last ~20 lines"},
    {"phase": "GREEN", "tests": ["..."], "command": "...", "exit_code": 0, "timestamp": "...", "output_tail": "..."},
    {"phase": "REFACTOR", "command": "ctest --preset debug", "exit_code": 0, "timestamp": "...", "output_tail": "..."}
  ],
  "commit": null
}
```

Rules:
- A RED event must have a non-zero exit code caused by the missing/incorrect behaviour,
  not by an unrelated broken build environment.
- A GREEN/REFACTOR event must have exit code 0.
- Several RED→GREEN cycles may be appended to the same task.
- Never edit a test's expected value to match the implementation's output.

## Task evidence from GitHub Actions

`scripts/ci/task_evidence.py` reads `.tdd/ci-task.json`: `task_id`, `phases` (RED alone,
GREEN alone, REFACTOR alone, or GREEN then REFACTOR), `test_regex`, `targets`, optional
`preset` (ci or ci-release), and `reason` (required for RED). Start the task before pushing.
The `task evidence` workflow runs on `wip/task-evidence-*` and uploads the generated task
JSON, exact source SHA and actual test logs. Configure/build/discovery failures do not
create a RED event. A RED workflow success means the intended test failed; inspect its
failure reason before importing the artifact unchanged. It is not a successful product gate.
The full `ci` and `sanitizer` workflows remain required before integrating algorithm changes.

`uv run python scripts/tdd.py redact-task ID` removes machine paths from recorded text
without changing event count, phases, exit codes or timestamps. Changed field names are
audited in `redactions`; repeating the command is a no-op. This is for publication hygiene,
not for changing a test result. Raw local logs remain untouched and are not committed.

## Test-only tasks

A task that only adds verification tests for behaviour that already exists (a differential
test of finished baselines, an integration test composing components that were each developed
test-first) cannot honestly produce a RED event. Never manufacture one (for example by
breaking the implementation or the test on purpose). Record the task as test-only instead:

```json
{
  "id": "P2-DIFF-BASELINES",
  "kind": "test-only",
  "test_only_reason": "why no RED is possible: which existing behaviour is verified and why it is not new",
  "spec": "...",
  "paper_ref": null,
  "files": {"impl": [], "tests": ["tests/differential/test_baselines_differential.cpp"],
            "covers": ["src/baseline/dijkstra_binary.cpp"]},
  "phase": "GREEN | REFACTOR | DONE",
  "events": [
    {"phase": "GREEN", "tests": ["..."], "command": "...", "exit_code": 0, "timestamp": "...", "output_tail": "..."}
  ],
  "commit": null
}
```

Create one with
`uv run python scripts/tdd.py start <ID> --spec "..." --test <glob> [--covers <glob>] --test-only "<reason>"`,
then record `tdd.py green <ID> -- <test cmd>` (`tdd.py red` is refused for test-only tasks: a
failing verification test means a bug, which gets a normal task with a RED event).

Rules checked by `tdd.py check`:
- `kind` is optional; the only allowed value is `"test-only"`.
- Only for `"kind": "test-only"` may the first event be GREEN. Without `kind`, a task whose
  first event is not RED stays invalid.
- `test_only_reason` must be a non-empty string.
- `files.impl` must be empty. Files the tests exercise but the task does not change go into
  `files.covers` (optional, a list of strings; allowed for every task). The only exception is
  a task whose `commit` is set: then `files.impl` may be non-empty as long as that commit
  changes no file under the implementation directories (`impl_dirs` in `.tdd/config.json`:
  `src/`, `include/`, `tools/`).

### Mutation checks on Actions

For a test-only task, the task-evidence configuration may include `mutations` with
`name`, `file`, `before`, `after` and `test_regex` strings. Phases must be GREEN then
REFACTOR. Names are bounded and unique; paths stay inside the checkout and match that
task's `files.covers`; each literal replacement must match exactly once. The definitions
are test data. Mutated implementation bytes are never committed.

The original tests pass first. Each mutation is then built and its nonempty test selection
executed. Only CTest exit 8 with Catch2's failed-assertion summary counts as detected:
configure/build errors, timeouts, missing executables and survivors do not. Source bytes
are restored in a `finally` block after every outcome. Before REFACTOR, rebuild and test
the original source again. A survivor makes the workflow fail even if the restored tests
pass. Inspect the score, source SHA, original/mutant/restored hashes, exact test names and
exit codes in `.tdd/runtime/mutations/report.json` and the actual per-mutation logs.

Those files and CTest's LastTest.log join the evidence artifact. Mock-process Python
checks prove orchestration behaviour; a real C++ mutation run is still required to claim
that verification tests detected a solver defect. Never label an unrelated setup failure
as detection or record a mutation as an ordinary RED of a test-only task.
