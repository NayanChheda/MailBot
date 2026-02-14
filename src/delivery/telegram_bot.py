"""
Telegram Bot Delivery Module.

Handles:
- Sending Markdown-formatted messages via the Telegram Bot API.
- Splitting long messages that exceed Telegram's character limit.
- Error handling with descriptive logging.

References:
- FR-09: Primary Channel — Telegram Bot.
- FR-11: Message formatting must use Markdown.
"""

import requests

from src.config import TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID, TELEGRAM_API_URL
from src.utils import setup_logger, retry

logger = setup_logger("mailbot.delivery.telegram")

# Telegram message limit is 4096 characters
TELEGRAM_MAX_LENGTH = 4096


def _validate_config() -> None:
    """
    Validate that Telegram configuration is present.

    Raises:
        ValueError: If bot token or chat ID is missing.
    """
    if not TELEGRAM_BOT_TOKEN:
        raise ValueError(
            "TELEGRAM_BOT_TOKEN is not set. "
            "Add it to .env or GitHub Secrets."
        )
    if not TELEGRAM_CHAT_ID:
        raise ValueError(
            "TELEGRAM_CHAT_ID is not set. "
            "Send /start to your bot and use the getUpdates API to find your chat ID."
        )


def _split_message(text: str, max_length: int = TELEGRAM_MAX_LENGTH) -> list[str]:
    """
    Split a long message into chunks that fit within Telegram's
    character limit, breaking at newlines when possible.

    Args:
        text: Full message text.
        max_length: Maximum characters per chunk.

    Returns:
        List of message chunks.
    """
    if len(text) <= max_length:
        return [text]

    chunks = []
    while text:
        if len(text) <= max_length:
            chunks.append(text)
            break

        # Find the last newline within the limit
        split_pos = text.rfind("\n", 0, max_length)
        if split_pos == -1:
            # No newline found; hard-cut at the limit
            split_pos = max_length

        chunks.append(text[:split_pos])
        text = text[split_pos:].lstrip("\n")

    logger.info("Message split into %d chunks.", len(chunks))
    return chunks


@retry(max_attempts=3, delay=1.0)
def _send_chunk(text: str) -> dict:
    """
    Send a single text chunk to the Telegram chat.

    Args:
        text: Message text (must be within Telegram's limit).

    Returns:
        Telegram API response dict.

    Raises:
        requests.HTTPError: On non-2xx response.
    """
    payload = {
        "chat_id": TELEGRAM_CHAT_ID,
        "text": text,
        "parse_mode": "Markdown",
        "disable_web_page_preview": True,
    }

    response = requests.post(TELEGRAM_API_URL, json=payload, timeout=30)
    response.raise_for_status()

    result = response.json()
    if not result.get("ok"):
        logger.error("Telegram API error response: %s", result)
        raise RuntimeError(f"Telegram API returned error: {result}")

    return result


def _send_chunk(text: str, parse_mode: str = "Markdown") -> dict:
    """
    Send a single text chunk to the Telegram chat.

    Args:
        text: Message text (must be within Telegram's limit).
        parse_mode: 'Markdown' or None.

    Returns:
        Telegram API response dict.
    """
    payload = {
        "chat_id": TELEGRAM_CHAT_ID,
        "text": text,
        "disable_web_page_preview": True,
    }
    if parse_mode:
        payload["parse_mode"] = parse_mode

    response = requests.post(TELEGRAM_API_URL, json=payload, timeout=30)
    
    # improved error logging
    if not response.ok:
        logger.error("Telegram API failed. Status: %s, Response: %s", response.status_code, response.text)

    response.raise_for_status()
    return response.json()


def send_message(text: str) -> None:
    """
    Send a formatted briefing message to Telegram.

    Automatically splits messages that exceed the Telegram
    character limit (4096 chars).

    Falls back to plain text if Markdown parsing fails.

    Args:
        text: Full briefing message to send.
    """
    _validate_config()

    chunks = _split_message(text)

    for i, chunk in enumerate(chunks, 1):
        logger.info("Sending chunk %d/%d (%d chars)...", i, len(chunks), len(chunk))
        try:
            _send_chunk(chunk, parse_mode="Markdown")
        except requests.HTTPError as e:
            if e.response.status_code == 400:
                logger.warning("Markdown sending failed (400). Retrying as plain text...")
                _send_chunk(chunk, parse_mode=None)
            else:
                raise

    logger.info("✅ Telegram message delivered successfully.")


def send_error_alert(error_message: str) -> None:
    """
    Send an error alert to Telegram when the pipeline fails.
    Used as a last-resort notification mechanism.

    Args:
        error_message: Description of the error.
    """
    try:
        _validate_config()
        alert = (
            "🚨 **Mailbot Error Alert**\n\n"
            f"The daily briefing pipeline failed:\n\n"
            f"`{error_message}`\n\n"
            "Please check the GitHub Actions logs."
        )
        _send_chunk(alert)
        logger.info("Error alert sent to Telegram.")
    except Exception as e:
        logger.error("Failed to send error alert to Telegram: %s", e)
