"""
Gmail Email Fetcher Module.

Handles:
- Fetching unread emails from the last 24 hours.
- Filtering out Promotions and Spam categories.
- Parsing both text/plain and text/html email bodies.

References:
- FR-02: Fetch emails only from the last 24 hours.
- FR-03: Filter out Promotions/Spam.
- FR-04: Parse text/plain and text/html bodies.
"""

import base64
from datetime import datetime, timezone, timedelta
from typing import Any

from src.gmail.auth import get_gmail_service
from src.config import EMAIL_LOOKBACK_HOURS
from src.utils import setup_logger, get_cutoff_timestamp

logger = setup_logger("mailbot.gmail.fetcher")


def _build_query(hours: int = EMAIL_LOOKBACK_HOURS) -> str:
    """
    Build a Gmail API search query for unread inbox emails
    received after the cutoff date, excluding Promotions and Spam.

    Args:
        hours: Number of hours to look back.

    Returns:
        Gmail search query string.
    """
    cutoff_date = get_cutoff_timestamp(hours)
    query = (
        f"is:unread "
        f"in:inbox "
        f"after:{cutoff_date} "
        f"-category:promotions "
        f"-category:spam"
    )
    logger.info("Gmail query: %s", query)
    return query


def _extract_header(headers: list[dict], name: str) -> str:
    """
    Extract a specific header value from Gmail message headers.

    Args:
        headers: List of header dicts from the Gmail API.
        name: Header name (case-insensitive).

    Returns:
        Header value or empty string if not found.
    """
    for header in headers:
        if header.get("name", "").lower() == name.lower():
            return header.get("value", "")
    return ""


def _decode_body(data: str) -> str:
    """
    Decode a base64url-encoded email body part.

    Args:
        data: Base64url-encoded string from the Gmail API.

    Returns:
        Decoded UTF-8 string.
    """
    if not data:
        return ""
    try:
        decoded = base64.urlsafe_b64decode(data).decode("utf-8", errors="replace")
        return decoded
    except Exception as e:
        logger.warning("Failed to decode body: %s", e)
        return ""


def _extract_body(payload: dict) -> str:
    """
    Recursively extract the email body from a Gmail message payload.

    Prefers text/plain over text/html. Handles both simple and
    multipart MIME structures.

    Args:
        payload: The 'payload' dict from a Gmail message resource.

    Returns:
        The email body as a string.
    """
    mime_type = payload.get("mimeType", "")
    body_data = payload.get("body", {}).get("data", "")
    parts = payload.get("parts", [])

    # Simple (non-multipart) message
    if not parts:
        if body_data:
            return _decode_body(body_data)
        return ""

    # Multipart: prefer text/plain, fall back to text/html
    plain_text = ""
    html_text = ""

    for part in parts:
        part_mime = part.get("mimeType", "")
        part_data = part.get("body", {}).get("data", "")

        if part_mime == "text/plain" and part_data:
            plain_text = _decode_body(part_data)
        elif part_mime == "text/html" and part_data:
            html_text = _decode_body(part_data)
        elif part.get("parts"):
            # Nested multipart (e.g., multipart/alternative inside multipart/mixed)
            nested = _extract_body(part)
            if nested:
                plain_text = plain_text or nested

    return plain_text if plain_text else html_text


def _parse_message(service, msg_id: str) -> dict[str, str] | None:
    """
    Fetch a full message by ID and parse it into a structured dict.

    Args:
        service: Gmail API service object.
        msg_id: Gmail message ID.

    Returns:
        Dict with keys: id, sender, subject, date, body.
        None if parsing fails.
    """
    try:
        msg = (
            service.users()
            .messages()
            .get(userId="me", id=msg_id, format="full")
            .execute()
        )
    except Exception as e:
        logger.warning("Failed to fetch message %s: %s", msg_id, e)
        return None

    headers = msg.get("payload", {}).get("headers", [])
    body = _extract_body(msg.get("payload", {}))

    return {
        "id": msg_id,
        "sender": _extract_header(headers, "From"),
        "subject": _extract_header(headers, "Subject"),
        "date": _extract_header(headers, "Date"),
        "body": body,
    }


def fetch_unread_emails() -> list[dict[str, str]]:
    """
    Fetch all unread emails from the last 24 hours, excluding
    Promotions and Spam.

    Returns:
        List of email dicts, each containing:
        id, sender, subject, date, body.
        Returns an empty list if no emails are found.
    """
    service = get_gmail_service()
    query = _build_query()

    emails: list[dict[str, str]] = []
    page_token = None

    while True:
        try:
            results = (
                service.users()
                .messages()
                .list(
                    userId="me",
                    q=query,
                    pageToken=page_token,
                    maxResults=100,
                )
                .execute()
            )
        except Exception as e:
            logger.error("Gmail API list request failed: %s", e)
            break

        messages = results.get("messages", [])
        if not messages:
            break

        logger.info("Fetched page with %d message IDs.", len(messages))

        for msg_meta in messages:
            parsed = _parse_message(service, msg_meta["id"])
            if parsed:
                emails.append(parsed)

        page_token = results.get("nextPageToken")
        if not page_token:
            break

    logger.info("Total emails fetched: %d", len(emails))
    return emails
