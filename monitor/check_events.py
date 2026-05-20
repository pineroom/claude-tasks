#!/usr/bin/env python3
"""
Daily tech event monitoring script.
Searches for specific AI/tech events and sends Slack notifications when detected.
Runs daily at 11 AM JST via GitHub Actions.
"""

import os
import json
import re
import sys
import requests
from datetime import datetime, timezone, timedelta
import anthropic

EVENTS_TO_MONITOR = [
    {
        "id": "claude_ssd",
        "description": "ClaudeAIが外部SSDにアクセスできるようになった",
        "queries": [
            "Claude AI external SSD file system access announcement",
            "Anthropic Claude local file SSD storage access new feature 2025",
            "Claude AI computer use external drive SSD",
        ],
    },
    {
        "id": "siri_gemini",
        "description": "SiriのファウンデーションモデルがGeminiカスタムモデルになった",
        "queries": [
            "Siri foundation model Gemini custom model Apple Google",
            "Apple Siri powered by Google Gemini announcement",
            "Siri Gemini AI integration deal partnership 2025",
        ],
    },
    {
        "id": "carplay_gemini_japan",
        "description": "日本で、CarPlayにGeminiカスタムモデルが使えるようになった",
        "queries": [
            "CarPlay Gemini AI Japan launch release",
            "Apple CarPlay Google Gemini Japan available",
            "CarPlay Gemini 日本 リリース 提供開始",
        ],
    },
    {
        "id": "google_maps_gemini",
        "description": "Google MapsでGeminiが使えるようになった",
        "queries": [
            "Google Maps Gemini AI integration launch release",
            "Google Maps Gemini feature available announcement",
            "Google Maps AI Gemini navigation update 2025",
        ],
    },
]

JST = timezone(timedelta(hours=9))


def search_with_ddg(query: str, max_results: int = 5) -> list[dict]:
    """Search using DuckDuckGo HTML (no API key required)."""
    try:
        from duckduckgo_search import DDGS
        with DDGS() as ddgs:
            return list(ddgs.text(query, max_results=max_results, timelimit="w"))
    except Exception as e:
        print(f"  Search error for '{query}': {e}", file=sys.stderr)
        return []


def gather_search_results(event: dict) -> list[dict]:
    results = []
    seen_urls = set()
    for query in event["queries"]:
        for r in search_with_ddg(query, max_results=5):
            url = r.get("href", "")
            if url not in seen_urls:
                seen_urls.add(url)
                results.append(r)
    return results[:15]  # cap to avoid huge prompts


def analyze_with_claude(event: dict, search_results: list[dict]) -> dict:
    client = anthropic.Anthropic()

    if not search_results:
        return {"occurred": False, "confidence": "low", "summary": "検索結果なし", "source_url": ""}

    results_text = "\n\n".join([
        f"タイトル: {r.get('title', '')}\nURL: {r.get('href', '')}\n概要: {r.get('body', '')}"
        for r in search_results
    ])

    today_jst = datetime.now(JST).strftime("%Y-%m-%d")

    prompt = f"""今日の日付（JST）: {today_jst}

以下の検索結果を確認し、「{event['description']}」という事象が**今週（{today_jst}から過去7日以内）**に実際に発生・発表されたかどうかを判断してください。

重要な判断基準:
- 公式発表・信頼できるニュースソースに基づいていること
- 今週以内の新しい情報であること（古いニュースや噂は除外）
- 「予定」「検討中」「噂」は occurred: false とすること
- 実際にリリース・提供開始・正式発表されたものだけ occurred: true とすること

検索結果:
{results_text}

以下のJSON形式のみで回答してください（他のテキスト不要）:
{{
  "occurred": true または false,
  "confidence": "high" または "medium" または "low",
  "summary": "事象の概要（日本語、2〜3文）",
  "source_url": "最も信頼できるソースのURL（なければ空文字）"
}}"""

    message = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=600,
        messages=[{"role": "user", "content": prompt}],
    )

    response_text = message.content[0].text.strip()
    json_match = re.search(r'\{[\s\S]*\}', response_text)
    if json_match:
        try:
            return json.loads(json_match.group())
        except json.JSONDecodeError:
            pass

    return {"occurred": False, "confidence": "low", "summary": "解析エラー", "source_url": ""}


def send_slack_notification(detected_events: list[dict]) -> None:
    webhook_url = os.environ.get("SLACK_WEBHOOK_URL")
    if not webhook_url:
        print("WARNING: SLACK_WEBHOOK_URL not set. Skipping Slack notification.", file=sys.stderr)
        print("Detected events:", json.dumps(detected_events, ensure_ascii=False, indent=2))
        return

    today_jst = datetime.now(JST).strftime("%Y-%m-%d")

    blocks = [
        {
            "type": "header",
            "text": {
                "type": "plain_text",
                "text": "🔔 Tech モニタリング - 新着情報検出",
                "emoji": True,
            },
        },
        {
            "type": "section",
            "text": {
                "type": "mrkdwn",
                "text": f"*{today_jst}* の定期チェック（毎朝11時 JST）で以下の事象が検出されました：",
            },
        },
        {"type": "divider"},
    ]

    for ev in detected_events:
        analysis = ev["analysis"]
        confidence_label = {"high": "🟢 高", "medium": "🟡 中", "low": "🔴 低"}.get(
            analysis.get("confidence", "low"), "不明"
        )
        source_text = (
            f"\n<{analysis['source_url']}|ソースを見る>"
            if analysis.get("source_url")
            else ""
        )
        blocks.append(
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": (
                        f"✅ *{ev['description']}*\n"
                        f"{analysis.get('summary', '')}"
                        f"{source_text}\n"
                        f"_信頼度: {confidence_label}_"
                    ),
                },
            }
        )
        blocks.append({"type": "divider"})

    payload = {
        "text": f"Tech モニタリング: {len(detected_events)}件の事象を検出しました",
        "blocks": blocks,
    }

    resp = requests.post(webhook_url, json=payload, timeout=10)
    resp.raise_for_status()
    print(f"Slack notification sent (HTTP {resp.status_code})")


def main() -> None:
    now_jst = datetime.now(JST)
    print(f"=== Monitoring started: {now_jst.strftime('%Y-%m-%d %H:%M JST')} ===")

    detected_events = []

    for event in EVENTS_TO_MONITOR:
        print(f"\nChecking: {event['description']}")
        results = gather_search_results(event)
        print(f"  Found {len(results)} unique search results")

        analysis = analyze_with_claude(event, results)
        print(f"  Result: occurred={analysis.get('occurred')}, confidence={analysis.get('confidence')}")

        if analysis.get("occurred") and analysis.get("confidence") in ("high", "medium"):
            print(f"  *** DETECTED ***")
            detected_events.append({"description": event["description"], "analysis": analysis})
        else:
            print(f"  Not detected (or low confidence)")

    print(f"\n=== Summary: {len(detected_events)} event(s) detected ===")

    if detected_events:
        send_slack_notification(detected_events)
    else:
        print("No qualifying events detected. No Slack notification sent.")


if __name__ == "__main__":
    main()
