"""
Unit tests for Authentication API endpoints.

Tests:
- POST /api/auth/register
- POST /api/auth/login
- POST /api/auth/refresh
- GET /api/auth/me
- GET /api/auth/health

Author: Claude Code
Module: tests
"""

import pytest


# ===== POST /api/auth/register Tests =====

def test_register_success(client, sample_user_data):
    """Test successful user registration."""
    response = client.post("/api/auth/register", json=sample_user_data)

    assert response.status_code == 201
    data = response.json()
    assert data["email"] == sample_user_data["email"]
    assert data["first_name"] == sample_user_data["first_name"]
    assert data["last_name"] == sample_user_data["last_name"]
    assert data["role"] == sample_user_data["role"]
    assert data["is_active"] is True
    assert data["is_verified"] is False
    assert "id" in data
    assert "created_at" in data
    # Ensure sensitive data not in response
    assert "npi" not in data
    assert "password" not in data
    assert "hashed_password" not in data


def test_register_duplicate_email(client, sample_user, sample_user_data):
    """Test registration with duplicate email fails."""
    response = client.post("/api/auth/register", json=sample_user_data)

    assert response.status_code == 400
    assert "email" in response.json()["detail"].lower()


def test_register_duplicate_npi(client, sample_user, sample_user_data):
    """Test registration with duplicate NPI fails."""
    duplicate_data = sample_user_data.copy()
    duplicate_data["email"] = "different@example.com"
    response = client.post("/api/auth/register", json=duplicate_data)

    assert response.status_code == 400
    assert "npi" in response.json()["detail"].lower()


def test_register_invalid_email(client, sample_user_data):
    """Test registration with invalid email format fails."""
    invalid_data = sample_user_data.copy()
    invalid_data["email"] = "not-an-email"
    response = client.post("/api/auth/register", json=invalid_data)

    assert response.status_code == 422


def test_register_invalid_npi_too_short(client, sample_user_data):
    """Test registration with NPI too short fails."""
    invalid_data = sample_user_data.copy()
    invalid_data["npi"] = "123456789"  # 9 digits
    response = client.post("/api/auth/register", json=invalid_data)

    assert response.status_code == 422


def test_register_invalid_npi_too_long(client, sample_user_data):
    """Test registration with NPI too long fails."""
    invalid_data = sample_user_data.copy()
    invalid_data["npi"] = "12345678901"  # 11 digits
    response = client.post("/api/auth/register", json=invalid_data)

    assert response.status_code == 422


def test_register_invalid_npi_non_numeric(client, sample_user_data):
    """Test registration with non-numeric NPI fails."""
    invalid_data = sample_user_data.copy()
    invalid_data["npi"] = "abcdefghij"
    response = client.post("/api/auth/register", json=invalid_data)

    assert response.status_code == 422


def test_register_weak_password_too_short(client, sample_user_data):
    """Test registration with password too short fails."""
    invalid_data = sample_user_data.copy()
    invalid_data["password"] = "Test123"  # 7 chars
    response = client.post("/api/auth/register", json=invalid_data)

    assert response.status_code == 422


def test_register_weak_password_no_uppercase(client, sample_user_data):
    """Test registration with password missing uppercase fails."""
    invalid_data = sample_user_data.copy()
    invalid_data["password"] = "testpass123"
    response = client.post("/api/auth/register", json=invalid_data)

    assert response.status_code == 422


def test_register_weak_password_no_lowercase(client, sample_user_data):
    """Test registration with password missing lowercase fails."""
    invalid_data = sample_user_data.copy()
    invalid_data["password"] = "TESTPASS123"
    response = client.post("/api/auth/register", json=invalid_data)

    assert response.status_code == 422


def test_register_weak_password_no_digit(client, sample_user_data):
    """Test registration with password missing digit fails."""
    invalid_data = sample_user_data.copy()
    invalid_data["password"] = "TestPassword"
    response = client.post("/api/auth/register", json=invalid_data)

    assert response.status_code == 422


def test_register_invalid_role(client, sample_user_data):
    """Test registration with invalid role fails."""
    invalid_data = sample_user_data.copy()
    invalid_data["role"] = "invalid_role"
    response = client.post("/api/auth/register", json=invalid_data)

    assert response.status_code == 422


# ===== POST /api/auth/login Tests =====

def test_login_success(client, sample_user, sample_user_data):
    """Test successful login."""
    login_data = {
        "email": sample_user_data["email"],
        "password": sample_user_data["password"]
    }
    response = client.post("/api/auth/login", json=login_data)

    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert "refresh_token" in data
    assert data["token_type"] == "bearer"
    assert data["expires_in"] > 0


def test_login_wrong_password(client, sample_user, sample_user_data):
    """Test login with wrong password fails."""
    login_data = {
        "email": sample_user_data["email"],
        "password": "WrongPassword123"
    }
    response = client.post("/api/auth/login", json=login_data)

    assert response.status_code == 401
    assert "incorrect" in response.json()["detail"].lower()


def test_login_nonexistent_email(client):
    """Test login with non-existent email fails."""
    login_data = {
        "email": "nonexistent@example.com",
        "password": "TestPass123"
    }
    response = client.post("/api/auth/login", json=login_data)

    assert response.status_code == 401


