"""
WhatsApp webhook handler with signature verification.
"""

import hmac
import hashlib
import logging
from typing import Dict, Any, Optional, List
from fastapi import Request, HTTPException

try:
  from .config import whatsapp_config
except ImportError:
  from whatsapp.config import whatsapp_config


logger = logging.getLogger(__name__)


class WebhookHandler:
  """Handles WhatsApp webhook verification and message processing."""

  def __init__(self):
    self.verify_token = whatsapp_config.webhook_verify_token
    self.app_secret = whatsapp_config.app_secret

  async def verify_webhook(self, request: Request) -> str:
    """
    Verify webhook during initial setup.
    Meta sends GET request with hub.mode, hub.verify_token, hub.challenge.

    Returns:
      The challenge string to echo back
    """
    params = request.query_params

    mode = params.get("hub.mode")
    token = params.get("hub.verify_token")
    challenge = params.get("hub.challenge")

    if not mode or not token:
      logger.error("Missing mode or token in webhook verification")
      raise HTTPException(status_code=400, detail="Missing parameters")

    if mode == "subscribe" and token == self.verify_token:
      logger.info("Webhook verified successfully")
      return challenge

    logger.error("Webhook verification failed - token mismatch")
    raise HTTPException(status_code=403, detail="Verification failed")

  def verify_signature(self, request_body: bytes, signature: str) -> bool:
    """
    Verify X-Hub-Signature-256 header to ensure request is from Meta.

    Args:
      request_body: Raw request body bytes
      signature: X-Hub-Signature-256 header value

    Returns:
      True if signature is valid, False otherwise
    """
    if not self.app_secret:
      logger.warning("App secret not configured, skipping signature verification")
      return True  # Allow in development

    # Signature format: sha256=<hash>
    if not signature.startswith("sha256="):
      logger.error("Invalid signature format")
      return False

    expected_signature = signature.split("sha256=")[1]

    # Calculate HMAC
    hmac_obj = hmac.new(
      self.app_secret.encode(),
      request_body,
      hashlib.sha256
    )
    calculated_signature = hmac_obj.hexdigest()

    # Compare signatures (constant-time comparison to prevent timing attacks)
    is_valid = hmac.compare_digest(calculated_signature, expected_signature)

    if not is_valid:
      logger.error("Signature verification failed")

    return is_valid

  def parse_webhook_payload(self, payload: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    Parse incoming webhook payload and extract messages.

    Returns:
      List of parsed messages with standardized format
    """
    messages = []

    try:
      # WhatsApp sends changes in this structure
      entry = payload.get("entry", [])

      for entry_item in entry:
        changes = entry_item.get("changes", [])

        for change in changes:
          value = change.get("value", {})

          # Check if it's a message event
          if "messages" not in value:
            continue

          for message in value.get("messages", []):
            parsed = self._parse_single_message(message, value)
            if parsed:
              messages.append(parsed)

    except Exception as e:
      logger.error(f"Error parsing webhook payload: {str(e)}")

    return messages

  def _parse_single_message(
    self,
    message: Dict[str, Any],
    value: Dict[str, Any]
  ) -> Optional[Dict[str, Any]]:
    """
    Parse a single message from webhook payload.

    Returns:
      Standardized message dict or None if unable to parse
    """
    try:
      # Get basic info
      from_number = message.get("from")
      message_id = message.get("id")
      timestamp = message.get("timestamp")
      message_type = message.get("type")

      if not from_number or not message_id:
        return None

      parsed = {
        "from_number": from_number,
        "message_id": message_id,
        "timestamp": timestamp,
        "message_type": message_type,
        "text_body": None,
        "button_reply_id": None,
        "list_reply_id": None,
        "list_reply_title": None
      }

      # Parse based on message type
      if message_type == "text":
        parsed["text_body"] = message.get("text", {}).get("body")

      elif message_type == "interactive":
        interactive = message.get("interactive", {})
        interactive_type = interactive.get("type")

        if interactive_type == "button_reply":
          # User clicked a button
          button_reply = interactive.get("button_reply", {})
          parsed["button_reply_id"] = button_reply.get("id")

        elif interactive_type == "list_reply":
          # User selected from list
          list_reply = interactive.get("list_reply", {})
          parsed["list_reply_id"] = list_reply.get("id")
          parsed["list_reply_title"] = list_reply.get("title")

      return parsed

    except Exception as e:
      logger.error(f"Error parsing single message: {str(e)}")
      return None

  def should_process_message(self, parsed_message: Dict[str, Any]) -> bool:
    """
    Determine if message should be processed.
    Filter out status updates, echoes, etc.

    Returns:
      True if message should be processed
    """
    # Check if we have required fields
    if not parsed_message.get("from_number") or not parsed_message.get("message_id"):
      return False

    # Check if message has content
    has_content = (
      parsed_message.get("text_body") or
      parsed_message.get("button_reply_id") or
      parsed_message.get("list_reply_id")
    )

    return has_content


# Global instance
webhook_handler = WebhookHandler()

