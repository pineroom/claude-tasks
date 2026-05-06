#!/usr/bin/env bash
# Daily news monitoring agent - runs at 11:00 JST (02:00 UTC)

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROMPT_FILE="${SCRIPT_DIR}/daily_news_check_prompt.md"
LOG_DIR="${SCRIPT_DIR}/logs"
LOG_FILE="${LOG_DIR}/daily_check_$(date +%Y%m%d).log"

mkdir -p "${LOG_DIR}"

echo "[$(date '+%Y-%m-%d %H:%M:%S %Z')] Starting daily news check..." | tee -a "${LOG_FILE}"

# Run Claude agent in non-interactive mode with the monitoring prompt
# --allowedTools: WebSearch for news lookup, mcp__Slack for notification
claude \
  --allowedTools "WebSearch,mcp__Slack__slack_send_message,mcp__Slack__slack_search_channels" \
  -p "$(cat "${PROMPT_FILE}")" \
  2>&1 | tee -a "${LOG_FILE}"

EXIT_CODE=${PIPESTATUS[0]}

echo "[$(date '+%Y-%m-%d %H:%M:%S %Z')] Daily news check finished (exit: ${EXIT_CODE})" | tee -a "${LOG_FILE}"

# Rotate logs: keep only last 30 days
find "${LOG_DIR}" -name "daily_check_*.log" -mtime +30 -delete 2>/dev/null || true

exit "${EXIT_CODE}"
