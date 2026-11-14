"""
User Service Layer
Handles user profile retrieval and updates.
"""

from sqlalchemy.orm import Session
from app.models.user import User
from app.schemas.user import UserUpdateRequest
from app.core.exceptions import ConflictError


class UserService:
    @staticmethod
    def update_profile(db: Session, user: User, payload: UserUpdateRequest) -> User:
        """Updates full name and/or username for the authenticated user."""
        if payload.username and payload.username != user.username:
            existing = db.query(User).filter(
                User.username == payload.username,
                User.id != user.id
            ).first()
            if existing:
                raise ConflictError("This username is already in use by another account.")
            user.username = payload.username

        if payload.full_name:
            user.full_name = payload.full_name

        db.commit()
        db.refresh(user)
        return user
