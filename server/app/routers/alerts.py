"""Alerts router for managing geofence breach and other alerts."""

from typing import List, Optional
from uuid import UUID
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import CurrentUser, AdminUser
from app.models.user import UserRole
from app.models.alert import Alert, AlertStatus
from app.models.migrant import Migrant
from app.schemas.alert import AlertUpdate, AlertResponse, AlertWithDetails
from app.services.auth import get_district_scope

router = APIRouter()


@router.get("", response_model=List[AlertWithDetails])
def list_alerts(
    current_user: AdminUser,
    db: Session = Depends(get_db),
    status_filter: Optional[AlertStatus] = Query(None, alias="status"),
    alert_type: Optional[str] = Query(None),
    migrant_id: Optional[UUID] = Query(None),
    district_id: Optional[UUID] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
):
    """List alerts with optional filters. Scoped by district for Admin."""
    query = db.query(Alert).join(Migrant)
    
    # District scoping
    scope = get_district_scope(current_user)
    if scope:
        query = query.filter(Migrant.district_id == scope)
    elif district_id:
        query = query.filter(Migrant.district_id == district_id)
    
    if status_filter:
        query = query.filter(Alert.status == status_filter)
    
    if alert_type:
        query = query.filter(Alert.alert_type == alert_type)
    
    if migrant_id:
        query = query.filter(Alert.migrant_id == migrant_id)
    
    alerts = query.order_by(Alert.triggered_at.desc()).offset(skip).limit(limit).all()
    
    result = []
    for alert in alerts:
        migrant = db.query(Migrant).filter(Migrant.id == alert.migrant_id).first()
        result.append(AlertWithDetails(
            id=alert.id,
            migrant_id=alert.migrant_id,
            geofence_id=alert.geofence_id,
            alert_type=alert.alert_type,
            status=alert.status,
            message=alert.message,
            breach_lat=alert.breach_lat,
            breach_lng=alert.breach_lng,
            distance_from_fence=alert.distance_from_fence,
            triggered_at=alert.triggered_at,
            acknowledged_at=alert.acknowledged_at,
            resolved_by=alert.resolved_by,
            resolved_at=alert.resolved_at,
            resolution_notes=alert.resolution_notes,
            migrant_name=migrant.name if migrant else None,
            migrant_umid=migrant.umid if migrant else None,
            district_name=None,  # Could be expanded with district join
        ))
    
    return result


@router.get("/active", response_model=List[AlertWithDetails])
def list_active_alerts(
    current_user: AdminUser,
    db: Session = Depends(get_db),
    district_id: Optional[UUID] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
):
    """List only active alerts (not resolved or dismissed)."""
    query = db.query(Alert).join(Migrant).filter(
        Alert.status.in_([AlertStatus.ACTIVE, AlertStatus.ACKNOWLEDGED])
    )
    
    scope = get_district_scope(current_user)
    if scope:
        query = query.filter(Migrant.district_id == scope)
    elif district_id:
        query = query.filter(Migrant.district_id == district_id)
    
    alerts = query.order_by(Alert.triggered_at.desc()).offset(skip).limit(limit).all()
    
    result = []
    for alert in alerts:
        migrant = db.query(Migrant).filter(Migrant.id == alert.migrant_id).first()
        result.append(AlertWithDetails(
            id=alert.id,
            migrant_id=alert.migrant_id,
            geofence_id=alert.geofence_id,
            alert_type=alert.alert_type,
            status=alert.status,
            message=alert.message,
            breach_lat=alert.breach_lat,
            breach_lng=alert.breach_lng,
            distance_from_fence=alert.distance_from_fence,
            triggered_at=alert.triggered_at,
            acknowledged_at=alert.acknowledged_at,
            resolved_by=alert.resolved_by,
            resolved_at=alert.resolved_at,
            resolution_notes=alert.resolution_notes,
            migrant_name=migrant.name if migrant else None,
            migrant_umid=migrant.umid if migrant else None,
            district_name=None,
        ))
    
    return result


