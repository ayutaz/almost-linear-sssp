#!/usr/bin/env bash
# usage: auto_integrate.sh <id>=<sha>=<merge message> ...   Wait each SHA in parallel; integrate green ones one at a time.
T=${SSSP_LEAD_STATE:-${TMPDIR:-/tmp}/sssp-lead}; mkdir -p "$T"
export CI_WAIT_SINCE=${CI_WAIT_SINCE:-2026-11-27T08:50:00Z}
one() {
  local id=${1%%=*} rest=${1#*=}; local sha=${rest%%=*} msg=${rest#*=}
  if python3 $(dirname "$0")/ci_wait.py "$sha" > $T/aw-$id.log 2>&1; then
    until mkdir $T/integrate.lock 2>/dev/null; do sleep 15; done
    if MERGE_SHA=$sha CI_GREEN=1 bash $(dirname "$0")/integrate.sh "$id" "$msg" >> $T/aw-$id.log 2>&1; then echo "$id INTEGRATED"; else echo "$id INTEGRATE-FAILED"; fi
    rmdir $T/integrate.lock
  else echo "$id CI-RED"; tail -3 $T/aw-$id.log; fi
}
for a in "$@"; do one "$a" & done; wait
