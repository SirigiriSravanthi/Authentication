"""
Cryptographic & Security Boundary Unit Tests
Direct unit tests on Argon2id hashing, token signing, expiration, and tampering detection.
"""

from datetime import timedelta
import pytest
import jwt
from app.config import get_settings
from app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_token
)
from app.core.exceptions import AuthenticationError

settings = get_settings()


def test_argon2id_hashing_and_verification():
    """Verify Argon2id produces salted hashes and verifies accurately."""
    password = "MyStrongPassword123!"
    hashed = hash_password(password)

    # Must be Argon2id format
    assert hashed.startswith("$argon2id$")

    # Verification must succeed for correct password
    assert verify_password(password, hashed) is True

    # Verification must fail for incorrect password
    assert verify_password("WrongPassword123!", hashed) is False

    # Two hashes of the same password must differ (cryptographic random salts)
    hashed2 = hash_password(password)
    assert hashed != hashed2


def test_jwt_access_and_refresh_token_creation():
    """Verify JWT access and refresh tokens have correct claims and types."""
    user_id = 42
    access_token = create_access_token(user_id)
    refresh_token = create_refresh_token(user_id)

    access_payload = decode_token(access_token, expected_type="access")
    assert access_payload["sub"] == "42"
    assert access_payload["type"] == "access"
    assert "exp" in access_payload
    assert "jti" in access_payload

    refresh_payload = decode_token(refresh_token, expected_type="refresh")
    assert refresh_payload["sub"] == "42"
    assert refresh_payload["type"] == "refresh"


def test_jwt_token_type_mismatch():
    """Verify decode_token rejects an access token when expecting a refresh token."""
    access_token = create_access_token(user_id=1)
    with pytest.raises(AuthenticationError) as exc_info:
        decode_token(access_token, expected_type="refresh")
    assert "Invalid token type" in str(exc_info.value)


def test_jwt_tampered_signature_fails():
    """Verify that any modification to token body or signature is rejected."""
    token = create_access_token(user_id=1)
    # Tamper with the last character of signature
    tampered_token = token[:-1] + ("A" if token[-1] != "A" else "B")

    with pytest.raises(AuthenticationError):
        decode_token(tampered_token)


def test_jwt_expired_token_fails():
    """Verify that an expired token raises an AuthenticationError."""
    # Create token expired 1 hour ago
    expired_token = create_access_token(user_id=1, expires_delta=timedelta(hours=-1))

    with pytest.raises(AuthenticationError) as exc_info:
        decode_token(expired_token)
    assert "expired" in str(exc_info.value).lower()


def test_sha256_token_hashing():
    """Verify SHA-256 token hashing produces consistent 64-char hex strings."""
    token = "sample_raw_refresh_token_string"
    hashed = hash_token(token)
    assert len(hashed) == 64
    assert hash_token(token) == hashed
    assert hash_token("different_token") != hashed
