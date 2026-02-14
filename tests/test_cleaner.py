"""
Unit tests for email content cleaner module.
"""

from src.processing.cleaner import (
    strip_html,
    truncate_body,
    prioritize_emails,
    clean_emails,
)


class TestStripHtml:
    """Tests for HTML stripping."""

    def test_removes_basic_tags(self):
        html = "<p>Hello <b>World</b></p>"
        result = strip_html(html)
        assert "Hello" in result
        assert "World" in result
        assert "<p>" not in result
        assert "<b>" not in result

    def test_removes_script_and_style(self):
        html = "<script>alert('xss')</script><style>.x{}</style><p>Content</p>"
        result = strip_html(html)
        assert "alert" not in result
        assert "Content" in result

    def test_returns_empty_for_empty_input(self):
        assert strip_html("") == ""
        assert strip_html(None) == ""

    def test_handles_plain_text_passthrough(self):
        text = "Just plain text"
        result = strip_html(text)
        assert result == text


class TestTruncateBody:
    """Tests for body truncation."""

    def test_no_truncation_under_limit(self):
        body = "Short text"
        result = truncate_body(body, max_chars=100)
        assert result == body
        assert "[truncated]" not in result

    def test_truncates_over_limit(self):
        body = "word " * 1500  # ~7500 chars
        result = truncate_body(body, max_chars=100)
        assert len(result) <= 120  # Some margin for the marker
        assert "[truncated]" in result

    def test_truncates_at_word_boundary(self):
        body = "hello world this is a test string"
        result = truncate_body(body, max_chars=15)
        assert not result.startswith("hello world thi")  # Not mid-word


class TestPrioritizeEmails:
    """Tests for email prioritization when count exceeds threshold."""

    def test_no_change_under_threshold(self):
        emails = [{"subject": f"Email {i}", "sender": "a@b.com"} for i in range(10)]
        result = prioritize_emails(emails)
        assert len(result) == 10

    def test_caps_to_max_when_over_threshold(self):
        emails = [{"subject": f"Email {i}", "sender": "a@b.com"} for i in range(60)]
        result = prioritize_emails(emails)
        assert len(result) == 20  # MAX_EMAILS_TO_SUMMARIZE

    def test_prioritizes_reply_threads(self):
        emails = [
            {"subject": "Newsletter", "sender": "noreply@news.com"},
        ] * 55 + [
            {"subject": "Re: Important Meeting", "sender": "boss@work.com"},
        ] * 5
        result = prioritize_emails(emails)
        # Reply threads should appear first
        assert result[0]["subject"] == "Re: Important Meeting"


class TestCleanEmails:
    """Tests for the full cleaning pipeline."""

    def test_empty_list(self):
        result = clean_emails([])
        assert result == []

    def test_cleans_html_and_truncates(self):
        emails = [{
            "sender": "test@example.com",
            "subject": "Test",
            "body": "<p>" + "x" * 6000 + "</p>",
        }]
        result = clean_emails(emails)
        assert len(result) == 1
        assert "<p>" not in result[0]["body"]
        assert len(result[0]["body"]) <= 5100  # Allows for truncation marker
