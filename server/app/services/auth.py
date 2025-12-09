import secrets
from passlib.context import CryptContext
from sqlalchemy.orm import Session
from typing import Optional
from uuid import UUID

from app.models.user import User, UserRole

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    """Hash a password using bcrypt."""
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against a hash."""
    return pwd_context.verify(plain_password, hashed_password)


def authenticate_user(db: Session, phone: str, password: str) -> Optional[User]:
    """Authenticate a user by phone and password."""
    user = db.query(User).filter(User.phone == phone).first()
    if not user:
        return None
    if not verify_password(password, user.password_hash):
        return None
    if not user.is_active:
        return None
    return user


def get_user_by_id(db: Session, user_id: UUID) -> Optional[User]:
    """Get user by ID."""
    return db.query(User).filter(User.id == user_id).first()


def get_user_by_phone(db: Session, phone: str) -> Optional[User]:
    """Get user by phone number."""
    return db.query(User).filter(User.phone == phone).first()


def can_create_migrant(user: User) -> bool:
    """Check if user role can create migrants."""
    return user.role in [UserRole.SUPER_ADMIN, UserRole.ADMIN, UserRole.DOCTOR]


def can_manage_organisation(user: User) -> bool:
    """Check if user role can manage organisations."""
    return user.role in [UserRole.SUPER_ADMIN, UserRole.ADMIN]


def can_create_geofence(user: User) -> bool:
    """Check if user role can create geofences."""
    return user.role in [UserRole.SUPER_ADMIN, UserRole.ADMIN]


def can_view_analytics(user: User) -> bool:
    """Check if user role can view analytics."""
    return user.role in [UserRole.SUPER_ADMIN, UserRole.ADMIN]


def can_create_users(user: User) -> bool:
    """Check if user role can create other users."""
    return user.role in [UserRole.SUPER_ADMIN, UserRole.ADMIN]


def get_district_scope(user: User) -> Optional[UUID]:
    """
    Get district scope for user.
    SuperAdmin: None (all districts)
    Admin/Doctor: their district_id
    OrgUser: their organisation's district
    """
    if user.role == UserRole.SUPER_ADMIN:
        return None  # No restriction
    return user.district_id

