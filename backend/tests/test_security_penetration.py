"""
Security Penetration & Attack Simulation Test Suite
Tests application resilience against common web application vulnerabilities (OWASP Top 10):
- SQL Injection attacks
- Cross-Site Scripting (XSS) payload persistence and rendering
- JWT 'none' algorithm and signature forgery attacks
- Session hijacking and revoked token injection
- User enumeration resistance
"""

import pytest
import jwt
from fastapi import status
from app.config import get_settings
from app.models.user import User

settings = get_settings()


# ---------------------------------------------------------------------------
# 1. SQL INJECTION (SQLi) PENETRATION TESTS
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("sqli_payload", [
    "' OR '1'='1",
    "admin' --",
    "admin' /*",
    "' UNION SELECT 1, 'admin', 'hash', 'admin@example.com' --",
    "'; DROP TABLE users; --",
    "\" OR \"\"=\"",
    "1' OR '1' = '1' --"
])
def test_sql_injection_on_login(client, sqli_payload):
    """
    Simulates SQL injection attempts in login identity field.
    SQLAlchemy parameterization must treat payload as literal text and reject authentication.
    """
    response = client.post("/api/v1/auth/login", json={
        "identity": sqli_payload,
        "password": "AnyPassword123!"
    })
    # Must fail with 401 Unauthorized, never 500 (SQL syntax error) or 200 (bypass)
    assert response.status_code == status.HTTP_401_UNAUTHORIZED
    assert "access_token" not in response.cookies


def test_sql_injection_on_registration(client):
    """
    Tests that SQL injection strings in username or email are blocked by Pydantic regex
    or parameterized safely.
    """
    # Username injection attempt
    resp1 = client.post("/api/v1/auth/register", json={
        "full_name": "Attacker",
        "username": "user'; DROP TABLE users; --",
        "email": "attacker@example.com",
        "password": "Password123!"
    })
    # Blocked by username validator
    assert resp1.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    # Email injection attempt
    resp2 = client.post("/api/v1/auth/register", json={
        "full_name": "Attacker",
        "username": "legituser",
        "email": "attacker' OR '1'='1'@example.com",
        "password": "Password123!"
    })
    # Blocked by email format validator
    assert resp2.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY


# ---------------------------------------------------------------------------
# 2. CROSS-SITE SCRIPTING (XSS) RESILIENCE TESTS
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("xss_payload", [
    "<script>alert('XSS')</script>",
    "<img src=x onerror=alert(1)>",
    "javascript:/*--></title></style></textarea></script><svg/onload=alert()>",
    "<body onload=alert('XSS')>"
])
def test_stored_xss_sanitization_in_profile(client, xss_payload, db_session):
    """
    Tests that malicious HTML/JS payloads submitted in full_name do not execute
    and are safely returned as plain string data without execution.
    """
    client.post("/api/v1/auth/register", json={
        "full_name": "Legit Name",
        "username": "xss_tester",
        "email": "xss@example.com",
        "password": "Password123!"
    })
    client.post("/api/v1/auth/login", json={
        "identity": "xss_tester",
        "password": "Password123!"
    })

    # Update profile with XSS payload in full_name
    update_resp = client.put("/api/v1/users/me", json={
        "full_name": xss_payload
    })
    assert update_resp.status_code == status.HTTP_200_OK

    # Fetch profile back
    me_resp = client.get("/api/v1/auth/me")
    assert me_resp.status_code == status.HTTP_200_OK
    assert me_resp.json()["full_name"] == xss_payload
    # Response content-type must be application/json, ensuring browser does not render as HTML
    assert "application/json" in me_resp.headers["content-type"]


# ---------------------------------------------------------------------------
# 3. JWT FORGERY & ALGORITHM CONFUSION ATTACKS
# ---------------------------------------------------------------------------
def test_jwt_none_algorithm_attack_rejected(client):
    """
    Tests 'alg: none' vulnerability where an attacker crafts an unsigned token.
    PyJWT and decode_token must strictly reject this.
    """
    forged_payload = {
        "sub": "1",
        "type": "access",
        "exp": 9999999999,
        "iat": 1000000000
    }
    # Craft token with algorithm=none
    forged_token = jwt.encode(forged_payload, key="", algorithm="none")

    client.cookies.set("access_token", forged_token)
    response = client.get("/api/v1/auth/me")
    assert response.status_code == status.HTTP_401_UNAUTHORIZED


def test_jwt_wrong_secret_signature_rejected(client):
    """
    Tests forged token signed by a different secret key.
    """
    forged_payload = {
        "sub": "1",
        "type": "access",
        "exp": 9999999999,
        "iat": 1000000000
    }
    forged_token = jwt.encode(forged_payload, key="attacker-fake-secret-key-32chars!", algorithm="HS256")

    client.cookies.set("access_token", forged_token)
    response = client.get("/api/v1/auth/me")
    assert response.status_code == status.HTTP_401_UNAUTHORIZED


# ---------------------------------------------------------------------------
# 4. USER ENUMERATION RESISTANCE
# ---------------------------------------------------------------------------
def test_forgot_password_does_not_enumerate_users(client):
    """
    Tests that forgot-password returns the identical safe generic message
    regardless of whether the email exists or not in MySQL.
    """
    # Registered email
    client.post("/api/v1/auth/register", json={
        "full_name": "Enum User",
        "username": "enumuser",
        "email": "existing@example.com",
        "password": "Password123!"
    })

    resp_existing = client.post("/api/v1/auth/forgot-password", json={
        "email": "existing@example.com"
    })
    resp_nonexistent = client.post("/api/v1/auth/forgot-password", json={
        "email": "nonexistent_email_404@example.com"
    })

    assert resp_existing.status_code == status.HTTP_200_OK
    assert resp_nonexistent.status_code == status.HTTP_200_OK
    assert resp_existing.json()["message"] == resp_nonexistent.json()["message"]


# ---------------------------------------------------------------------------
# 5. SECURE COOKIE FLAGS ENFORCEMENT
# ---------------------------------------------------------------------------
def test_cookie_security_flags(client):
    """
    Verifies that all Set-Cookie response headers declare HttpOnly and SameSite.
    """
    client.post("/api/v1/auth/register", json={
        "full_name": "Cookie User",
        "username": "cookieuser",
        "email": "cookie@example.com",
        "password": "Password123!"
    })
    login_resp = client.post("/api/v1/auth/login", json={
        "identity": "cookieuser",
        "password": "Password123!"
    })

    set_cookie_headers = login_resp.headers.get_list("set-cookie")
    assert len(set_cookie_headers) >= 2

    # Check access_token cookie
    access_cookie_str = [h for h in set_cookie_headers if "access_token=" in h][0]
    assert "httponly" in access_cookie_str.lower()
    assert "samesite=lax" in access_cookie_str.lower()
    assert "path=/" in access_cookie_str.lower()

    # Check refresh_token cookie is restricted to /api/v1/auth path
    refresh_cookie_str = [h for h in set_cookie_headers if "refresh_token=" in h][0]
    assert "httponly" in refresh_cookie_str.lower()
    assert "path=/api/v1/auth" in refresh_cookie_str.lower()
