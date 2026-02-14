"""
Personal Email Intelligence Agent — Main Pipeline Orchestrator.

This is the entry point for the daily briefing pipeline.
It ties together all three stages:

    authenticate → fetch → clean → summarize → deliver

Execution:
    python main.py

The pipeline is designed to be stateless and idempotent.
On any uncaught failure, it attempts to send a Telegram error alert
before exiting with a non-zero code.
"""

import sys
import argparse

from src.gmail.fetcher import fetch_unread_emails
from src.processing.cleaner import clean_emails
from src.processing.summarizer import summarize_emails
from src.delivery.telegram_bot import send_message, send_error_alert
from src.utils import setup_logger

logger = setup_logger("mailbot.main")


def run_pipeline(test_mode: bool = False) -> None:
    """
    Execute the full email intelligence pipeline:

    1. Fetch unread emails from Gmail (last 24h, no promos/spam).
    2. Clean HTML, truncate bodies, cap email count.
    3. Summarize via Gemini 1.5 Flash (or fallback to subjects).
    4. Deliver briefing via Telegram.

    Args:
        test_mode: If True, limit processing to 5 emails for verification.

    Raises:
        Exception: Re-raises any unhandled error after sending
                   a Telegram alert.
    """
    logger.info("=" * 60)
    if test_mode:
        logger.info("🧪 RUNNING IN TEST MODE (Limit: 5 emails)")
    logger.info("🚀 Starting Email Intelligence Agent pipeline...")
    logger.info("=" * 60)

    # ── Stage 1: Fetch ──
    logger.info("📥 Stage 1/4: Fetching unread emails...")
    emails = fetch_unread_emails()
    
    if test_mode:
        logger.info("   → Found %d unread emails (processing only top 5).", len(emails))
        emails = emails[:5]
    else:
        logger.info("   → Found %d unread emails.", len(emails))
    
    if not emails and test_mode:
        logger.warning("   ⚠️ No unread emails found even for test mode.")

    # ── Stage 2: Clean ──
    logger.info("🧹 Stage 2/4: Cleaning email content...")
    cleaned_emails = clean_emails(emails)
    logger.info("   → %d emails after cleaning.", len(cleaned_emails))

    # ── Stage 3: Summarize ──
    logger.info("🧠 Stage 3/4: Generating AI summary...")
    briefing = summarize_emails(cleaned_emails)
    
    if test_mode:
        logger.info("-" * 40)
        logger.info("🧪 TEST MODE OUTPUT:\n%s", briefing)
        logger.info("-" * 40)

    logger.info("   → Briefing generated (%d chars).", len(briefing))

    # ── Stage 4: Deliver ──
    logger.info("📤 Stage 4/4: Delivering via Telegram...")
    send_message(briefing)

    logger.info("=" * 60)
    logger.info("✅ Pipeline completed successfully!")
    logger.info("=" * 60)


def main() -> None:
    """
    Entry point with top-level error handling.
    On failure, sends a Telegram error alert before exiting.
    """
    parser = argparse.ArgumentParser(description="Run the Email Intelligence Agent.")
    parser.add_argument(
        "--test",
        action="store_true",
        help="Run in test mode (process only 5 emails, verbose logging).",
    )
    args = parser.parse_args()

    try:
        run_pipeline(test_mode=args.test)
    except Exception as e:
        logger.critical("❌ Pipeline failed: %s", e, exc_info=True)

        # Attempt to notify via Telegram
        send_error_alert(str(e))

        sys.exit(1)


if __name__ == "__main__":
    main()
