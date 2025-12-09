"""Location router for tracking migrant positions and checking geofence breaches."""

from typing import List, Optional
from uuid import UUID
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException, status, Query, BackgroundTasks
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import CurrentUser
from app.models.user import UserRole
from app.models.location_log import LocationLog
from app.models.migrant import Migrant
from app.schemas.location import LocationLogCreate, LocationLogResponse, LocationLogBatch
from app.services.auth import get_district_scope
from app.services.geofence import process_location_for_geofence

router = APIRouter()


@router.post("", response_model=LocationLogResponse)
def log_location(
    location_data: LocationLogCreate,
    background_tasks: BackgroundTasks,
    current_user: CurrentUser,
    db: Session = Depends(get_db),
):
    """
    Log a location update for a migrant.
    Also checks for geofence breaches in background.
    """
    # Verify migrant exists
    migrant = db.query(Migrant).filter(Migrant.id == location_data.migrant_id).first()
    if not migrant:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Migrant not found",
        )
    
    # Access check
    scope = get_district_scope(current_user)
    if scope and migrant.district_id != scope:
        if current_user.role == UserRole.ORG_USER:
            if migrant.organisation_id != current_user.organisation_id:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Access denied",
                )
        elif current_user.role != UserRole.MIGRANT or str(current_user.id) != str(location_data.migrant_id):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied",
            )
    
    location_log = LocationLog(
        migrant_id=location_data.migrant_id,
        latitude=location_data.latitude,
        longitude=location_data.longitude,
        accuracy_meters=location_data.accuracy_meters,
        source=location_data.source,
        device_id=location_data.device_id,
    )
    
    db.add(location_log)
    db.commit()
    db.refresh(location_log)
    
    # Check geofence in background to not block response
    # For immediate response, we process synchronously but could be made async
    alert = process_location_for_geofence(
        db,
        location_data.migrant_id,
        location_data.latitude,
        location_data.longitude,
    )
    
    return location_log


@router.post("/batch")
def log_locations_batch(
    batch_data: LocationLogBatch,
    current_user: CurrentUser,
    db: Session = Depends(get_db),
):
    """
    Log multiple location updates at once (for offline sync scenarios).
    """
    logged_count = 0
    alerts_generated = 0
    
    for location_data in batch_data.locations:
        # Verify migrant exists
        migrant = db.query(Migrant).filter(Migrant.id == location_data.migrant_id).first()
        if not migrant:
            continue
        
        # Basic access check (simplified for batch)
        scope = get_district_scope(current_user)
        if scope and migrant.district_id != scope:
            continue
        
        location_log = LocationLog(
            migrant_id=location_data.migrant_id,
            latitude=location_data.latitude,
            longitude=location_data.longitude,
            accuracy_meters=location_data.accuracy_meters,
            source=location_data.source,
            device_id=location_data.device_id,
        )
        
        db.add(location_log)
        logged_count += 1
        
        # Check geofence
        alert = process_location_for_geofence(
            db,
            location_data.migrant_id,
            location_data.latitude,
            location_data.longitude,
        )
        if alert:
            alerts_generated += 1
    
    db.commit()
    
    return {
        "message": "Batch processed",
        "logged_count": logged_count,
        "alerts_generated": alerts_generated,
    }


@router.get("/migrant/{migrant_id}", response_model=List[LocationLogResponse])
def get_migrant_locations(
    migrant_id: UUID,
    current_user: CurrentUser,
    db: Session = Depends(get_db),
    from_date: Optional[datetime] = Query(None),
    to_date: Optional[datetime] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
):
    """Get location history for a migrant."""
    migrant = db.query(Migrant).filter(Migrant.id == migrant_id).first()
    if not migrant:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Migrant not found",
        )
    
    # Access check
    scope = get_district_scope(current_user)
    if scope and migrant.district_id != scope:
        if current_user.role == UserRole.ORG_USER:
            if migrant.organisation_id != current_user.organisation_id:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Access denied",
                )
        else:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied",
            )
    
    query = db.query(LocationLog).filter(LocationLog.migrant_id == migrant_id)
    
    if from_date:
        query = query.filter(LocationLog.captured_at >= from_date)
    if to_date:
        query = query.filter(LocationLog.captured_at <= to_date)
    
    return query.order_by(LocationLog.captured_at.desc()).offset(skip).limit(limit).all()


@router.get("/migrant/{migrant_id}/latest", response_model=Optional[LocationLogResponse])
def get_migrant_latest_location(
    migrant_id: UUID,
    current_user: CurrentUser,
    db: Session = Depends(get_db),
):
    """Get the latest location for a migrant."""
    migrant = db.query(Migrant).filter(Migrant.id == migrant_id).first()
    if not migrant:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Migrant not found",
        )
    
    # Access check
    scope = get_district_scope(current_user)
    if scope and migrant.district_id != scope:
        if current_user.role == UserRole.ORG_USER:
            if migrant.organisation_id != current_user.organisation_id:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Access denied",
                )
        else:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied",
            )
    
    return db.query(LocationLog).filter(
        LocationLog.migrant_id == migrant_id
    ).order_by(LocationLog.captured_at.desc()).first()


@router.get("/migrant/{migrant_id}/recent", response_model=List[LocationLogResponse])
def get_migrant_recent_locations(
    migrant_id: UUID,
    current_user: CurrentUser,
    db: Session = Depends(get_db),
    hours: int = Query(24, ge=1, le=168),  # Default 24 hours, max 1 week
):
    """Get recent locations for a migrant within specified hours."""
    migrant = db.query(Migrant).filter(Migrant.id == migrant_id).first()
    if not migrant:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Migrant not found",
        )
    
    # Access check
    scope = get_district_scope(current_user)
    if scope and migrant.district_id != scope:
        if current_user.role == UserRole.ORG_USER:
            if migrant.organisation_id != current_user.organisation_id:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Access denied",
                )
        else:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied",
            )
    
    cutoff = datetime.utcnow() - timedelta(hours=hours)
    
    return db.query(LocationLog).filter(
        LocationLog.migrant_id == migrant_id,
        LocationLog.captured_at >= cutoff
    ).order_by(LocationLog.captured_at.desc()).all()
