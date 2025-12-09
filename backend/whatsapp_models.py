"""
SQLAlchemy models for WhatsApp bot sessions and migrant worker registrations.
"""

import enum
import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, DateTime, Enum, ForeignKey, JSON, Integer
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

try:
    from .database import Base
except ImportError:
    from database import Base


class ConversationStep(enum.Enum):
  """Enum representing different steps in the conversation flow."""
  LANGUAGE_SELECT = "language_select"
  MAIN_MENU = "main_menu"
  NAME_INPUT = "name_input"
  ABHA_ID = "abha_id"
  WORK_TYPE = "work_type"
  HEALTH_STATUS = "health_status"
  LOCATION_CURRENT = "location_current"
  LOCATION_NATIVE = "location_native"
  CONFIRMATION = "confirmation"
  COMPLETED = "completed"


class SessionStatus(enum.Enum):
  """Enum for session status."""
  IN_PROGRESS = "in_progress"
  COMPLETED = "completed"
  EXPIRED = "expired"


class WorkType(enum.Enum):
  """Enum for types of work."""
  CONSTRUCTION = "construction"
  FACTORY = "factory"
  HOUSEKEEPING = "housekeeping"
  AGRICULTURE = "agriculture"
  OTHER = "other"


class HealthStatus(enum.Enum):
  """Enum for health status."""
  HEALTHY = "healthy"
  MINOR_ISSUES = "minor_issues"
  SERIOUS_ISSUE = "serious_issue"


class RegistrationStatus(enum.Enum):
  """Enum for registration status."""
  ACTIVE = "active"
  ARCHIVED = "archived"


class WhatsAppSession(Base):
  """
  Model to track WhatsApp conversation sessions.
  Stores the current state and collected data for multi-step conversations.
  """
  __tablename__ = "whatsapp_sessions"

  session_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
  phone_number = Column(String(20), nullable=False, index=True)
  current_step = Column(
    Enum(ConversationStep),
    nullable=False,
    default=ConversationStep.LANGUAGE_SELECT
  )
  conversation_data = Column(JSON, nullable=False, default=dict)
  language_preference = Column(String(10), nullable=True)
  started_at = Column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
  last_activity_at = Column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
  status = Column(
    Enum(SessionStatus),
    nullable=False,
    default=SessionStatus.IN_PROGRESS
  )
  retry_count = Column(Integer, nullable=False, default=0)

  # Relationship to registration
  registration = relationship(
    "MigrantWorkerRegistration",
    back_populates="session",
    uselist=False
  )

  def __repr__(self):
    return f"<WhatsAppSession {self.session_id} - {self.phone_number} - {self.current_step.value}>"


class MigrantWorkerRegistration(Base):
  """
  Model to store complete migrant worker registration data.
  Created after successful completion of the conversation flow.
  """
  __tablename__ = "migrant_worker_registrations"

  id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
  phone_number = Column(String(20), nullable=False, unique=True, index=True)
  name = Column(String(255), nullable=False)
  abha_id = Column(String(50), nullable=True)
  athidhi_id = Column(String(50), nullable=True)
  work_type = Column(Enum(WorkType), nullable=False)
  health_status = Column(Enum(HealthStatus), nullable=False)
  current_location_kerala = Column(String(255), nullable=False)
  native_place = Column(String(255), nullable=False)
  language_preference = Column(String(10), nullable=False)
  registered_at = Column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
  status = Column(
    Enum(RegistrationStatus),
    nullable=False,
    default=RegistrationStatus.ACTIVE
  )
  extra_data = Column(JSON, nullable=True, default=dict)

  # Foreign key to session
  whatsapp_session_id = Column(
    UUID(as_uuid=True),
    ForeignKey("whatsapp_sessions.session_id"),
    nullable=True
  )

  # Relationship
  session = relationship("WhatsAppSession", back_populates="registration")

  def __repr__(self):
    return f"<MigrantWorkerRegistration {self.id} - {self.name} - {self.phone_number}>"

