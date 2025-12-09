import uuid
from datetime import datetime
from enum import Enum as PyEnum
from sqlalchemy import Column, String, DateTime, Enum, ForeignKey, Integer, Text, Boolean
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
from app.database import Base


class Gender(str, PyEnum):
    """Gender options."""
    MALE = "male"
    FEMALE = "female"
    OTHER = "other"


class MigrantStatus(str, PyEnum):
    """Status of migrant in the system."""
    ACTIVE = "active"
    INACTIVE = "inactive"
    REMOVED = "removed"


class Migrant(Base):
    """Migrant model - main patient entity."""
    
    __tablename__ = "migrants"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    umid = Column(String(20), unique=True, nullable=False, index=True)  # UMID-####-####-####
    
    # Required fields
    name = Column(String(200), nullable=False)
    age = Column(Integer, nullable=False)
    gender = Column(Enum(Gender), nullable=False)
    phone = Column(String(15), nullable=False)
    
    # Optional ID fields
    aadhar_id = Column(String(12), unique=True, nullable=True)
    abha_id = Column(String(20), unique=True, nullable=True)
    
    # Medical info
    medical_history = Column(JSONB, default=dict)
    current_diseases = Column(JSONB, default=list)  # List of current disease flags
    is_quarantined = Column(Boolean, default=False)
    
    # Status
    status = Column(Enum(MigrantStatus), default=MigrantStatus.ACTIVE)
    
    # Foreign keys
    district_id = Column(UUID(as_uuid=True), ForeignKey("districts.id"), nullable=False)
    organisation_id = Column(UUID(as_uuid=True), ForeignKey("organisations.id"), nullable=True)
    created_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    district = relationship("District", back_populates="migrants")
    organisation = relationship("Organisation", back_populates="migrants")
    created_by_user = relationship("User", back_populates="created_migrants", foreign_keys=[created_by])
    consultations = relationship("Consultation", back_populates="migrant")
    geofences = relationship("Geofence", back_populates="migrant")
    location_logs = relationship("LocationLog", back_populates="migrant")
    alerts = relationship("Alert", back_populates="migrant")

