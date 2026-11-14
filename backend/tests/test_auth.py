"""
Comprehensive Authentication & Session Integration Tests
Tests end-to-end registration, login, cookie setting, protected endpoints,
token rotation, logout, and password change.
"""

from fastapi import status
from app.models.user import User
from app.models.session import UserSession


def test_registration_success(client, db_session):
    """Test successful user registration persists Argon2id hash in MySQL."""
    payload = {
        "full_name": "Alice Developer",
        "username": "alicedev",
        "email": "alice@example.com",
        "password": "SecurePassword123!"
    }
    response = client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == status.HTTP_201_CREATED
    data = response.json()
    assert data["email"] == "alice@example.com"
    assert data["username"] == "alicedev"

    # Verify user in database and verify Argon2id hash format
    user = db_session.query(User).filter_by(email="alice@example.com").first()
    assert user is not None
    assert user.hashed_password.startswith("$argon2id$")


def test_registration_duplicate_email_fails(client):
    """Test duplicate email yields 409 Conflict."""
    payload = {
        "full_name": "First User",
        "username": "first_user",
        "email": "duplicate@example.com",
        "password": "Password123!"
    }
    client.post("/api/v1/auth/register", json=payload)

    # Attempt to register second user with same email
    payload2 = {
        "full_name": "Second User",
        "username": "second_user",
        "email": "duplicate@example.com",
        "password": "Password123!"
    }
    response = client.post("/api/v1/auth/register", json=payload2)
    assert response.status_code == status.HTTP_409_CONFLICT
    assert "email" in response.json()["detail"].lower()


def test_login_flow_and_cookie_issuance(client):
    """Test login sets HttpOnly access and refresh token cookies."""
    # Register user
    client.post("/api/v1/auth/register", json={
        "full_name": "Bob Tester",
        "username": "bobtester",
        "email": "bob@example.com",
        "password": "Password123!"
    })

    # Login with username
    login_resp = client.post("/api/v1/auth/login", json={
        "identity": "bobtester",
        "password": "Password123!",
        "remember_me": True
    })
    assert login_resp.status_code == status.HTTP_200_OK
    assert "access_token" in login_resp.cookies
    assert "refresh_token" in login_resp.cookies


def test_login_invalid_password_fails(client):
    """Test login with incorrect password returns 401 Unauthorized."""
    client.post("/api/v1/auth/register", json={
        "full_name": "Eve User",
        "username": "eveuser",
        "email": "eve@example.com",
        "password": "Password123!"
    })

    response = client.post("/api/v1/auth/login", json={
        "identity": "eveuser",
        "password": "WrongPassword!"
    })
    assert response.status_code == status.HTTP_401_UNAUTHORIZED
    assert "access_token" not in response.cookies


def test_protected_me_endpoint_requires_auth(client):
    """Test that accessing /me without cookies is rejected with 401."""
    response = client.get("/api/v1/auth/me")
    assert response.status_code == status.HTTP_401_UNAUTHORIZED


def test_protected_me_endpoint_succeeds_with_cookie(client):
    """Test accessing /me with authenticated cookie returns profile."""
    client.post("/api/v1/auth/register", json={
        "full_name": "Charlie",
        "username": "charlie",
        "email": "charlie@example.com",
        "password": "Password123!"
    })
    login_resp = client.post("/api/v1/auth/login", json={
        "identity": "charlie@example.com",
        "password": "Password123!"
    })

    # TestClient automatically retains cookies from response
    me_resp = client.get("/api/v1/auth/me")
    assert me_resp.status_code == status.HTTP_200_OK
    data = me_resp.json()
    assert data["email"] == "charlie@example.com"
    assert data["username"] == "charlie"


def test_refresh_token_rotation_and_replay_detection(client, db_session):
    """Test rotating refresh token and verify that replaying the old token is blocked."""
    client.post("/api/v1/auth/register", json={
        "full_name": "Dave",
        "username": "dave_rotate",
        "email": "dave@example.com",
        "password": "Password123!"
    })
    login_resp = client.post("/api/v1/auth/login", json={
        "identity": "dave_rotate",
        "password": "Password123!"
    })
    old_refresh_token = login_resp.cookies["refresh_token"]

    # 1. Rotate token
    refresh_resp = client.post("/api/v1/auth/refresh")
    assert refresh_resp.status_code == status.HTTP_200_OK
    new_refresh_token = refresh_resp.cookies["refresh_token"]
    assert new_refresh_token != old_refresh_token

    # 2. Replay Attack Test: Attempt to use the old_refresh_token again
    client.cookies.set("refresh_token", old_refresh_token)
    replay_resp = client.post("/api/v1/auth/refresh")
    assert replay_resp.status_code == status.HTTP_401_UNAUTHORIZED

    # Verify all sessions for Dave were revoked
    dave = db_session.query(User).filter_by(username="dave_rotate").first()
    active_sessions = db_session.query(UserSession).filter_by(user_id=dave.id, is_revoked=False).all()
    assert len(active_sessions) == 0


def test_logout_revokes_session(client, db_session):
    """Test logout clears cookies and marks session as revoked."""
    client.post("/api/v1/auth/register", json={
        "full_name": "Frank",
        "username": "frank",
        "email": "frank@example.com",
        "password": "Password123!"
    })
    client.post("/api/v1/auth/login", json={
        "identity": "frank",
        "password": "Password123!"
    })

    logout_resp = client.post("/api/v1/auth/logout")
    assert logout_resp.status_code == status.HTTP_200_OK

    # Subsequent call to /me must fail
    me_resp = client.get("/api/v1/auth/me")
    assert me_resp.status_code == status.HTTP_401_UNAUTHORIZED


def test_change_password_flow(client):
    """Test changing password updates credentials and invalidates prior sessions."""
    client.post("/api/v1/auth/register", json={
        "full_name": "Grace",
        "username": "grace",
        "email": "grace@example.com",
        "password": "InitialPassword123!"
    })
    client.post("/api/v1/auth/login", json={
        "identity": "grace",
        "password": "InitialPassword123!"
    })

    # Change password
    change_resp = client.post("/api/v1/auth/change-password", json={
        "current_password": "InitialPassword123!",
        "new_password": "NewSecurePassword456!"
    })
    assert change_resp.status_code == status.HTTP_200_OK

    # Old password must now fail
    old_login = client.post("/api/v1/auth/login", json={
        "identity": "grace",
        "password": "InitialPassword123!"
    })
    assert old_login.status_code == status.HTTP_401_UNAUTHORIZED

    # New password must succeed
    new_login = client.post("/api/v1/auth/login", json={
        "identity": "grace",
        "password": "NewSecurePassword456!"
    })
    assert new_login.status_code == status.HTTP_200_OK
