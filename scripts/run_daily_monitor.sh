#!/bin/bash
# 毎朝11時（JST）に実行されるニュース監視エージェント
# cron: 0 2 * * * /home/user/claude-tasks/scripts/run_daily_monitor.sh

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROMPT_FILE="$SCRIPT_DIR/daily_news_monitor_prompt.txt"
LOG_DIR="$SCRIPT_DIR/../logs"
LOG_FILE="$LOG_DIR/daily_monitor_$(date +%Y%m%d).log"

mkdir -p "$LOG_DIR"

echo "[$(date '+%Y-%m-%d %H:%M:%S JST')] 監視エージェント起動" >> "$LOG_FILE"

# Claude CLI を使ってニュース監視タスクを実行
# Slack connector UUID: 68777cf7-90e3-4908-b3e2-c48952bb8e38
claude \
  --connector-id "68777cf7-90e3-4908-b3e2-c48952bb8e38" \
  -p "$(cat "$PROMPT_FILE")" \
  --allowedTools "WebSearch,mcp__Slack__slack_send_message,mcp__Slack__slack_search_channels" \
  >> "$LOG_FILE" 2>&1

echo "[$(date '+%Y-%m-%d %H:%M:%S JST')] 監視エージェント完了" >> "$LOG_FILE"
