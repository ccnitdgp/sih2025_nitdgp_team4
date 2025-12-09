from datetime import datetime, timezone
from typing import List, Optional
import logging

from fastapi import Depends, FastAPI, HTTPException, Query, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from pydantic import BaseModel

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

try:
    from . import config
    from .database import SessionLocal, engine
    from .dhis2_service import dhis2_service
    from . import models, schemas
    from .whatsapp_service import send_message as send_whatsapp_message
    from .detection_service import detection_service
    from . import whatsapp_models
    from .whatsapp import whatsapp_router
except ImportError:
    # Fallback for running directly from the backend directory
    import config
    from database import SessionLocal, engine
    from dhis2_service import dhis2_service
    import models
    import schemas
    from whatsapp_service import send_message as send_whatsapp_message
    from detection_service import detection_service
    import whatsapp_models
    from whatsapp import whatsapp_router

# Create database tables on startup
models.Base.metadata.create_all(bind=engine)
whatsapp_models.Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Arogyam Backend",
    version="0.1.0",
    description=(
        "Backend service for Arogyam health application. "
        "Handles location tracking, video calls, and DHIS2 integration."
    ),
)


# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify exact origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include WhatsApp router
app.include_router(whatsapp_router)


# Initialize detection service on startup
@app.on_event("startup")
async def startup_event():
    """Initialize detection service engines"""
    detection_service.initialize()


# Pydantic models for patient creation
class PatientCreate(BaseModel):
    first_name: str
    last_name: str
    phone_number: str
    medical_history: str
    enrollment_date: str
    incident_date: str
    aadhar_card: Optional[str] = None
    athiti_id: Optional[str] = None
    awaz_id: Optional[str] = None
    org_unit_id: Optional[str] = None


def get_db() -> Session:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@app.get("/health")
def health_check() -> dict:
    """
    Simple health check endpoint.
    """

    return {"status": "ok"}


@app.get(
    "/stream/video/token",
    summary="Generate Stream Video token for user",
)
def get_stream_video_token(user_id: str) -> dict:
    """
    Generate a Stream Video token for the given user.

    The token is generated using the Stream secret key stored securely
    on the backend. This endpoint should be called by your mobile app
    to obtain a valid token for authentication.
    """
    from stream_chat import StreamChat

    if not config.STREAM_API_KEY or not config.STREAM_SECRET_KEY:
        raise HTTPException(
            status_code=500,
            detail="Stream Video is not configured. Set STREAM_API_KEY and STREAM_SECRET_KEY environment variables.",
        )

    try:
        # Initialize Stream client with API key and secret
        stream_client = StreamChat(
            api_key=config.STREAM_API_KEY,
            api_secret=config.STREAM_SECRET_KEY,
        )

        # Generate token for the user
        token = stream_client.create_token(user_id)

        return {"token": token}
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to generate Stream token: {str(e)}",
        )


