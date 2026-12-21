#!/usr/bin/env bash
# Get today's feeds before writing an edition. GitHub starts scheduled jobs hours late, but starts jobs
# caused by a push at once, so this pushes sources/refresh.txt (which starts .github/workflows/feeds.yml)
# and waits up to 9 minutes for the new feed data. Does nothing when the data is under 3 hours old.
# Run from the repo root with a clean tree. Safe to run again: a request under 20 minutes old is not repeated.
set -uo pipefail
age() {   # minutes since the feed data on origin/main was made
  git show origin/main:sources/today.json 2>/dev/null | python3 -I -c '
import json, sys
from datetime import datetime, timezone
try:
    t = datetime.fromisoformat(json.load(sys.stdin)["generated_at"].replace("Z", "+00:00"))
    print(int((datetime.now(timezone.utc) - t).total_seconds() // 60))
except Exception:
    print(99999)'
}
git fetch -q --depth=50 origin main && git checkout -q -B main && git rebase -q origin/main || { echo "could not sync with origin/main"; exit 1; }
if [ "$(age)" -lt 180 ]; then echo "FRESH: feeds are $(age) minutes old"; exit 0; fi
last=$(cat sources/refresh.txt 2>/dev/null || echo 0)
case "$last" in *[!0-9]*|'') last=0;; esac
if [ $(( $(date +%s) - last )) -gt 1200 ]; then
  sent=0
  for n in 1 2 3; do
    date +%s > sources/refresh.txt
    git add sources/refresh.txt && git commit -qm "Request fresh feeds"
    if git push -q origin HEAD:main; then sent=1; break; fi
    git fetch -q --depth=50 origin main; git reset -q --hard origin/main; sleep 5
  done
  [ "$sent" = 1 ] || { echo "STALE: could not send the request; feeds are $(age) minutes old"; exit 1; }
fi
for n in $(seq 1 27); do
  sleep 20
  git fetch -q --depth=50 origin main || continue
  if [ "$(age)" -lt 180 ]; then git reset -q --hard origin/main; echo "FRESH: feeds are $(age) minutes old"; exit 0; fi
done
echo "STALE: no new feeds after 9 minutes; feeds are $(age) minutes old"
exit 1