@router.get("/{alert_id}", response_model=AlertWithDetails)
def get_alert(
    alert_id: UUID,
    current_user: AdminUser,
    db: Session = Depends(get_db),
):
    """Get alert by ID."""
    alert = db.query(Alert).filter(Alert.id == alert_id).first()
    if not alert:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Alert not found",
        )
    
    migrant = db.query(Migrant).filter(Migrant.id == alert.migrant_id).first()
    
    # Check access
    scope = get_district_scope(current_user)
    if scope and migrant and migrant.district_id != scope:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied",
        )
    
    return AlertWithDetails(
        id=alert.id,
        migrant_id=alert.migrant_id,
        geofence_id=alert.geofence_id,
        alert_type=alert.alert_type,
        status=alert.status,
        message=alert.message,
        breach_lat=alert.breach_lat,
        breach_lng=alert.breach_lng,
        distance_from_fence=alert.distance_from_fence,
        triggered_at=alert.triggered_at,
        acknowledged_at=alert.acknowledged_at,
        resolved_by=alert.resolved_by,
        resolved_at=alert.resolved_at,
        resolution_notes=alert.resolution_notes,
        migrant_name=migrant.name if migrant else None,
        migrant_umid=migrant.umid if migrant else None,
        district_name=None,
    )


@router.post("/{alert_id}/acknowledge")
def acknowledge_alert(
    alert_id: UUID,
    current_user: AdminUser,
    db: Session = Depends(get_db),
):
    """Acknowledge an alert."""
    alert = db.query(Alert).filter(Alert.id == alert_id).first()
    if not alert:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Alert not found",
        )
    
    migrant = db.query(Migrant).filter(Migrant.id == alert.migrant_id).first()
    
    # Check access
    scope = get_district_scope(current_user)
    if scope and migrant and migrant.district_id != scope:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied",
        )
    
    if alert.status != AlertStatus.ACTIVE:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Alert is not in active state",
        )
    
    alert.status = AlertStatus.ACKNOWLEDGED
    alert.acknowledged_at = datetime.utcnow()
    db.commit()
    
    return {"message": "Alert acknowledged"}


@router.post("/{alert_id}/resolve")
def resolve_alert(
    alert_id: UUID,
    alert_data: AlertUpdate,
    current_user: AdminUser,
    db: Session = Depends(get_db),
):
    """Resolve an alert."""
    alert = db.query(Alert).filter(Alert.id == alert_id).first()
    if not alert:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Alert not found",
        )
    
    migrant = db.query(Migrant).filter(Migrant.id == alert.migrant_id).first()
    
    # Check access
    scope = get_district_scope(current_user)
    if scope and migrant and migrant.district_id != scope:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied",
        )
    
    if alert.status in [AlertStatus.RESOLVED, AlertStatus.DISMISSED]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Alert is already resolved or dismissed",
        )
    
    alert.status = AlertStatus.RESOLVED
    alert.resolved_by = current_user.id
    alert.resolved_at = datetime.utcnow()
    if alert_data.resolution_notes:
        alert.resolution_notes = alert_data.resolution_notes
    
    db.commit()
    
    return {"message": "Alert resolved"}


@router.post("/{alert_id}/dismiss")
def dismiss_alert(
    alert_id: UUID,
    alert_data: AlertUpdate,
    current_user: AdminUser,
    db: Session = Depends(get_db),
):
    """Dismiss an alert (false positive, etc.)."""
    alert = db.query(Alert).filter(Alert.id == alert_id).first()
    if not alert:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Alert not found",
        )
    
    migrant = db.query(Migrant).filter(Migrant.id == alert.migrant_id).first()
    
    # Check access
    scope = get_district_scope(current_user)
    if scope and migrant and migrant.district_id != scope:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied",
        )
    
    alert.status = AlertStatus.DISMISSED
    alert.resolved_by = current_user.id
    alert.resolved_at = datetime.utcnow()
    if alert_data.resolution_notes:
        alert.resolution_notes = alert_data.resolution_notes
    
    db.commit()
    
    return {"message": "Alert dismissed"}

