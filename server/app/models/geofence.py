import uuid
from datetime import datetime
from sqlalchemy import Column, String, DateTime, ForeignKey, Boolean, Float, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.database import Base


class Geofence(Base):
    """Geofence model for restricting migrant movement."""
    
    __tablename__ = "geofences"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Foreign keys
    migrant_id = Column(UUID(as_uuid=True), ForeignKey("migrants.id"), nullable=False)
    
    # Geofence definition (circle-based for simplicity)
    center_lat = Column(Float, nullable=False)
    center_lng = Column(Float, nullable=False)
    radius_meters = Column(Float, nullable=False, default=1000.0)  # Default 1km radius
    
    # Status
    is_active = Column(Boolean, default=True)
    reason = Column(Text, nullable=True)  # Why the geofence was created
    disease_name = Column(String(200), nullable=True)  # Associated disease if any
    
    # Validity period
    valid_from = Column(DateTime, default=datetime.utcnow)
    valid_until = Column(DateTime, nullable=True)
    
    # Created by (admin/superadmin)
    created_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    migrant = relationship("Migrant", back_populates="geofences")
    alerts = relationship("Alert", back_populates="geofence")

