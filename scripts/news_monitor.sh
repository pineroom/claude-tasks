#!/bin/bash
# Scheduled AI news monitoring agent
# Runs daily at 11:00 AM JST (02:00 UTC) via cron
# Searches for 4 target events and notifies Slack #general if any are found.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LOG_FILE="${SCRIPT_DIR}/../logs/news_monitor.log"

mkdir -p "$(dirname "$LOG_FILE")"
echo "=== $(date '+%Y-%m-%d %H:%M:%S %Z') ===" >> "$LOG_FILE"

PROMPT=$(cat << 'PROMPT_EOF'
あなたは毎日実行されるAIニュース監視エージェントです。今日の日付を確認し、以下の4トピックをそれぞれWeb検索してください。

【監視トピック】
1. ClaudeAIが外部SSDにアクセスできるようになった
   検索キーワード: "Claude AI external SSD" OR "Claude AI 外部SSD"

2. SiriのファウンデーションモデルがGeminiカスタムモデルになった
   検索キーワード: "Siri Gemini foundation model" OR "Siri Gemini custom model"

3. 日本でCarPlayにGeminiカスタムモデルが使えるようになった
   検索キーワード: "CarPlay Gemini Japan" OR "CarPlay Gemini 日本"

4. Google MapsでGeminiが使えるようになった
   検索キーワード: "Google Maps Gemini feature" OR "Google Maps Gemini 機能"

【判断基準】
- 各トピックについて直近の公式発表・リリース・正式機能追加が確認できた場合のみ通知する
- 噂・予測・ロードマップ情報は除外する
- 何も新しい情報がない場合はSlackに通知せず静かに終了する

【Slack通知】
新しい情報が1件以上見つかった場合は、mcp__Slack__slack_send_message を使って以下の設定で送信してください：
  connector_id: 68777cf7-90e3-4908-b3e2-c48952bb8e38
  channel: #general
  text の形式:
    【AIニュース速報 - {今日の日付}】
    以下のニュースが確認されました：

    • {見つかった項目1}: {概要} {ソースURL}
    • {見つかった項目2}: {概要} {ソースURL}
    ...

まずWeb検索を実行し、その結果に基づいて判断してください。
PROMPT_EOF
)

echo "Invoking claude monitoring agent..." >> "$LOG_FILE"
claude -p "$PROMPT" >> "$LOG_FILE" 2>&1
echo "Done: $(date '+%Y-%m-%d %H:%M:%S %Z')" >> "$LOG_FILE"
echo "" >> "$LOG_FILE"
