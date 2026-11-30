#!/usr/bin/env python3
"""usage: ci_wait.py <sha>...  Low-API wait for dispatched ci + sanitizer runs whose title contains
each SHA: one `gh run list` per workflow every 90 s, shared by all SHAs. Exit 0 iff all succeed."""

import json
import subprocess
import sys
import time

R = "ayutaz/almost-linear-sssp"
import datetime, os
shas = sys.argv[1:]
# Only runs created at or after SINCE count (ISO UTC; default: 10 min before start), so an
# older run of the same SHA (e.g. a cancelled one) is never mistaken for the new dispatch.
SINCE = os.environ.get("CI_WAIT_SINCE") or (datetime.datetime.now(datetime.timezone.utc)
         - datetime.timedelta(minutes=10)).strftime("%Y-%m-%dT%H:%M:%SZ")
done: dict[tuple[str, str], str] = {}
while True:
    left = False
    for wf in ("ci", "sanitizer"):
        p = subprocess.run(
            ["gh", "run", "list", "-R", R, "-w", wf, "-b", "main", "-e", "workflow_dispatch",
             "-L", "60", "--json", "databaseId,displayTitle,status,conclusion,createdAt"],
            capture_output=True, text=True, check=False)
        if p.returncode != 0:
            print(time.strftime("%H:%M"), "gh error:", p.stderr.strip()[:120], flush=True)
            left = True
            continue
        runs = json.loads(p.stdout)
        for s in shas:
            if (wf, s) in done:
                continue
            r = next((x for x in runs if s in x["displayTitle"] and x["createdAt"] >= SINCE), None)
            if r and r["status"] == "completed":
                done[(wf, s)] = r["conclusion"]
                print(time.strftime("%H:%M"), s[:7], wf, r["databaseId"], r["conclusion"], flush=True)
            else:
                left = True
    if not left:
        break
    time.sleep(90)
ok = True
for s in shas:
    g = all(done[(wf, s)] == "success" for wf in ("ci", "sanitizer"))
    ok &= g
    print(s[:7], "GREEN" if g else "RED", flush=True)
sys.exit(0 if ok else 1)
