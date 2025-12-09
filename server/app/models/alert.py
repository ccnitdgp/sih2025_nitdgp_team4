import uuid
from datetime import datetime
from enum import Enum as PyEnum
from sqlalchemy import Column, String, DateTime, ForeignKey, Enum, Text, Float
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.database import Base


class AlertStatus(str, PyEnum):
    """Alert status options."""
    ACTIVE = "active"
    ACKNOWLEDGED = "acknowledged"
    RESOLVED = "resolved"
    DISMISSED = "dismissed"


class Alert(Base):
    """Alert model for geofence breaches and other notifications."""
    
    __tablename__ = "alerts"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Foreign keys
    migrant_id = Column(UUID(as_uuid=True), ForeignKey("migrants.id"), nullable=False)
    geofence_id = Column(UUID(as_uuid=True), ForeignKey("geofences.id"), nullable=True)
    
    # Alert details
    alert_type = Column(String(50), default="geofence_breach")  # geofence_breach, health_alert, etc.
    status = Column(Enum(AlertStatus), default=AlertStatus.ACTIVE)
    message = Column(Text, nullable=True)
    
    # Location at time of alert
    breach_lat = Column(Float, nullable=True)
    breach_lng = Column(Float, nullable=True)
    distance_from_fence = Column(Float, nullable=True)  # Distance in meters
    
    # Resolution
    resolved_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    resolved_at = Column(DateTime, nullable=True)
    resolution_notes = Column(Text, nullable=True)
    
    # Timestamps
    triggered_at = Column(DateTime, default=datetime.utcnow)
    acknowledged_at = Column(DateTime, nullable=True)
    
    # Relationships
    migrant = relationship("Migrant", back_populates="alerts")
    geofence = relationship("Geofence", back_populates="alerts")

