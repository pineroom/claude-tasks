#!/usr/bin/env python3
"""
Daily AI news checker — monitors 4 tech events and notifies Slack #general if any occur.

Required env vars:
  ANTHROPIC_API_KEY  - Anthropic API key (model: claude-opus-4-8)
  SLACK_BOT_TOKEN    - Slack bot token (xoxb-...)
"""

import os
import sys
import json
import time
import requests
import anthropic
from datetime import date, timedelta

SLACK_CHANNEL_ID = "C02NBM6FA"  # #general

EVENTS = [
    {
        "id": "claude_ssd",
        "description": "Claude AIが外部SSDにアクセスできるようになった",
        "queries": [
            f"Claude AI external SSD file access {date.today().year}",
            f"Anthropic Claude local file system external storage {date.today().year}",
        ],
    },
    {
        "id": "siri_gemini",
        "description": "SiriのファウンデーションモデルがGeminiカスタムモデルになった",
        "queries": [
            f"Siri foundation model Gemini custom model Apple {date.today().year}",
            f"Apple Siri Gemini AI partnership {date.today().year}",
        ],
    },
    {
        "id": "carplay_gemini_japan",
        "description": "日本でCarPlayにGeminiカスタムモデルが使えるようになった",
        "queries": [
            f"CarPlay Gemini AI Japan {date.today().year}",
            f"Apple CarPlay Google Gemini Japan release {date.today().year}",
        ],
    },
    {
        "id": "google_maps_gemini",
        "description": "Google MapsでGeminiが使えるようになった",
        "queries": [
            f"Google Maps Gemini AI integration {date.today().year}",
            f"Google Maps artificial intelligence Gemini feature {date.today().year}",
        ],
    },
]


def search_ddg(query: str, max_results: int = 6) -> list[dict]:
    """Search DuckDuckGo and return results. Retries once on failure."""
    from duckduckgo_search import DDGS

    for attempt in range(2):
        try:
            with DDGS() as ddgs:
                results = list(
                    ddgs.text(
                        query,
                        max_results=max_results,
                        timelimit="m",  # last month
                    )
                )
            return results
        except Exception as e:
            if attempt == 0:
                time.sleep(3)
            else:
                print(f"    DDG search failed: {e}", file=sys.stderr)
    return []


def format_search_results(results: list[dict]) -> str:
    if not results:
        return "検索結果なし"
    lines = []
    for r in results:
        lines.append(f"タイトル: {r.get('title', '')}")
        lines.append(f"URL: {r.get('href', '')}")
        lines.append(f"概要: {r.get('body', '')}")
        lines.append("")
    return "\n".join(lines)


def check_event(client: anthropic.Anthropic, event: dict) -> tuple[bool, str]:
    """Return (detected, japanese_summary)."""
    today = date.today()
    since = (today - timedelta(days=30)).strftime("%Y-%m-%d")

    all_results = []
    for query in event["queries"]:
        all_results.extend(search_ddg(query))

    # Deduplicate by URL
    seen = set()
    unique_results = []
    for r in all_results:
        url = r.get("href", "")
        if url not in seen:
            seen.add(url)
            unique_results.append(r)

    search_text = format_search_results(unique_results[:8])

    prompt = f"""今日は{today.strftime("%Y年%m月%d日")}です。

以下のWeb検索結果（{since}以降を対象に取得）を分析して、
**このイベントが実際に発生したかどうか**を判断してください。

## 確認するイベント
{event["description"]}

## 検索結果
{search_text}

## 判断基準
- 公式プレスリリースまたは信頼性の高いテックメディア（TechCrunch, The Verge, 9to5Mac 等）が報道していること
- 「開始した」「提供開始」「リリース」など、実際の機能提供を示す内容であること
- 噂・リーク・予測・未確認情報はNOT_DETECTEDとすること

## 回答形式（必ずこの形式のみで回答）
- イベントが発生した場合: DETECTED: [日本語で60字以内の要約]
- 発生していない場合: NOT_DETECTED"""

    response = client.messages.create(
        model="claude-opus-4-8",
        max_tokens=256,
        messages=[{"role": "user", "content": prompt}],
    )

    text = response.content[0].text.strip()
    detected = text.startswith("DETECTED:")
    summary = text[len("DETECTED:"):].strip() if detected else ""
    return detected, summary


def post_to_slack(message: str) -> None:
    token = os.environ.get("SLACK_BOT_TOKEN")
    if not token:
        raise ValueError("SLACK_BOT_TOKEN is not set")

    resp = requests.post(
        "https://slack.com/api/chat.postMessage",
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        },
        json={
            "channel": SLACK_CHANNEL_ID,
            "text": message,
            "unfurl_links": False,
            "unfurl_media": False,
        },
        timeout=30,
    )
    result = resp.json()
    if not result.get("ok"):
        raise RuntimeError(f"Slack API error: {result.get('error', 'unknown')}")


def main() -> int:
    if not os.environ.get("ANTHROPIC_API_KEY"):
        print("ERROR: ANTHROPIC_API_KEY is not set", file=sys.stderr)
        return 1

    client = anthropic.Anthropic()
    today_jp = date.today().strftime("%Y年%-m月%-d日")

    print(f"=== Daily AI News Check — {today_jp} ===\n")

    detected_events: list[dict] = []

    for event in EVENTS:
        print(f"Checking: {event['description']}")
        try:
            detected, summary = check_event(client, event)
            if detected:
                detected_events.append(
                    {"description": event["description"], "summary": summary}
                )
                print(f"  DETECTED: {summary}")
            else:
                print(f"  Not detected")
        except Exception as e:
            print(f"  Error: {e}", file=sys.stderr)

    print()

    if not detected_events:
        print("No events detected. Slack notification skipped.")
        return 0

    lines = [f":bell: *AI ニュース速報 — {today_jp}*\n監視中のイベントが発生しました：\n"]
    for ev in detected_events:
        lines.append(f"• *{ev['description']}*")
        if ev["summary"]:
            lines.append(f"  └ {ev['summary']}")

    message = "\n".join(lines)

    print(f"Posting to Slack: {len(detected_events)} event(s)")
    try:
        post_to_slack(message)
        print("Slack notification sent successfully.")
    except Exception as e:
        print(f"ERROR: Failed to post to Slack: {e}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
