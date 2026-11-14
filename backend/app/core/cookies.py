"""
Cookie Management & Security Helper
Centralizes configuration and serialization of HttpOnly, SameSite authentication cookies.
"""

from fastapi import Response
from app.config import get_settings

settings = get_settings()


def set_auth_cookies(
    response: Response,
    access_token: str,
    refresh_token: str,
    remember_me: bool = False
) -> None:
    """
    Sets HttpOnly, SameSite cookies for access and refresh tokens.
    Access token is scoped globally (path="/").
    Refresh token is scoped strictly to auth endpoints (path="/api/v1/auth").
    """
    access_max_age = settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
    refresh_max_age = settings.REFRESH_TOKEN_EXPIRE_DAYS * 86400 if remember_me else None

    # Access Token Cookie
    response.set_cookie(
        key="access_token",
        value=access_token,
        max_age=access_max_age,
        expires=access_max_age,
        path="/",
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE
    )

    # Refresh Token Cookie (Scoped strictly to /api/v1/auth)
    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        max_age=refresh_max_age,
        expires=refresh_max_age,
        path="/api/v1/auth",
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE
    )


def clear_auth_cookies(response: Response) -> None:
    """Deletes access and refresh cookies from client browser."""
    response.delete_cookie(
        key="access_token",
        path="/",
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE
    )
    response.delete_cookie(
        key="refresh_token",
        path="/api/v1/auth",
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE
    )
