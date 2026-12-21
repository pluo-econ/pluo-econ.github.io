#!/bin/bash
set -euo pipefail
export PATH="/usr/local/bin:/opt/homebrew/bin:/usr/bin:/bin"
cd "$HOME/luopan-site"
# Prevent overlapping local crawls; preserve conflicts for manual resolution.
lock_dir="$HOME/.pluo-zh-radar.lock"
if ! mkdir "$lock_dir" 2>/dev/null; then
  echo "Another Chinese radar run holds $lock_dir" >&2
  exit 1
fi
trap 'rmdir "$lock_dir"' EXIT
git pull --rebase --autostash origin main
/usr/bin/python3 scripts/update_zh_journals.py
if ! git diff --quiet data/zh_radar.json || [ -n "$(git status --porcelain data/zh_radar.json)" ]; then
  git add data/zh_radar.json
  git commit -m "Mac mini scheduled Chinese journals update ($(date '+%Y-%m-%d %H:%M CST'))"
fi
# Retry pending commits even when this crawl finds no new records.
for attempt in 1 2 3; do
  git pull --rebase --autostash origin main || exit 1
  if GIT_SSH_COMMAND="ssh -o BatchMode=yes" git push origin main; then
    exit 0
  fi
  sleep "$((attempt * 2))"
done
echo "Push failed after three attempts; local commits preserved." >&2
exit 1
