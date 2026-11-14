"""
Core Cryptographic & Security Module
Handles Argon2id password hashing and verification, JWT generation and validation,
and refresh token hashing.
"""

from datetime import datetime, timezone, timedelta
from typing import Optional, Dict, Any
import hashlib
import uuid
import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError, VerificationError, InvalidHashError

from app.config import get_settings
from app.core.exceptions import AuthenticationError

settings = get_settings()

# Initialize Argon2id password hasher with secure memory & time cost parameters
ph = PasswordHasher(
    time_cost=3,          # Number of iterations
    memory_cost=65536,    # 64 MiB of memory
    parallelism=4,        # 4 concurrent threads
    hash_len=32,          # 32-byte hash output
    salt_len=16           # 16-byte random salt
)


def hash_password(password: str) -> str:
    """Hashes a plaintext password using Argon2id."""
    return ph.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verifies a plaintext password against an Argon2id hash."""
    try:
        return ph.verify(hashed_password, plain_password)
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        return False


def hash_token(raw_token: str) -> str:
    """Computes SHA-256 hex digest of a token string for safe database storage."""
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def create_access_token(user_id: int, expires_delta: Optional[timedelta] = None) -> str:
    """
    Creates a signed, short-lived JWT Access Token.
    Standard lifetime: 15 minutes.
    """
    now = datetime.now(timezone.utc)
    expire = now + (expires_delta or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES))

    payload = {
        "sub": str(user_id),
        "type": "access",
        "jti": str(uuid.uuid4()),
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp())
    }

    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def create_refresh_token(user_id: int, expires_delta: Optional[timedelta] = None) -> str:
    """
    Creates a signed, long-lived JWT Refresh Token.
    Standard lifetime: 7 days.
    """
    now = datetime.now(timezone.utc)
    expire = now + (expires_delta or timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS))

    payload = {
        "sub": str(user_id),
        "type": "refresh",
        "jti": str(uuid.uuid4()),
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp())
    }

    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def decode_token(token: str, expected_type: Optional[str] = None) -> Dict[str, Any]:
    """
    Decodes and cryptographically verifies a JWT token.
    Enforces signature validity, expiration, and token type (access vs refresh).
    """
    try:
        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[settings.ALGORITHM],
            options={"require": ["exp", "sub", "iat", "type"]}
        )

        if expected_type and payload.get("type") != expected_type:
            raise AuthenticationError(f"Invalid token type. Expected '{expected_type}' token.")

        return payload

    except jwt.ExpiredSignatureError:
        raise AuthenticationError("Token has expired. Please sign in again.")
    except jwt.InvalidTokenError:
        raise AuthenticationError("Invalid or corrupted token.")
