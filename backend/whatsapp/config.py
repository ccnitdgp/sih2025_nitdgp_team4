"""
WhatsApp bot configuration.
"""

import os
from typing import Optional

from dotenv import load_dotenv

load_dotenv()


class WhatsAppConfig:
  """WhatsApp Cloud API configuration."""
  
  def __init__(self):
    self.phone_number_id: Optional[str] = os.getenv("WHATSAPP_PHONE_NUMBER_ID")
    self.business_account_id: Optional[str] = os.getenv("WHATSAPP_BUSINESS_ACCOUNT_ID")
    self.access_token: Optional[str] = os.getenv("WHATSAPP_ACCESS_TOKEN")
    self.webhook_verify_token: Optional[str] = os.getenv("WHATSAPP_WEBHOOK_VERIFY_TOKEN")
    self.app_secret: Optional[str] = os.getenv("WHATSAPP_APP_SECRET")
    
    # Feature flags
    self.enable_audio_messages: bool = os.getenv("WHATSAPP_ENABLE_AUDIO_MESSAGES", "false").lower() == "true"
    self.session_expiry_days: int = int(os.getenv("WHATSAPP_SESSION_EXPIRY_DAYS", "7"))
    self.max_retry_attempts: int = int(os.getenv("WHATSAPP_MAX_RETRY_ATTEMPTS", "3"))
    
    # Optional Redis
    self.redis_url: Optional[str] = os.getenv("REDIS_URL")
  
  def is_configured(self) -> bool:
    """Check if minimum required config is present."""
    return bool(self.phone_number_id and self.access_token)


# Global config instance
whatsapp_config = WhatsAppConfig()


