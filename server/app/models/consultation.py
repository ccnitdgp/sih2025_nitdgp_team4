import uuid
from datetime import datetime
from sqlalchemy import Column, String, DateTime, ForeignKey, Text
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
from app.database import Base


class Consultation(Base):
    """Consultation model for doctor-migrant appointments."""
    
    __tablename__ = "consultations"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Foreign keys
    migrant_id = Column(UUID(as_uuid=True), ForeignKey("migrants.id"), nullable=False)
    doctor_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    
    # Consultation details
    consultation_type = Column(String(50), default="in_person")  # in_person, video_call
    scheduled_at = Column(DateTime, nullable=True)
    conducted_at = Column(DateTime, nullable=True)
    
    # Clinical notes
    symptoms = Column(Text, nullable=True)
    diagnosis = Column(Text, nullable=True)
    prescription = Column(JSONB, default=list)  # List of medications
    notes = Column(Text, nullable=True)
    follow_up_date = Column(DateTime, nullable=True)
    
    # Video call specific
    video_call_link = Column(String(500), nullable=True)
    call_duration_minutes = Column(String(10), nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    migrant = relationship("Migrant", back_populates="consultations")
    doctor = relationship("User", back_populates="consultations_as_doctor", foreign_keys=[doctor_id])

