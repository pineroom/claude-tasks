#!/usr/bin/env bash
# Install the daily news monitor cron job
# Schedule: 11:00 AM JST = 02:00 UTC every day
#
# Usage: bash install_cron.sh
#        bash install_cron.sh --remove   (to uninstall)

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
RUN_SCRIPT="$SCRIPT_DIR/run_monitor.sh"
CRON_ENTRY="0 2 * * * $RUN_SCRIPT >> $SCRIPT_DIR/monitor.log 2>&1"
CRON_MARKER="# news-monitor-agent"

chmod +x "$RUN_SCRIPT"

if [[ "${1:-}" == "--remove" ]]; then
  crontab -l 2>/dev/null | grep -v "$CRON_MARKER" | crontab -
  echo "Cron job removed."
  exit 0
fi

# Add cron entry if not already present
EXISTING="$(crontab -l 2>/dev/null || true)"
if echo "$EXISTING" | grep -q "news-monitor-agent"; then
  echo "Cron job already installed:"
  crontab -l | grep "news-monitor-agent" -A 0
else
  (echo "$EXISTING"; echo "$CRON_ENTRY $CRON_MARKER") | crontab -
  echo "Cron job installed successfully!"
  echo "Schedule: every day at 11:00 AM JST (02:00 UTC)"
  echo ""
  echo "Current crontab:"
  crontab -l
fi
