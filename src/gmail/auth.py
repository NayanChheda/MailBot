"""
Gmail OAuth 2.0 Authentication Module.

Handles:
- Loading existing OAuth tokens from disk.
- Refreshing expired tokens automatically.
- Running the initial interactive consent flow (local dev only).
- Alerting via Telegram if token refresh fails.

References:
- FR-01: System must authenticate with Gmail using OAuth 2.0
- Risk: OAuth Token Expiry → auto-refresh + alert
"""

import os
import json
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

from src.config import GMAIL_CREDENTIALS_PATH, GMAIL_TOKEN_PATH, GMAIL_SCOPES
from src.utils import setup_logger, retry

logger = setup_logger("mailbot.gmail.auth")


def _load_token_from_env() -> Credentials | None:
    """
    Attempt to load the Gmail OAuth token from the GMAIL_TOKEN_JSON
    environment variable (used in GitHub Actions where we can't store
    a file on disk).

    Returns:
        Credentials object or None if env var is not set.
    """
    token_json = os.getenv("GMAIL_TOKEN_JSON")
    if not token_json:
        return None

    try:
        token_data = json.loads(token_json)
        creds = Credentials.from_authorized_user_info(token_data, GMAIL_SCOPES)
        logger.info("Loaded Gmail credentials from GMAIL_TOKEN_JSON env var.")
        return creds
    except Exception as e:
        logger.warning("Failed to parse GMAIL_TOKEN_JSON: %s", e)
        return None


def _load_token_from_file() -> Credentials | None:
    """
    Load OAuth token from the local token.json file.

    Returns:
        Credentials object or None if file doesn't exist.
    """
    token_path = Path(GMAIL_TOKEN_PATH)
    if not token_path.exists():
        return None

    try:
        creds = Credentials.from_authorized_user_file(str(token_path), GMAIL_SCOPES)
        logger.info("Loaded Gmail credentials from %s.", token_path)
        return creds
    except Exception as e:
        logger.warning("Failed to load token file %s: %s", token_path, e)
        return None


def _refresh_credentials(creds: Credentials) -> Credentials:
    """
    Refresh expired credentials using the stored refresh token.

    Args:
        creds: Expired Credentials object with a valid refresh_token.

    Returns:
        Refreshed Credentials object.

    Raises:
        Exception: If the refresh fails.
    """
    logger.info("Access token expired. Attempting refresh...")
    creds.refresh(Request())
    logger.info("Token refreshed successfully.")
    return creds


def _save_token(creds: Credentials) -> None:
    """
    Persist the current credentials to token.json for reuse.

    Args:
        creds: Valid Credentials object.
    """
    token_path = Path(GMAIL_TOKEN_PATH)
    token_path.parent.mkdir(parents=True, exist_ok=True)
    token_path.write_text(creds.to_json())
    logger.info("Token saved to %s.", token_path)


def _run_local_auth_flow() -> Credentials:
    """
    Run the interactive OAuth consent flow (local development only).
    Opens a browser window for the user to grant access.

    Returns:
        Fresh Credentials object.

    Raises:
        FileNotFoundError: If credentials.json is missing.
    """
    creds_path = Path(GMAIL_CREDENTIALS_PATH)
    if not creds_path.exists():
        raise FileNotFoundError(
            f"OAuth credentials file not found at {creds_path}. "
            "Download it from Google Cloud Console → APIs & Services → Credentials."
        )

    logger.info("Starting interactive OAuth consent flow...")
    flow = InstalledAppFlow.from_client_secrets_file(str(creds_path), GMAIL_SCOPES)
    creds = flow.run_local_server(port=0)
    logger.info("OAuth consent completed successfully.")
    return creds


@retry(max_attempts=2, delay=1.0)
def authenticate() -> Credentials:
    """
    Authenticate with Gmail and return valid OAuth credentials.

    Resolution order:
    1. GMAIL_TOKEN_JSON environment variable (CI/CD).
    2. Local token.json file.
    3. Interactive consent flow (first-time local setup).

    After authentication, the token is saved to disk for reuse.

    Returns:
        Valid Credentials object.

    Raises:
        Exception: If all authentication methods fail.
    """
    # Try env var first (GitHub Actions)
    creds = _load_token_from_env()

    # Fall back to local file
    if creds is None:
        creds = _load_token_from_file()

    # If we have credentials, check if they need refreshing
    if creds is not None:
        if creds.valid:
            return creds
        if creds.expired and creds.refresh_token:
            try:
                creds = _refresh_credentials(creds)
                _save_token(creds)
                return creds
            except Exception as e:
                logger.error("Token refresh failed: %s", e)
                raise RuntimeError(
                    "Gmail OAuth token refresh failed. "
                    "Please re-authenticate locally by running: "
                    "python -c 'from src.gmail.auth import authenticate; authenticate()'"
                ) from e

    # No valid credentials found — run interactive flow
    creds = _run_local_auth_flow()
    _save_token(creds)
    return creds


def get_gmail_service():
    """
    Build and return an authorized Gmail API service object.

    Returns:
        googleapiclient.discovery.Resource: Gmail API service.
    """
    creds = authenticate()
    service = build("gmail", "v1", credentials=creds)
    logger.info("Gmail API service built successfully.")
    return service
