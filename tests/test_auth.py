"""
Unit tests for Gmail OAuth authentication module.
"""

import json
from unittest.mock import patch, MagicMock
import pytest

from src.gmail.auth import (
    _load_token_from_env,
    _load_token_from_file,
    _refresh_credentials,
    authenticate,
)


class TestLoadTokenFromEnv:
    """Tests for loading credentials from GMAIL_TOKEN_JSON env var."""

    @patch.dict("os.environ", {"GMAIL_TOKEN_JSON": ""})
    def test_returns_none_when_env_empty(self):
        result = _load_token_from_env()
        assert result is None

    @patch.dict("os.environ", {}, clear=True)
    def test_returns_none_when_env_missing(self):
        result = _load_token_from_env()
        assert result is None

    @patch("src.gmail.auth.Credentials")
    @patch.dict("os.environ", {"GMAIL_TOKEN_JSON": '{"token": "test"}'})
    def test_returns_credentials_when_valid_json(self, mock_creds_class):
        mock_creds = MagicMock()
        mock_creds_class.from_authorized_user_info.return_value = mock_creds

        result = _load_token_from_env()

        assert result == mock_creds
        mock_creds_class.from_authorized_user_info.assert_called_once()

    @patch.dict("os.environ", {"GMAIL_TOKEN_JSON": "not-valid-json"})
    def test_returns_none_on_invalid_json(self):
        result = _load_token_from_env()
        assert result is None


class TestLoadTokenFromFile:
    """Tests for loading credentials from token.json file."""

    @patch("src.gmail.auth.Path")
    def test_returns_none_when_file_missing(self, mock_path_class):
        mock_path = MagicMock()
        mock_path.exists.return_value = False
        mock_path_class.return_value = mock_path

        result = _load_token_from_file()
        assert result is None

    @patch("src.gmail.auth.Credentials")
    @patch("src.gmail.auth.Path")
    def test_returns_credentials_when_file_exists(self, mock_path_class, mock_creds_class):
        mock_path = MagicMock()
        mock_path.exists.return_value = True
        mock_path_class.return_value = mock_path

        mock_creds = MagicMock()
        mock_creds_class.from_authorized_user_file.return_value = mock_creds

        result = _load_token_from_file()
        assert result == mock_creds


class TestRefreshCredentials:
    """Tests for token refresh logic."""

    def test_refresh_calls_request(self):
        mock_creds = MagicMock()
        result = _refresh_credentials(mock_creds)

        mock_creds.refresh.assert_called_once()
        assert result == mock_creds

    def test_refresh_raises_on_failure(self):
        mock_creds = MagicMock()
        mock_creds.refresh.side_effect = Exception("Refresh failed")

        with pytest.raises(Exception, match="Refresh failed"):
            _refresh_credentials(mock_creds)


class TestAuthenticate:
    """Tests for the main authenticate() function."""

    @patch("src.gmail.auth._load_token_from_file")
    @patch("src.gmail.auth._load_token_from_env")
    def test_returns_valid_env_credentials(self, mock_env, mock_file):
        mock_creds = MagicMock()
        mock_creds.valid = True
        mock_env.return_value = mock_creds

        result = authenticate()

        assert result == mock_creds
        mock_file.assert_not_called()

    @patch("src.gmail.auth._save_token")
    @patch("src.gmail.auth._refresh_credentials")
    @patch("src.gmail.auth._load_token_from_file")
    @patch("src.gmail.auth._load_token_from_env")
    def test_refreshes_expired_credentials(self, mock_env, mock_file, mock_refresh, mock_save):
        mock_creds = MagicMock()
        mock_creds.valid = False
        mock_creds.expired = True
        mock_creds.refresh_token = "refresh_token"
        mock_env.return_value = mock_creds

        refreshed_creds = MagicMock()
        refreshed_creds.valid = True
        mock_refresh.return_value = refreshed_creds

        result = authenticate()

        assert result == refreshed_creds
        mock_refresh.assert_called_once_with(mock_creds)
        mock_save.assert_called_once_with(refreshed_creds)
