"""
Centralized configuration for the Email Intelligence Agent.

Loads environment variables and defines constants/thresholds
referenced throughout the pipeline.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# ── Load .env for local development ──
load_dotenv()

# ── Project Paths ──
PROJECT_ROOT = Path(__file__).resolve().parent.parent
CREDENTIALS_DIR = PROJECT_ROOT / "credentials"

# ── Gmail OAuth ──
GMAIL_CREDENTIALS_PATH = os.getenv(
    "GMAIL_CREDENTIALS_PATH",
    str(CREDENTIALS_DIR / "credentials.json"),
)
GMAIL_TOKEN_PATH = os.getenv(
    "GMAIL_TOKEN_PATH",
    str(CREDENTIALS_DIR / "token.json"),
)
GMAIL_SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]

# ── Google Gemini ──
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = "gemini-2.5-flash"

# ── Telegram ──
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "")
TELEGRAM_API_URL = (
    f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
)

# ── Processing Thresholds ──
MAX_EMAIL_BODY_CHARS = 5_000   # Truncate individual emails beyond this length
MAX_EMAILS_TO_SUMMARIZE = 20  # If >50 emails, keep only top 20 by priority
EMAIL_OVERFLOW_THRESHOLD = 50 # Threshold that triggers the priority cap

# ── Time Window ──
EMAIL_LOOKBACK_HOURS = 24     # Fetch emails from the last N hours
