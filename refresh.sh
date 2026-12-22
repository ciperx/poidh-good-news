#!/usr/bin/env bash
# Refresh docs/data.json and push it (cron: 17 */4 * * * python3 fetch.py ...)
set -euo pipefail
cd "$(dirname "$0")"
TOK=$(cat "$HOME/../secrets/ghtok.txt" 2>/dev/null || cat /opt/data/profiles/idea/secrets/ghtok.txt)
python3 fetch.py docs/data.json
git add docs/data.json
git -c user.email=bot@example.com -c user.name=good-news-bot diff --cached --quiet && exit 0
git -c user.email=bot@example.com -c user.name=good-news-bot commit -qm "chore: refresh feed $(date -u +%Y-%m-%dT%H:%MZ)"
git push -q "https://x-access-token:$TOK@github.com/ciperx/poidh-good-news.git" main
