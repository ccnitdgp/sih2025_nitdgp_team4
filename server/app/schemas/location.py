from pydantic import BaseModel, Field
from typing import Optional
from uuid import UUID
from datetime import datetime


class LocationLogBase(BaseModel):
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)
    accuracy_meters: Optional[float] = Field(None, ge=0)
    device_id: Optional[str] = Field(None, max_length=100)


class LocationLogCreate(LocationLogBase):
    migrant_id: UUID
    source: str = Field(default="mobile_app", max_length=50)


class LocationLogResponse(LocationLogBase):
    id: UUID
    migrant_id: UUID
    source: str
    captured_at: datetime

    class Config:
        from_attributes = True


class LocationLogBatch(BaseModel):
    """Batch location update from mobile app."""
    locations: list[LocationLogCreate]

