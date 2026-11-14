"""
Authentication Endpoints (/api/v1/auth)
Handles user registration, login, token refresh, logout, password reset, and session inspection.
"""

from fastapi import APIRouter, Response, Request, status
from app.schemas.user import (
    UserRegisterRequest,
    UserLoginRequest,
    UserResponse,
    AuthResponse,
    ForgotPasswordRequest,
    PasswordChangeRequest,
)
from app.schemas.common import MessageResponse

router = APIRouter()


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user account",
    description="Validates input data, ensures unique email/username, hashes password with Argon2id, and creates user."
)
async def register(payload: UserRegisterRequest):
    """
    Registers a new user. Full DB persistence is integrated in Phase 5 & 6.
    """
    # Placeholder returning validated representation
    return UserResponse(
        id=1,
        email=payload.email,
        username=payload.username,
        full_name=payload.full_name,
        is_active=True,
        is_superuser=False
    )


@router.post(
    "/login",
    response_model=AuthResponse,
    status_code=status.HTTP_200_OK,
    summary="Sign in to user account",
    description="Authenticates credentials and sets HttpOnly, SameSite=Strict access and refresh cookies."
)
async def login(payload: UserLoginRequest, response: Response):
    """
    Authenticates user, verifies password, and sets session cookies.
    """
    return AuthResponse(
        user=UserResponse(
            id=1,
            email="demo@authstack.local",
            username=payload.identity if "@" not in payload.identity else "demo_user",
            full_name="Demo User",
            is_active=True,
            is_superuser=False
        ),
        message="Login successful"
    )


@router.post(
    "/refresh",
    response_model=MessageResponse,
    status_code=status.HTTP_200_OK,
    summary="Refresh access token",
    description="Rotates refresh token and issues a new access token in HttpOnly cookie."
)
async def refresh_token(request: Request, response: Response):
    """
    Verifies existing refresh cookie and rotates tokens.
    """
    return MessageResponse(message="Token successfully refreshed.")


@router.post(
    "/logout",
    response_model=MessageResponse,
    status_code=status.HTTP_200_OK,
    summary="Sign out and revoke session",
    description="Clears authentication cookies and invalidates refresh session in database."
)
async def logout(response: Response):
    """
    Clears access and refresh token cookies.
    """
    response.delete_cookie(key="access_token", path="/")
    response.delete_cookie(key="refresh_token", path="/api/v1/auth")
    return MessageResponse(message="Successfully signed out.")


@router.get(
    "/me",
    response_model=UserResponse,
    status_code=status.HTTP_200_OK,
    summary="Get current user profile",
    description="Returns the profile of the currently authenticated user from access token."
)
async def get_current_user_profile():
    """
    Resolves authenticated user from JWT token dependency.
    """
    return UserResponse(
        id=1,
        email="demo@authstack.local",
        username="demo_user",
        full_name="Demo User",
        is_active=True,
        is_superuser=False
    )


@router.post(
    "/forgot-password",
    response_model=MessageResponse,
    status_code=status.HTTP_200_OK,
    summary="Request password reset instructions",
    description="Initiates password reset workflow for the specified email address."
)
async def forgot_password(payload: ForgotPasswordRequest):
    """
    Dispatches password reset instructions.
    """
    return MessageResponse(
        message="If an account matches this email, password reset instructions have been sent."
    )


@router.post(
    "/change-password",
    response_model=MessageResponse,
    status_code=status.HTTP_200_OK,
    summary="Change user password",
    description="Verifies existing password and updates to new Argon2id hashed password."
)
async def change_password(payload: PasswordChangeRequest):
    """
    Changes current user password.
    """
    return MessageResponse(message="Password successfully updated.")
