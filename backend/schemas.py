from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field


class LocationSampleCreate(BaseModel):
    """
    Single location sample as sent by the Android app.
    """

    device_id: str = Field(..., max_length=255)
    timestamp: datetime
    latitude: float
    longitude: float
    accuracy: Optional[float] = None
    altitude: Optional[float] = None
    speed: Optional[float] = None
    bearing: Optional[float] = None


class LocationSampleOut(LocationSampleCreate):
    id: int
    created_at: datetime

    class Config:
        orm_mode = True


class LocationBatchCreate(BaseModel):
    """
    Batch of location samples so the mobile app can send
    multiple points in a single network call.
    """

    samples: List[LocationSampleCreate]


