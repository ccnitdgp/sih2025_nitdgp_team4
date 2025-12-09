from pydantic import BaseModel, Field
from typing import Optional, List, Any
from uuid import UUID
from datetime import datetime


class PrescriptionItem(BaseModel):
    medicine_name: str
    dosage: str
    frequency: str
    duration: str
    notes: Optional[str] = None


class ConsultationBase(BaseModel):
    consultation_type: str = Field(default="in_person")  # in_person, video_call
    symptoms: Optional[str] = None
    diagnosis: Optional[str] = None
    prescription: Optional[List[PrescriptionItem]] = None
    notes: Optional[str] = None
    follow_up_date: Optional[datetime] = None


class ConsultationCreate(ConsultationBase):
    migrant_id: UUID
    scheduled_at: Optional[datetime] = None


class ConsultationUpdate(BaseModel):
    symptoms: Optional[str] = None
    diagnosis: Optional[str] = None
    prescription: Optional[List[PrescriptionItem]] = None
    notes: Optional[str] = None
    follow_up_date: Optional[datetime] = None
    conducted_at: Optional[datetime] = None
    video_call_link: Optional[str] = None
    call_duration_minutes: Optional[str] = None


class ConsultationResponse(ConsultationBase):
    id: UUID
    migrant_id: UUID
    doctor_id: UUID
    scheduled_at: Optional[datetime]
    conducted_at: Optional[datetime]
    video_call_link: Optional[str]
    call_duration_minutes: Optional[str]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class ConsultationWithDetails(ConsultationResponse):
    migrant_name: Optional[str] = None
    migrant_umid: Optional[str] = None
    doctor_name: Optional[str] = None