@app.post(
    "/api/v1/patients",
    summary="Create a new patient in DHIS2 Kerala OPD v1 program",
)
def create_patient(patient: PatientCreate, db: Session = Depends(get_db)) -> dict:
    """
    Create a new patient in DHIS2 Kerala OPD v1 program.

    This endpoint creates a tracked entity with enrollment in the Kerala OPD program,
    including patient demographics and medical history. Also stores locally for quick access.
    """
    try:
        # Create patient in DHIS2
        result = dhis2_service.create_patient(
            first_name=patient.first_name,
            last_name=patient.last_name,
            phone_number=patient.phone_number,
            medical_history=patient.medical_history,
            enrollment_date=patient.enrollment_date,
            incident_date=patient.incident_date,
            aadhar_card=patient.aadhar_card,
            athiti_id=patient.athiti_id,
            awaz_id=patient.awaz_id,
            org_unit_id=patient.org_unit_id or "NY3ky9hMSXP",
        )

        # Also store locally in our database
        if result.get("umid"):
            try:
                # Extract DHIS2 tracked entity ID if available
                dhis2_te_id = None
                if result.get("data") and result["data"].get("bundleReport"):
                    type_reports = result["data"]["bundleReport"].get(
                        "typeReportMap", {}
                    )
                    te_report = type_reports.get("TRACKED_ENTITY", {})
                    object_reports = te_report.get("objectReports", [])
                    if object_reports:
                        dhis2_te_id = object_reports[0].get("uid")

                local_patient = models.Patient(
                    umid=int(result["umid"]),
                    dhis2_tracked_entity_id=dhis2_te_id,
                    first_name=patient.first_name,
                    last_name=patient.last_name,
                    phone_number=patient.phone_number,
                    medical_history=patient.medical_history,
                    aadhar_card=patient.aadhar_card,
                    athiti_id=patient.athiti_id,
                    awaz_id=patient.awaz_id,
                    org_unit_id=patient.org_unit_id or "NY3ky9hMSXP",
                    enrollment_date=patient.enrollment_date,
                    incident_date=patient.incident_date,
                )
                db.add(local_patient)
                db.commit()
                db.refresh(local_patient)
                print(f"[Backend] Patient stored locally with ID: {local_patient.id}")
            except Exception as local_err:
                print(
                    f"[Backend] Warning: Failed to store patient locally: {local_err}"
                )
                # Don't fail the request if local storage fails - DHIS2 is the source of truth

        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get(
    "/api/v1/patients",
    summary="Get patients from DHIS2 Kerala OPD v1 program",
)
def get_patients(
    org_unit_id: str = "NY3ky9hMSXP", page: int = 1, page_size: int = 50
) -> dict:
    """
    Retrieve patients enrolled in Kerala OPD v1 program.
    """
    try:
        result = dhis2_service.get_patients(
            org_unit_id=org_unit_id, page=page, page_size=page_size
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post(
    "/api/v1/locations",
    response_model=List[schemas.LocationSampleOut],
    summary="Ingest a batch of location samples",
)
def create_location_samples(
    batch: schemas.LocationBatchCreate,
    db: Session = Depends(get_db),
) -> List[schemas.LocationSampleOut]:
    """
    Store a batch of location samples from the Android app.

    Each request can contain multiple samples, all of which will be
    stored within a single database transaction.
    """

    if not batch.samples:
        raise HTTPException(status_code=400, detail="No samples provided")

    db_samples: list[models.LocationSample] = []

    for sample in batch.samples:
        db_sample = models.LocationSample(
            device_id=sample.device_id,
            patient_umid=sample.patient_umid,
            doctor_id=sample.doctor_id,
            subject_type=sample.subject_type,
            timestamp=sample.timestamp,
            latitude=sample.latitude,
            longitude=sample.longitude,
            accuracy=sample.accuracy,
            altitude=sample.altitude,
            speed=sample.speed,
            bearing=sample.bearing,
        )
        db.add(db_sample)
        db_samples.append(db_sample)

    db.commit()

    for db_sample in db_samples:
        db.refresh(db_sample)

    return db_samples


@app.get(
    "/api/v1/locations/history",
    response_model=List[schemas.LocationSampleOut],
    summary="Retrieve location history for a patient or doctor",
)
def get_location_history(
    patient_umid: Optional[int] = Query(
        default=None, description="12-digit UMID of the patient whose history to fetch."
    ),
    doctor_id: Optional[str] = Query(
        default=None, description="Doctor identifier whose history to fetch."
    ),
    from_ts: Optional[datetime] = Query(
        default=None, description="Start of time range (inclusive, ISO8601)."
    ),
    to_ts: Optional[datetime] = Query(
        default=None, description="End of time range (inclusive, ISO8601)."
    ),
    limit: int = Query(
        default=500,
        ge=1,
        le=5000,
        description="Maximum number of samples to return.",
    ),
    db: Session = Depends(get_db),
) -> List[schemas.LocationSampleOut]:
    """
    Retrieve location samples filtered by patient UMID and/or doctor ID.
    """

    if patient_umid is None and (doctor_id is None or doctor_id.strip() == ""):
        raise HTTPException(
            status_code=400,
            detail="At least one of patient_umid or doctor_id must be provided.",
        )

    query = db.query(models.LocationSample)

    if patient_umid is not None:
        query = query.filter(models.LocationSample.patient_umid == patient_umid)
    if doctor_id:
        query = query.filter(models.LocationSample.doctor_id == doctor_id)
    if from_ts is not None:
        query = query.filter(models.LocationSample.timestamp >= from_ts)
    if to_ts is not None:
        query = query.filter(models.LocationSample.timestamp <= to_ts)

    samples = query.order_by(models.LocationSample.timestamp.asc()).limit(limit).all()

    return samples


APPOINTMENT_ALLOWED_STATUSES = {"scheduled", "confirmed", "cancelled", "completed"}


@app.post(
    "/api/v1/appointments",
    response_model=schemas.AppointmentOut,
    summary="Create a new appointment between a patient and a doctor",
)
def create_appointment(
    appointment_in: schemas.AppointmentCreate,
    db: Session = Depends(get_db),
) -> schemas.AppointmentOut:
    appointment = models.Appointment(
        patient_umid=appointment_in.patient_umid,
        doctor_id=appointment_in.doctor_id,
        scheduled_start=appointment_in.scheduled_start,
        scheduled_end=appointment_in.scheduled_end,
        reason=appointment_in.reason,
        notes=appointment_in.notes,
        status="scheduled",
    )
    db.add(appointment)
    db.commit()
    db.refresh(appointment)
    return appointment


@app.get(
    "/api/v1/appointments",
    response_model=List[schemas.AppointmentOut],
    summary="List appointments with optional filters",
)
def list_appointments(
    patient_umid: Optional[int] = Query(default=None),
    doctor_id: Optional[str] = Query(default=None),
    status: Optional[str] = Query(default=None),
    from_ts: Optional[datetime] = Query(default=None),
    to_ts: Optional[datetime] = Query(default=None),
    limit: int = Query(default=100, ge=1, le=1000),
    db: Session = Depends(get_db),
) -> List[schemas.AppointmentOut]:
    query = db.query(models.Appointment)

    if patient_umid is not None:
        query = query.filter(models.Appointment.patient_umid == patient_umid)
    if doctor_id:
        query = query.filter(models.Appointment.doctor_id == doctor_id)
    if status:
        query = query.filter(models.Appointment.status == status)
    if from_ts is not None:
        query = query.filter(models.Appointment.scheduled_start >= from_ts)
    if to_ts is not None:
        query = query.filter(models.Appointment.scheduled_start <= to_ts)

    appointments = (
        query.order_by(models.Appointment.scheduled_start.asc()).limit(limit).all()
    )
    return appointments


@app.patch(
    "/api/v1/appointments/{appointment_id}",
    response_model=schemas.AppointmentOut,
    summary="Update an appointment (status, schedule, notes)",
)
def update_appointment(
    appointment_id: int,
    update: schemas.AppointmentUpdate,
    db: Session = Depends(get_db),
) -> schemas.AppointmentOut:
    appointment = db.query(models.Appointment).get(appointment_id)
    if appointment is None:
        raise HTTPException(status_code=404, detail="Appointment not found")

    if update.scheduled_start is not None:
        appointment.scheduled_start = update.scheduled_start
    if update.scheduled_end is not None:
        appointment.scheduled_end = update.scheduled_end
    if update.reason is not None:
        appointment.reason = update.reason
    if update.notes is not None:
        appointment.notes = update.notes
    if update.status is not None:
        if update.status not in APPOINTMENT_ALLOWED_STATUSES:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid status '{update.status}'. Allowed: {sorted(APPOINTMENT_ALLOWED_STATUSES)}",
            )
        appointment.status = update.status

    db.commit()
    db.refresh(appointment)
    return appointment


