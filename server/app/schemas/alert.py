from pydantic import BaseModel, Field
from typing import Optional
from uuid import UUID
from datetime import datetime
from app.models.alert import AlertStatus


class AlertBase(BaseModel):
    alert_type: str = Field(default="geofence_breach", max_length=50)
    message: Optional[str] = None


class AlertCreate(AlertBase):
    migrant_id: UUID
    geofence_id: Optional[UUID] = None
    breach_lat: Optional[float] = None
    breach_lng: Optional[float] = None
    distance_from_fence: Optional[float] = None


class AlertUpdate(BaseModel):
    status: Optional[AlertStatus] = None
    resolution_notes: Optional[str] = None


class AlertResponse(AlertBase):
    id: UUID
    migrant_id: UUID
    geofence_id: Optional[UUID]
    status: AlertStatus
    breach_lat: Optional[float]
    breach_lng: Optional[float]
    distance_from_fence: Optional[float]
    triggered_at: datetime
    acknowledged_at: Optional[datetime]
    resolved_by: Optional[UUID]
    resolved_at: Optional[datetime]
    resolution_notes: Optional[str]

    class Config:
        from_attributes = True


class AlertWithDetails(AlertResponse):
    migrant_name: Optional[str] = None
    migrant_umid: Optional[str] = None
    district_name: Optional[str] = None

