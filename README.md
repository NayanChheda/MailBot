# 📬 Personal Email Intelligence Agent

An automated pipeline that fetches your unread Gmail, summarizes them with **Google Gemini 1.5 Flash**, and delivers a structured morning briefing to **Telegram** — all at **$0.00 cost**.

---

## ✨ Features

- **Smart Fetching** — Pulls only unread emails from the last 24 hours, filters out Promotions & Spam.
- **AI Summarization** — Categorizes emails into 🔴 Action Required, 💼 Updates, and 📰 Read Later.
- **Zero Inbox Detection** — Sends a friendly "nothing to do" message when your inbox is clear.
- **Graceful Fallback** — If Gemini is down, delivers a subject-only list instead of failing silently.
- **Automatic Scheduling** — Runs every morning via GitHub Actions cron job.
- **Error Alerts** — Sends a Telegram notification if the pipeline fails.

---

## 📁 Project Structure

```
Mailbot/
├── .github/workflows/daily_briefing.yml   # Cron trigger (08:00 AM IST)
├── src/
│   ├── gmail/
│   │   ├── auth.py                        # OAuth 2.0 authentication
│   │   └── fetcher.py                     # Email fetching & parsing
│   ├── processing/
│   │   ├── cleaner.py                     # HTML stripping & truncation
│   │   └── summarizer.py                  # Gemini LLM summarization
│   ├── delivery/
│   │   ├── telegram_bot.py                # Telegram message delivery
│   │   └── whatsapp_bot.py                # WhatsApp placeholder (Twilio)
│   ├── config.py                          # Environment & constants
│   └── utils.py                           # Logging, dates, retry decorator
├── tests/                                 # Unit tests for all modules
├── credentials/                           # OAuth tokens (git-ignored)
├── main.py                                # Pipeline entry point
├── requirements.txt                       # Python dependencies
└── .env.example                           # Environment variable template
```

---

## 🚀 Quick Start

### Prerequisites
- Python 3.10+
- A Google Cloud project with Gmail API enabled
- A Telegram Bot (created via [@BotFather](https://t.me/BotFather))
- A Gemini API key ([Google AI Studio](https://aistudio.google.com/apikey))

### 1. Clone & Install

```bash
git clone <your-repo-url>
cd Mailbot
pip install -r requirements.txt
```

### 2. Configure Gmail OAuth

1. Go to [Google Cloud Console](https://console.cloud.google.com/) → APIs & Services → Credentials.
2. Create an OAuth 2.0 Client ID (Desktop App).
3. Download the JSON and save it as `credentials/credentials.json`.

### 3. Set Environment Variables

```bash
cp .env.example .env
# Edit .env with your actual keys:
#   GEMINI_API_KEY=...
#   TELEGRAM_BOT_TOKEN=...
#   TELEGRAM_CHAT_ID=...
```

To find your Telegram Chat ID, send `/start` to your bot, then visit:
```
https://api.telegram.org/bot<YOUR_TOKEN>/getUpdates
```

### 4. First Run (Local)

```bash
python main.py
```

On the first run, a browser window will open for Gmail OAuth consent. After granting access, `credentials/token.json` is saved automatically.

### 5. Deploy to GitHub Actions

1. Push to a **private** GitHub repo.
2. Go to Settings → Secrets and variables → Actions.
3. Add these secrets:
   - `GEMINI_API_KEY`
   - `TELEGRAM_BOT_TOKEN`
   - `TELEGRAM_CHAT_ID`
   - `GMAIL_TOKEN_JSON` — paste the contents of `credentials/token.json`
4. The workflow runs daily at 08:00 AM IST (configurable in `daily_briefing.yml`).

---

## 🧪 Running Tests

```bash
pip install pytest
pytest tests/ -v
```

---

## 📋 Sample Output

```
☀️ Good Morning, Nayan!

Here is your briefing for Tuesday, Feb 10:

🔴 Action Required
• HR (Anblicks): They need your signature on the NDA by EOD today.
• AWS Billing: Your alert for "Budget Exceeded" was triggered ($10.50).

💼 Updates
• Project Manager: The sprint meeting is moved to 3 PM.
• Jira: 3 new tickets assigned to you regarding the OCR pipeline.

📰 Read Later
• TLDR AI Newsletter: New release of Llama-3 discussed.
• Medium: "5 Ways to Optimize Python Garbage Collection."
```

---

## 🔒 Security Notes

- `credentials/` and `token.json` are in `.gitignore` — never committed.
- API keys are stored in GitHub Secrets, not in code.
- The repository should be **private**.

---

## 📜 License

Personal project — not intended for redistribution.
