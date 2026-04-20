#!/usr/bin/env python3
"""
Daily AI news monitoring agent.
Searches for specific AI events and notifies Slack #general if any are found.
Scheduled to run at 11:00 AM JST (02:00 UTC) daily.
"""

import os
import sys
import json
import datetime
import anthropic

# Slack connector UUID for #general channel
SLACK_CONNECTOR_UUID = "68777cf7-90e3-4908-b3e2-c48952bb8e38"
SLACK_CHANNEL = "#general"

# Monitoring targets: (search query, human-readable description)
MONITORING_TARGETS = [
    (
        "Claude AI external SSD access files storage 2025 2026",
        "ClaudeAIが外部SSDにアクセスできるようになった",
    ),
    (
        "Siri foundation model Gemini custom model Apple 2025 2026",
        "SiriのファウンデーションモデルがGeminiカスタムモデルになった",
    ),
    (
        "CarPlay Gemini custom model Japan Japanese 2025 2026",
        "日本で、CarPlayにGeminiカスタムモデルが使えるようになった",
    ),
    (
        "Google Maps Gemini AI feature release 2025 2026",
        "Google MapsでGeminiが使えるようになった",
    ),
]

SYSTEM_PROMPT = """You are a news monitoring agent. Your job is to determine whether a specific AI technology event has actually been officially announced or released, based on web search results.

Be strict: only report TRUE if there is clear evidence of an official announcement, press release, or confirmed news article from a reputable source. Do NOT report TRUE based on rumors, speculation, or unconfirmed reports.

Respond ONLY with valid JSON in this exact format:
{"detected": true/false, "summary": "brief explanation in Japanese (1-2 sentences)", "source": "source URL or name if available"}"""


def check_event(client: anthropic.Anthropic, query: str, description: str) -> dict:
    """Search for a specific event and return detection result."""
    today = datetime.date.today().isoformat()

    messages = [
        {
            "role": "user",
            "content": (
                f"今日は{today}です。\n\n"
                f"以下のイベントが実際に発生・発表されたかどうかをWeb検索で確認してください。\n\n"
                f"確認するイベント: {description}\n"
                f"検索クエリ: {query}\n\n"
                f"最新のニュースや公式発表を検索し、このイベントが実際に起きたかどうかをJSON形式で回答してください。"
            ),
        }
    ]

    response = client.messages.create(
        model="claude-opus-4-7",
        max_tokens=512,
        system=SYSTEM_PROMPT,
        tools=[{"type": "web_search_20250305", "name": "web_search", "max_uses": 3}],
        messages=messages,
    )

    # Extract text from the response
    result_text = ""
    for block in response.content:
        if block.type == "text":
            result_text = block.text
            break

    try:
        return json.loads(result_text)
    except json.JSONDecodeError:
        return {"detected": False, "summary": "解析エラー", "source": ""}


def send_slack_notification(client: anthropic.Anthropic, detected_events: list[dict]) -> None:
    """Send a Slack notification for detected events using the MCP connector."""
    today = datetime.date.today().strftime("%Y年%m月%d日")
    lines = [f"*【AIニュース速報】{today}*", ""]
    lines.append("以下の注目イベントが検出されました：")
    lines.append("")

    for event in detected_events:
        lines.append(f"• *{event['description']}*")
        if event.get("summary"):
            lines.append(f"  {event['summary']}")
        if event.get("source"):
            lines.append(f"  ソース: {event['source']}")
        lines.append("")

    message = "\n".join(lines)

    # Use Claude with the Slack MCP tool to send the message
    send_response = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=256,
        tools=[
            {
                "type": "mcp_20250124",
                "name": "slack_send_message",
                "server_name": "Slack",
                "server_url": f"connector://{SLACK_CONNECTOR_UUID}",
            }
        ],
        messages=[
            {
                "role": "user",
                "content": (
                    f"Slack の {SLACK_CHANNEL} チャンネルに以下のメッセージを送信してください:\n\n{message}"
                ),
            }
        ],
    )

    print(f"Slack notification sent: {send_response.stop_reason}")


def main() -> None:
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        print("ERROR: ANTHROPIC_API_KEY environment variable not set", file=sys.stderr)
        sys.exit(1)

    client = anthropic.Anthropic(api_key=api_key)

    print(f"[{datetime.datetime.now().isoformat()}] Starting daily AI news check...")

    detected_events = []

    for query, description in MONITORING_TARGETS:
        print(f"  Checking: {description}")
        result = check_event(client, query, description)

        if result.get("detected"):
            detected_events.append(
                {
                    "description": description,
                    "summary": result.get("summary", ""),
                    "source": result.get("source", ""),
                }
            )
            print(f"    -> DETECTED: {result.get('summary', '')}")
        else:
            print(f"    -> Not detected")

    if detected_events:
        print(f"\n{len(detected_events)} event(s) detected. Sending Slack notification...")
        send_slack_notification(client, detected_events)
    else:
        print("\nNo events detected. No notification sent.")

    print(f"[{datetime.datetime.now().isoformat()}] Done.")


if __name__ == "__main__":
    main()
