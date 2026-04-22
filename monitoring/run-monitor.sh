#!/bin/bash
# AI News Monitoring Agent
# Schedule: Daily at 11:00 JST (02:00 UTC)
# Slack: #general (connector UUID: 68777cf7-90e3-4908-b3e2-c48952bb8e38)

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LOG_FILE="${SCRIPT_DIR}/monitor.log"
PROMPT_TEMPLATE="${SCRIPT_DIR}/prompt.md"
MCP_CONFIG="${SCRIPT_DIR}/mcp-config.json"

log() {
  echo "[$(date '+%Y-%m-%d %H:%M:%S %Z')] $*" | tee -a "$LOG_FILE"
}

# --- Date substitution ---
TODAY=$(TZ='Asia/Tokyo' date '+%Y-%m-%d')
PROMPT=$(sed "s/{{DATE}}/${TODAY}/g" "$PROMPT_TEMPLATE")

log "Starting AI news monitoring for ${TODAY}"

# --- Run claude agent ---
# Requires ANTHROPIC_API_KEY to be set in the environment (or .env file below).
# The Slack MCP connector (UUID: 68777cf7-90e3-4908-b3e2-c48952bb8e38) is
# loaded via mcp-config.json so claude can post to #general.

RESULT=$(claude \
  --print \
  --mcp-config "${MCP_CONFIG}" \
  --allowedTools "WebSearch,mcp__Slack__slack_send_message,mcp__Slack__slack_search_channels" \
  --output-format text \
  --max-turns 20 \
  <<< "$PROMPT" 2>&1)

EXIT_CODE=$?

if [ $EXIT_CODE -ne 0 ]; then
  log "ERROR: claude exited with code ${EXIT_CODE}"
  log "Output: ${RESULT}"
  exit $EXIT_CODE
fi

log "Monitoring complete."
log "Agent output: ${RESULT}"
