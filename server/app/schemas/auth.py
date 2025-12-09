from pydantic import BaseModel, Field
from typing import Optional
from uuid import UUID
from app.models.user import UserRole


class LoginRequest(BaseModel):
    phone: str = Field(..., min_length=10, max_length=15)
    password: str = Field(..., min_length=1)


class LoginResponse(BaseModel):
    user_id: UUID
    name: str
    phone: str
    role: UserRole
    district_id: Optional[UUID] = None
    organisation_id: Optional[UUID] = None
    message: str = "Login successful"


class PasswordChange(BaseModel):
    old_password: str = Field(..., min_length=1)
    new_password: str = Field(..., min_length=6)