@app.post(
    "/api/v1/appointments/{appointment_id}/start-call",
    response_model=schemas.CallSessionOut,
    summary="Start a call session for an appointment",
)
def start_call_for_appointment(
    appointment_id: int,
    payload: schemas.StartCallFromAppointmentRequest,
    db: Session = Depends(get_db),
) -> schemas.CallSessionOut:
    appointment = db.query(models.Appointment).get(appointment_id)
    if appointment is None:
        raise HTTPException(status_code=404, detail="Appointment not found")
    if appointment.status == "cancelled":
        raise HTTPException(
            status_code=400,
            detail="Cannot start a call for a cancelled appointment.",
        )

    now = datetime.now(timezone.utc)

    call_session = models.CallSession(
        patient_umid=appointment.patient_umid,
        doctor_id=appointment.doctor_id,
        appointment_id=appointment.id,
        stream_call_id=payload.stream_call_id,
        status="started",
        created_at=now,
        started_at=now,
    )
    db.add(call_session)
    db.commit()
    db.refresh(call_session)

    # Link the appointment to this call session.
    appointment.call_session_id = call_session.id
    if appointment.status == "scheduled":
        appointment.status = "confirmed"
    db.commit()

    return call_session


@app.post(
    "/api/v1/calls",
    response_model=schemas.CallSessionOut,
    summary="Create a call session between a patient and a doctor",
)
def create_call_session(
    payload: schemas.CallSessionCreate,
    db: Session = Depends(get_db),
) -> schemas.CallSessionOut:
    call_session = models.CallSession(
        patient_umid=payload.patient_umid,
        doctor_id=payload.doctor_id,
        appointment_id=payload.appointment_id,
        stream_call_id=payload.stream_call_id,
        status="created",
    )
    db.add(call_session)
    db.commit()
    db.refresh(call_session)
    return call_session


