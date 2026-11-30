#!/usr/bin/env bash
# usage: integrate.sh <agent-id> "<merge message>"   (run anywhere)
# Merges an agent's worktree branch into main WITHOUT rewriting its history, so the SHAs that
# the agent recorded in docs/tdd/tasks/*.json stay valid. If the public-safety audit finds a
# local path or secret in the files the branch changed, nothing is merged: the agent must fix it.
set -euo pipefail
M=${SSSP_ROOT:-$(git rev-parse --show-toplevel)}
W=$M/.claude/worktrees/agent-$1; BR=worktree-agent-$1; B=${MERGE_SHA:-$BR}  # MERGE_SHA = the CI-tested commit (set by auto_integrate)
if [ -n "$(git -C "$W" status --porcelain)" ]; then echo "worktree dirty:"; git -C "$W" status --short; exit 1; fi
base=$(git -C "$M" merge-base main "$B")
if git -C "$M" log --format=%B "$base..$B" | grep -qE "/Users/|/home/[a-z]|/private/(tmp|var)"; then
  echo "commit message contains a local path; ask the agent to amend (branch is unpushed)"; exit 1
fi
changed=$(git -C "$W" diff --name-only --diff-filter=d "$base" HEAD)
if [ -n "$changed" ]; then
  # shellcheck disable=SC2086
  (cd "$W" && uv run --project "$M" python "$M/scripts/check_public_safety.py" --root "$W" $changed) \
    || { echo "public-safety findings: not merged"; exit 1; }
fi
git -C "$M" merge --no-ff -q -m "$2" "$B"
# CI_GREEN=1: the branch commit already passed lint, ci, ci-release (incl. slow) and sanitizer on GitHub;
# the merged main is checked again by the push CI (verify_push.sh), so the slow local re-run is skipped.
if [ "${CI_GREEN:-0}" != 1 ]; then
if cmake --build "$M/build/debug" -j16 2>&1 | grep -E "error|warning:"; then echo "BUILD PROBLEM"; exit 1; fi
TIDY=/opt/homebrew/opt/llvm/bin/clang-tidy; SDK=--extra-arg=-isysroot$(xcrun --show-sdk-path)
tidy_files=$(git -C "$M" diff --name-only --diff-filter=d HEAD^1 HEAD -- 'src/*.cpp' 'tools/*.cpp')
if [ -n "$tidy_files" ]; then
  # shellcheck disable=SC2086
  (cd "$M" && echo "$tidy_files" | xargs -P 8 -n 2 $TIDY -p build/debug --quiet $SDK) > /dev/null 2>"$M/build/tidy-integrate.log" \
    || { grep -E "error:" "$M/build/tidy-integrate.log" | head -10; echo "CLANG-TIDY FAILED after merge (fix forward)"; exit 1; }
  echo "clang-tidy: $(echo "$tidy_files" | wc -l | tr -d ' ') changed file(s) clean"
fi
out=$(ctest --test-dir "$M/build/debug" -j8 ${LOCAL_LE:--LE slow} 2>&1 | grep -E "% tests passed|Failed  ")
echo "$out"
echo "$out" | grep -q "100% tests passed" || { echo "TESTS FAILED after merge (merge commit kept; fix forward)"; exit 1; }
fi
# diagnostics-OFF build: counter assertions must be guarded by SSSP_DIAGNOSTICS (CI ci-release)
# CI_GREEN=1: ci_offload.sh already ran ci (lint, ci, ci-release incl. slow) + sanitizer on GitHub
if [ "${SKIP_RELEASE:-0}" != 1 ] && [ "${CI_GREEN:-0}" != 1 ]; then
  [ -d "$M/build/ci-release" ] || cmake --preset ci-release -S "$M" >/dev/null
  if cmake --build "$M/build/ci-release" -j16 2>&1 | grep -E "error|warning:"; then echo "CI-RELEASE BUILD PROBLEM"; exit 1; fi
  rel=$(ctest --test-dir "$M/build/ci-release" -j8 2>&1 | grep -E "% tests passed|Failed  ")
  echo "ci-release: $rel"
  echo "$rel" | grep -q "100% tests passed" || { echo "CI-RELEASE TESTS FAILED after merge (fix forward)"; exit 1; }
fi
git -C "$M" worktree unlock "$W" 2>/dev/null || true
git -C "$M" worktree remove "$W" && { git -C "$M" branch -d "$BR" >/dev/null 2>&1 || echo "note: branch $BR kept (tip not fully merged)"; }
[ "${CI_GREEN:-0}" = 1 ] && git -C "$M" push https://github.com/ayutaz/almost-linear-sssp.git --delete "wip/$1" >/dev/null 2>&1 && echo "deleted wip/$1"
git -C "$M" log --oneline -1 | cat
