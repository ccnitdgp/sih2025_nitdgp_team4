"""FastAPI dependencies for authentication and authorization."""

import base64
from typing import Annotated, Optional, List
from fastapi import Depends, HTTPException, status, Header
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User, UserRole
from app.services.auth import verify_password


def decode_basic_auth(authorization: str) -> tuple[str, str]:
    """Decode Basic Auth header and return (phone, password)."""
    if not authorization.startswith("Basic "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication scheme",
            headers={"WWW-Authenticate": "Basic"},
        )
    
    try:
        credentials = base64.b64decode(authorization[6:]).decode("utf-8")
        phone, password = credentials.split(":", 1)
        return phone, password
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials format",
            headers={"WWW-Authenticate": "Basic"},
        )


def get_current_user(
    authorization: Annotated[str, Header()],
    db: Session = Depends(get_db),
) -> User:
    """
    Get current authenticated user from Basic Auth header.
    Returns User object or raises 401.
    """
    phone, password = decode_basic_auth(authorization)
    
    user = db.query(User).filter(User.phone == phone).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
            headers={"WWW-Authenticate": "Basic"},
        )
    
    if not verify_password(password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
            headers={"WWW-Authenticate": "Basic"},
        )
    
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is disabled",
        )
    
    return user


def get_optional_user(
    authorization: Annotated[Optional[str], Header()] = None,
    db: Session = Depends(get_db),
) -> Optional[User]:
    """Get current user if authenticated, else None."""
    if not authorization:
        return None
    try:
        return get_current_user(authorization, db)
    except HTTPException:
        return None


# Role-based dependency factories
def require_roles(allowed_roles: List[UserRole]):
    """Create a dependency that requires specific roles."""
    def role_checker(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access denied. Required roles: {[r.value for r in allowed_roles]}",
            )
        return current_user
    return role_checker


# Pre-defined role dependencies
RequireSuperAdmin = Depends(require_roles([UserRole.SUPER_ADMIN]))
RequireAdmin = Depends(require_roles([UserRole.SUPER_ADMIN, UserRole.ADMIN]))
RequireDoctor = Depends(require_roles([UserRole.SUPER_ADMIN, UserRole.ADMIN, UserRole.DOCTOR]))
RequireOrgUser = Depends(require_roles([UserRole.SUPER_ADMIN, UserRole.ADMIN, UserRole.ORG_USER]))
RequireCanCreateMigrant = Depends(require_roles([UserRole.SUPER_ADMIN, UserRole.ADMIN, UserRole.DOCTOR]))


# Type aliases for cleaner router signatures
CurrentUser = Annotated[User, Depends(get_current_user)]
OptionalUser = Annotated[Optional[User], Depends(get_optional_user)]
SuperAdminUser = Annotated[User, RequireSuperAdmin]
AdminUser = Annotated[User, RequireAdmin]
DoctorUser = Annotated[User, RequireDoctor]
OrgUser = Annotated[User, RequireOrgUser]
MigrantCreator = Annotated[User, RequireCanCreateMigrant]

