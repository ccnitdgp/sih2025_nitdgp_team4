from typing import List, Optional

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from pydantic import BaseModel

from . import config, models, schemas
from .database import SessionLocal, engine
from .dhis2_service import dhis2_service

# Create database tables on startup (simple approach for now).
models.Base.metadata.create_all(bind=engine)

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
def create_patient(patient: PatientCreate) -> dict:
    """
    Create a new patient in DHIS2 Kerala OPD v1 program.

    This endpoint creates a tracked entity with enrollment in the Kerala OPD program,
    including patient demographics and medical history.
    """
    try:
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


if __name__ == "__main__":
    # For local development:
    #   python -m backend.main
    # or use uvicorn:
    #   uvicorn backend.main:app --reload
    import uvicorn

    uvicorn.run("backend.main:app", host="0.0.0.0", port=8000, reload=True)


