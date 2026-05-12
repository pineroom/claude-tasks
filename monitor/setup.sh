#!/usr/bin/env bash
# セットアップスクリプト: 依存パッケージのインストールと cron ジョブの登録を行う

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV_DIR="$SCRIPT_DIR/.venv"
ENV_FILE="$SCRIPT_DIR/.env"

# -----------------------------------------------------------------------
# 1. .env ファイルの確認
# -----------------------------------------------------------------------
if [[ ! -f "$ENV_FILE" ]]; then
    echo "[ERROR] .env ファイルが見つかりません。"
    echo "  cp $SCRIPT_DIR/.env.example $ENV_FILE"
    echo "  その後、ANTHROPIC_API_KEY と SLACK_WEBHOOK_URL を設定してください。"
    exit 1
fi

# -----------------------------------------------------------------------
# 2. Python 仮想環境の作成とパッケージインストール
# -----------------------------------------------------------------------
echo "[INFO] Python 仮想環境を作成します: $VENV_DIR"
python3 -m venv "$VENV_DIR"
"$VENV_DIR/bin/pip" install --quiet --upgrade pip
"$VENV_DIR/bin/pip" install --quiet -r "$SCRIPT_DIR/requirements.txt"
echo "[INFO] パッケージのインストール完了"

# -----------------------------------------------------------------------
# 3. ラッパースクリプトの作成
# -----------------------------------------------------------------------
WRAPPER="$SCRIPT_DIR/run.sh"
cat > "$WRAPPER" <<WRAPPER_EOF
#!/usr/bin/env bash
# cron から呼び出されるラッパー。環境変数を読み込んで news_monitor.py を実行する。
set -euo pipefail
SCRIPT_DIR="\$(cd "\$(dirname "\${BASH_SOURCE[0]}")" && pwd)"
set -a; source "\$SCRIPT_DIR/.env"; set +a
exec "\$SCRIPT_DIR/.venv/bin/python" "\$SCRIPT_DIR/news_monitor.py" >> "\$SCRIPT_DIR/monitor.log" 2>&1
WRAPPER_EOF
chmod +x "$WRAPPER"
echo "[INFO] ラッパースクリプト作成: $WRAPPER"

# -----------------------------------------------------------------------
# 4. cron ジョブの登録（毎朝 11:00 JST = 02:00 UTC）
# -----------------------------------------------------------------------
CRON_JOB="0 2 * * * $WRAPPER"
CRON_MARKER="# ai-news-monitor"

# 既存の同一ジョブを削除してから追加（冪等）
(crontab -l 2>/dev/null | grep -v "$CRON_MARKER" || true; \
 echo "$CRON_JOB  $CRON_MARKER") | crontab -

echo "[INFO] cron ジョブを登録しました:"
echo "  $CRON_JOB"
echo ""
echo "======================================================"
echo " セットアップ完了！"
echo " スケジュール: 毎朝 11:00 JST（02:00 UTC）"
echo " ログ出力先 : $SCRIPT_DIR/monitor.log"
echo "======================================================"
echo ""
echo "手動テスト:"
echo "  $WRAPPER"
