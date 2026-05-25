#!/usr/bin/env python3
"""
AI/テクノロジー事象モニタリングエージェント
毎朝11時（日本時間）に実行し、監視対象の事象を検索してSlackに通知する
"""

import os
import json
import sys
import requests
from datetime import datetime, timezone, timedelta
import anthropic

JST = timezone(timedelta(hours=9))
SLACK_CHANNEL_ID = "C02NBM6FA"

MONITORING_TARGETS = [
    {
        "name": "ClaudeAIが外部SSDにアクセスできるようになった",
        "queries": [
            "Claude AI external SSD access Anthropic announcement",
            '"Claude Code" external storage SSD access feature',
        ],
    },
    {
        "name": "SiriのファウンデーションモデルがGeminiカスタムモデルになった",
        "queries": [
            "Siri foundation model Gemini custom Apple announcement",
            "Apple Siri Gemini integration official announcement",
        ],
    },
    {
        "name": "日本でCarPlayにGeminiカスタムモデルが使えるようになった",
        "queries": [
            "CarPlay Gemini Japan availability launch",
            "Apple CarPlay Gemini custom model Japan release",
        ],
    },
    {
        "name": "Google MapsでGeminiが使えるようになった",
        "queries": [
            "Google Maps Gemini integration launch release",
            "Google Maps Gemini feature available",
        ],
    },
]


def brave_search(query: str) -> list[dict]:
    api_key = os.environ["BRAVE_API_KEY"]
    response = requests.get(
        "https://api.search.brave.com/res/v1/web/search",
        headers={
            "Accept": "application/json",
            "Accept-Encoding": "gzip",
            "X-Subscription-Token": api_key,
        },
        params={"q": query, "count": 5, "freshness": "pd"},
        timeout=30,
    )
    response.raise_for_status()
    data = response.json()
    results = data.get("web", {}).get("results", [])
    return [
        {
            "title": r.get("title", ""),
            "url": r.get("url", ""),
            "description": r.get("description", ""),
            "age": r.get("age", ""),
        }
        for r in results[:5]
    ]


def send_slack_message(text: str) -> dict:
    token = os.environ["SLACK_BOT_TOKEN"]
    response = requests.post(
        "https://slack.com/api/chat.postMessage",
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        },
        json={"channel": SLACK_CHANNEL_ID, "text": text},
        timeout=30,
    )
    response.raise_for_status()
    result = response.json()
    if not result.get("ok"):
        raise RuntimeError(f"Slack API error: {result.get('error')}")
    return result


def handle_tool(tool_name: str, tool_input: dict) -> str:
    if tool_name == "web_search":
        try:
            results = brave_search(tool_input["query"])
            print(f"  検索完了: {tool_input['query']!r} → {len(results)}件")
            return json.dumps(results, ensure_ascii=False)
        except Exception as e:
            print(f"  検索エラー: {e}", file=sys.stderr)
            return json.dumps({"error": str(e)})

    if tool_name == "send_slack_notification":
        try:
            result = send_slack_message(tool_input["message"])
            print("  Slack通知送信完了")
            return json.dumps({"success": True, "ts": result.get("ts")})
        except Exception as e:
            print(f"  Slack送信エラー: {e}", file=sys.stderr)
            return json.dumps({"error": str(e)})

    return json.dumps({"error": f"Unknown tool: {tool_name}"})


def run():
    client = anthropic.Anthropic()
    today = datetime.now(JST).strftime("%Y年%m月%d日")

    tools = [
        {
            "name": "web_search",
            "description": "Web検索を行い、最新ニュース・公式発表を取得します。",
            "input_schema": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "検索クエリ（英語推奨）"}
                },
                "required": ["query"],
            },
        },
        {
            "name": "send_slack_notification",
            "description": "Slackの#generalチャンネルに通知を送ります。事象が確認された場合のみ使用してください。",
            "input_schema": {
                "type": "object",
                "properties": {
                    "message": {"type": "string", "description": "送信するメッセージ本文"}
                },
                "required": ["message"],
            },
        },
    ]

    all_queries = [q for t in MONITORING_TARGETS for q in t["queries"]]
    targets_text = "\n".join(
        f"{i+1}. {t['name']}" for i, t in enumerate(MONITORING_TARGETS)
    )

    system = f"""あなたはAI/テクノロジー事象の監視エージェントです。今日の日付は{today}です。

以下の4つの事象が本日または昨日以降に公式に発表・報道されたかをWeb検索で確認し、確認された場合のみSlackの#generalチャンネルに通知してください。

監視対象：
{targets_text}

判断基準：
- 通知する：公式ブログ・プレスリリース・信頼性の高いメディア（The Verge, TechCrunch, 9to5Mac, Wired, 日経, Impress等）による報道
- 通知しない：噂・リーク・予測・投機的記事・2日以上前の古い情報
- 何も確認できなかった場合はSlack通知不要"""

    user_msg = f"""以下の検索クエリを順番に実行して、監視対象の事象が発生したか確認してください：

{chr(10).join(f'- {q}' for q in all_queries)}

確認後、発生が認められた事象があれば以下フォーマットでSlackに通知してください（複数あれば1メッセージにまとめる）：

🚨 AI/テクノロジー監視アラート（{today}）

以下の事象の発生が確認されました：

【事象1】
📌 {{事象名}}
📰 概要：{{2〜3文で説明}}
🔗 情報源：{{ソースURL}}

---（複数の場合は追記）

何も確認されなければSlack通知は不要です。"""

    messages = [{"role": "user", "content": user_msg}]

    print(f"監視エージェント開始 ({today})")

    for iteration in range(1, 30):
        response = client.messages.create(
            model="claude-opus-4-7",
            max_tokens=4096,
            system=[
                {
                    "type": "text",
                    "text": system,
                    "cache_control": {"type": "ephemeral"},
                }
            ],
            tools=tools,
            messages=messages,
        )

        messages.append({"role": "assistant", "content": response.content})

        if response.stop_reason == "end_turn":
            print(f"完了（{iteration}イテレーション）")
            break

        if response.stop_reason == "tool_use":
            tool_results = []
            for block in response.content:
                if block.type == "tool_use":
                    result = handle_tool(block.name, block.input)
                    tool_results.append(
                        {
                            "type": "tool_result",
                            "tool_use_id": block.id,
                            "content": result,
                        }
                    )
            messages.append({"role": "user", "content": tool_results})
        else:
            print(f"予期しないstop_reason: {response.stop_reason}", file=sys.stderr)
            break
    else:
        print("警告: 最大イテレーション数に達しました", file=sys.stderr)


if __name__ == "__main__":
    run()
