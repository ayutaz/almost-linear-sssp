#!/usr/bin/env bash
# usage: verify_push.sh <sha>  — make verify in a detached worktree, push <sha> to main, watch CI.
set -uo pipefail
M=${SSSP_ROOT:-$(git rev-parse --show-toplevel)}; R=ayutaz/almost-linear-sssp; S=$(git -C "$M" rev-parse "$1")
D=$(mktemp -d "${TMPDIR:-/private/tmp}/vp-XXXX")
git -C "$M" worktree add --detach "$D" "$S" >/dev/null 2>&1 || { echo "worktree add failed"; exit 1; }
if [ "${FULL:-0}" = 1 ]; then ( cd "$D" && make verify > "$D.log" 2>&1 && make sanitizer > "$D.san.log" 2>&1 ); rc=$?
else ( cd "$D" && make format-check > "$D.log" 2>&1 && uv run ruff check . >> "$D.log" 2>&1 && uv run ruff format --check . >> "$D.log" 2>&1 && uv run python scripts/tdd.py check >> "$D.log" 2>&1 ); rc=$?; fi
if [ $rc -eq 0 ] && [ "${FULL:-0}" != 1 ]; then
  TIDY=/opt/homebrew/opt/llvm/bin/clang-tidy; SDK=--extra-arg=-isysroot$(xcrun --show-sdk-path)
  old=$(git -C "$M" ls-remote https://github.com/$R.git refs/heads/main | cut -f1)
  tf=$(git -C "$M" diff --name-only --diff-filter=d "$old" "$S" -- 'src/*.cpp' 'tools/*.cpp')
  if [ -n "$tf" ]; then
    [ "$(git -C "$M" rev-parse HEAD)" = "$S" ] || { echo "main checkout is not at $S: cannot tidy"; rc=1; }
    # shellcheck disable=SC2086
    [ $rc -eq 0 ] && { (cd "$M" && echo "$tf" | xargs -P 8 -n 2 $TIDY -p build/debug --quiet $SDK) >/dev/null 2>"$D.tidy.log" || { grep "error:" "$D.tidy.log" | head; rc=1; }; }
    echo "clang-tidy: $(echo "$tf" | wc -l | tr -d ' ') file(s), rc=$rc"
  fi
fi
echo "verify $S exit=$rc"; grep -E "% tests passed|passed.*in [0-9]|invalid" "$D.log" "$D.san.log" 2>/dev/null | tail -4
git -C "$M" worktree remove --force "$D"
[ $rc -eq 0 ] || { echo "not pushed; log $D.log"; exit 1; }
git -C "$M" push https://github.com/$R.git "$S:main" 2>&1 | tail -1
sleep 30
# Low-API wait: one `gh run list -c <sha>` every 90 s until ci, sanitizer, benchmark are completed.
while :; do
  j=$(gh run list -R $R -c "$S" -e push -L 10 --json workflowName,status,conclusion,databaseId 2>/dev/null) || { sleep 90; continue; }
  n=$(jq '[.[] | select(.status=="completed")] | length' <<<"$j"); t=$(jq length <<<"$j")
  [ "$t" -gt 0 ] && [ "$n" = "$t" ] && break; sleep 90
done
jq -r '.[] | "== \(.workflowName) run \(.databaseId): \(.conclusion)"' <<<"$j"
[ "$(jq '[.[] | select(.conclusion!="success")] | length' <<<"$j")" = 0 ] && echo "${S:0:7} main GREEN" || { echo "${S:0:7} main RED"; exit 1; }
