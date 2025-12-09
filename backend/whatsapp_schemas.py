"""
Pydantic schemas for WhatsApp bot API requests and responses.
"""

from datetime import datetime
from typing import Dict, Any, Optional
from pydantic import BaseModel, Field
from uuid import UUID


class WhatsAppSessionResponse(BaseModel):
  """Response schema for WhatsApp session."""
  session_id: UUID
  phone_number: str
  current_step: str
  conversation_data: Dict[str, Any]
  language_preference: Optional[str]
  started_at: datetime
  last_activity_at: datetime
  status: str

  class Config:
    from_attributes = True


class MigrantWorkerRegistrationResponse(BaseModel):
  """Response schema for migrant worker registration."""
  id: UUID
  phone_number: str
  name: str
  abha_id: Optional[str]
  athidhi_id: Optional[str]
  work_type: str
  health_status: str
  current_location_kerala: str
  native_place: str
  language_preference: str
  registered_at: datetime
  status: str

  class Config:
    from_attributes = True


class WebhookVerificationRequest(BaseModel):
  """Schema for webhook verification during setup."""
  hub_mode: str = Field(alias="hub.mode")
  hub_verify_token: str = Field(alias="hub.verify_token")
  hub_challenge: str = Field(alias="hub.challenge")

  class Config:
    populate_by_name = True


class WhatsAppWebhookMessage(BaseModel):
  """Simplified schema for incoming WhatsApp messages."""
  from_number: str
  message_id: str
  timestamp: str
  message_type: str
  text_body: Optional[str] = None
  button_reply_id: Optional[str] = None
  list_reply_id: Optional[str] = None
  list_reply_title: Optional[str] = None


class SendMessageRequest(BaseModel):
  """Schema for sending WhatsApp messages."""
  phone_number: str
  message_type: str
  body: Optional[str] = None
  template_name: Optional[str] = None
  interactive_payload: Optional[Dict[str, Any]] = None


