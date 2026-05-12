#!/usr/bin/env python3
"""
毎朝11時（JST）にAI関連の特定イベントをWeb検索し、
検出時に Slack #general へ通知するスケジュールエージェント。
"""

import os
import json
import datetime
from typing import Any

import anthropic
from duckduckgo_search import DDGS
import requests

# ---------------------------------------------------------------------------
# 設定
# ---------------------------------------------------------------------------
SLACK_WEBHOOK_URL = os.environ.get("SLACK_WEBHOOK_URL", "")
ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY", "")
MODEL = "claude-opus-4-7"

WATCH_EVENTS = [
    "Claude AI（Anthropic）が外部SSDや外部ストレージデバイスにアクセスできるようになった",
    "SiriのファウンデーションモデルがGeminiカスタムモデルに変更された",
    "日本でCarPlayにGeminiカスタムモデルが使えるようになった",
    "Google MapsでGeminiが使えるようになった（日本または全世界）",
]

SEARCH_QUERIES = [
    "Claude AI external SSD access file system 2025 2026",
    "Siri Gemini foundation model custom 2025 2026",
    "CarPlay Gemini Japan 2025 2026",
    "Google Maps Gemini integration 2025 2026",
]

# ---------------------------------------------------------------------------
# ツール定義（Claude が呼び出す）
# ---------------------------------------------------------------------------
tools = [
    {
        "name": "web_search",
        "description": "指定クエリでWeb検索を行い、最新ニュースの一覧を返す。",
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "検索クエリ（英語推奨）"},
                "max_results": {"type": "integer", "description": "最大取得件数 (default: 8)", "default": 8},
            },
            "required": ["query"],
        },
    },
    {
        "name": "notify_slack",
        "description": "Slack #general チャンネルへメッセージを送信する。イベントが確認されたときのみ呼び出すこと。",
        "input_schema": {
            "type": "object",
            "properties": {
                "message": {"type": "string", "description": "送信するメッセージ（日本語可）"},
            },
            "required": ["message"],
        },
    },
]


# ---------------------------------------------------------------------------
# ツール実装
# ---------------------------------------------------------------------------
def web_search(query: str, max_results: int = 8) -> list[dict]:
    results = []
    try:
        with DDGS() as ddgs:
            for r in ddgs.text(query, max_results=max_results):
                results.append({
                    "title": r.get("title", ""),
                    "url": r.get("href", ""),
                    "snippet": r.get("body", ""),
                })
    except Exception as e:
        results = [{"error": str(e)}]
    return results


def notify_slack(message: str) -> dict:
    if not SLACK_WEBHOOK_URL:
        print("[WARN] SLACK_WEBHOOK_URL が未設定のため、Slack通知をスキップします。")
        return {"ok": False, "reason": "SLACK_WEBHOOK_URL not set"}

    payload = {
        "text": message,
        "username": "AIニュース監視Bot",
        "icon_emoji": ":newspaper:",
    }
    resp = requests.post(SLACK_WEBHOOK_URL, json=payload, timeout=10)
    return {"ok": resp.status_code == 200, "status": resp.status_code}


def handle_tool_call(name: str, tool_input: dict[str, Any]) -> str:
    if name == "web_search":
        result = web_search(tool_input["query"], tool_input.get("max_results", 8))
        return json.dumps(result, ensure_ascii=False)
    if name == "notify_slack":
        result = notify_slack(tool_input["message"])
        return json.dumps(result, ensure_ascii=False)
    return json.dumps({"error": f"Unknown tool: {name}"})


# ---------------------------------------------------------------------------
# エージェントループ
# ---------------------------------------------------------------------------
def run_agent() -> None:
    client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)

    today = datetime.date.today().strftime("%Y年%m月%d日")
    events_list = "\n".join(f"  {i+1}. {e}" for i, e in enumerate(WATCH_EVENTS))
    queries_hint = "\n".join(f"  - {q}" for q in SEARCH_QUERIES)

    system_prompt = f"""あなたはAI業界のニュース監視エージェントです。
今日の日付は {today} です。

以下の4つのイベントが実際に発生したかどうかを、web_search ツールを使って調査してください。
各イベントについて必ず検索を行い、信頼できるソース（公式ブログ、主要メディア等）を確認してください。

【監視対象イベント】
{events_list}

【推奨検索クエリ（参考）】
{queries_hint}

【判断基準】
- 2025年以降の新しい情報であること
- 公式発表または信頼性の高いメディアの報道であること
- 「噂」「リーク」「未確認」ではなく、実際にリリース・実装済みであること

【行動ルール】
- いずれかのイベントが確認できた場合 → notify_slack ツールを呼び出し、#general へ通知する
  - 通知メッセージには「どのイベントが発生したか」「ソースURL」「概要」を含めること
  - 複数のイベントが確認できた場合はまとめて1通知にすること
- 何も確認できなかった場合 → notify_slack は呼び出さず、調査結果を日本語でサマリーするだけ

調査が完了したら、各イベントの調査結果を日本語でまとめてください。"""

    messages: list[dict] = [{"role": "user", "content": "監視対象イベントの発生有無を調査し、必要なら通知してください。"}]

    print(f"[{datetime.datetime.now()}] エージェント開始")

    while True:
        response = client.messages.create(
            model=MODEL,
            max_tokens=4096,
            system=system_prompt,
            tools=tools,
            messages=messages,
        )

        # アシスタントの応答をメッセージ履歴に追加
        messages.append({"role": "assistant", "content": response.content})

        if response.stop_reason == "end_turn":
            # 最終テキスト出力を表示
            for block in response.content:
                if hasattr(block, "text"):
                    print("\n=== エージェント最終レポート ===")
                    print(block.text)
            break

        if response.stop_reason == "tool_use":
            tool_results = []
            for block in response.content:
                if block.type == "tool_use":
                    print(f"[TOOL] {block.name}({json.dumps(block.input, ensure_ascii=False)[:120]})")
                    result_str = handle_tool_call(block.name, block.input)
                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": result_str,
                    })

            messages.append({"role": "user", "content": tool_results})
        else:
            print(f"[WARN] 予期しない stop_reason: {response.stop_reason}")
            break

    print(f"[{datetime.datetime.now()}] エージェント終了")


if __name__ == "__main__":
    run_agent()
