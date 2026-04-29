#!/bin/bash
# Install cron job for the news monitor agent.
# Schedule: 11:00 AM JST = 02:00 UTC daily

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
MONITOR_SCRIPT="${SCRIPT_DIR}/news_monitor.sh"
CRON_ENTRY="0 2 * * * ${MONITOR_SCRIPT}"
CRON_COMMENT="# AI news monitor - runs at 11:00 AM JST"

# Check for existing entry
if crontab -l 2>/dev/null | grep -qF "$MONITOR_SCRIPT"; then
    echo "Cron job already registered:"
    crontab -l | grep "$MONITOR_SCRIPT"
    exit 0
fi

# Append new entry
(crontab -l 2>/dev/null; echo "$CRON_COMMENT"; echo "$CRON_ENTRY") | crontab -

echo "Cron job registered successfully:"
crontab -l | grep -A1 "AI news monitor"
echo ""
echo "Schedule: daily at 11:00 AM JST (02:00 UTC)"
echo "Script:   ${MONITOR_SCRIPT}"
echo "Logs:     ${SCRIPT_DIR}/../logs/news_monitor.log"
