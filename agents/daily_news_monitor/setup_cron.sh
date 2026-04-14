#!/usr/bin/env bash
# setup_cron.sh — cron ジョブを登録するセットアップスクリプト
# 初回のみ実行してください: bash setup_cron.sh

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
RUN_SCRIPT="$SCRIPT_DIR/run.sh"

chmod +x "$RUN_SCRIPT"

# 登録するcronエントリ（毎朝 02:00 UTC = 11:00 JST）
CRON_ENTRY="0 2 * * * $RUN_SCRIPT"

# 既存のcrontabを取得し、重複していなければ追加
CURRENT_CRON="$(crontab -l 2>/dev/null || true)"

if echo "$CURRENT_CRON" | grep -qF "$RUN_SCRIPT"; then
    echo "すでに cron に登録済みです:"
    echo "  $CRON_ENTRY"
else
    (echo "$CURRENT_CRON"; echo "$CRON_ENTRY") | crontab -
    echo "cron に登録しました:"
    echo "  $CRON_ENTRY"
fi

echo ""
echo "現在の crontab:"
crontab -l
