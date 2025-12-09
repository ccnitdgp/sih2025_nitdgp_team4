from pydantic import BaseModel, Field
from typing import Optional, List, Any, Dict
from uuid import UUID
from datetime import datetime
from app.models.migrant import Gender, MigrantStatus


class MigrantBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    age: int = Field(..., ge=0, le=150)
    gender: Gender
    phone: str = Field(..., min_length=10, max_length=15)
    aadhar_id: Optional[str] = Field(None, min_length=12, max_length=12)
    abha_id: Optional[str] = Field(None, max_length=20)
    medical_history: Optional[Dict[str, Any]] = None


class MigrantCreate(MigrantBase):
    district_id: Optional[UUID] = None  # Can be inferred from creator
    organisation_id: Optional[UUID] = None


class MigrantUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=200)
    age: Optional[int] = Field(None, ge=0, le=150)
    phone: Optional[str] = Field(None, min_length=10, max_length=15)
    aadhar_id: Optional[str] = Field(None, min_length=12, max_length=12)
    abha_id: Optional[str] = Field(None, max_length=20)
    medical_history: Optional[Dict[str, Any]] = None
    current_diseases: Optional[List[str]] = None
    is_quarantined: Optional[bool] = None
    status: Optional[MigrantStatus] = None
    organisation_id: Optional[UUID] = None


class MigrantResponse(MigrantBase):
    id: UUID
    umid: str
    status: MigrantStatus
    district_id: UUID
    organisation_id: Optional[UUID]
    current_diseases: List[str] = []
    is_quarantined: bool
    created_by: UUID
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class MigrantWithDetails(MigrantResponse):
    """Migrant with expanded relationships."""
    organisation_name: Optional[str] = None
    district_name: Optional[str] = None
    consultation_count: int = 0
    has_active_geofence: bool = False

