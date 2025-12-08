"""
Thin abstraction layer for sending WhatsApp messages.

At the moment this module only provides a stub implementation that records
messages in the database via the FastAPI endpoints but does not call any
external WhatsApp provider. It is intentionally minimal and can be extended
later to integrate with WhatsApp Cloud API, Twilio, or another provider.
"""

from typing import Any, Dict, Optional, Tuple

try:
    from . import config
except ImportError:
    import config


def send_message(
    *,
    phone_number: str,
    body_text: Optional[str],
    template_name: Optional[str],
    payload: Optional[Dict[str, Any]],
) -> Tuple[Optional[str], str, Optional[str]]:
    """
    Send a WhatsApp message using the configured provider.

    Returns a tuple of:
      - external_message_id (if known),
      - status (e.g. "queued", "sent"),
      - error_message (if any).

    For now, this function does not perform any external HTTP calls to avoid
    coupling to a specific provider and to keep this backend runnable without
    additional credentials. It always returns a "queued" status.
    """

    # The configuration is currently unused but left here for future expansion.
    _ = (
        config.WHATSAPP_API_BASE_URL,
        config.WHATSAPP_API_TOKEN,
        config.WHATSAPP_SENDER_NUMBER,
    )

    # In a real implementation, you would perform an HTTP request here and map
    # the provider's response into (external_message_id, status, error_message).
    return None, "queued", None



