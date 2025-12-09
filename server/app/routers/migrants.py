"""Migrants router for migrant management."""

from typing import List, Optional
from uuid import UUID
import logging
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import CurrentUser, MigrantCreator
from app.models.user import UserRole
from app.models.migrant import Migrant, MigrantStatus
from app.schemas.migrant import (
    MigrantCreate,
    MigrantUpdate,
    MigrantResponse,
    MigrantWithDetails,
)
from app.services.umid import generate_umid, is_valid_umid
from app.services.auth import get_district_scope
from app.services.notification import notification_service

router = APIRouter()
logger = logging.getLogger(__name__)


@router.post("", response_model=MigrantResponse)
def create_migrant(
    migrant_data: MigrantCreate,
    current_user: MigrantCreator,
    db: Session = Depends(get_db),
):
    """
    Create a new migrant with auto-generated UMID.
    SuperAdmin, Admin, and Doctor can create migrants.
    """
    # Determine district
    district_id = migrant_data.district_id
    if current_user.role in [UserRole.ADMIN, UserRole.DOCTOR]:
        district_id = current_user.district_id

    if not district_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="District ID is required",
        )

    # Check for duplicate Aadhar if provided
    if migrant_data.aadhar_id:
        existing = (
            db.query(Migrant)
            .filter(Migrant.aadhar_id == migrant_data.aadhar_id)
            .first()
        )
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Migrant with Aadhar ID already exists. UMID: {existing.umid}",
            )

    # Check for duplicate ABHA if provided
    if migrant_data.abha_id:
        existing = (
            db.query(Migrant).filter(Migrant.abha_id == migrant_data.abha_id).first()
        )
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Migrant with ABHA ID already exists. UMID: {existing.umid}",
            )

    # Generate UMID
    umid = generate_umid(db)

    migrant = Migrant(
        umid=umid,
        name=migrant_data.name,
        age=migrant_data.age,
        gender=migrant_data.gender,
        phone=migrant_data.phone,
        aadhar_id=migrant_data.aadhar_id,
        abha_id=migrant_data.abha_id,
        medical_history=migrant_data.medical_history or {},
        district_id=district_id,
        organisation_id=migrant_data.organisation_id,
        created_by=current_user.id,
    )

    db.add(migrant)
    db.commit()
    db.refresh(migrant)

    # Send WhatsApp registration confirmation in the background of this request
    try:
        success, result = notification_service.notify_migrant_registration(
            migrant=migrant,
            umid=umid,
        )
        if not success:
            logger.warning(
                "Failed to send migrant registration WhatsApp message: %s", result
            )
    except Exception as exc:
        logger.error("Error while sending registration notification: %s", exc)

    return migrant


@router.get("", response_model=List[MigrantResponse])
def list_migrants(
    current_user: CurrentUser,
    db: Session = Depends(get_db),
    status_filter: Optional[MigrantStatus] = Query(None, alias="status"),
    organisation_id: Optional[UUID] = Query(None),
    district_id: Optional[UUID] = Query(None),
    is_quarantined: Optional[bool] = Query(None),
    search: Optional[str] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
):
    """
    List migrants with optional filters.
    Results are scoped based on user role.
    """
    query = db.query(Migrant)

    # Role-based scoping
    if current_user.role == UserRole.ADMIN:
        query = query.filter(Migrant.district_id == current_user.district_id)
    elif current_user.role == UserRole.DOCTOR:
        query = query.filter(Migrant.district_id == current_user.district_id)
    elif current_user.role == UserRole.ORG_USER:
        query = query.filter(Migrant.organisation_id == current_user.organisation_id)
    # SuperAdmin sees all

    # Apply filters
    if status_filter:
        query = query.filter(Migrant.status == status_filter)

    if organisation_id:
        query = query.filter(Migrant.organisation_id == organisation_id)

    if district_id and current_user.role == UserRole.SUPER_ADMIN:
        query = query.filter(Migrant.district_id == district_id)

    if is_quarantined is not None:
        query = query.filter(Migrant.is_quarantined == is_quarantined)

    if search:
        search_term = f"%{search}%"
        query = query.filter(
            (Migrant.name.ilike(search_term))
            | (Migrant.umid.ilike(search_term))
            | (Migrant.phone.ilike(search_term))
        )

    return query.order_by(Migrant.created_at.desc()).offset(skip).limit(limit).all()


@router.get("/by-umid/{umid}", response_model=MigrantResponse)
def get_migrant_by_umid(
    umid: str,
    current_user: CurrentUser,
    db: Session = Depends(get_db),
):
    """Get migrant by UMID."""
    if not is_valid_umid(umid):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid UMID format",
        )

    migrant = db.query(Migrant).filter(Migrant.umid == umid).first()
    if not migrant:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Migrant not found",
        )

    # Check access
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

    return migrant


@router.get("/{migrant_id}", response_model=MigrantResponse)
def get_migrant(
    migrant_id: UUID,
    current_user: CurrentUser,
    db: Session = Depends(get_db),
):
    """Get migrant by ID."""
    migrant = db.query(Migrant).filter(Migrant.id == migrant_id).first()
    if not migrant:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Migrant not found",
        )

    # Check access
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

    return migrant


@router.patch("/{migrant_id}", response_model=MigrantResponse)
def update_migrant(
    migrant_id: UUID,
    migrant_data: MigrantUpdate,
    current_user: MigrantCreator,
    db: Session = Depends(get_db),
):
    """Update migrant details."""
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

    # Update fields
    update_data = migrant_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(migrant, field, value)

    db.commit()
    db.refresh(migrant)

    return migrant


@router.delete("/{migrant_id}")
def remove_migrant(
    migrant_id: UUID,
    current_user: MigrantCreator,
    db: Session = Depends(get_db),
):
    """Remove migrant (soft delete by setting status to REMOVED)."""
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

    migrant.status = MigrantStatus.REMOVED
    db.commit()

    return {"message": "Migrant removed successfully", "umid": migrant.umid}
