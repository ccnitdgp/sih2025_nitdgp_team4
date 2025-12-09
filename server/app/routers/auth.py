"""Authentication router."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import CurrentUser
from app.schemas.auth import LoginRequest, LoginResponse, PasswordChange
from app.schemas.user import UserResponse
from app.services.auth import authenticate_user, hash_password, verify_password

router = APIRouter()


@router.post("/login", response_model=LoginResponse)
def login(
    request: LoginRequest,
    db: Session = Depends(get_db),
):
    """
    Authenticate user with phone and password.
    Returns user info on success.
    """
    user = authenticate_user(db, request.phone, request.password)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid phone or password",
        )
    
    return LoginResponse(
        user_id=user.id,
        name=user.name,
        phone=user.phone,
        role=user.role,
        district_id=user.district_id,
        organisation_id=user.organisation_id,
    )


@router.get("/me", response_model=UserResponse)
def get_current_user_info(current_user: CurrentUser):
    """Get current authenticated user's info."""
    return current_user


@router.post("/change-password")
def change_password(
    request: PasswordChange,
    current_user: CurrentUser,
    db: Session = Depends(get_db),
):
    """Change current user's password."""
    if not verify_password(request.old_password, current_user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect",
        )
    
    current_user.password_hash = hash_password(request.new_password)
    db.commit()
    
    return {"message": "Password changed successfully"}

