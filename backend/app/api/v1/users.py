"""
Users Endpoints (/api/v1/users)
Handles authenticated profile operations.
"""

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.schemas.user import UserUpdateRequest, UserResponse
from app.services.user_service import UserService
from app.api.deps import get_current_user

router = APIRouter()


@router.put(
    "/me",
    response_model=UserResponse,
    status_code=status.HTTP_200_OK,
    summary="Update current user profile",
    description="Updates the authenticated user's display name or username."
)
async def update_profile(
    payload: UserUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    updated_user = UserService.update_profile(
        db=db,
        user=current_user,
        payload=payload
    )
    return UserResponse.model_validate(updated_user)
