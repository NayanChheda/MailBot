"""
WhatsApp Delivery Module (Twilio Sandbox) — PLACEHOLDER.

This module is a placeholder for optional WhatsApp delivery
via the Twilio Sandbox API. It is NOT active by default.

References:
- FR-10: Secondary Channel (Optional) — WhatsApp via Twilio Sandbox.

To activate:
1. pip install twilio
2. Set TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN, and TWILIO_WHATSAPP_TO
   in your .env or GitHub Secrets.
3. Replace the placeholder logic below with actual Twilio calls.

Note from PRD: Twilio Sandbox requires re-verification every 3 days,
which makes it less reliable for automated daily use.
"""

import os
from src.utils import setup_logger

logger = setup_logger("mailbot.delivery.whatsapp")

# ── Configuration (uncomment and populate when activating) ──
# TWILIO_ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID", "")
# TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN", "")
# TWILIO_WHATSAPP_FROM = "whatsapp:+14155238886"  # Twilio Sandbox number
# TWILIO_WHATSAPP_TO = os.getenv("TWILIO_WHATSAPP_TO", "")  # Your number


def send_message(text: str) -> None:
    """
    Send a message via WhatsApp using Twilio.

    This is a PLACEHOLDER implementation. Uncomment the Twilio
    integration below when ready to activate.

    Args:
        text: Briefing message to send.
    """
    logger.warning(
        "WhatsApp delivery is not yet configured. "
        "See src/delivery/whatsapp_bot.py for setup instructions."
    )

    # ── Uncomment below to activate Twilio WhatsApp ──
    #
    # from twilio.rest import Client
    #
    # if not all([TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN, TWILIO_WHATSAPP_TO]):
    #     raise ValueError(
    #         "Twilio credentials not configured. "
    #         "Set TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN, and TWILIO_WHATSAPP_TO."
    #     )
    #
    # client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)
    #
    # message = client.messages.create(
    #     body=text,
    #     from_=TWILIO_WHATSAPP_FROM,
    #     to=TWILIO_WHATSAPP_TO,
    # )
    #
    # logger.info("WhatsApp message sent. SID: %s", message.sid)
