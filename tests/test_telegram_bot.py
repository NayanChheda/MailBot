"""
Unit tests for Telegram bot delivery module.
"""

from unittest.mock import patch, MagicMock

from src.delivery.telegram_bot import (
    _validate_config,
    _split_message,
    send_message,
    send_error_alert,
)
import pytest


class TestValidateConfig:
    """Tests for Telegram config validation."""

    @patch("src.delivery.telegram_bot.TELEGRAM_BOT_TOKEN", "")
    def test_raises_on_missing_token(self):
        with pytest.raises(ValueError, match="TELEGRAM_BOT_TOKEN"):
            _validate_config()

    @patch("src.delivery.telegram_bot.TELEGRAM_BOT_TOKEN", "valid_token")
    @patch("src.delivery.telegram_bot.TELEGRAM_CHAT_ID", "")
    def test_raises_on_missing_chat_id(self):
        with pytest.raises(ValueError, match="TELEGRAM_CHAT_ID"):
            _validate_config()

    @patch("src.delivery.telegram_bot.TELEGRAM_BOT_TOKEN", "valid_token")
    @patch("src.delivery.telegram_bot.TELEGRAM_CHAT_ID", "12345")
    def test_passes_with_valid_config(self):
        _validate_config()  # Should not raise


class TestSplitMessage:
    """Tests for message splitting."""

    def test_no_split_under_limit(self):
        text = "Short message"
        chunks = _split_message(text, max_length=100)
        assert len(chunks) == 1
        assert chunks[0] == text

    def test_splits_long_message(self):
        text = "Line one\nLine two\nLine three\nLine four"
        chunks = _split_message(text, max_length=20)
        assert len(chunks) > 1
        # All original content should be preserved
        combined = "\n".join(chunks)
        assert "Line one" in combined
        assert "Line four" in combined

    def test_splits_at_newline_boundary(self):
        text = "First line\nSecond line\nThird line"
        chunks = _split_message(text, max_length=15)
        # Should split at newlines, not mid-word
        for chunk in chunks:
            assert len(chunk) <= 15


class TestSendMessage:
    """Tests for the send_message function."""

    @patch("src.delivery.telegram_bot._send_chunk")
    @patch("src.delivery.telegram_bot._validate_config")
    def test_sends_single_chunk(self, mock_validate, mock_send):
        send_message("Hello, World!")
        mock_send.assert_called_once_with("Hello, World!")

    @patch("src.delivery.telegram_bot._send_chunk")
    @patch("src.delivery.telegram_bot._validate_config")
    def test_sends_multiple_chunks_for_long_message(self, mock_validate, mock_send):
        long_msg = "A" * 5000
        send_message(long_msg)
        assert mock_send.call_count >= 2


class TestSendErrorAlert:
    """Tests for the error alert function."""

    @patch("src.delivery.telegram_bot._send_chunk")
    @patch("src.delivery.telegram_bot._validate_config")
    def test_sends_error_alert(self, mock_validate, mock_send):
        send_error_alert("Something broke")
        mock_send.assert_called_once()
        call_args = mock_send.call_args[0][0]
        assert "Error Alert" in call_args
        assert "Something broke" in call_args
