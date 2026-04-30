You are a news monitoring agent. Today's date is $(date '+%Y-%m-%d'). Your job is to check whether any of the following milestone events have occurred, and notify Slack if they have.

## Events to monitor

1. **Claude AI external SSD access** – Claude AI (Anthropic's AI assistant) has gained the ability to directly access external SSDs or local storage/files outside the sandbox.
2. **Siri Gemini foundation model** – Apple has replaced or supplemented Siri's foundation model with a Gemini custom model (Google DeepMind).
3. **CarPlay Gemini in Japan** – Google Gemini custom model integration is available in Apple CarPlay specifically in Japan.
4. **Gemini in Google Maps** – Google has launched Gemini AI features inside Google Maps (available to users).

## Instructions

### Step 1: Check notification state
Read the file at `/home/user/claude-tasks/news_monitor/notified_events.json`. If it doesn't exist, treat all events as unnotified.

### Step 2: Search for each event
For each event NOT already marked as "notified: true" in the state file, perform web searches to determine whether the event has been publicly confirmed/announced. Use recent search results (focus on news from the past 30 days). Use multiple search queries per topic if needed.

Search queries to use (examples):
- Event 1: "Claude AI external SSD access" OR "Claude Anthropic local file storage access 2025 OR 2026"
- Event 2: "Siri Gemini model Apple 2025 OR 2026" OR "Apple Siri foundation model Gemini Google"
- Event 3: "CarPlay Gemini Japan 2025 OR 2026" OR "Apple CarPlay Gemini custom model Japan"
- Event 4: "Google Maps Gemini AI feature launch 2025 OR 2026" OR "Gemini Google Maps integration"

### Step 3: Evaluate results
For each event, determine: **Has this event definitively occurred?** Only mark as occurred if there is clear evidence from a credible news source (not just rumors or speculation).

### Step 4: Send Slack notifications for newly confirmed events
For each event that has newly occurred (not previously in state file as notified), send a Slack message to channel `C02NBM6FA` (#general) using this format:

```
🚨 *[NEWS ALERT]* 新しいニュースが検出されました！

*イベント:* <event name in Japanese>
*概要:* <2-3 sentence summary in Japanese of what happened, with source URL>
*確認日:* $(date '+%Y-%m-%d')
```

Japanese event names:
1. → Claude AIが外部SSDにアクセス可能に
2. → SiriのファウンデーションモデルがGeminiカスタムモデルに
3. → 日本のCarPlayでGeminiカスタムモデルが利用可能に
4. → Google MapsでGeminiが利用可能に

### Step 5: Update state file
Write an updated `/home/user/claude-tasks/news_monitor/notified_events.json` with this structure:
```json
{
  "last_checked": "YYYY-MM-DD",
  "events": {
    "claude_ssd_access": { "notified": true/false, "notified_date": "YYYY-MM-DD or null" },
    "siri_gemini_model": { "notified": true/false, "notified_date": "YYYY-MM-DD or null" },
    "carplay_gemini_japan": { "notified": true/false, "notified_date": "YYYY-MM-DD or null" },
    "gemini_google_maps": { "notified": true/false, "notified_date": "YYYY-MM-DD or null" }
  }
}
```

Only set `notified: true` for events that have definitively occurred. Once an event is marked `notified: true`, do not notify again on subsequent runs.

### Final output
Print a brief summary of: which events were checked, which were newly detected, and which Slack messages were sent.
