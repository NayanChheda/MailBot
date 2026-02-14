"""
Unit tests for Gmail email fetcher module.
"""

from unittest.mock import patch, MagicMock
import base64

from src.gmail.fetcher import (
    _build_query,
    _extract_header,
    _decode_body,
    _extract_body,
    _parse_message,
)


class TestBuildQuery:
    """Tests for Gmail search query construction."""

    @patch("src.gmail.fetcher.get_cutoff_timestamp", return_value="2026/02/09")
    def test_builds_correct_query(self, mock_cutoff):
        query = _build_query(24)
        assert "is:unread" in query
        assert "in:inbox" in query
        assert "after:2026/02/09" in query
        assert "-category:promotions" in query
        assert "-category:spam" in query


class TestExtractHeader:
    """Tests for header extraction."""

    def test_finds_existing_header(self):
        headers = [
            {"name": "From", "value": "test@example.com"},
            {"name": "Subject", "value": "Hello"},
        ]
        assert _extract_header(headers, "From") == "test@example.com"
        assert _extract_header(headers, "Subject") == "Hello"

    def test_returns_empty_for_missing_header(self):
        headers = [{"name": "From", "value": "test@example.com"}]
        assert _extract_header(headers, "X-Missing") == ""

    def test_case_insensitive_match(self):
        headers = [{"name": "FROM", "value": "test@example.com"}]
        assert _extract_header(headers, "from") == "test@example.com"


class TestDecodeBody:
    """Tests for base64url body decoding."""

    def test_decodes_valid_base64(self):
        text = "Hello, World!"
        encoded = base64.urlsafe_b64encode(text.encode()).decode()
        assert _decode_body(encoded) == text

    def test_returns_empty_for_empty_input(self):
        assert _decode_body("") == ""
        assert _decode_body(None) == ""


class TestExtractBody:
    """Tests for recursive body extraction."""

    def test_simple_plain_text(self):
        encoded = base64.urlsafe_b64encode(b"Simple text").decode()
        payload = {
            "mimeType": "text/plain",
            "body": {"data": encoded},
        }
        assert _extract_body(payload) == "Simple text"

    def test_multipart_prefers_plain(self):
        plain = base64.urlsafe_b64encode(b"Plain version").decode()
        html = base64.urlsafe_b64encode(b"<b>HTML version</b>").decode()
        payload = {
            "mimeType": "multipart/alternative",
            "body": {},
            "parts": [
                {"mimeType": "text/plain", "body": {"data": plain}},
                {"mimeType": "text/html", "body": {"data": html}},
            ],
        }
        assert _extract_body(payload) == "Plain version"

    def test_multipart_falls_back_to_html(self):
        html = base64.urlsafe_b64encode(b"<b>HTML only</b>").decode()
        payload = {
            "mimeType": "multipart/alternative",
            "body": {},
            "parts": [
                {"mimeType": "text/html", "body": {"data": html}},
            ],
        }
        assert _extract_body(payload) == "<b>HTML only</b>"


class TestParseMessage:
    """Tests for full message parsing."""

    def test_parses_complete_message(self):
        encoded_body = base64.urlsafe_b64encode(b"Email body text").decode()
        mock_service = MagicMock()
        mock_service.users().messages().get().execute.return_value = {
            "payload": {
                "mimeType": "text/plain",
                "body": {"data": encoded_body},
                "headers": [
                    {"name": "From", "value": "sender@test.com"},
                    {"name": "Subject", "value": "Test Subject"},
                    {"name": "Date", "value": "Mon, 10 Feb 2026 08:00:00"},
                ],
            }
        }

        result = _parse_message(mock_service, "msg123")

        assert result is not None
        assert result["id"] == "msg123"
        assert result["sender"] == "sender@test.com"
        assert result["subject"] == "Test Subject"
        assert result["body"] == "Email body text"

    def test_returns_none_on_api_error(self):
        mock_service = MagicMock()
        mock_service.users().messages().get().execute.side_effect = Exception("API Error")

        result = _parse_message(mock_service, "msg_fail")
        assert result is None
