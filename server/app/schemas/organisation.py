from pydantic import BaseModel, Field, EmailStr
from typing import Optional
from uuid import UUID
from datetime import datetime


class OrganisationBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    registration_no: Optional[str] = Field(None, max_length=100)
    contact_person: Optional[str] = Field(None, max_length=200)
    contact_phone: Optional[str] = Field(None, max_length=15)
    contact_email: Optional[str] = Field(None, max_length=200)
    address: Optional[str] = None
    district_id: UUID


class OrganisationCreate(OrganisationBase):
    pass


class OrganisationUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=200)
    registration_no: Optional[str] = Field(None, max_length=100)
    contact_person: Optional[str] = Field(None, max_length=200)
    contact_phone: Optional[str] = Field(None, max_length=15)
    contact_email: Optional[str] = Field(None, max_length=200)
    address: Optional[str] = None


class OrganisationResponse(OrganisationBase):
    id: UUID
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class OrganisationWithStats(OrganisationResponse):
    migrant_count: int = 0
    active_migrant_count: int = 0

