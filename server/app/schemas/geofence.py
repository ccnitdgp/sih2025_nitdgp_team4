from pydantic import BaseModel, Field
from typing import Optional
from uuid import UUID
from datetime import datetime


class GeofenceBase(BaseModel):
    center_lat: float = Field(..., ge=-90, le=90)
    center_lng: float = Field(..., ge=-180, le=180)
    radius_meters: float = Field(default=1000.0, ge=10, le=50000)  # Min 10m for strict quarantine
    reason: Optional[str] = None
    disease_name: Optional[str] = None
    valid_until: Optional[datetime] = None


class GeofenceCreate(GeofenceBase):
    migrant_id: UUID


class GeofenceUpdate(BaseModel):
    center_lat: Optional[float] = Field(None, ge=-90, le=90)
    center_lng: Optional[float] = Field(None, ge=-180, le=180)
    radius_meters: Optional[float] = Field(None, ge=10, le=50000)  # Min 10m for strict quarantine
    is_active: Optional[bool] = None
    reason: Optional[str] = None
    disease_name: Optional[str] = None
    valid_until: Optional[datetime] = None


class GeofenceResponse(GeofenceBase):
    id: UUID
    migrant_id: UUID
    is_active: bool
    valid_from: datetime
    created_by: UUID
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class GeofenceWithMigrant(GeofenceResponse):
    migrant_name: Optional[str] = None
    migrant_umid: Optional[str] = None

