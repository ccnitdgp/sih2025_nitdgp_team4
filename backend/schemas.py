from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field, model_validator


UMID_MIN: int = 10**11
UMID_MAX: int = 10**12 - 1


class LocationSampleCreate(BaseModel):
    """
    Single location sample as sent by the Android app.
    """

    device_id: str = Field(..., max_length=255)
    # Optional logical subject identifiers.
    patient_umid: Optional[int] = Field(
        default=None, ge=UMID_MIN, le=UMID_MAX, description="12-digit UMID for patients."
    )
    doctor_id: Optional[str] = Field(
        default=None, description="Doctor identifier (e.g. NMC number, DHIS2 ID, etc.)."
    )
    subject_type: Optional[str] = Field(
        default=None,
        description='Optional hint like "patient" or "doctor" to simplify querying.',
    )
    timestamp: datetime
    latitude: float
    longitude: float
    accuracy: Optional[float] = None
    altitude: Optional[float] = None
    speed: Optional[float] = None
    bearing: Optional[float] = None

    @model_validator(mode="after")
    def validate_subject_identifiers(self) -> "LocationSampleCreate":
        """
        Ensure that at least one of patient_umid or doctor_id is provided.
        """

        if self.patient_umid is None and (self.doctor_id is None or self.doctor_id.strip() == ""):
            raise ValueError("Either patient_umid or doctor_id must be provided for a location sample.")
        return self


class LocationSampleOut(LocationSampleCreate):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True


class LocationBatchCreate(BaseModel):
    """
    Batch of location samples so the mobile app can send
    multiple points in a single network call.
    """

    samples: List[LocationSampleCreate]


class AppointmentBase(BaseModel):
    patient_umid: int = Field(..., ge=UMID_MIN, le=UMID_MAX)
    doctor_id: str
    scheduled_start: datetime
    scheduled_end: Optional[datetime] = None
    reason: Optional[str] = None
    notes: Optional[str] = None


class AppointmentCreate(AppointmentBase):
    pass


class AppointmentUpdate(BaseModel):
    scheduled_start: Optional[datetime] = None
    scheduled_end: Optional[datetime] = None
    status: Optional[str] = None
    reason: Optional[str] = None
    notes: Optional[str] = None


class AppointmentOut(AppointmentBase):
    id: int
    status: str
    call_session_id: Optional[int] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class CallSessionCreate(BaseModel):
    """
    Request payload for creating a call session.
    """

    patient_umid: int = Field(..., ge=UMID_MIN, le=UMID_MAX)
    doctor_id: str
    appointment_id: Optional[int] = None
    # Optional Stream call identifier. If not provided, the caller may set it later.
    stream_call_id: Optional[str] = None
    # "doctor" or "patient" initiating the call (free-form string for now).
    caller_role: str = "doctor"


class CallSessionOut(BaseModel):
    id: int
    patient_umid: int
    doctor_id: str
    appointment_id: Optional[int] = None
    stream_call_id: Optional[str] = None
    status: str
    created_at: datetime
    started_at: Optional[datetime] = None
    ended_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class CallSessionStatusUpdate(BaseModel):
    """
    Payload for starting/ending a call session.
    """

    stream_call_id: Optional[str] = None


class StartCallFromAppointmentRequest(BaseModel):
    """
    Payload for starting a call from an appointment.
    """

    stream_call_id: Optional[str] = None
    caller_role: str = "doctor"


class WhatsappMessageCreate(BaseModel):
    """
    Request payload for sending/logging a WhatsApp message.
    """

    recipient_type: str = Field(
        ...,
        description='Recipient type, e.g. "patient" or "doctor".',
    )
    patient_umid: Optional[int] = Field(
        default=None,
        ge=UMID_MIN,
        le=UMID_MAX,
        description="12-digit UMID when recipient is a patient.",
    )
    doctor_id: Optional[str] = Field(
        default=None,
        description="Doctor identifier when recipient is a doctor.",
    )
    phone_number: str = Field(..., description="E.164 formatted WhatsApp phone number.")
    template_name: Optional[str] = Field(
        default=None,
        description="Optional template name if using template-based messages.",
    )
    body_text: Optional[str] = Field(
        default=None,
        description="Free-form message body when not using a template.",
    )
    payload: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Additional variables used to render template messages.",
    )

    @model_validator(mode="after")
    def validate_recipient_identifiers(self) -> "WhatsappMessageCreate":
        if self.patient_umid is None and (self.doctor_id is None or self.doctor_id.strip() == ""):
            raise ValueError("Either patient_umid or doctor_id must be provided for a WhatsApp message.")
        if not self.template_name and not self.body_text:
            raise ValueError("Either template_name or body_text must be provided for a WhatsApp message.")
        return self


class WhatsappMessageOut(WhatsappMessageCreate):
    id: int
    external_message_id: Optional[str] = None
    status: str
    error_message: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    sent_at: Optional[datetime] = None
    delivered_at: Optional[datetime] = None
    read_at: Optional[datetime] = None

    class Config:
        from_attributes = True


