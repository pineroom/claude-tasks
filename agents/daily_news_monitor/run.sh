#!/usr/bin/env bash
# run.sh — 日次AIニュース監視エージェントのエントリポイント
# cron から呼び出される。ログは logs/ に書き出す。
#
# cron設定（11:00 JST = 02:00 UTC）:
#   0 2 * * * /home/user/claude-tasks/agents/daily_news_monitor/run.sh

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LOG_DIR="$SCRIPT_DIR/logs"
LOG_FILE="$LOG_DIR/monitor_$(TZ=Asia/Tokyo date +%Y%m%d).log"

mkdir -p "$LOG_DIR"

# ログローテーション（30日以上前のファイルを削除）
find "$LOG_DIR" -name "monitor_*.log" -mtime +30 -delete 2>/dev/null || true

echo "======================================" | tee -a "$LOG_FILE"
echo "開始時刻: $(TZ=Asia/Tokyo date '+%Y-%m-%d %H:%M:%S JST')" | tee -a "$LOG_FILE"
echo "======================================" | tee -a "$LOG_FILE"

# ANTHROPIC_API_KEY が環境変数に無い場合は .env から読み込む
ENV_FILE="$SCRIPT_DIR/.env"
if [[ -f "$ENV_FILE" ]]; then
    # shellcheck disable=SC1090
    set -o allexport
    source "$ENV_FILE"
    set +o allexport
fi

if [[ -z "${ANTHROPIC_API_KEY:-}" ]]; then
    echo "[ERROR] ANTHROPIC_API_KEY が設定されていません。" | tee -a "$LOG_FILE"
    exit 1
fi

# Python スクリプトを実行
python3 "$SCRIPT_DIR/monitor.py" 2>&1 | tee -a "$LOG_FILE"
EXIT_CODE="${PIPESTATUS[0]}"

echo "" | tee -a "$LOG_FILE"
echo "終了コード: $EXIT_CODE" | tee -a "$LOG_FILE"
echo "終了時刻: $(TZ=Asia/Tokyo date '+%Y-%m-%d %H:%M:%S JST')" | tee -a "$LOG_FILE"

exit "$EXIT_CODE"
