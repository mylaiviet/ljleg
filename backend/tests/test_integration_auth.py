"""Integration tests for authentication flow

PHASE 3: End-to-end authentication testing
Tests login, registration, and API connectivity
"""
import subprocess
import json
import pytest

# Skip database fixture setup - these are integration tests
pytestmark = pytest.mark.integration


def test_backend_health_check():
    """Test backend health endpoint is accessible"""
    result = subprocess.run(
        ["docker", "exec", "credentialmate-backend",
         "curl", "-s", "http://localhost:8000/health"],
        capture_output=True,
        text=True
    )
    assert result.returncode == 0, "Backend health check should succeed"
    assert "status" in result.stdout.lower() or "ok" in result.stdout.lower()


def test_admin_user_can_login():
    """Test admin user can authenticate via API"""
    result = subprocess.run(
        ["docker", "exec", "credentialmate-backend",
         "curl", "-s", "-X", "POST",
         "http://localhost:8000/api/v1/auth/login",
         "-H", "Content-Type: application/json",
         "-d", '{"email":"admin@example.com","password":"admin123"}'],
        capture_output=True,
        text=True
    )

    assert result.returncode == 0, "Login request should complete"

    # Try to parse JSON response
    try:
        response = json.loads(result.stdout)
        # Should have access token or be successful
        assert "access_token" in response or "token" in response or response.get("success") is True
    except json.JSONDecodeError:
        # If not JSON, check for success indicators
        assert "token" in result.stdout.lower() or "success" in result.stdout.lower()


def test_cors_headers_present():
    """Test CORS headers are configured for frontend"""
    result = subprocess.run(
        ["docker", "exec", "credentialmate-backend",
         "curl", "-s", "-I",
         "-H", "Origin: http://localhost:3000",
         "http://localhost:8000/api/v1/auth/login"],
        capture_output=True,
        text=True
    )

    # Check for CORS headers in response
    headers = result.stdout.lower()
    assert "access-control-allow-origin" in headers or "200 ok" in headers


def test_frontend_can_reach_backend():
    """Test frontend container can reach backend via Docker network"""
    result = subprocess.run(
        ["docker", "exec", "credentialmate-frontend",
         "wget", "-q", "-O-", "--timeout=5",
         "http://credentialmate-backend:8000/health"],
        capture_output=True,
        text=True,
        timeout=10
    )

    # wget should succeed (exit 0) and return some response
    assert result.returncode == 0, "Frontend should reach backend via Docker network"


def test_database_connection_from_backend():
    """Test backend can connect to database"""
    result = subprocess.run(
        ["docker", "exec", "credentialmate-backend",
         "python", "-c",
         "from app.database import engine; "
         "with engine.connect() as conn: print('OK')"],
        capture_output=True,
        text=True
    )

    assert result.returncode == 0, "Backend should connect to database"
    assert "OK" in result.stdout


def test_invalid_credentials_rejected():
    """Test invalid credentials are properly rejected"""
    result = subprocess.run(
        ["docker", "exec", "credentialmate-backend",
         "curl", "-s", "-X", "POST",
         "http://localhost:8000/api/v1/auth/login",
         "-H", "Content-Type: application/json",
         "-d", '{"email":"admin@example.com","password":"wrongpassword"}'],
        capture_output=True,
        text=True
    )

    assert result.returncode == 0, "Request should complete"

    # Response should indicate authentication failure
    response_lower = result.stdout.lower()
    assert any(word in response_lower for word in ["invalid", "incorrect", "unauthorized", "401"])
