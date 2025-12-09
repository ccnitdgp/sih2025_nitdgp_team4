"""
Session manager for WhatsApp conversations.
Handles CRUD operations for session state and conversation data.
"""

import uuid
from datetime import datetime, timezone, timedelta
from typing import Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import and_

try:
  from ..whatsapp_models import (
    WhatsAppSession,
    MigrantWorkerRegistration,
    ConversationStep,
    SessionStatus,
    WorkType,
    HealthStatus,
    RegistrationStatus
  )
  from .config import whatsapp_config
except ImportError:
  import sys
  import os
  sys.path.append(os.path.dirname(os.path.dirname(__file__)))
  from whatsapp_models import (
    WhatsAppSession,
    MigrantWorkerRegistration,
    ConversationStep,
    SessionStatus,
    WorkType,
    HealthStatus,
    RegistrationStatus
  )
  from whatsapp.config import whatsapp_config


class SessionManager:
  """Manages WhatsApp conversation sessions."""

  def __init__(self, db: Session):
    self.db = db

  def get_or_create_session(self, phone_number: str) -> WhatsAppSession:
    """
    Get the active session for a phone number, or create a new one.
    If an expired session exists, mark it as expired and create new.
    """
    # Look for active session
    active_session = self.db.query(WhatsAppSession).filter(
      and_(
        WhatsAppSession.phone_number == phone_number,
        WhatsAppSession.status == SessionStatus.IN_PROGRESS
      )
    ).order_by(WhatsAppSession.last_activity_at.desc()).first()

    if active_session:
      # Check if session is still valid (not expired)
      expiry_delta = timedelta(days=whatsapp_config.session_expiry_days)
      
      # Make sure both datetimes are timezone-aware
      last_activity = active_session.last_activity_at
      if last_activity.tzinfo is None:
        last_activity = last_activity.replace(tzinfo=timezone.utc)
      
      if datetime.now(timezone.utc) - last_activity > expiry_delta:
        # Session expired, mark it
        active_session.status = SessionStatus.EXPIRED
        self.db.commit()
        active_session = None

    if not active_session:
      # Create new session
      active_session = WhatsAppSession(
        session_id=uuid.uuid4(),
        phone_number=phone_number,
        current_step=ConversationStep.LANGUAGE_SELECT,
        conversation_data={},
        status=SessionStatus.IN_PROGRESS
      )
      self.db.add(active_session)
      self.db.commit()
      self.db.refresh(active_session)

    return active_session

  def get_session(self, session_id: uuid.UUID) -> Optional[WhatsAppSession]:
    """Get a session by ID."""
    return self.db.query(WhatsAppSession).filter(
      WhatsAppSession.session_id == session_id
    ).first()

  def update_session(
    self,
    session: WhatsAppSession,
    next_step: Optional[ConversationStep] = None,
    data_update: Optional[Dict[str, Any]] = None,
    language: Optional[str] = None,
    increment_retry: bool = False
  ) -> WhatsAppSession:
    """
    Update session with new step, data, or language preference.
    """
    if next_step:
      session.current_step = next_step
      # Reset retry count when moving to next step
      session.retry_count = 0

    if data_update:
      # Merge new data into existing conversation_data
      # Make a copy to avoid SQLAlchemy tracking issues
      current_data = dict(session.conversation_data) if session.conversation_data else {}
      current_data.update(data_update)
      session.conversation_data = current_data
      # Mark as modified for SQLAlchemy
      from sqlalchemy.orm.attributes import flag_modified
      flag_modified(session, "conversation_data")

    if language:
      session.language_preference = language

    if increment_retry:
      session.retry_count += 1

    # Update last activity timestamp
    session.last_activity_at = datetime.now(timezone.utc)

    self.db.commit()
    self.db.refresh(session)
    return session

  def complete_session(self, session: WhatsAppSession) -> WhatsAppSession:
    """Mark session as completed."""
    session.status = SessionStatus.COMPLETED
    session.current_step = ConversationStep.COMPLETED
    session.last_activity_at = datetime.now(timezone.utc)
    self.db.commit()
    self.db.refresh(session)
    return session

  def expire_old_sessions(self) -> int:
    """
    Expire sessions older than configured expiry days.
    Returns count of expired sessions.
    """
    expiry_cutoff = datetime.now(timezone.utc) - timedelta(
      days=whatsapp_config.session_expiry_days
    )

    expired_count = self.db.query(WhatsAppSession).filter(
      and_(
        WhatsAppSession.last_activity_at < expiry_cutoff,
        WhatsAppSession.status == SessionStatus.IN_PROGRESS
      )
    ).update({
      "status": SessionStatus.EXPIRED
    }, synchronize_session=False)

    self.db.commit()
    return expired_count

  def create_registration(
    self,
    session: WhatsAppSession,
    phone_number: str,
    name: str,
    work_type: str,
    health_status: str,
    current_location_kerala: str,
    native_place: str,
    language_preference: str,
    abha_id: Optional[str] = None,
    athidhi_id: Optional[str] = None,
    metadata: Optional[Dict[str, Any]] = None
  ) -> MigrantWorkerRegistration:
    """
    Create a migrant worker registration from completed session data.
    """
    # Check if registration already exists for this phone number
    existing = self.db.query(MigrantWorkerRegistration).filter(
      MigrantWorkerRegistration.phone_number == phone_number
    ).first()

    if existing:
      # Update existing registration
      existing.name = name
      existing.abha_id = abha_id
      existing.athidhi_id = athidhi_id
      existing.work_type = WorkType[work_type.upper()]
      existing.health_status = HealthStatus[health_status.upper()]
      existing.current_location_kerala = current_location_kerala
      existing.native_place = native_place
      existing.language_preference = language_preference
      existing.whatsapp_session_id = session.session_id
      if metadata:
        existing.metadata = metadata
      self.db.commit()
      self.db.refresh(existing)
      return existing

    # Create new registration
    registration = MigrantWorkerRegistration(
      id=uuid.uuid4(),
      phone_number=phone_number,
      name=name,
      abha_id=abha_id,
      athidhi_id=athidhi_id,
      work_type=WorkType[work_type.upper()],
      health_status=HealthStatus[health_status.upper()],
      current_location_kerala=current_location_kerala,
      native_place=native_place,
      language_preference=language_preference,
      whatsapp_session_id=session.session_id,
      status=RegistrationStatus.ACTIVE,
      metadata=metadata or {}
    )

    self.db.add(registration)
    self.db.commit()
    self.db.refresh(registration)
    return registration

  def get_registration_by_phone(self, phone_number: str) -> Optional[MigrantWorkerRegistration]:
    """Get registration by phone number."""
    return self.db.query(MigrantWorkerRegistration).filter(
      MigrantWorkerRegistration.phone_number == phone_number
    ).first()

  def reset_session(self, phone_number: str) -> WhatsAppSession:
    """
    Reset/restart conversation for a phone number.
    Expires current session and creates a new one.
    """
    # Expire any active sessions
    self.db.query(WhatsAppSession).filter(
      and_(
        WhatsAppSession.phone_number == phone_number,
        WhatsAppSession.status == SessionStatus.IN_PROGRESS
      )
    ).update({
      "status": SessionStatus.EXPIRED
    }, synchronize_session=False)
    self.db.commit()

    # Create new session
    return self.get_or_create_session(phone_number)

