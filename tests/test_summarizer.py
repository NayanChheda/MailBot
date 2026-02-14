"""
Unit tests for the Gemini summarizer module.
"""

from unittest.mock import patch, MagicMock

from src.processing.summarizer import (
    _format_email_block,
    _build_zero_inbox_message,
    _build_fallback_summary,
    summarize_emails,
)


class TestFormatEmailBlock:
    """Tests for email block formatting."""

    def test_formats_single_email(self):
        emails = [{
            "sender": "alice@example.com",
            "subject": "Project Update",
            "body": "The project is on track.",
        }]
        result = _format_email_block(emails)
        assert "Email 1" in result
        assert "alice@example.com" in result
        assert "Project Update" in result
        assert "The project is on track." in result

    def test_formats_multiple_emails(self):
        emails = [
            {"sender": f"user{i}@test.com", "subject": f"Subject {i}", "body": f"Body {i}"}
            for i in range(3)
        ]
        result = _format_email_block(emails)
        assert "Email 1" in result
        assert "Email 2" in result
        assert "Email 3" in result

    def test_handles_missing_fields(self):
        emails = [{"sender": "", "subject": "", "body": ""}]
        result = _format_email_block(emails)
        assert "Unknown" in result or "Email 1" in result


class TestZeroInboxMessage:
    """Tests for the zero inbox message."""

    def test_contains_zero_inbox_marker(self):
        result = _build_zero_inbox_message()
        assert "Zero Inbox" in result
        assert "Nayan" in result


class TestFallbackSummary:
    """Tests for the fallback summary (subject-only list)."""

    def test_lists_subjects(self):
        emails = [
            {"sender": "alice@test.com", "subject": "Meeting Tomorrow"},
            {"sender": "bob@test.com", "subject": "Invoice Attached"},
        ]
        result = _build_fallback_summary(emails)
        assert "Meeting Tomorrow" in result
        assert "Invoice Attached" in result
        assert "unavailable" in result.lower()


class TestSummarizeEmails:
    """Tests for the main summarize_emails function."""

    def test_zero_inbox_when_empty(self):
        result = summarize_emails([])
        assert "Zero Inbox" in result

    @patch("src.processing.summarizer._call_gemini")
    def test_uses_gemini_when_available(self, mock_gemini):
        mock_gemini.return_value = "🔴 **Action Required**\n- Test summary"

        emails = [{"sender": "test@test.com", "subject": "Test", "body": "Body"}]
        result = summarize_emails(emails)

        assert "Action Required" in result
        mock_gemini.assert_called_once()

    @patch("src.processing.summarizer._call_gemini")
    def test_falls_back_on_gemini_failure(self, mock_gemini):
        mock_gemini.side_effect = Exception("API Down")

        emails = [{"sender": "test@test.com", "subject": "Urgent Task", "body": "Do this"}]
        result = summarize_emails(emails)

        # Should fall back to subject list
        assert "Urgent Task" in result
        assert "unavailable" in result.lower()
