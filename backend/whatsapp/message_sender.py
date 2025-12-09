"""
WhatsApp Cloud API message sender with retry logic.
"""

import requests
import time
import logging
from typing import Dict, Any, Optional, Tuple

try:
  from .config import whatsapp_config
except ImportError:
  from whatsapp.config import whatsapp_config


logger = logging.getLogger(__name__)


class WhatsAppAPIError(Exception):
  """Custom exception for WhatsApp API errors."""
  pass


class MessageSender:
  """Handles sending messages via WhatsApp Cloud API."""

  def __init__(self):
    self.api_version = "v18.0"
    self.base_url = f"https://graph.facebook.com/{self.api_version}"
    self.phone_number_id = whatsapp_config.phone_number_id
    self.access_token = whatsapp_config.access_token
    self.max_retries = 3
    self.retry_delay = 2  # seconds

  def _get_headers(self) -> Dict[str, str]:
    """Get headers for API requests."""
    return {
      "Authorization": f"Bearer {self.access_token}",
      "Content-Type": "application/json"
    }

  def _make_request(
    self,
    payload: Dict[str, Any],
    retry_count: int = 0
  ) -> Tuple[bool, Optional[str], Optional[str]]:
    """
    Make API request with retry logic.

    Returns:
      Tuple of (success, message_id, error_message)
    """
    if not self.phone_number_id or not self.access_token:
      logger.error("WhatsApp credentials not configured")
      return False, None, "WhatsApp API not configured. Please set WHATSAPP_PHONE_NUMBER_ID and WHATSAPP_ACCESS_TOKEN."

    url = f"{self.base_url}/{self.phone_number_id}/messages"

    try:
      response = requests.post(
        url,
        headers=self._get_headers(),
        json=payload,
        timeout=30
      )

      # Check if request was successful
      if response.status_code == 200:
        data = response.json()
        message_id = data.get("messages", [{}])[0].get("id")
        logger.info(f"Message sent successfully. ID: {message_id}")
        return True, message_id, None

      # Handle rate limiting (429)
      elif response.status_code == 429:
        if retry_count < self.max_retries:
          wait_time = self.retry_delay * (2 ** retry_count)  # Exponential backoff
          logger.warning(f"Rate limited. Retrying in {wait_time}s...")
          time.sleep(wait_time)
          return self._make_request(payload, retry_count + 1)
        else:
          return False, None, "Rate limit exceeded. Please try again later."

      # Handle other errors
      else:
        error_data = response.json()
        error_message = error_data.get("error", {}).get("message", "Unknown error")
        logger.error(f"API error ({response.status_code}): {error_message}")

        # Retry on server errors (5xx)
        if 500 <= response.status_code < 600 and retry_count < self.max_retries:
          wait_time = self.retry_delay * (2 ** retry_count)
          logger.warning(f"Server error. Retrying in {wait_time}s...")
          time.sleep(wait_time)
          return self._make_request(payload, retry_count + 1)

        return False, None, error_message

    except requests.exceptions.Timeout:
      logger.error("Request timeout")
      if retry_count < self.max_retries:
        wait_time = self.retry_delay * (2 ** retry_count)
        logger.warning(f"Timeout. Retrying in {wait_time}s...")
        time.sleep(wait_time)
        return self._make_request(payload, retry_count + 1)
      return False, None, "Request timeout. Please try again."

    except requests.exceptions.RequestException as e:
      logger.error(f"Request error: {str(e)}")
      return False, None, f"Network error: {str(e)}"

    except Exception as e:
      logger.error(f"Unexpected error: {str(e)}")
      return False, None, f"Unexpected error: {str(e)}"

  def send_message(self, payload: Dict[str, Any]) -> Tuple[bool, Optional[str], Optional[str]]:
    """
    Send a message via WhatsApp Cloud API.

    Args:
      payload: Message payload (built by MessageBuilder)

    Returns:
      Tuple of (success, message_id, error_message)
    """
    return self._make_request(payload)

  def send_text_message(self, to: str, body: str) -> Tuple[bool, Optional[str], Optional[str]]:
    """
    Send a simple text message.

    Args:
      to: Recipient phone number (with country code, no + sign)
      body: Message text

    Returns:
      Tuple of (success, message_id, error_message)
    """
    payload = {
      "messaging_product": "whatsapp",
      "recipient_type": "individual",
      "to": to,
      "type": "text",
      "text": {
        "body": body
      }
    }

    return self.send_message(payload)

  def send_template_message(
    self,
    to: str,
    template_name: str,
    language_code: str = "en",
    components: Optional[list] = None
  ) -> Tuple[bool, Optional[str], Optional[str]]:
    """
    Send a pre-approved template message.

    Args:
      to: Recipient phone number
      template_name: Name of approved template
      language_code: Template language
      components: Optional template components

    Returns:
      Tuple of (success, message_id, error_message)
    """
    payload = {
      "messaging_product": "whatsapp",
      "recipient_type": "individual",
      "to": to,
      "type": "template",
      "template": {
        "name": template_name,
        "language": {
          "code": language_code
        }
      }
    }

    if components:
      payload["template"]["components"] = components

    return self.send_message(payload)

  def mark_as_read(self, message_id: str) -> bool:
    """
    Mark a message as read.

    Args:
      message_id: WhatsApp message ID

    Returns:
      True if successful, False otherwise
    """
    if not self.phone_number_id or not self.access_token:
      return False

    url = f"{self.base_url}/{self.phone_number_id}/messages"

    payload = {
      "messaging_product": "whatsapp",
      "status": "read",
      "message_id": message_id
    }

    try:
      response = requests.post(
        url,
        headers=self._get_headers(),
        json=payload,
        timeout=10
      )
      return response.status_code == 200
    except Exception as e:
      logger.error(f"Error marking message as read: {str(e)}")
      return False


# Global instance
message_sender = MessageSender()

