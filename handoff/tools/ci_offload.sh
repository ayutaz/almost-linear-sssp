#!/usr/bin/env bash
# usage: ci_offload.sh <agent-id>
# Pushes the agent's committed branch HEAD to the public repo as wip/<agent-id> (never forced,
# no remote added), dispatches the ci and sanitizer workflows on it, waits, prints every job.
# Exit 0 only if both workflows succeed. Same public-safety gates as integrate.sh.
set -uo pipefail
M=${SSSP_ROOT:-$(git rev-parse --show-toplevel)}; R=ayutaz/almost-linear-sssp; URL=https://github.com/$R.git
W=$M/.claude/worktrees/agent-$1; B=worktree-agent-$1
if [ -n "$(git -C "$W" status --porcelain)" ]; then echo "worktree dirty:"; git -C "$W" status --short; exit 1; fi
S=$(git -C "$W" rev-parse HEAD); base=$(git -C "$M" merge-base main "$B")
if git -C "$M" log --format=%B "$base..$B" | grep -qE "/Users/|/home/[a-z]|/private/(tmp|var)"; then
  echo "commit message contains a local path"; exit 1; fi
changed=$(git -C "$W" diff --name-only --diff-filter=d "$base" HEAD)
if [ -n "$changed" ]; then
  # shellcheck disable=SC2086
  (cd "$W" && uv run --project "$M" python "$M/scripts/check_public_safety.py" --root "$W" $changed) \
    || { echo "public-safety findings: not pushed"; exit 1; }
fi
REF=wip/$1
remote=$(git ls-remote "$URL" "refs/heads/$REF" | cut -f1)
if [ -n "$remote" ] && ! git -C "$M" merge-base --is-ancestor "$remote" "$S" 2>/dev/null; then REF=wip/$1-${S:0:7}; fi
git -C "$M" push "$URL" "$S:refs/heads/$REF" 2>&1 | tail -1
rc=0
# Dispatch main's workflow (os=ubuntu: no macOS quota) on the pushed commit; runs are named after it.
for wf in ci sanitizer; do
  gh workflow run "$wf.yml" -R $R --ref main -f os=ubuntu -f ref="$S" >/dev/null || { echo "dispatch $wf failed"; rc=1; }
done
# Waiting is done separately with ci_wait.sh (low API use).
echo "ref=$REF sha=$S dispatched=$([ $rc -eq 0 ] && echo yes || echo FAILED)"
exit $rc
