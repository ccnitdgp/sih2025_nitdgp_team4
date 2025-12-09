import uuid
from datetime import datetime
from sqlalchemy import Column, String, DateTime, ForeignKey, Float
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.database import Base


class LocationLog(Base):
    """Location log model for tracking migrant positions."""
    
    __tablename__ = "location_logs"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Foreign keys
    migrant_id = Column(UUID(as_uuid=True), ForeignKey("migrants.id"), nullable=False)
    
    # Location data
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    accuracy_meters = Column(Float, nullable=True)
    
    # Source info
    source = Column(String(50), default="mobile_app")  # mobile_app, manual, etc.
    device_id = Column(String(100), nullable=True)
    
    # Timestamp
    captured_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    migrant = relationship("Migrant", back_populates="location_logs")

