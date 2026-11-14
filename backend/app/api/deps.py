"""
FastAPI Security & Authentication Dependencies
Resolves authenticated user from HttpOnly cookie (or Bearer header) per request.
"""

from typing import Optional
from fastapi import Depends, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.core.security import decode_token
from app.core.exceptions import AuthenticationError, PermissionDeniedError

# Optional HTTPBearer scheme so Swagger UI displays authorization button
bearer_scheme = HTTPBearer(auto_error=False)


def get_token_from_request(
    request: Request,
    auth_header: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme)
) -> str:
    """
    Extracts access token with preference for HttpOnly cookie,
    falling back to Authorization Bearer header.
    """
    # 1. Primary: Extract from secure cookie
    token = request.cookies.get("access_token")
    if token:
        return token

    # 2. Fallback: Extract from Authorization Bearer header
    if auth_header and auth_header.credentials:
        return auth_header.credentials

    raise AuthenticationError("Authentication required. Please sign in.")


def get_current_user(
    token: str = Depends(get_token_from_request),
    db: Session = Depends(get_db)
) -> User:
    """
    Decodes JWT token, verifies signature and expiration, and fetches user from MySQL.
    """
    payload = decode_token(token, expected_type="access")
    user_id = payload.get("sub")
    if not user_id:
        raise AuthenticationError("Malformed token payload.")

    user = db.query(User).filter_by(id=int(user_id)).first()
    if not user:
        raise AuthenticationError("User associated with this token no longer exists.")

    if not user.is_active:
        raise AuthenticationError("User account is inactive.")

    return user


def get_current_active_superuser(
    current_user: User = Depends(get_current_user)
) -> User:
    """Ensures the authenticated user has administrative privileges."""
    if not current_user.is_superuser:
        raise PermissionDeniedError("Administrative privileges required.")
    return current_user
