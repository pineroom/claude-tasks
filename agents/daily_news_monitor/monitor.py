#!/usr/bin/env python3
"""
Daily AI News Monitor
---------------------
毎日朝11時（JST）に以下の事象を監視し、発生時に Slack #general へ通知する。

監視対象：
  1. ClaudeAIが外部SSDにアクセスできるようになった
  2. SiriのファウンデーションモデルがGeminiカスタムモデルになった
  3. 日本で、CarPlayにGeminiカスタムモデルが使えるようになった
  4. Google MapsでGeminiが使えるようになった

Slack connector UUID: 68777cf7-90e3-4908-b3e2-c48952bb8e38
"""

import json
import os
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone

import anthropic

# ── 定数 ────────────────────────────────────────────────────────────────────
JST = timezone(timedelta(hours=9))

SLACK_CONNECTOR_UUID = "68777cf7-90e3-4908-b3e2-c48952bb8e38"
SLACK_CHANNEL = "#general"

EVENTS = [
    {
        "id": "claude_external_ssd",
        "description_ja": "ClaudeAIが外部SSDにアクセスできるようになった",
        "queries": [
            "Claude AI external SSD access file system 2025 2026",
            "Claude AI 外部SSD アクセス できるようになった",
            "Anthropic Claude file system external storage announced",
        ],
    },
    {
        "id": "siri_gemini_model",
        "description_ja": "SiriのファウンデーションモデルがGeminiカスタムモデルになった",
        "queries": [
            "Siri foundation model Gemini custom model Apple announced 2025 2026",
            "Apple Siri Gemini Google AI partnership",
            "Siri Gemini カスタムモデル 発表",
        ],
    },
    {
        "id": "carplay_gemini_japan",
        "description_ja": "日本で、CarPlayにGeminiカスタムモデルが使えるようになった",
        "queries": [
            "CarPlay Gemini custom model Japan available launch 2025 2026",
            "Apple CarPlay Google Gemini Japan release",
            "CarPlay Gemini 日本 利用可能",
        ],
    },
    {
        "id": "google_maps_gemini",
        "description_ja": "Google MapsでGeminiが使えるようになった",
        "queries": [
            "Google Maps Gemini AI feature launch announced 2025 2026",
            "Google Maps Gemini integration available",
            "Google Maps Gemini 機能 公開",
        ],
    },
]


# ── ニュースチェック ─────────────────────────────────────────────────────────

def check_events() -> list[dict]:
    """
    Anthropic API の web_search ツールを使って各事象を検索し、
    過去24時間以内に発生したと判定されたものを返す。
    """
    client = anthropic.Anthropic()
    today_jst = datetime.now(JST).strftime("%Y年%m月%d日")

    prompt = f"""あなたはAIニュース監視エージェントです。
今日は {today_jst}（日本時間）です。

以下の4つの事象が **過去24時間以内** に発生・正式発表されたかどうかを確認してください。
各事象について複数のクエリでウェブ検索を行い、信頼できる一次情報源（公式ブログ、主要メディア等）を確認してください。

## 確認すべき事象

1. **ClaudeAIが外部SSDにアクセスできるようになった**
   - 検索クエリ例: "Claude AI external SSD access", "Anthropic Claude file system storage"

2. **SiriのファウンデーションモデルがGeminiカスタムモデルになった**
   - 検索クエリ例: "Siri Gemini foundation model Apple", "Apple Google Siri AI model"

3. **日本で、CarPlayにGeminiカスタムモデルが使えるようになった**
   - 検索クエリ例: "CarPlay Gemini Japan launch", "Apple CarPlay Google Gemini Japan"

4. **Google MapsでGeminiが使えるようになった**
   - 検索クエリ例: "Google Maps Gemini feature launch", "Google Maps AI Gemini"

## 判定基準
- 過去24時間以内の情報のみ対象
- 公式発表・主要メディアの報道が確認できる場合のみ「発生」と判定
- 噂・予測・過去の記事は「未発生」として扱う

## 出力フォーマット（必ずこのJSON形式で回答）

```json
{{
  "check_date": "{today_jst}",
  "results": [
    {{
      "event_id": "claude_external_ssd",
      "description": "ClaudeAIが外部SSDにアクセスできるようになった",
      "occurred": false,
      "confidence": "high",
      "summary": "検索結果の要約（日本語・2〜3文）",
      "sources": []
    }},
    {{
      "event_id": "siri_gemini_model",
      "description": "SiriのファウンデーションモデルがGeminiカスタムモデルになった",
      "occurred": false,
      "confidence": "high",
      "summary": "検索結果の要約（日本語・2〜3文）",
      "sources": []
    }},
    {{
      "event_id": "carplay_gemini_japan",
      "description": "日本で、CarPlayにGeminiカスタムモデルが使えるようになった",
      "occurred": false,
      "confidence": "high",
      "summary": "検索結果の要約（日本語・2〜3文）",
      "sources": []
    }},
    {{
      "event_id": "google_maps_gemini",
      "description": "Google MapsでGeminiが使えるようになった",
      "occurred": false,
      "confidence": "high",
      "summary": "検索結果の要約（日本語・2〜3文）",
      "sources": []
    }}
  ]
}}
```

必ずウェブ検索を実行してから回答してください。JSONのみを返してください（コードブロック含む）。
"""

    response = client.messages.create(
        model="claude-opus-4-6",
        max_tokens=4096,
        tools=[
            {
                "type": "web_search_20250305",
                "name": "web_search",
                "max_uses": 12,
            }
        ],
        messages=[{"role": "user", "content": prompt}],
    )

    # テキストブロックを結合
    text = ""
    for block in response.content:
        if hasattr(block, "text"):
            text += block.text

    # JSONを抽出
    json_match = re.search(r"```(?:json)?\s*(\{[\s\S]*?\})\s*```", text)
    if not json_match:
        json_match = re.search(r"(\{[\s\S]*\"results\"[\s\S]*\})", text)

    if not json_match:
        print(f"[ERROR] JSONを解析できませんでした。レスポンス:\n{text[:500]}", file=sys.stderr)
        return []

    try:
        data = json.loads(json_match.group(1))
        return data.get("results", [])
    except json.JSONDecodeError as e:
        print(f"[ERROR] JSONデコードエラー: {e}", file=sys.stderr)
        return []


