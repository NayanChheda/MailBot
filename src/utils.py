"""
Shared utility functions for the Email Intelligence Agent.

Provides logging setup, date helpers, and a retry decorator.
"""

import logging
import time
import functools
from datetime import datetime, timezone, timedelta


def setup_logger(name: str = "mailbot", level: int = logging.INFO) -> logging.Logger:
    """
    Configure and return a logger with a clean console format.

    Args:
        name: Logger name.
        level: Logging level (default: INFO).

    Returns:
        Configured Logger instance.
    """
    logger = logging.getLogger(name)
    if not logger.handlers:
        # Console Handler
        console_handler = logging.StreamHandler()
        formatter = logging.Formatter(
            "%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)

        # File Handler
        file_handler = logging.FileHandler("mailbot.log")
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)

    logger.setLevel(level)
    return logger


def get_cutoff_timestamp(hours: int = 24) -> str:
    """
    Return an RFC 3339 timestamp for `hours` ago in UTC.
    Used to build Gmail API query filters.

    Args:
        hours: Number of hours to look back.

    Returns:
        ISO-format UTC timestamp string.
    """
    cutoff = datetime.now(timezone.utc) - timedelta(hours=hours)
    return cutoff.strftime("%Y/%m/%d")


def get_greeting() -> str:
    """
    Return a time-aware greeting string based on the current local hour.

    Returns:
        A greeting like '☀️ Good Morning' or '🌙 Good Evening'.
    """
    hour = datetime.now().hour
    if hour < 12:
        return "☀️ Good Morning"
    elif hour < 17:
        return "🌤️ Good Afternoon"
    else:
        return "🌙 Good Evening"


def get_today_formatted() -> str:
    """
    Return today's date in a human-friendly format.

    Returns:
        Date string like 'Tuesday, Feb 10'.
    """
    return datetime.now().strftime("%A, %b %d")


def retry(max_attempts: int = 3, delay: float = 2.0, backoff: float = 2.0):
    """
    Decorator that retries a function on exception with exponential backoff.

    Args:
        max_attempts: Maximum number of attempts.
        delay: Initial delay between retries in seconds.
        backoff: Multiplier applied to delay after each retry.

    Returns:
        Decorated function.
    """
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            logger = logging.getLogger("mailbot")
            current_delay = delay
            for attempt in range(1, max_attempts + 1):
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    if attempt == max_attempts:
                        logger.error(
                            "Function '%s' failed after %d attempts: %s",
                            func.__name__, max_attempts, e,
                        )
                        raise
                    logger.warning(
                        "Attempt %d/%d for '%s' failed: %s. Retrying in %.1fs...",
                        attempt, max_attempts, func.__name__, e, current_delay,
                    )
                    time.sleep(current_delay)
                    current_delay *= backoff
        return wrapper
    return decorator
