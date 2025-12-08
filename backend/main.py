from typing import List

from fastapi import Depends, FastAPI, HTTPException
from sqlalchemy.orm import Session

from . import config, models, schemas
from .database import SessionLocal, engine

# Create database tables on startup (simple approach for now).
models.Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Arogyam Location Backend",
    version="0.1.0",
    description=(
        "Backend service responsible for ingesting and storing "
        "time-series geolocation data from the Android application."
    ),
)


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


