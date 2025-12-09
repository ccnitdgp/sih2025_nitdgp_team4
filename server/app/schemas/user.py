from pydantic import BaseModel, Field
from typing import Optional
from uuid import UUID
from datetime import datetime
from app.models.user import UserRole


class UserBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    phone: str = Field(..., min_length=10, max_length=15)
    role: UserRole
    district_id: Optional[UUID] = None
    organisation_id: Optional[UUID] = None


class UserCreate(UserBase):
    password: str = Field(..., min_length=6)


class UserUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=200)
    phone: Optional[str] = Field(None, min_length=10, max_length=15)
    is_active: Optional[bool] = None
    district_id: Optional[UUID] = None
    organisation_id: Optional[UUID] = None


class UserResponse(UserBase):
    id: UUID
    is_active: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class UserWithProfile(UserResponse):
    doctor_profile: Optional["DoctorProfileResponse"] = None


class DoctorProfileBase(BaseModel):
    registration_no: str = Field(..., min_length=1, max_length=50)
    specialization: Optional[str] = Field(None, max_length=100)
    qualification: Optional[str] = Field(None, max_length=200)
    hospital_name: Optional[str] = Field(None, max_length=200)


class DoctorProfileCreate(DoctorProfileBase):
    pass


class DoctorProfileResponse(DoctorProfileBase):
    id: UUID
    user_id: UUID
    created_at: datetime

    class Config:
        from_attributes = True


class DoctorCreate(BaseModel):
    """Combined doctor user + profile creation."""
    name: str = Field(..., min_length=1, max_length=200)
    phone: str = Field(..., min_length=10, max_length=15)
    password: str = Field(..., min_length=6)
    district_id: Optional[UUID] = None
    registration_no: str = Field(..., min_length=1, max_length=50)
    specialization: Optional[str] = None
    qualification: Optional[str] = None
    hospital_name: Optional[str] = None


# Update forward references
UserWithProfile.model_rebuild()

