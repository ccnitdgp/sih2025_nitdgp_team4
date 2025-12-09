"""Geofence router for managing migrant movement restrictions."""

from typing import List, Optional
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import CurrentUser, AdminUser
from app.models.user import UserRole
from app.models.geofence import Geofence
from app.models.migrant import Migrant
from app.schemas.geofence import (
    GeofenceCreate, GeofenceUpdate, GeofenceResponse, GeofenceWithMigrant
)
from app.services.auth import get_district_scope

router = APIRouter()


@router.post("", response_model=GeofenceResponse)
def create_geofence(
    geofence_data: GeofenceCreate,
    current_user: AdminUser,
    db: Session = Depends(get_db),
):
    """
    Create a geofence for a migrant. Only SuperAdmin and Admin can create.
    """
    # Verify migrant exists
    migrant = db.query(Migrant).filter(Migrant.id == geofence_data.migrant_id).first()
    if not migrant:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Migrant not found",
        )
    
    # Check district access
    scope = get_district_scope(current_user)
    if scope and migrant.district_id != scope:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to this migrant",
        )
    
    # Deactivate any existing active geofences for this migrant
    existing_geofences = db.query(Geofence).filter(
        Geofence.migrant_id == geofence_data.migrant_id,
        Geofence.is_active == True
    ).all()
    
    for gf in existing_geofences:
        gf.is_active = False
    
    geofence = Geofence(
        migrant_id=geofence_data.migrant_id,
        center_lat=geofence_data.center_lat,
        center_lng=geofence_data.center_lng,
        radius_meters=geofence_data.radius_meters,
        reason=geofence_data.reason,
        disease_name=geofence_data.disease_name,
        valid_until=geofence_data.valid_until,
        created_by=current_user.id,
    )
    
    db.add(geofence)
    db.commit()
    db.refresh(geofence)
    
    # Mark migrant as quarantined if geofence is created
    migrant.is_quarantined = True
    db.commit()
    
    return geofence


@router.get("", response_model=List[GeofenceWithMigrant])
def list_geofences(
    current_user: AdminUser,
    db: Session = Depends(get_db),
    migrant_id: Optional[UUID] = Query(None),
    is_active: Optional[bool] = Query(None),
    district_id: Optional[UUID] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
):
    """List geofences with optional filters."""
    query = db.query(Geofence).join(Migrant)
    
    # District scoping
    scope = get_district_scope(current_user)
    if scope:
        query = query.filter(Migrant.district_id == scope)
    elif district_id:
        query = query.filter(Migrant.district_id == district_id)
    
    if migrant_id:
        query = query.filter(Geofence.migrant_id == migrant_id)
    
    if is_active is not None:
        query = query.filter(Geofence.is_active == is_active)
    
    geofences = query.order_by(Geofence.created_at.desc()).offset(skip).limit(limit).all()
    
    result = []
    for gf in geofences:
        migrant = db.query(Migrant).filter(Migrant.id == gf.migrant_id).first()
        result.append(GeofenceWithMigrant(
            id=gf.id,
            migrant_id=gf.migrant_id,
            center_lat=gf.center_lat,
            center_lng=gf.center_lng,
            radius_meters=gf.radius_meters,
            is_active=gf.is_active,
            reason=gf.reason,
            disease_name=gf.disease_name,
            valid_from=gf.valid_from,
            valid_until=gf.valid_until,
            created_by=gf.created_by,
            created_at=gf.created_at,
            updated_at=gf.updated_at,
            migrant_name=migrant.name if migrant else None,
            migrant_umid=migrant.umid if migrant else None,
        ))
    
    return result


@router.get("/{geofence_id}", response_model=GeofenceWithMigrant)
def get_geofence(
    geofence_id: UUID,
    current_user: AdminUser,
    db: Session = Depends(get_db),
):
    """Get geofence by ID."""
    geofence = db.query(Geofence).filter(Geofence.id == geofence_id).first()
    if not geofence:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Geofence not found",
        )
    
    migrant = db.query(Migrant).filter(Migrant.id == geofence.migrant_id).first()
    
    # Check access
    scope = get_district_scope(current_user)
    if scope and migrant and migrant.district_id != scope:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied",
        )
    
    return GeofenceWithMigrant(
        id=geofence.id,
        migrant_id=geofence.migrant_id,
        center_lat=geofence.center_lat,
        center_lng=geofence.center_lng,
        radius_meters=geofence.radius_meters,
        is_active=geofence.is_active,
        reason=geofence.reason,
        disease_name=geofence.disease_name,
        valid_from=geofence.valid_from,
        valid_until=geofence.valid_until,
        created_by=geofence.created_by,
        created_at=geofence.created_at,
        updated_at=geofence.updated_at,
        migrant_name=migrant.name if migrant else None,
        migrant_umid=migrant.umid if migrant else None,
    )


@router.patch("/{geofence_id}", response_model=GeofenceResponse)
def update_geofence(
    geofence_id: UUID,
    geofence_data: GeofenceUpdate,
    current_user: AdminUser,
    db: Session = Depends(get_db),
):
    """Update geofence."""
    geofence = db.query(Geofence).filter(Geofence.id == geofence_id).first()
    if not geofence:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Geofence not found",
        )
    
    migrant = db.query(Migrant).filter(Migrant.id == geofence.migrant_id).first()
    
    # Check access
    scope = get_district_scope(current_user)
    if scope and migrant and migrant.district_id != scope:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied",
        )
    
    update_data = geofence_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(geofence, field, value)
    
    # If geofence is deactivated, update migrant quarantine status
    if "is_active" in update_data and not update_data["is_active"]:
        # Check if there are other active geofences
        other_active = db.query(Geofence).filter(
            Geofence.migrant_id == geofence.migrant_id,
            Geofence.id != geofence_id,
            Geofence.is_active == True
        ).first()
        
        if not other_active and migrant:
            migrant.is_quarantined = False
    
    db.commit()
    db.refresh(geofence)
    
    return geofence


@router.delete("/{geofence_id}")
def deactivate_geofence(
    geofence_id: UUID,
    current_user: AdminUser,
    db: Session = Depends(get_db),
):
    """Deactivate a geofence."""
    geofence = db.query(Geofence).filter(Geofence.id == geofence_id).first()
    if not geofence:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Geofence not found",
        )
    
    migrant = db.query(Migrant).filter(Migrant.id == geofence.migrant_id).first()
    
    # Check access
    scope = get_district_scope(current_user)
    if scope and migrant and migrant.district_id != scope:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied",
        )
    
    geofence.is_active = False
    
    # Update migrant quarantine status
    other_active = db.query(Geofence).filter(
        Geofence.migrant_id == geofence.migrant_id,
        Geofence.id != geofence_id,
        Geofence.is_active == True
    ).first()
    
    if not other_active and migrant:
        migrant.is_quarantined = False
    
    db.commit()
    
    return {"message": "Geofence deactivated"}


@router.get("/migrant/{migrant_id}/active", response_model=Optional[GeofenceResponse])
def get_migrant_active_geofence(
    migrant_id: UUID,
    current_user: CurrentUser,
    db: Session = Depends(get_db),
):
    """Get active geofence for a migrant."""
    migrant = db.query(Migrant).filter(Migrant.id == migrant_id).first()
    if not migrant:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Migrant not found",
        )
    
    # Check access
    scope = get_district_scope(current_user)
    if scope and migrant.district_id != scope:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied",
        )
    
    geofence = db.query(Geofence).filter(
        Geofence.migrant_id == migrant_id,
        Geofence.is_active == True
    ).first()
    
    return geofence

