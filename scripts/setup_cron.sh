#!/usr/bin/env bash
# Installs (or updates) the cron job for the AI news monitor.
# Schedule: 02:00 UTC daily = 11:00 JST daily.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
MONITOR_SCRIPT="$SCRIPT_DIR/monitor_ai_news.sh"

if [[ ! -x "$MONITOR_SCRIPT" ]]; then
  chmod +x "$MONITOR_SCRIPT"
fi

CRON_ENTRY="0 2 * * * $MONITOR_SCRIPT"
CRON_MARKER="# ai-news-monitor"

# Build new crontab: remove old entry (if any) then append new one
NEW_CRONTAB=$(
  { crontab -l 2>/dev/null | grep -v "$CRON_MARKER" || true; \
    echo "$CRON_ENTRY  $CRON_MARKER"; }
)

echo "$NEW_CRONTAB" | crontab -

echo "Cron job installed successfully."
echo "Schedule : 02:00 UTC (11:00 JST) every day"
echo "Command  : $MONITOR_SCRIPT"
echo ""
echo "Current crontab:"
crontab -l
