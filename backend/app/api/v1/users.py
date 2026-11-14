"""
Users Endpoints (/api/v1/users)
Handles user profile inspection and updates.
"""

from fastapi import APIRouter, status
from app.schemas.user import UserUpdateRequest, UserResponse

router = APIRouter()


@router.put(
    "/me",
    response_model=UserResponse,
    status_code=status.HTTP_200_OK,
    summary="Update current user profile",
    description="Updates the authenticated user's display name or username."
)
async def update_profile(payload: UserUpdateRequest):
    """
    Updates profile attributes for current user.
    """
    return UserResponse(
        id=1,
        email="demo@authstack.local",
        username=payload.username or "demo_user",
        full_name=payload.full_name or "Demo User",
        is_active=True,
        is_superuser=False
    )