# ── Slack通知 ────────────────────────────────────────────────────────────────

def build_slack_message(detected: list[dict]) -> str:
    """検知された事象からSlack通知メッセージを作成する。"""
    now_jst = datetime.now(JST).strftime("%Y年%m月%d日 %H:%M")

    lines = [
        f"*:rotating_light: AIニュースアラート*　{now_jst} JST",
        "",
        "以下の事象が確認されました：",
        "",
    ]

    for item in detected:
        lines.append(f"*■ {item['description']}*")
        if item.get("summary"):
            lines.append(item["summary"])
        if item.get("sources"):
            for src in item["sources"][:2]:
                lines.append(f"　• {src}")
        lines.append("")

    return "\n".join(lines).strip()


def send_slack_notification(message: str) -> bool:
    """
    `claude` CLI をサブプロセスで呼び出し、Slack MCP ツール経由で通知を送信する。
    Slack connector UUID: 68777cf7-90e3-4908-b3e2-c48952bb8e38
    """
    prompt = (
        f"以下のメッセージをSlackの #general チャンネルに送信してください。"
        f"Slack connector UUID は {SLACK_CONNECTOR_UUID} です。"
        f"メッセージ本文（そのまま送信）:\n\n{message}"
    )

    try:
        result = subprocess.run(
            ["claude", "--print", "-p", prompt],
            capture_output=True,
            text=True,
            timeout=120,
        )
        if result.returncode != 0:
            print(f"[ERROR] claude CLI 失敗 (code {result.returncode}):\n{result.stderr}", file=sys.stderr)
            return False
        print(f"[INFO] Slack通知送信完了:\n{result.stdout.strip()}")
        return True
    except FileNotFoundError:
        print("[ERROR] `claude` コマンドが見つかりません。Claude Code CLI がインストールされているか確認してください。", file=sys.stderr)
        return False
    except subprocess.TimeoutExpired:
        print("[ERROR] claude CLI がタイムアウトしました。", file=sys.stderr)
        return False


# ── メイン ───────────────────────────────────────────────────────────────────

def main() -> int:
    now_jst = datetime.now(JST).strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{now_jst} JST] 日次AIニュース監視を開始します...")

    # ニュースチェック
    results = check_events()
    if not results:
        print("[WARN] チェック結果が空です。APIエラーの可能性があります。")
        return 1

    # 発生した事象を抽出（confidence が high or medium のみ）
    detected = [
        r for r in results
        if r.get("occurred") is True and r.get("confidence", "low") in ("high", "medium")
    ]

    # 結果サマリーを出力
    print("\n--- チェック結果 ---")
    for r in results:
        status = "✓ 検知" if r in detected else "✗ 未検知"
        print(f"  {status}: {r.get('description', r.get('event_id'))}")
    print("-------------------\n")

    if not detected:
        print("本日は対象事象が発生していません。Slack通知はスキップします。")
        return 0

    # Slack通知
    message = build_slack_message(detected)
    print(f"[INFO] {len(detected)} 件の事象を検知。Slack に通知します...")
    success = send_slack_notification(message)
    return 0 if success else 1


if __name__ == "__main__":
    sys.exit(main())
