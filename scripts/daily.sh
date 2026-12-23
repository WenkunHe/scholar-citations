#!/bin/bash
# Daily job run by launchd on the Mac: fetch Scholar, rebuild, push.
cd "$(dirname "$0")/.." || exit 1
export PATH=/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin
echo "== $(date)"
git pull -q --rebase origin main || exit 1
/usr/bin/python3 scripts/fetch.py || exit 0
/usr/bin/python3 scripts/build.py || exit 1
git add data docs
git diff --cached --quiet && exit 0
git commit -q -m "Update $(date +%F)" && git push -q origin main
