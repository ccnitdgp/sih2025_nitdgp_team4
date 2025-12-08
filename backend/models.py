from sqlalchemy import (
    BigInteger,
    Column,
    DateTime,
    Float,
    Integer,
    String,
    Text,
    ForeignKey,
)
from sqlalchemy.sql import func

try:
    from .database import Base
except ImportError:
    from database import Base


class Patient(Base):
    """
    Local cache of patient data registered through DHIS2.
    Primary source of truth is DHIS2, this is for quick local access.
    """

    __tablename__ = "patients"

    id = Column(Integer, primary_key=True, index=True)
    # 12-digit UMID from DHIS2
    umid = Column(BigInteger, unique=True, index=True, nullable=False)
    # DHIS2 tracked entity ID
    dhis2_tracked_entity_id = Column(String, unique=True, index=True, nullable=True)
    first_name = Column(String, nullable=False)
    last_name = Column(String, nullable=False)
    phone_number = Column(String, index=True, nullable=False)
    medical_history = Column(Text, nullable=True)
    aadhar_card = Column(String, index=True, nullable=True)
    athiti_id = Column(String, index=True, nullable=True)
    awaz_id = Column(String, index=True, nullable=True)
    org_unit_id = Column(String, nullable=True)
    enrollment_date = Column(String, nullable=True)
    incident_date = Column(String, nullable=True)
    created_at = Column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at = Column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class LocationSample(Base):
    """
    Time-series location sample sent from a mobile device.

    This table can grow large over time; consider moving to a
    dedicated time-series database if needed in the future.
    """

    __tablename__ = "location_samples"

    id = Column(Integer, primary_key=True, index=True)
    device_id = Column(String, index=True, nullable=False)
    # Optional identifiers linking this sample to a logical subject in the system.
    # For patients we use a 12-digit UMID stored as a BIGINT in PostgreSQL.
    patient_umid = Column(BigInteger, index=True, nullable=True)
    # For doctors we use a string identifier (could be NMC number, DHIS2 ID, etc.).
    doctor_id = Column(String, index=True, nullable=True)
    # Optional high-level subject type hint (e.g. "patient", "doctor") for easier querying.
    subject_type = Column(String, index=True, nullable=True)
    timestamp = Column(DateTime(timezone=True), index=True, nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    accuracy = Column(Float, nullable=True)
    altitude = Column(Float, nullable=True)
    speed = Column(Float, nullable=True)
    bearing = Column(Float, nullable=True)
    created_at = Column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class CallSession(Base):
    """
    Video/voice call session, typically backed by a Stream call/channel.
    """

    __tablename__ = "call_sessions"

    id = Column(Integer, primary_key=True, index=True)
    # Optional Stream call/cid identifier provided by the client or another service.
    stream_call_id = Column(String, unique=True, index=True, nullable=True)
    # Logical participants for quick filtering.
    patient_umid = Column(BigInteger, index=True, nullable=False)
    doctor_id = Column(String, index=True, nullable=False)
    # Optional link to an appointment that this call is part of.
    appointment_id = Column(Integer, ForeignKey("appointments.id"), nullable=True)
    status = Column(String, index=True, nullable=False, default="created")
    created_at = Column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    started_at = Column(DateTime(timezone=True), nullable=True)
    ended_at = Column(DateTime(timezone=True), nullable=True)


class CallParticipant(Base):
    """
    Individual participant in a call session.
    """

    __tablename__ = "call_participants"

    id = Column(Integer, primary_key=True, index=True)
    call_session_id = Column(
        Integer, ForeignKey("call_sessions.id"), index=True, nullable=False
    )
    # "caller" / "callee"
    role = Column(String, nullable=False)
    # "patient" / "doctor" (or other roles in the future)
    participant_type = Column(String, index=True, nullable=False)
    patient_umid = Column(BigInteger, index=True, nullable=True)
    doctor_id = Column(String, index=True, nullable=True)
    display_name = Column(String, nullable=True)
    created_at = Column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class Appointment(Base):
    """
    Basic appointment between a patient (UMID holder) and a doctor.
    """

    __tablename__ = "appointments"

    id = Column(Integer, primary_key=True, index=True)
    patient_umid = Column(BigInteger, index=True, nullable=False)
    doctor_id = Column(String, index=True, nullable=False)
    scheduled_start = Column(DateTime(timezone=True), index=True, nullable=False)
    scheduled_end = Column(DateTime(timezone=True), nullable=True)
    status = Column(String, index=True, nullable=False, default="scheduled")
    reason = Column(String, nullable=True)
    notes = Column(Text, nullable=True)
    # Optional one-to-one link to the call session that actually took place.
    call_session_id = Column(Integer, ForeignKey("call_sessions.id"), nullable=True)
    created_at = Column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )


class WhatsappMessage(Base):
    """
    Audit trail of WhatsApp messages sent by the system.
    """

    __tablename__ = "whatsapp_messages"

    id = Column(Integer, primary_key=True, index=True)
    external_message_id = Column(String, index=True, nullable=True)
    # "patient" / "doctor" / "other"
    recipient_type = Column(String, index=True, nullable=False)
    patient_umid = Column(BigInteger, index=True, nullable=True)
    doctor_id = Column(String, index=True, nullable=True)
    phone_number = Column(String, index=True, nullable=False)
    # For now we mostly support outbound messages, but keep a field for completeness.
    direction = Column(String, index=True, nullable=False, default="outbound")
    template_name = Column(String, nullable=True)
    body_text = Column(Text, nullable=True)
    # JSON-encoded payload (e.g. template variables) for debugging/audit.
    payload_json = Column(Text, nullable=True)
    status = Column(String, index=True, nullable=False, default="queued")
    error_message = Column(Text, nullable=True)
    created_at = Column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    sent_at = Column(DateTime(timezone=True), nullable=True)
    delivered_at = Column(DateTime(timezone=True), nullable=True)
    read_at = Column(DateTime(timezone=True), nullable=True)
