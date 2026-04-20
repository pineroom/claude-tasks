#!/bin/bash
# Sets up a cron job to run daily_news_agent.py every day at 11:00 AM JST (02:00 UTC).
# Usage: bash setup_cron.sh

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SCRIPT_PATH="$SCRIPT_DIR/daily_news_agent.py"
LOG_PATH="$SCRIPT_DIR/daily_news_agent.log"
PYTHON_BIN="${PYTHON_BIN:-$(which python3)}"

if [ -z "$ANTHROPIC_API_KEY" ]; then
    echo "WARNING: ANTHROPIC_API_KEY is not set in the current environment."
    echo "Make sure it is available when the cron job runs (e.g. via /etc/environment or ~/.profile)."
fi

# Cron entry: 02:00 UTC = 11:00 JST
CRON_LINE="0 2 * * * ANTHROPIC_API_KEY=\"\$ANTHROPIC_API_KEY\" $PYTHON_BIN $SCRIPT_PATH >> $LOG_PATH 2>&1"

# Read existing crontab, remove any previous entry for this script, then add the new one
( crontab -l 2>/dev/null | grep -v "daily_news_agent.py"; echo "$CRON_LINE" ) | crontab -

echo "Cron job registered:"
echo "  Schedule : Every day at 02:00 UTC (11:00 JST)"
echo "  Command  : $PYTHON_BIN $SCRIPT_PATH"
echo "  Log      : $LOG_PATH"
echo ""
echo "Current crontab:"
crontab -l