def test_login_inactive_user(client, inactive_user):
    """Test login with inactive user fails."""
    login_data = {
        "email": inactive_user.email,
        "password": "InactivePass123"
    }
    response = client.post("/api/auth/login", json=login_data)

    assert response.status_code == 401


def test_login_invalid_email_format(client):
    """Test login with invalid email format fails."""
    login_data = {
        "email": "not-an-email",
        "password": "TestPass123"
    }
    response = client.post("/api/auth/login", json=login_data)

    assert response.status_code == 422


# ===== POST /api/auth/refresh Tests =====

def test_refresh_token_success(client, sample_user, refresh_token):
    """Test successful token refresh."""
    refresh_data = {
        "refresh_token": refresh_token
    }
    response = client.post("/api/auth/refresh", json=refresh_data)

    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert "refresh_token" in data
    assert data["token_type"] == "bearer"


def test_refresh_token_invalid(client):
    """Test token refresh with invalid token fails."""
    refresh_data = {
        "refresh_token": "invalid.token.here"
    }
    response = client.post("/api/auth/refresh", json=refresh_data)

    assert response.status_code == 401


def test_refresh_token_access_token_used(client, access_token):
    """Test refresh with access token instead of refresh token fails."""
    refresh_data = {
        "refresh_token": access_token
    }
    response = client.post("/api/auth/refresh", json=refresh_data)

    assert response.status_code == 401


# ===== GET /api/auth/me Tests =====

def test_get_current_user_success(client, sample_user, auth_headers):
    """Test getting current user profile."""
    response = client.get("/api/auth/me", headers=auth_headers)

    assert response.status_code == 200
    data = response.json()
    assert data["id"] == str(sample_user.id)
    assert data["email"] == sample_user.email
    assert data["first_name"] == sample_user.first_name
    assert data["last_name"] == sample_user.last_name
    assert data["npi"] == sample_user.npi  # Included in detailed response
    assert data["role"] == sample_user.role.value
    assert data["is_active"] is True


def test_get_current_user_no_token(client):
    """Test getting current user without token fails."""
    response = client.get("/api/auth/me")

    assert response.status_code == 403  # FastAPI returns 403 for missing token


def test_get_current_user_invalid_token(client):
    """Test getting current user with invalid token fails."""
    headers = {"Authorization": "Bearer invalid.token.here"}
    response = client.get("/api/auth/me", headers=headers)

    assert response.status_code == 401


def test_get_current_user_malformed_header(client):
    """Test getting current user with malformed auth header fails."""
    headers = {"Authorization": "NotBearer token"}
    response = client.get("/api/auth/me", headers=headers)

    assert response.status_code == 403


# ===== GET /api/auth/health Tests =====

def test_health_check(client):
    """Test health check endpoint."""
    response = client.get("/api/auth/health")

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["service"] == "authentication"
    assert "version" in data


# ===== Integration Tests =====

def test_full_registration_and_login_flow(client):
    """Test complete registration and login flow."""
    # Register new user
    register_data = {
        "email": "newuser@example.com",
        "password": "NewUserPass123",
        "npi": "5555555555",
        "first_name": "New",
        "last_name": "User",
        "role": "provider"
    }
    register_response = client.post("/api/auth/register", json=register_data)
    assert register_response.status_code == 201

    # Login with new user
    login_data = {
        "email": register_data["email"],
        "password": register_data["password"]
    }
    login_response = client.post("/api/auth/login", json=login_data)
    assert login_response.status_code == 200
    tokens = login_response.json()

    # Get user profile
    auth_headers = {"Authorization": f"Bearer {tokens['access_token']}"}
    me_response = client.get("/api/auth/me", headers=auth_headers)
    assert me_response.status_code == 200
    user_data = me_response.json()
    assert user_data["email"] == register_data["email"]


def test_full_token_refresh_flow(client, sample_user, sample_user_data):
    """Test complete token refresh flow."""
    # Login
    login_data = {
        "email": sample_user_data["email"],
        "password": sample_user_data["password"]
    }
    login_response = client.post("/api/auth/login", json=login_data)
    tokens = login_response.json()

    # Refresh tokens
    refresh_data = {
        "refresh_token": tokens["refresh_token"]
    }
    refresh_response = client.post("/api/auth/refresh", json=refresh_data)
    assert refresh_response.status_code == 200
    new_tokens = refresh_response.json()

    # Use new access token
    auth_headers = {"Authorization": f"Bearer {new_tokens['access_token']}"}
    me_response = client.get("/api/auth/me", headers=auth_headers)
    assert me_response.status_code == 200


def test_admin_registration_and_login(client):
    """Test admin user registration and login."""
    register_data = {
        "email": "admin@test.com",
        "password": "AdminPass123",
        "npi": "8888888888",
        "first_name": "Admin",
        "last_name": "Test",
        "role": "admin"
    }
    register_response = client.post("/api/auth/register", json=register_data)
    assert register_response.status_code == 201

    login_data = {
        "email": register_data["email"],
        "password": register_data["password"]
    }
    login_response = client.post("/api/auth/login", json=login_data)
    assert login_response.status_code == 200

    tokens = login_response.json()
    auth_headers = {"Authorization": f"Bearer {tokens['access_token']}"}
    me_response = client.get("/api/auth/me", headers=auth_headers)
    user_data = me_response.json()
    assert user_data["role"] == "admin"
