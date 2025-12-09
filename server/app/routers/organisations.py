"""Organisations router for organisation and migrant-org link management."""

from typing import List, Optional
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.database import get_db
from app.deps import CurrentUser, AdminUser, OrgUser
from app.models.user import UserRole
from app.models.organisation import Organisation
from app.models.migrant import Migrant, MigrantStatus
from app.schemas.organisation import (
    OrganisationCreate, OrganisationUpdate, OrganisationResponse, OrganisationWithStats
)
from app.schemas.migrant import MigrantResponse
from app.services.auth import get_district_scope

router = APIRouter()


@router.post("", response_model=OrganisationResponse)
def create_organisation(
    org_data: OrganisationCreate,
    current_user: AdminUser,
    db: Session = Depends(get_db),
):
    """Create a new organisation. Only SuperAdmin and Admin can create."""
    # District scoping for Admin
    district_id = org_data.district_id
    if current_user.role == UserRole.ADMIN:
        if district_id != current_user.district_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Admin can only create organisations in their district",
            )
    
    org = Organisation(
        name=org_data.name,
        registration_no=org_data.registration_no,
        contact_person=org_data.contact_person,
        contact_phone=org_data.contact_phone,
        contact_email=org_data.contact_email,
        address=org_data.address,
        district_id=district_id,
    )
    
    db.add(org)
    db.commit()
    db.refresh(org)
    
    return org


@router.get("", response_model=List[OrganisationWithStats])
def list_organisations(
    current_user: CurrentUser,
    db: Session = Depends(get_db),
    district_id: Optional[UUID] = Query(None),
    search: Optional[str] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
):
    """List organisations with migrant counts."""
    query = db.query(Organisation)
    
    # District scoping
    scope = get_district_scope(current_user)
    if scope:
        query = query.filter(Organisation.district_id == scope)
    elif district_id:
        query = query.filter(Organisation.district_id == district_id)
    
    if search:
        search_term = f"%{search}%"
        query = query.filter(Organisation.name.ilike(search_term))
    
    organisations = query.offset(skip).limit(limit).all()
    
    # Add stats
    result = []
    for org in organisations:
        total_migrants = db.query(func.count(Migrant.id)).filter(
            Migrant.organisation_id == org.id
        ).scalar()
        
        active_migrants = db.query(func.count(Migrant.id)).filter(
            Migrant.organisation_id == org.id,
            Migrant.status == MigrantStatus.ACTIVE
        ).scalar()
        
        org_dict = OrganisationWithStats(
            id=org.id,
            name=org.name,
            registration_no=org.registration_no,
            contact_person=org.contact_person,
            contact_phone=org.contact_phone,
            contact_email=org.contact_email,
            address=org.address,
            district_id=org.district_id,
            created_at=org.created_at,
            updated_at=org.updated_at,
            migrant_count=total_migrants,
            active_migrant_count=active_migrants,
        )
        result.append(org_dict)
    
    return result


@router.get("/{org_id}", response_model=OrganisationWithStats)
def get_organisation(
    org_id: UUID,
    current_user: CurrentUser,
    db: Session = Depends(get_db),
):
    """Get organisation by ID with stats."""
    org = db.query(Organisation).filter(Organisation.id == org_id).first()
    if not org:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Organisation not found",
        )
    
    # Check access
    scope = get_district_scope(current_user)
    if scope and org.district_id != scope:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied",
        )
    
    # Get stats
    total_migrants = db.query(func.count(Migrant.id)).filter(
        Migrant.organisation_id == org.id
    ).scalar()
    
    active_migrants = db.query(func.count(Migrant.id)).filter(
        Migrant.organisation_id == org.id,
        Migrant.status == MigrantStatus.ACTIVE
    ).scalar()
    
    return OrganisationWithStats(
        id=org.id,
        name=org.name,
        registration_no=org.registration_no,
        contact_person=org.contact_person,
        contact_phone=org.contact_phone,
        contact_email=org.contact_email,
        address=org.address,
        district_id=org.district_id,
        created_at=org.created_at,
        updated_at=org.updated_at,
        migrant_count=total_migrants,
        active_migrant_count=active_migrants,
    )


@router.patch("/{org_id}", response_model=OrganisationResponse)
def update_organisation(
    org_id: UUID,
    org_data: OrganisationUpdate,
    current_user: AdminUser,
    db: Session = Depends(get_db),
):
    """Update organisation. Only SuperAdmin and Admin can update."""
    org = db.query(Organisation).filter(Organisation.id == org_id).first()
    if not org:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Organisation not found",
        )
    
    # Check access
    scope = get_district_scope(current_user)
    if scope and org.district_id != scope:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied",
        )
    
    update_data = org_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(org, field, value)
    
    db.commit()
    db.refresh(org)
    
    return org


@router.get("/{org_id}/migrants", response_model=List[MigrantResponse])
def list_organisation_migrants(
    org_id: UUID,
    current_user: CurrentUser,
    db: Session = Depends(get_db),
    status_filter: Optional[MigrantStatus] = Query(None, alias="status"),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
):
    """List migrants belonging to an organisation."""
    org = db.query(Organisation).filter(Organisation.id == org_id).first()
    if not org:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Organisation not found",
        )
    
    # Check access
    if current_user.role == UserRole.ORG_USER:
        if current_user.organisation_id != org_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied",
            )
    else:
        scope = get_district_scope(current_user)
        if scope and org.district_id != scope:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied",
            )
    
    query = db.query(Migrant).filter(Migrant.organisation_id == org_id)
    
    if status_filter:
        query = query.filter(Migrant.status == status_filter)
    
    return query.offset(skip).limit(limit).all()


@router.post("/{org_id}/migrants/{migrant_id}")
def add_migrant_to_organisation(
    org_id: UUID,
    migrant_id: UUID,
    current_user: OrgUser,
    db: Session = Depends(get_db),
):
    """Add a migrant to an organisation."""
    org = db.query(Organisation).filter(Organisation.id == org_id).first()
    if not org:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Organisation not found",
        )
    
    # Check access
    if current_user.role == UserRole.ORG_USER:
        if current_user.organisation_id != org_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied",
            )
    else:
        scope = get_district_scope(current_user)
        if scope and org.district_id != scope:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied",
            )
    
    migrant = db.query(Migrant).filter(Migrant.id == migrant_id).first()
    if not migrant:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Migrant not found",
        )
    
    # Update migrant's organisation
    migrant.organisation_id = org_id
    db.commit()
    
    return {"message": "Migrant added to organisation", "umid": migrant.umid}


@router.delete("/{org_id}/migrants/{migrant_id}")
def remove_migrant_from_organisation(
    org_id: UUID,
    migrant_id: UUID,
    current_user: OrgUser,
    db: Session = Depends(get_db),
):
    """Remove a migrant from an organisation."""
    org = db.query(Organisation).filter(Organisation.id == org_id).first()
    if not org:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Organisation not found",
        )
    
    # Check access
    if current_user.role == UserRole.ORG_USER:
        if current_user.organisation_id != org_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied",
            )
    else:
        scope = get_district_scope(current_user)
        if scope and org.district_id != scope:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied",
            )
    
    migrant = db.query(Migrant).filter(
        Migrant.id == migrant_id,
        Migrant.organisation_id == org_id
    ).first()
    if not migrant:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Migrant not found in this organisation",
        )
    
    # Remove from organisation (set to None)
    migrant.organisation_id = None
    db.commit()
    
    return {"message": "Migrant removed from organisation", "umid": migrant.umid}

