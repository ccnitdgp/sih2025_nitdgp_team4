"""Users router for user management."""

from typing import List, Optional
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import CurrentUser, AdminUser
from app.models.user import User, UserRole
from app.models.doctor_profile import DoctorProfile
from app.schemas.user import (
    UserCreate, UserUpdate, UserResponse, UserWithProfile,
    DoctorCreate, DoctorProfileResponse
)
from app.services.auth import hash_password, get_district_scope

router = APIRouter()


@router.post("", response_model=UserResponse)
def create_user(
    user_data: UserCreate,
    current_user: AdminUser,
    db: Session = Depends(get_db),
):
    """
    Create a new user. Only SuperAdmin and Admin can create users.
    Admin can only create users in their district.
    """
    # Check if phone already exists
    existing = db.query(User).filter(User.phone == user_data.phone).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Phone number already registered",
        )
    
    # District scoping for Admin
    district_id = user_data.district_id
    if current_user.role == UserRole.ADMIN:
        # Admin can only create users in their district
        if district_id and district_id != current_user.district_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Admin can only create users in their own district",
            )
        district_id = current_user.district_id
    
    # SuperAdmin cannot be created by Admin
    if user_data.role == UserRole.SUPER_ADMIN and current_user.role != UserRole.SUPER_ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only SuperAdmin can create SuperAdmin users",
        )
    
    user = User(
        name=user_data.name,
        phone=user_data.phone,
        password_hash=hash_password(user_data.password),
        role=user_data.role,
        district_id=district_id,
        organisation_id=user_data.organisation_id,
    )
    
    db.add(user)
    db.commit()
    db.refresh(user)
    
    return user


@router.post("/doctor", response_model=UserWithProfile)
def create_doctor(
    doctor_data: DoctorCreate,
    current_user: AdminUser,
    db: Session = Depends(get_db),
):
    """Create a doctor with profile. Only SuperAdmin and Admin can create doctors."""
    # Check if phone already exists
    existing = db.query(User).filter(User.phone == doctor_data.phone).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Phone number already registered",
        )
    
    # Check if registration number exists
    existing_reg = db.query(DoctorProfile).filter(
        DoctorProfile.registration_no == doctor_data.registration_no
    ).first()
    if existing_reg:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Doctor registration number already exists",
        )
    
    # District scoping
    district_id = doctor_data.district_id
    if current_user.role == UserRole.ADMIN:
        district_id = current_user.district_id
    
    # Create user
    user = User(
        name=doctor_data.name,
        phone=doctor_data.phone,
        password_hash=hash_password(doctor_data.password),
        role=UserRole.DOCTOR,
        district_id=district_id,
    )
    db.add(user)
    db.flush()
    
    # Create doctor profile
    profile = DoctorProfile(
        user_id=user.id,
        registration_no=doctor_data.registration_no,
        specialization=doctor_data.specialization,
        qualification=doctor_data.qualification,
        hospital_name=doctor_data.hospital_name,
    )
    db.add(profile)
    db.commit()
    db.refresh(user)
    
    return user


@router.get("", response_model=List[UserResponse])
def list_users(
    current_user: AdminUser,
    db: Session = Depends(get_db),
    role: Optional[UserRole] = Query(None),
    district_id: Optional[UUID] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
):
    """List users with optional filters. Scoped by district for Admin."""
    query = db.query(User)
    
    # District scoping
    scope = get_district_scope(current_user)
    if scope:
        query = query.filter(User.district_id == scope)
    elif district_id:
        query = query.filter(User.district_id == district_id)
    
    if role:
        query = query.filter(User.role == role)
    
    return query.offset(skip).limit(limit).all()


@router.get("/{user_id}", response_model=UserWithProfile)
def get_user(
    user_id: UUID,
    current_user: CurrentUser,
    db: Session = Depends(get_db),
):
    """Get user by ID."""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )
    
    # Check access
    scope = get_district_scope(current_user)
    if scope and user.district_id != scope:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to this user",
        )
    
    return user


@router.patch("/{user_id}", response_model=UserResponse)
def update_user(
    user_id: UUID,
    user_data: UserUpdate,
    current_user: AdminUser,
    db: Session = Depends(get_db),
):
    """Update user. Only SuperAdmin and Admin can update users."""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )
    
    # Check access
    scope = get_district_scope(current_user)
    if scope and user.district_id != scope:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to this user",
        )
    
    # Update fields
    update_data = user_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(user, field, value)
    
    db.commit()
    db.refresh(user)
    
    return user


@router.delete("/{user_id}")
def deactivate_user(
    user_id: UUID,
    current_user: AdminUser,
    db: Session = Depends(get_db),
):
    """Deactivate user (soft delete)."""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )
    
    # Check access
    scope = get_district_scope(current_user)
    if scope and user.district_id != scope:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to this user",
        )
    
    # Cannot deactivate SuperAdmin unless you're SuperAdmin
    if user.role == UserRole.SUPER_ADMIN and current_user.role != UserRole.SUPER_ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cannot deactivate SuperAdmin",
        )
    
    user.is_active = False
    db.commit()
    
    return {"message": "User deactivated successfully"}

