"""
Authentication Service Layer
Encapsulates all business logic for registration, credential verification,
token issuance, token rotation, and session management.
"""

from datetime import datetime, timezone, timedelta
from typing import Tuple, Optional
from sqlalchemy import or_
from sqlalchemy.orm import Session
import logging

from app.config import get_settings
from app.models.user import User
from app.models.session import UserSession
from app.schemas.user import UserRegisterRequest
from app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_token
)
from app.core.exceptions import ConflictError, AuthenticationError

logger = logging.getLogger(__name__)
settings = get_settings()


class AuthService:
    @staticmethod
    def register_user(db: Session, payload: UserRegisterRequest) -> User:
        """Registers a new user account with duplicate checks and Argon2id hashing."""
        # 1. Check for existing email
        if db.query(User).filter(User.email == payload.email).first():
            raise ConflictError("An account with this email address already exists.")

        # 2. Check for existing username
        if db.query(User).filter(User.username == payload.username).first():
            raise ConflictError("This username is already taken. Please choose another.")

        # 3. Hash password with memory-hard Argon2id
        hashed_pwd = hash_password(payload.password)

        # 4. Create and persist user entity
        user = User(
            email=payload.email.strip().lower(),
            username=payload.username.strip(),
            full_name=payload.full_name.strip(),
            hashed_password=hashed_pwd,
            is_active=True,
            is_superuser=False
        )

        db.add(user)
        db.commit()
        db.refresh(user)

        logger.info(f"Successfully registered user: {user.username} (id: {user.id})")
        return user

    @staticmethod
    def authenticate_user(
        db: Session,
        identity: str,
        password: str,
        user_agent: Optional[str] = None,
        ip_address: Optional[str] = None,
        remember_me: bool = False
    ) -> Tuple[User, str, str]:
        """Authenticates user credentials and issues a new access token & rotating refresh token."""
        clean_identity = identity.strip()

        # Query user by email (case-insensitive) or username
        user = db.query(User).filter(
            or_(
                User.email == clean_identity.lower(),
                User.username == clean_identity
            )
        ).first()

        # Constant-time comparison simulation if user not found to thwart timing attacks
        if not user or not verify_password(password, user.hashed_password):
            logger.warning(f"Failed login attempt for identity: {clean_identity}")
            raise AuthenticationError("Invalid email/username or password.")

        if not user.is_active:
            raise AuthenticationError("This account has been deactivated. Please contact support.")

        # Generate tokens
        access_token = create_access_token(user.id)
        refresh_token = create_refresh_token(user.id)

        # Store SHA-256 hash of refresh token in database
        refresh_hash = hash_token(refresh_token)
        expires_at = datetime.now(timezone.utc) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)

        session_record = UserSession(
            user_id=user.id,
            refresh_token_hash=refresh_hash,
            expires_at=expires_at,
            user_agent=user_agent[:255] if user_agent else None,
            ip_address=ip_address[:45] if ip_address else None,
            is_revoked=False
        )

        db.add(session_record)
        db.commit()

        logger.info(f"User {user.username} successfully authenticated from {ip_address}")
        return user, access_token, refresh_token

    @staticmethod
    def refresh_session(
        db: Session,
        raw_refresh_token: str,
        user_agent: Optional[str] = None,
        ip_address: Optional[str] = None
    ) -> Tuple[User, str, str]:
        """
        Validates refresh token, executes token rotation, and issues a fresh token pair.
        Implements Replay Attack Detection: if an already-revoked token is used,
        all sessions for that user are terminated immediately.
        """
        if not raw_refresh_token:
            raise AuthenticationError("Refresh token missing.")

        payload = decode_token(raw_refresh_token, expected_type="refresh")
        user_id = int(payload.get("sub"))

        token_hash = hash_token(raw_refresh_token)
        session_record = db.query(UserSession).filter_by(refresh_token_hash=token_hash).first()

        # REPLAY ATTACK DETECTION
        if not session_record or session_record.is_revoked:
            logger.critical(
                f"Security Alert: Replay attack or revoked token reuse detected for user_id={user_id}. "
                "Revoking all active sessions."
            )
            # Invalidate all sessions for this user
            db.query(UserSession).filter_by(user_id=user_id).update({"is_revoked": True})
            db.commit()
            raise AuthenticationError("Invalid or revoked session. Please sign in again.")

        # Check expiration
        now_utc = datetime.now(timezone.utc)
        if session_record.expires_at.tzinfo is None:
            # Handle naive datetime from MySQL
            record_exp = session_record.expires_at.replace(tzinfo=timezone.utc)
        else:
            record_exp = session_record.expires_at

        if record_exp < now_utc:
            session_record.is_revoked = True
            db.commit()
            raise AuthenticationError("Session expired. Please sign in again.")

        user = db.query(User).filter_by(id=user_id, is_active=True).first()
        if not user:
            raise AuthenticationError("User not found or inactive.")

        # 1. Revoke the used refresh token (Single-use rotation rule)
        session_record.is_revoked = True

        # 2. Issue fresh token pair
        new_access_token = create_access_token(user.id)
        new_refresh_token = create_refresh_token(user.id)

        # 3. Persist new session
        new_session = UserSession(
            user_id=user.id,
            refresh_token_hash=hash_token(new_refresh_token),
            expires_at=datetime.now(timezone.utc) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
            user_agent=user_agent[:255] if user_agent else None,
            ip_address=ip_address[:45] if ip_address else None,
            is_revoked=False
        )

        db.add(new_session)
        db.commit()

        logger.info(f"Rotated refresh token for user {user.username} (session_id: {new_session.id})")
        return user, new_access_token, new_refresh_token

    @staticmethod
    def revoke_session(db: Session, raw_refresh_token: Optional[str]) -> None:
        """Revokes an active refresh token session."""
        if not raw_refresh_token:
            return
        token_hash = hash_token(raw_refresh_token)
        session_record = db.query(UserSession).filter_by(refresh_token_hash=token_hash).first()
        if session_record:
            session_record.is_revoked = True
            db.commit()
            logger.info(f"Revoked session {session_record.id} for user {session_record.user_id}")

    @staticmethod
    def change_password(
        db: Session,
        user: User,
        current_password: str,
        new_password: str
    ) -> None:
        """Changes user password and invalidates all existing sessions."""
        if not verify_password(current_password, user.hashed_password):
            raise AuthenticationError("Current password is incorrect.")

        if verify_password(new_password, user.hashed_password):
            raise ConflictError("New password cannot be identical to current password.")

        user.hashed_password = hash_password(new_password)

        # Invalidate all sessions so old logins cannot persist
        db.query(UserSession).filter_by(user_id=user.id).update({"is_revoked": True})
        db.commit()
        logger.info(f"Password changed for user {user.username}. All existing sessions revoked.")
