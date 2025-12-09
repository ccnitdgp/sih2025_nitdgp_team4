import uuid
from datetime import datetime
from enum import Enum as PyEnum
from sqlalchemy import Column, String, DateTime, Enum, ForeignKey, Boolean
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.database import Base


class UserRole(str, PyEnum):
    """User roles in the system."""
    SUPER_ADMIN = "super_admin"
    ADMIN = "admin"
    DOCTOR = "doctor"
    ORG_USER = "org_user"
    MIGRANT = "migrant"


class User(Base):
    """User model for all system users."""
    
    __tablename__ = "users"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(200), nullable=False)
    phone = Column(String(15), unique=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    role = Column(Enum(UserRole), nullable=False)
    is_active = Column(Boolean, default=True)
    
    # Foreign keys
    district_id = Column(UUID(as_uuid=True), ForeignKey("districts.id"), nullable=True)
    organisation_id = Column(UUID(as_uuid=True), ForeignKey("organisations.id"), nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    district = relationship("District", back_populates="users")
    organisation = relationship("Organisation", back_populates="users")
    doctor_profile = relationship("DoctorProfile", back_populates="user", uselist=False)
    consultations_as_doctor = relationship("Consultation", back_populates="doctor", foreign_keys="Consultation.doctor_id")
    created_migrants = relationship("Migrant", back_populates="created_by_user", foreign_keys="Migrant.created_by")