@app.post(
    "/api/v1/calls/{call_id}/start",
    response_model=schemas.CallSessionOut,
    summary="Mark a call session as started",
)
def mark_call_started(
    call_id: int,
    payload: schemas.CallSessionStatusUpdate,
    db: Session = Depends(get_db),
) -> schemas.CallSessionOut:
    call_session = db.query(models.CallSession).get(call_id)
    if call_session is None:
        raise HTTPException(status_code=404, detail="Call session not found")

    if payload.stream_call_id is not None:
        call_session.stream_call_id = payload.stream_call_id

    if call_session.started_at is None:
        call_session.started_at = datetime.now(timezone.utc)
    call_session.status = "started"

    db.commit()
    db.refresh(call_session)
    return call_session


@app.post(
    "/api/v1/calls/{call_id}/end",
    response_model=schemas.CallSessionOut,
    summary="Mark a call session as ended",
)
def mark_call_ended(
    call_id: int,
    payload: schemas.CallSessionStatusUpdate,
    db: Session = Depends(get_db),
) -> schemas.CallSessionOut:
    call_session = db.query(models.CallSession).get(call_id)
    if call_session is None:
        raise HTTPException(status_code=404, detail="Call session not found")

    if payload.stream_call_id is not None:
        call_session.stream_call_id = payload.stream_call_id

    if call_session.ended_at is None:
        call_session.ended_at = datetime.now(timezone.utc)
    call_session.status = "completed"

    db.commit()
    db.refresh(call_session)
    return call_session


@app.get(
    "/api/v1/calls",
    response_model=List[schemas.CallSessionOut],
    summary="List call sessions between patients and doctors",
)
def list_calls(
    patient_umid: Optional[int] = Query(default=None),
    doctor_id: Optional[str] = Query(default=None),
    status: Optional[str] = Query(default=None),
    from_ts: Optional[datetime] = Query(default=None),
    to_ts: Optional[datetime] = Query(default=None),
    limit: int = Query(default=100, ge=1, le=1000),
    db: Session = Depends(get_db),
) -> List[schemas.CallSessionOut]:
    query = db.query(models.CallSession)

    if patient_umid is not None:
        query = query.filter(models.CallSession.patient_umid == patient_umid)
    if doctor_id:
        query = query.filter(models.CallSession.doctor_id == doctor_id)
    if status:
        query = query.filter(models.CallSession.status == status)
    if from_ts is not None:
        query = query.filter(models.CallSession.created_at >= from_ts)
    if to_ts is not None:
        query = query.filter(models.CallSession.created_at <= to_ts)

    calls = query.order_by(models.CallSession.created_at.desc()).limit(limit).all()
    return calls


@app.post(
    "/api/v1/whatsapp/messages",
    response_model=schemas.WhatsappMessageOut,
    summary="Send/log a WhatsApp message to a patient or doctor",
)
def create_whatsapp_message(
    payload: schemas.WhatsappMessageCreate,
    db: Session = Depends(get_db),
) -> schemas.WhatsappMessageOut:
    # Prepare persistence record first.
    message = models.WhatsappMessage(
        recipient_type=payload.recipient_type,
        patient_umid=payload.patient_umid,
        doctor_id=payload.doctor_id,
        phone_number=payload.phone_number,
        template_name=payload.template_name,
        body_text=payload.body_text,
        payload_json=None if payload.payload is None else str(payload.payload),
        status="queued",
    )
    db.add(message)
    db.commit()
    db.refresh(message)

    # Call the provider abstraction (currently a stub).
    external_message_id, status, error_message = send_whatsapp_message(
        phone_number=payload.phone_number,
        body_text=payload.body_text,
        template_name=payload.template_name,
        payload=payload.payload,
    )

    # Update the record with provider info.
    if external_message_id is not None:
        message.external_message_id = external_message_id
    if status:
        message.status = status
    if error_message:
        message.error_message = error_message

    db.commit()
    db.refresh(message)
    return message


