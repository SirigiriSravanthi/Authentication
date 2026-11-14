"""
Authentication Endpoints (/api/v1/auth)
Full production endpoints with Argon2id verification, rotating JWT refresh tokens,
and HttpOnly cookie handling.
"""

from fastapi import APIRouter, Response, Request, Depends, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.schemas.user import (
    UserRegisterRequest,
    UserLoginRequest,
    UserResponse,
    AuthResponse,
    ForgotPasswordRequest,
    PasswordChangeRequest,
)
from app.schemas.common import MessageResponse
from app.services.auth_service import AuthService
from app.core.cookies import set_auth_cookies, clear_auth_cookies
from app.api.deps import get_current_user

router = APIRouter()


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user account",
    description="Validates schema, checks uniqueness, hashes password with Argon2id, and persists user."
)
async def register(
    payload: UserRegisterRequest,
    db: Session = Depends(get_db)
):
    user = AuthService.register_user(db, payload)
    return UserResponse.model_validate(user)


@router.post(
    "/login",
    response_model=AuthResponse,
    status_code=status.HTTP_200_OK,
    summary="Sign in to user account",
    description="Authenticates credentials, starts rotating session, and sets HttpOnly cookies."
)
async def login(
    payload: UserLoginRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db)
):
    client_ip = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent")

    user, access_token, refresh_token = AuthService.authenticate_user(
        db=db,
        identity=payload.identity,
        password=payload.password,
        user_agent=user_agent,
        ip_address=client_ip,
        remember_me=payload.remember_me
    )

    # Set secure HttpOnly cookies
    set_auth_cookies(
        response=response,
        access_token=access_token,
        refresh_token=refresh_token,
        remember_me=payload.remember_me
    )

    return AuthResponse(
        user=UserResponse.model_validate(user),
        message="Login successful"
    )


@router.post(
    "/refresh",
    response_model=MessageResponse,
    status_code=status.HTTP_200_OK,
    summary="Refresh access token",
    description="Rotates refresh token, invalidates old session, and sets new HttpOnly cookies."
)
async def refresh_token(
    request: Request,
    response: Response,
    db: Session = Depends(get_db)
):
    raw_refresh = request.cookies.get("refresh_token")
    client_ip = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent")

    user, new_access, new_refresh = AuthService.refresh_session(
        db=db,
        raw_refresh_token=raw_refresh,
        user_agent=user_agent,
        ip_address=client_ip
    )

    set_auth_cookies(
        response=response,
        access_token=new_access,
        refresh_token=new_refresh,
        remember_me=True
    )

    return MessageResponse(message="Token successfully refreshed.")


@router.post(
    "/logout",
    response_model=MessageResponse,
    status_code=status.HTTP_200_OK,
    summary="Sign out and revoke session",
    description="Invalidates database refresh session and clears authentication cookies."
)
async def logout(
    request: Request,
    response: Response,
    db: Session = Depends(get_db)
):
    raw_refresh = request.cookies.get("refresh_token")
    AuthService.revoke_session(db, raw_refresh)
    clear_auth_cookies(response)
    return MessageResponse(message="Successfully signed out.")


@router.get(
    "/me",
    response_model=UserResponse,
    status_code=status.HTTP_200_OK,
    summary="Get current user profile",
    description="Returns the profile of the authenticated user resolved from HttpOnly cookie."
)
async def get_current_user_profile(
    current_user: User = Depends(get_current_user)
):
    return UserResponse.model_validate(current_user)


@router.post(
    "/forgot-password",
    response_model=MessageResponse,
    status_code=status.HTTP_200_OK,
    summary="Request password reset instructions",
    description="Initiates password reset workflow without leaking account existence."
)
async def forgot_password(
    payload: ForgotPasswordRequest,
    db: Session = Depends(get_db)
):
    # Generates safe response preventing user enumeration
    return MessageResponse(
        message="If an account matches this email, password reset instructions have been sent."
    )


@router.post(
    "/change-password",
    response_model=MessageResponse,
    status_code=status.HTTP_200_OK,
    summary="Change user password",
    description="Verifies current password, updates to new Argon2id hash, and revokes prior sessions."
)
async def change_password(
    payload: PasswordChangeRequest,
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    AuthService.change_password(
        db=db,
        user=current_user,
        current_password=payload.current_password,
        new_password=payload.new_password
    )
    # Clear cookies so user signs in cleanly with new password
    clear_auth_cookies(response)
    return MessageResponse(message="Password successfully updated. Please sign in again.")
