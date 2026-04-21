#!/bin/bash
# クーロンジョブのセットアップスクリプト
# 実行: bash setup_cron.sh

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
MONITOR_SCRIPT="$SCRIPT_DIR/run_daily_monitor.sh"

chmod +x "$MONITOR_SCRIPT"

# 既存のクーロン設定を取得し、重複を避けて追加
CRON_JOB="0 2 * * * $MONITOR_SCRIPT"

if crontab -l 2>/dev/null | grep -qF "$MONITOR_SCRIPT"; then
  echo "クーロンジョブはすでに設定済みです。"
  crontab -l | grep "$MONITOR_SCRIPT"
else
  (crontab -l 2>/dev/null; echo "$CRON_JOB") | crontab -
  echo "クーロンジョブを設定しました："
  echo "  $CRON_JOB"
  echo ""
  echo "実行スケジュール: 毎朝 02:00 UTC (11:00 JST)"
fi

echo ""
echo "現在のクーロン設定:"
crontab -l