@app.get(
    "/api/v1/whatsapp/messages",
    response_model=List[schemas.WhatsappMessageOut],
    summary="List WhatsApp messages with filters",
)
def list_whatsapp_messages(
    patient_umid: Optional[int] = Query(default=None),
    doctor_id: Optional[str] = Query(default=None),
    status: Optional[str] = Query(default=None),
    phone_number: Optional[str] = Query(default=None),
    limit: int = Query(default=100, ge=1, le=1000),
    db: Session = Depends(get_db),
) -> List[schemas.WhatsappMessageOut]:
    query = db.query(models.WhatsappMessage)

    if patient_umid is not None:
        query = query.filter(models.WhatsappMessage.patient_umid == patient_umid)
    if doctor_id:
        query = query.filter(models.WhatsappMessage.doctor_id == doctor_id)
    if status:
        query = query.filter(models.WhatsappMessage.status == status)
    if phone_number:
        query = query.filter(models.WhatsappMessage.phone_number == phone_number)

    messages = (
        query.order_by(models.WhatsappMessage.created_at.desc()).limit(limit).all()
    )
    return messages


# ============================================================================
# Disease Detection Endpoints
# ============================================================================

class ArticleRequest(BaseModel):
    """Request model for article processing"""
    text: str
    title: str = ""
    save_to_db: bool = False


@app.post(
    "/api/detection/process",
    summary="Process article text for disease detection",
)
def process_article_for_detection(request: ArticleRequest) -> dict:
    """
    Process article text through disease detection pipeline.
    
    Extracts disease signals, normalizes to ICD-11, calculates risk scores,
    and optionally saves to detection database.
    """
    try:
        result = detection_service.process_article(
            text=request.text,
            title=request.title,
            save_to_db=request.save_to_db
        )
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except RuntimeError as e:
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Processing error: {str(e)}")


@app.get(
    "/api/detection/health",
    summary="Health check for detection system",
)
def detection_health_check() -> dict:
    """
    Check health status of disease detection system engines.
    """
    return {
        "status": "healthy",
        **detection_service.get_health_status()
    }


@app.get("/api/v1/whatsapp/registrations", summary="List WhatsApp registrations")
def list_whatsapp_registrations(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """
    List migrant worker registrations from WhatsApp bot.
    """
    registrations = db.query(whatsapp_models.MigrantWorkerRegistration)\
      .offset(skip)\
      .limit(limit)\
      .all()

    return {
      "count": len(registrations),
      "registrations": registrations
    }


@app.get("/api/v1/whatsapp/registrations/{phone_number}", summary="Get registration by phone")
def get_whatsapp_registration(phone_number: str, db: Session = Depends(get_db)):
    """
    Get migrant worker registration by phone number.
    """
    registration = db.query(whatsapp_models.MigrantWorkerRegistration)\
      .filter(whatsapp_models.MigrantWorkerRegistration.phone_number == phone_number)\
      .first()

    if not registration:
      raise HTTPException(status_code=404, detail="Registration not found")

    return registration


@app.get("/api/v1/whatsapp/sessions/active", summary="List active sessions")
def list_active_sessions(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """
    List active WhatsApp conversation sessions.
    """
    sessions = db.query(whatsapp_models.WhatsAppSession)\
      .filter(whatsapp_models.WhatsAppSession.status == whatsapp_models.SessionStatus.IN_PROGRESS)\
      .offset(skip)\
      .limit(limit)\
      .all()

    return {
      "count": len(sessions),
      "sessions": sessions
    }


if __name__ == "__main__":
    # For local development:
    #   python -m backend.main
    # or use uvicorn:
    #   uvicorn backend.main:app --reload
    import uvicorn

    uvicorn.run("backend.main:app", host="0.0.0.0", port=8000, reload=True)
