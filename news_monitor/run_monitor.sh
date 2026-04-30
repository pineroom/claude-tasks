#!/usr/bin/env bash
# Scheduled news monitoring agent
# Runs daily at 11:00 AM JST (02:00 UTC) via cron
# Checks for milestone AI/tech events and notifies Slack #general if detected

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LOG_FILE="$SCRIPT_DIR/monitor.log"
PROMPT_FILE="$SCRIPT_DIR/monitor_prompt.md"
CLAUDE_BIN="/opt/node22/bin/claude"

# Rotate log: keep last 500 lines
if [[ -f "$LOG_FILE" ]]; then
  tail -n 500 "$LOG_FILE" > "${LOG_FILE}.tmp" && mv "${LOG_FILE}.tmp" "$LOG_FILE"
fi

echo "========================================" >> "$LOG_FILE"
echo "Run started: $(date '+%Y-%m-%d %H:%M:%S %Z')" >> "$LOG_FILE"

# Expand $(date ...) inside the prompt at runtime
PROMPT="$(sed "s/\$(date '+%Y-%m-%d')/$(date '+%Y-%m-%d')/g" "$PROMPT_FILE")"

"$CLAUDE_BIN" \
  --print \
  --dangerously-skip-permissions \
  --allowedTools "WebSearch,mcp__Slack__slack_send_message,Read,Write" \
  "$PROMPT" 2>&1 | tee -a "$LOG_FILE"

echo "Run finished: $(date '+%Y-%m-%d %H:%M:%S %Z')" >> "$LOG_FILE"
