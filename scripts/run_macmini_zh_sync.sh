#!/bin/bash
set -euo pipefail
export PATH="/usr/local/bin:/opt/homebrew/bin:/usr/bin:/bin"
cd "$HOME/luopan-site"

git pull --rebase --autostash origin main || true
/usr/bin/python3 scripts/update_zh_journals.py

if ! git diff --quiet data/zh_radar.json || [ -n "$(git status --porcelain data/zh_radar.json)" ]; then
  git add data/zh_radar.json
  git commit -m "Mac mini scheduled Chinese journals update ($(date '+%Y-%m-%d %H:%M CST'))"
  GIT_SSH_COMMAND="ssh -o BatchMode=yes" git push origin main
fi
