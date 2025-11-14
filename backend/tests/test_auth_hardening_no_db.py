"""
Auth Hardening Tests - No Database Required

These tests verify authentication hardening features that don't require a database.

Tests:
1. /healthz endpoint can be accessed (uses test client)
2. AUTH_DEBUG configuration exists
3. Restart scripts exist and contain required content
"""

import pytest
from fastapi.testclient import TestClient
from app.main import app


# ===== TEST 1: /healthz endpoint exists and returns correct status =====

def test_healthz_endpoint_exists():
    """
    TEST 1: /healthz endpoint exists and returns proper health status

    Expected response:
    {
        "status": "ok",
        "pid": <integer>,
        "database": "connected" or "disconnected",
        "version": <string>,
        "environment": <string>
    }
    """
    client = TestClient(app)
    response = client.get("/healthz")

    # ASSERTION 1: Endpoint returns 200 OK
    assert response.status_code == 200, (
        f"Expected 200 OK, got {response.status_code}. Response: {response.json()}"
    )

    # ASSERTION 2: Response contains required fields
    data = response.json()
    assert "status" in data, "Missing 'status' field"
    assert "pid" in data, "Missing 'pid' field"
    assert "database" in data, "Missing 'database' field"
    assert "version" in data, "Missing 'version' field"
    assert "environment" in data, "Missing 'environment' field"

    # ASSERTION 3: Status values are correct type
    assert isinstance(data["status"], str), "Status should be string"
    assert isinstance(data["pid"], int), "PID should be an integer"
    assert isinstance(data["database"], str), "Database status should be string"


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


# ===== TEST 3: Verify restart script exists (Windows) =====

def test_restart_script_windows_exists():
    """
    TEST 3: Windows restart script exists for clean restarts
    """
    import os
    # Get the parent directory of the backend folder
    base_path = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    script_path = os.path.join(base_path, "scripts", "restart-dev-servers.bat")
    assert os.path.exists(script_path), (
        f"Restart script missing: {script_path}"
    )

    # Verify it's not empty
    with open(script_path, 'r') as f:
        content = f.read()
        assert len(content) > 0, "Restart script is empty"
        assert "taskkill" in content, "Script should kill processes"
        assert "python" in content.lower(), "Script should handle Python"


# ===== TEST 4: Verify restart script exists (Linux/Mac) =====

def test_restart_script_linux_exists():
    """
    TEST 4: Linux/Mac restart script exists for clean restarts
    """
    import os
    # Get the parent directory of the backend folder
    base_path = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    script_path = os.path.join(base_path, "scripts", "restart-dev-servers.sh")
    assert os.path.exists(script_path), (
        f"Restart script missing: {script_path}"
    )

    # Verify it's not empty
    with open(script_path, 'r') as f:
        content = f.read()
        assert len(content) > 0, "Restart script is empty"
        assert "pkill" in content, "Script should kill processes"
        assert "uvicorn" in content, "Script should handle Uvicorn"


# ===== TEST 5: Verify /health endpoint still works =====

def test_health_endpoint_still_works():
    """
    TEST 5: Legacy /health endpoint still works (backward compatibility)
    """
    client = TestClient(app)
    response = client.get("/health")

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
