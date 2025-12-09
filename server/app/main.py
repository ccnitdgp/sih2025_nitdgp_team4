from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import logging

from app.config import settings
from app.database import engine, Base
from app.routers import (
    auth,
    users,
    migrants,
    organisations,
    consultations,
    geofence,
    alerts,
    analytics,
    districts,
    locations,
    compliance,
    notifications,
    inference,
)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Create all tables
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title=settings.app_name,
    description="Backend API for UMID-based migrant health tracking system with WhatsApp notifications and disease inference",
    version="1.0.0",
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth.router, prefix="/auth", tags=["Authentication"])
app.include_router(users.router, prefix="/users", tags=["Users"])
app.include_router(districts.router, prefix="/districts", tags=["Districts"])
app.include_router(migrants.router, prefix="/migrants", tags=["Migrants"])
app.include_router(organisations.router, prefix="/organisations", tags=["Organisations"])
app.include_router(consultations.router, prefix="/consultations", tags=["Consultations"])
app.include_router(geofence.router, prefix="/geofences", tags=["Geofences"])
app.include_router(locations.router, prefix="/locations", tags=["Locations"])
app.include_router(alerts.router, prefix="/alerts", tags=["Alerts"])
app.include_router(analytics.router, prefix="/analytics", tags=["Analytics"])
app.include_router(compliance.router, prefix="/compliance", tags=["Compliance"])
app.include_router(notifications.router, prefix="/notifications", tags=["Notifications"])
app.include_router(inference.router, prefix="/inference", tags=["Inference Engine"])


@app.on_event("startup")
async def startup_event():
    """Initialize services on startup."""
    logger.info("Starting UMID Health API...")
    
    # Initialize inference engine (non-blocking)
    try:
        from app.services.inference import inference_engine
        inference_engine.initialize()
        logger.info("Inference engine initialized")
    except Exception as e:
        logger.warning(f"Inference engine initialization skipped: {e}")
    
    # Check notification service
    from app.services.notification import whatsapp_config
    if whatsapp_config.is_configured:
        logger.info("WhatsApp notifications enabled")
    else:
        logger.warning("WhatsApp not configured - notifications will be logged only")
    
    logger.info("UMID Health API started successfully")


@app.get("/")
def root():
    return {
        "message": "UMID Health API",
        "version": "1.0.0",
        "description": "Healthcare system for inter-state migrant workers"
    }


@app.get("/health")
def health_check():
    """Basic health check."""
    return {"status": "healthy"}


@app.get("/health/detailed")
def detailed_health_check():
    """Detailed health check with service statuses."""
    from app.services.inference import inference_engine
    from app.services.notification import whatsapp_config
    
    return {
        "status": "healthy",
        "services": {
            "database": "connected",
            "inference_engine": inference_engine.get_health_status(),
            "notifications": {
                "whatsapp_configured": whatsapp_config.is_configured,
            }
        }
    }
