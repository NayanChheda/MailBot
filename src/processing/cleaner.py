"""
Email Content Cleaner Module.

Handles:
- Stripping HTML tags to reduce token usage.
- Truncating individual emails beyond the character threshold.
- Capping total emails when the overflow threshold is exceeded.

References:
- FR-05: Clean HTML tags to reduce token usage.
- Risk: Context Limit → truncate emails > 5,000 chars; cap at 20 if > 50.
"""

import re

from bs4 import BeautifulSoup

from src.config import (
    MAX_EMAIL_BODY_CHARS,
    MAX_EMAILS_TO_SUMMARIZE,
    EMAIL_OVERFLOW_THRESHOLD,
)
from src.utils import setup_logger

logger = setup_logger("mailbot.processing.cleaner")


def strip_html(html_content: str) -> str:
    """
    Remove all HTML tags from an email body and return clean text.

    Preserves meaningful whitespace while collapsing excessive
    blank lines down to single newlines.

    Args:
        html_content: Raw HTML string from an email body.

    Returns:
        Clean plain-text string.
    """
    if not html_content:
        return ""

    soup = BeautifulSoup(html_content, "html.parser")

    # Remove script and style elements entirely
    for element in soup(["script", "style", "head"]):
        element.decompose()

    text = soup.get_text(separator="\n")

    # Collapse multiple blank lines into single newlines
    text = re.sub(r"\n{3,}", "\n\n", text)

    # Strip leading/trailing whitespace from each line
    lines = [line.strip() for line in text.splitlines()]
    text = "\n".join(line for line in lines if line)

    return text.strip()


def truncate_body(body: str, max_chars: int = MAX_EMAIL_BODY_CHARS) -> str:
    """
    Truncate an email body to a maximum number of characters.
    Appends a marker if truncation occurred.

    Args:
        body: Email body text.
        max_chars: Maximum allowed characters.

    Returns:
        Truncated body string.
    """
    if len(body) <= max_chars:
        return body

    truncated = body[:max_chars].rsplit(" ", 1)[0]  # Cut at word boundary
    logger.debug("Truncated email body from %d to %d chars.", len(body), len(truncated))
    return truncated + "\n... [truncated]"


def prioritize_emails(emails: list[dict]) -> list[dict]:
    """
    If the number of emails exceeds the overflow threshold,
    keep only the top N emails prioritized by sender importance.

    Priority heuristic:
    1. Emails with 'Re:' or 'Fwd:' in the subject (conversation threads).
    2. Emails from non-noreply senders.
    3. Remaining emails in original order.

    Args:
        emails: List of email dicts.

    Returns:
        Prioritized (and possibly reduced) list of email dicts.
    """
    if len(emails) <= EMAIL_OVERFLOW_THRESHOLD:
        return emails

    logger.warning(
        "Email count (%d) exceeds threshold (%d). Prioritizing top %d.",
        len(emails),
        EMAIL_OVERFLOW_THRESHOLD,
        MAX_EMAILS_TO_SUMMARIZE,
    )

    def priority_score(email: dict) -> int:
        score = 0
        subject = email.get("subject", "").lower()
        sender = email.get("sender", "").lower()

        # Conversation threads get higher priority
        if subject.startswith("re:") or subject.startswith("fwd:"):
            score += 2

        # Non-automated senders get higher priority
        if "noreply" not in sender and "no-reply" not in sender:
            score += 1

        return score

    sorted_emails = sorted(emails, key=priority_score, reverse=True)
    return sorted_emails[:MAX_EMAILS_TO_SUMMARIZE]


def clean_emails(emails: list[dict]) -> list[dict]:
    """
    Full cleaning pipeline for a list of email dicts:
    1. Strip HTML from body.
    2. Truncate long bodies.
    3. Cap total count if overflow threshold is exceeded.

    Args:
        emails: List of raw email dicts from the fetcher.

    Returns:
        Cleaned and possibly reduced list of email dicts.
    """
    if not emails:
        logger.info("No emails to clean.")
        return []

    cleaned = []
    for email in emails:
        body = email.get("body", "")

        # Step 1: Strip HTML
        body = strip_html(body)

        # Step 2: Truncate
        body = truncate_body(body)

        cleaned.append({
            **email,
            "body": body,
        })

    # Step 3: Prioritize if too many
    cleaned = prioritize_emails(cleaned)

    logger.info("Cleaned %d emails (from %d original).", len(cleaned), len(emails))
    return cleaned
