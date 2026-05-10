#!/usr/bin/env bash
# Scheduled AI news monitor — runs via cron at 02:00 UTC (11:00 JST).
# Searches for specific AI events and notifies Slack #general if found.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_DIR="$(dirname "$SCRIPT_DIR")"
LOG_DIR="$REPO_DIR/logs"
DATE_JST=$(TZ='Asia/Tokyo' date '+%Y年%m月%d日')
LOG_FILE="$LOG_DIR/monitor_$(TZ='Asia/Tokyo' date '+%Y%m%d').log"

mkdir -p "$LOG_DIR"

log() {
  echo "[$(TZ='Asia/Tokyo' date '+%Y-%m-%d %H:%M:%S JST')] $*" | tee -a "$LOG_FILE"
}

log "=== AI news monitoring started ==="

# Build prompt with today's date substituted
PROMPT=$(sed "s/{{DATE}}/$DATE_JST/g" "$SCRIPT_DIR/monitor_prompt.md")

# Locate claude binary (support common install paths)
CLAUDE_BIN="${CLAUDE_BIN:-$(command -v claude 2>/dev/null || echo "")}"
if [[ -z "$CLAUDE_BIN" ]]; then
  log "ERROR: 'claude' binary not found. Set CLAUDE_BIN env var or add claude to PATH."
  exit 1
fi

log "Using claude binary: $CLAUDE_BIN"
log "Running monitoring prompt..."

"$CLAUDE_BIN" \
  --print \
  --model claude-sonnet-4-6 \
  --allowedTools "WebSearch,mcp__Slack__slack_send_message" \
  "$PROMPT" 2>&1 | tee -a "$LOG_FILE"

log "=== Monitoring complete ==="
