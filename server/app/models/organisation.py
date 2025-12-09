import uuid
from datetime import datetime
from sqlalchemy import Column, String, DateTime, ForeignKey, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.database import Base


class Organisation(Base):
    """Organisation model for employers/contractors of migrants."""
    
    __tablename__ = "organisations"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(200), nullable=False)
    registration_no = Column(String(100), unique=True, nullable=True)
    contact_person = Column(String(200), nullable=True)
    contact_phone = Column(String(15), nullable=True)
    contact_email = Column(String(200), nullable=True)
    address = Column(Text, nullable=True)
    
    # Foreign keys
    district_id = Column(UUID(as_uuid=True), ForeignKey("districts.id"), nullable=False)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    district = relationship("District", back_populates="organisations")
    users = relationship("User", back_populates="organisation")
    migrants = relationship("Migrant", back_populates="organisation")

