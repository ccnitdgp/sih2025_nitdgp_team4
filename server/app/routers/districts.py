"""Districts router for managing administrative districts."""

from typing import List, Optional
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import CurrentUser, AdminUser
from app.models.user import UserRole
from app.models.district import District
from app.schemas.district import DistrictCreate, DistrictUpdate, DistrictResponse
from app.services.auth import get_district_scope

router = APIRouter()


@router.post("", response_model=DistrictResponse)
def create_district(
    district_data: DistrictCreate,
    current_user: AdminUser,
    db: Session = Depends(get_db),
):
    """Create a new district. Only SuperAdmin can create districts."""
    if current_user.role != UserRole.SUPER_ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only SuperAdmin can create districts",
        )
    
    # Check for duplicate name or code
    existing = db.query(District).filter(
        (District.name == district_data.name) | (District.code == district_data.code)
    ).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="District with this name or code already exists",
        )
    
    district = District(
        name=district_data.name,
        code=district_data.code,
        state=district_data.state,
    )
    
    db.add(district)
    db.commit()
    db.refresh(district)
    
    return district


@router.get("", response_model=List[DistrictResponse])
def list_districts(
    current_user: CurrentUser,
    db: Session = Depends(get_db),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
):
    """List all districts."""
    scope = get_district_scope(current_user)
    
    query = db.query(District)
    if scope:
        query = query.filter(District.id == scope)
    
    return query.offset(skip).limit(limit).all()


@router.get("/{district_id}", response_model=DistrictResponse)
def get_district(
    district_id: UUID,
    current_user: CurrentUser,
    db: Session = Depends(get_db),
):
    """Get district by ID."""
    district = db.query(District).filter(District.id == district_id).first()
    if not district:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="District not found",
        )
    
    return district


@router.patch("/{district_id}", response_model=DistrictResponse)
def update_district(
    district_id: UUID,
    district_data: DistrictUpdate,
    current_user: AdminUser,
    db: Session = Depends(get_db),
):
    """Update district. Only SuperAdmin can update districts."""
    if current_user.role != UserRole.SUPER_ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only SuperAdmin can update districts",
        )
    
    district = db.query(District).filter(District.id == district_id).first()
    if not district:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="District not found",
        )
    
    update_data = district_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(district, field, value)
    
    db.commit()
    db.refresh(district)
    
    return district

