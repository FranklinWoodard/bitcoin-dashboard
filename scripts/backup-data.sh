#!/usr/bin/env bash
# Copy the production data volume to this computer.
#
# Usage (from the repo root):  scripts/backup-data.sh [destination folder]
# Default destination: ~/Backups/bitcoin-dashboard/<UTC timestamp>/
#
# Copies:
#   articles.json          published articles (the one file that can't be regenerated)
#   pending_articles.json  drafts awaiting review (if any)
#   metrics.db             history for the trend lines, copied with SQLite's backup API
#                          so a write in progress can't leave a corrupt copy
set -euo pipefail

cd "$(dirname "$0")/../backend"   # fly.toml lives here, so fly knows the app

dest="${1:-$HOME/Backups/bitcoin-dashboard/$(date -u +%Y-%m-%dT%H%M%SZ)}"
mkdir -p "$dest"

echo "Making a consistent copy of metrics.db on the machine..."
fly ssh console -C "python -c \"import sqlite3; sqlite3.connect('/data/metrics.db').backup(sqlite3.connect('/data/metrics-backup.db'))\""

echo "Downloading to $dest"
fly ssh sftp get /data/articles.json "$dest/articles.json"
fly ssh sftp get /data/pending_articles.json "$dest/pending_articles.json" 2>/dev/null \
  || echo "  (no pending_articles.json; nothing waiting for review)"
fly ssh sftp get /data/metrics-backup.db "$dest/metrics.db"
fly ssh console -C "rm -f /data/metrics-backup.db"

# Sanity check: articles.json must parse and list the articles.
python3 - "$dest/articles.json" <<'PY'
import json, sys
articles = json.load(open(sys.argv[1]))
print(f"articles.json OK: {len(articles)} articles")
for a in articles:
    print(f"  - {a.get('slug')}")
PY

echo "Done: $dest"
