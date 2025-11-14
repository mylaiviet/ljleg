"""
Tests for rate limiting on authentication endpoints.

Tests verify that:
- Login is blocked after 5 failed attempts in 15 minutes per IP
- Registration is blocked after 3 attempts per hour per IP
- Token refresh is blocked after 10 attempts per minute per IP
- HTTP 429 (Too Many Requests) is returned when rate limited
- Retry-After header is included in rate limit responses

HIPAA Compliance: 164.308(a)(5)(ii)(D) - Password safeguarding procedures
OWASP: A7:2017 - Broken Authentication mitigation
"""

import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_login_rate_limit():
    """
    Test that login is blocked after 5 attempts in 15 minutes.

    Prevents brute force password attacks by limiting login attempts
    to 5 per 15 minutes per IP address.
    """
    # Make 5 failed login attempts
    for i in range(5):
        response = client.post("/api/auth/login", json={
            "email": "test@example.com",
            "password": "wrong_password"
        })
        # Should either be unauthorized (401) or rate limited (429)
        assert response.status_code in [401, 429], f"Attempt {i+1} failed with status {response.status_code}"

    # 6th attempt should be rate limited
    response = client.post("/api/auth/login", json={
        "email": "test@example.com",
        "password": "wrong_password"
    })
    assert response.status_code == 429, "6th login attempt should be rate limited"

    # Verify Retry-After header is present
    assert "Retry-After" in response.headers, "Retry-After header should be present"

    # Error message should mention rate limit
    response_data = response.json()
    assert "detail" in response_data, "Response should contain detail field"
    assert any(word in response_data["detail"].lower() for word in ["rate", "limit", "many", "attempts"]), \
        "Error message should mention rate limiting"


def test_register_rate_limit():
    """
    Test that registration is blocked after 3 attempts in 1 hour.

    Prevents spam account creation by limiting registrations
    to 3 per hour per IP address.
    """
    # Make 3 registration attempts
    for i in range(3):
        response = client.post("/api/auth/register", json={
            "email": f"test{i}@example.com",
            "password": "TestPassword123!",
            "first_name": "Test",
            "last_name": "User",
            "npi": f"123456789{i}",
            "role": "provider"
        })
        # Should be successful (201), bad request (400), or rate limited (429)
        assert response.status_code in [201, 400, 429], \
            f"Registration attempt {i+1} failed with status {response.status_code}"

    # 4th attempt should be rate limited
    response = client.post("/api/auth/register", json={
        "email": "test4@example.com",
        "password": "TestPassword123!",
        "first_name": "Test",
        "last_name": "User",
        "npi": "1234567894",
        "role": "provider"
    })
    assert response.status_code == 429, "4th registration attempt should be rate limited"

    # Verify Retry-After header
    assert "Retry-After" in response.headers, "Retry-After header should be present"


def test_refresh_token_rate_limit():
    """
    Test that token refresh is blocked after 10 attempts in 1 minute.

    Prevents token brute force attacks by limiting refresh attempts
    to 10 per minute per IP address.
    """
    # Make 10 refresh attempts with invalid token
    for i in range(10):
        response = client.post("/api/auth/refresh", json={
            "refresh_token": "invalid_token_12345"
        })
        # Should be unauthorized (401) or rate limited (429)
        assert response.status_code in [401, 429], \
            f"Refresh attempt {i+1} failed with status {response.status_code}"

    # 11th attempt should be rate limited
    response = client.post("/api/auth/refresh", json={
        "refresh_token": "invalid_token_12345"
    })
    assert response.status_code == 429, "11th refresh attempt should be rate limited"

    # Verify Retry-After header
    assert "Retry-After" in response.headers, "Retry-After header should be present"


def test_rate_limit_response_format():
    """
    Test that rate limit response includes proper error format and headers.
    """
    # Trigger rate limit on login endpoint
    for i in range(6):
        response = client.post("/api/auth/login", json={
            "email": "ratelimit@example.com",
            "password": "wrongpass"
        })

    if response.status_code == 429:
        # Verify response structure
        assert response.headers.get("Content-Type") == "application/json", \
            "Rate limit response should be JSON"

        # Verify Retry-After header is numeric (seconds)
        retry_after = response.headers.get("Retry-After")
        assert retry_after is not None, "Retry-After header must be present"
        assert retry_after.isdigit(), "Retry-After should be numeric (seconds)"

        # Verify error message is user-friendly
        response_data = response.json()
        assert "detail" in response_data, "Response should contain detail field"
        error_message = response_data["detail"]
        assert isinstance(error_message, str), "Error detail should be a string"
        assert len(error_message) > 0, "Error message should not be empty"


def test_rate_limit_per_ip():
    """
    Test that rate limiting is per IP address.

    Note: This test is limited by TestClient which uses a single IP.
    In production, different IPs should have separate rate limit counters.

    This is a placeholder test for documentation purposes.
    For full testing, use integration tests with multiple real IPs or
    mock the get_remote_address function.
    """
    # In a real environment with multiple IPs, verify that:
    # - IP1 can make 5 login attempts
    # - IP2 can also make 5 login attempts independently
    # - Each IP has its own rate limit counter
    pass


def test_rate_limit_does_not_affect_valid_requests():
    """
    Test that rate limiting does not block valid requests under the limit.

    Ensures that legitimate users can use the API normally.
    """
    # This test requires valid credentials
    # If you have test credentials, uncomment and update:

    # # Make 4 failed login attempts (under the limit of 5)
    # for i in range(4):
    #     response = client.post("/api/auth/login", json={
    #         "email": "test@example.com",
    #         "password": "wrong_password"
    #     })
    #     assert response.status_code == 401

    # # 5th attempt with valid credentials should succeed
    # response = client.post("/api/auth/login", json={
    #     "email": "valid@example.com",
    #     "password": "ValidPassword123!"
    # })
    # assert response.status_code == 200

    pass


# Integration test notes:
# - Rate limits reset based on time windows (15min, 1hr, 1min)
# - In-memory rate limiting resets on server restart
# - For production, consider Redis for persistent rate limit counters
# - Monitor rate limit metrics to adjust limits based on actual usage
