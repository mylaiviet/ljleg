"""
Auth Flow Regression Test Suite (TDD Approach)

Tests for authentication hardening:
1. /healthz endpoint exists and works
2. Auth debug logging can be enabled/disabled
3. Login flow works with correct credentials
4. Login fails gracefully with wrong credentials
5. Token refresh works

These tests are written FIRST (TDD), before implementation.

Author: Claude Code
Module: tests
"""

import pytest
from fastapi.testclient import TestClient


# ===== TEST 1: /healthz endpoint exists and returns correct status =====

def test_healthz_endpoint_exists(client):
    """
    TEST 1: /healthz endpoint exists and returns proper health status

    Expected response:
    {
        "status": "ok",
        "pid": <integer>,
        "database": "connected",
        "version": <string>,
        "environment": <string>
    }
    """
    response = client.get("/healthz")

    # ASSERTION 1: Endpoint returns 200 OK
    assert response.status_code == 200, (
        f"Expected 200 OK, got {response.status_code}"
    )

    # ASSERTION 2: Response contains required fields
    data = response.json()
    assert "status" in data, "Missing 'status' field"
    assert "pid" in data, "Missing 'pid' field"
    assert "database" in data, "Missing 'database' field"
    assert "version" in data, "Missing 'version' field"
    assert "environment" in data, "Missing 'environment' field"

    # ASSERTION 3: Status values are correct
    assert data["status"] == "ok", "Status should be 'ok'"
    assert isinstance(data["pid"], int), "PID should be an integer"
    assert data["database"] == "connected", "Database should be 'connected'"


# ===== TEST 2: Auth debug logging can be enabled =====

def test_auth_debug_setting_exists():
    """
    TEST 2: AUTH_DEBUG configuration setting exists in config

    This allows enabling detailed authentication logging for debugging
    """
    from app.core.config import settings

    # ASSERTION: AUTH_DEBUG setting exists
    assert hasattr(settings, "AUTH_DEBUG"), (
        "Settings missing AUTH_DEBUG attribute"
    )

    # ASSERTION: AUTH_DEBUG is boolean
    assert isinstance(settings.AUTH_DEBUG, bool), (
        "AUTH_DEBUG should be boolean"
    )


# ===== TEST 3: Login with correct credentials works =====

def test_login_with_correct_credentials_succeeds(client, sample_user, sample_user_data):
    """
    TEST 3: Login with correct credentials returns tokens

    Regression test for: "Browser login fails with 401 but curl works"
    """
    login_data = {
        "email": sample_user_data["email"],
        "password": sample_user_data["password"]
    }
    response = client.post("/api/auth/login", json=login_data)

    # ASSERTION 1: Login returns 200 OK
    assert response.status_code == 200, (
        f"Login failed: {response.status_code} - {response.json()}"
    )

    # ASSERTION 2: Response contains tokens
    data = response.json()
    assert "access_token" in data, "Missing access_token"
    assert "refresh_token" in data, "Missing refresh_token"
    assert data["token_type"] == "bearer", "Invalid token_type"
    assert data["expires_in"] > 0, "Invalid expires_in"


# ===== TEST 4: Login with wrong credentials fails gracefully =====

def test_login_with_wrong_credentials_fails(client, sample_user, sample_user_data):
    """
    TEST 4: Login with wrong credentials returns 401 Unauthorized

    Should fail gracefully without exposing system details
    """
    login_data = {
        "email": sample_user_data["email"],
        "password": "WrongPassword123"
    }
    response = client.post("/api/auth/login", json=login_data)

    # ASSERTION 1: Login returns 401
    assert response.status_code == 401, (
        f"Expected 401, got {response.status_code}"
    )

    # ASSERTION 2: Error message is generic (doesn't expose which failed)
    data = response.json()
    assert "detail" in data, "Missing error detail"
    assert "incorrect" in data["detail"].lower(), (
        "Error message should indicate incorrect credentials"
    )


# ===== TEST 5: Token refresh works =====

def test_token_refresh_with_refresh_token_succeeds(client, sample_user, refresh_token):
    """
    TEST 5: Refresh token can be used to get new access token

    Ensures token lifecycle management works
    """
    refresh_data = {
        "refresh_token": refresh_token
    }
    response = client.post("/api/auth/refresh", json=refresh_data)

    # ASSERTION 1: Refresh returns 200 OK
    assert response.status_code == 200, (
        f"Token refresh failed: {response.status_code} - {response.json()}"
    )

    # ASSERTION 2: New tokens are returned
    data = response.json()
    assert "access_token" in data, "Missing new access_token"
    assert "refresh_token" in data, "Missing new refresh_token"


# ===== TEST 6: Protected endpoint requires auth =====

def test_auth_me_requires_valid_token(client):
    """
    TEST 6: /api/auth/me requires valid Bearer token

    Accessing without token or with invalid token should fail
    """
    # ASSERTION 1: No token returns error
    response = client.get("/api/auth/me")
    assert response.status_code in [401, 403], (
        f"Expected 401/403 without token, got {response.status_code}"
    )

    # ASSERTION 2: Invalid token returns error
    headers = {"Authorization": "Bearer invalid.token.here"}
    response = client.get("/api/auth/me", headers=headers)
    assert response.status_code == 401, (
        f"Expected 401 with invalid token, got {response.status_code}"
    )


# ===== TEST 7: Verify restart script exists =====

def test_restart_script_windows_exists():
    """
    TEST 7: Windows restart script exists for clean restarts
    """
    import os
    script_path = "scripts/restart-dev-servers.bat"
    assert os.path.exists(script_path), (
        f"Restart script missing: {script_path}"
    )

    # Verify it's not empty
    with open(script_path, 'r') as f:
        content = f.read()
        assert len(content) > 0, "Restart script is empty"
        assert "taskkill" in content, "Script should kill processes"


def test_restart_script_linux_exists():
    """
    TEST 7b: Linux/Mac restart script exists for clean restarts
    """
    import os
    script_path = "scripts/restart-dev-servers.sh"
    assert os.path.exists(script_path), (
        f"Restart script missing: {script_path}"
    )

    # Verify it's not empty
    with open(script_path, 'r') as f:
        content = f.read()
        assert len(content) > 0, "Restart script is empty"
        assert "pkill" in content, "Script should kill processes"
