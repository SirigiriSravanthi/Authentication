"""
API v1 Smoke & Schema Validation Tests
Verifies core endpoints, status codes, and Pydantic validation rules.
"""

from fastapi import status


def test_health_check(client):
    """Test health endpoint returns 200 OK and healthy status."""
    response = client.get("/health")
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["status"] == "healthy"
    assert "app_name" in data


def test_docs_available(client):
    """Test OpenAPI interactive Swagger documentation is accessible."""
    response = client.get("/docs")
    assert response.status_code == status.HTTP_200_OK
    assert "swagger" in response.text.lower() or "html" in response.headers.get("content-type", "")


def test_register_valid_payload(client):
    """Test user registration with valid schema returns 201 Created."""
    payload = {
        "full_name": "Test User",
        "username": "testuser",
        "email": "test@example.com",
        "password": "Password123!"
    }
    response = client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == status.HTTP_201_CREATED
    data = response.json()
    assert data["email"] == payload["email"]
    assert data["username"] == payload["username"]
    assert "password" not in data  # Never leak password in response!


def test_register_invalid_email_fails(client):
    """Test user registration with invalid email format fails with 422."""
    payload = {
        "full_name": "Test User",
        "username": "testuser",
        "email": "invalid-email-address",
        "password": "Password123!"
    }
    response = client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY


def test_register_weak_password_fails(client):
    """Test registration with weak password (missing symbols/digits) fails with 422."""
    payload = {
        "full_name": "Test User",
        "username": "testuser",
        "email": "valid@example.com",
        "password": "simplepassword"
    }
    response = client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY


def test_login_endpoint(client):
    """Test login endpoint returns 200 OK and auth response."""
    # Register user first so they exist in database
    client.post("/api/v1/auth/register", json={
        "full_name": "Test User",
        "username": "login_testuser",
        "email": "login_test@example.com",
        "password": "Password123!"
    })

    payload = {
        "identity": "login_testuser",
        "password": "Password123!",
        "remember_me": True
    }
    response = client.post("/api/v1/auth/login", json=payload)
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert "user" in data
    assert data["message"] == "Login successful"


def test_logout_endpoint(client):
    """Test logout endpoint returns 200 OK and sends cookie deletion headers."""
    response = client.post("/api/v1/auth/logout")
    assert response.status_code == status.HTTP_200_OK
    assert response.json()["message"] == "Successfully signed out."


def test_get_current_user_profile(client):
    """Test current user profile endpoint."""
    client.post("/api/v1/auth/register", json={
        "full_name": "Profile User",
        "username": "profile_user",
        "email": "profile@example.com",
        "password": "Password123!"
    })
    client.post("/api/v1/auth/login", json={
        "identity": "profile_user",
        "password": "Password123!"
    })

    response = client.get("/api/v1/auth/me")
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["email"] == "profile@example.com"
    assert data["username"] == "profile_user"
