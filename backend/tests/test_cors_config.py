"""
Tests for CORS configuration.

Verifies that CORS middleware is properly configured with explicit methods
(no wildcards) and correct origin handling for HIPAA compliance.

Related: HIPAA-014, OWASP A6:2017

Author: Agent 1 (Backend - Security & Headers)
Session: 20251111-181858
"""

import pytest
from fastapi.testclient import TestClient
from app.main import app


@pytest.fixture
def client():
    """Create test client for FastAPI app."""
    return TestClient(app)


class TestCORSConfiguration:
    """Test suite for CORS middleware configuration."""

    def test_cors_no_wildcard_methods(self, client):
        """
        Test that CORS doesn't use wildcard methods.

        HIPAA-014 requires explicit HTTP methods only (no allow_methods=['*']).
        """
        # Send preflight request
        response = client.options(
            "/health",
            headers={
                "Origin": "http://localhost:3000",
                "Access-Control-Request-Method": "GET"
            }
        )

        allowed_methods = response.headers.get("access-control-allow-methods", "")

        # Should NOT contain wildcard
        assert "*" not in allowed_methods, "CORS should not use wildcard methods"

        # Should contain explicit methods
        assert "GET" in allowed_methods
        assert "POST" in allowed_methods
        assert "PUT" in allowed_methods
        assert "DELETE" in allowed_methods
        assert "PATCH" in allowed_methods

    def test_cors_explicit_methods_list(self, client):
        """Test that all required HTTP methods are explicitly allowed."""
        response = client.options(
            "/health",
            headers={
                "Origin": "http://localhost:3000",
                "Access-Control-Request-Method": "DELETE"
            }
        )

        allowed_methods = response.headers.get("access-control-allow-methods", "").upper()

        required_methods = ["GET", "POST", "PUT", "DELETE", "PATCH"]
        for method in required_methods:
            assert method in allowed_methods, f"Method {method} should be explicitly allowed"

    def test_cors_preflight_caching(self, client):
        """
        Test that preflight requests are cached for 1 hour.

        Reduces OPTIONS calls and improves performance.
        """
        response = client.options(
            "/health",
            headers={
                "Origin": "http://localhost:3000",
                "Access-Control-Request-Method": "GET"
            }
        )

        assert "access-control-max-age" in response.headers
        max_age = response.headers["access-control-max-age"]
        assert max_age == "3600", "Preflight should be cached for 1 hour (3600 seconds)"

    def test_cors_credentials_allowed(self, client):
        """
        Test that credentials are allowed (required for httpOnly cookies).

        HIPAA-008 uses httpOnly cookies which require credentials: true.
        """
        response = client.options(
            "/health",
            headers={
                "Origin": "http://localhost:3000",
                "Access-Control-Request-Method": "GET"
            }
        )

        assert "access-control-allow-credentials" in response.headers
        assert response.headers["access-control-allow-credentials"] == "true"

    def test_cors_exposed_headers(self, client):
        """
        Test that pagination and request headers are exposed.

        Frontend needs access to X-Total-Count, X-Page-Size, X-Request-ID.
        Note: FastAPI CORSMiddleware only sets expose headers on actual responses, not OPTIONS.
        """
        # Use actual GET request, not OPTIONS preflight
        response = client.get(
            "/health",
            headers={"Origin": "http://localhost:3000"}
        )

        exposed_headers = response.headers.get("access-control-expose-headers", "").lower()

        # FastAPI CORSMiddleware should set exposed headers in actual responses
        required_exposed = ["x-total-count", "x-page-size", "x-request-id"]
        for header in required_exposed:
            assert header in exposed_headers, f"Header {header} should be exposed for frontend"

    def test_cors_localhost_origin_allowed(self, client):
        """Test that localhost origins are allowed in development."""
        test_origins = [
            "http://localhost:3000",
            "http://localhost:3001",
            "http://127.0.0.1:3000",
        ]

        for origin in test_origins:
            response = client.options(
                "/health",
                headers={
                    "Origin": origin,
                    "Access-Control-Request-Method": "GET"
                }
            )

            allowed_origin = response.headers.get("access-control-allow-origin")
            assert allowed_origin == origin, f"Origin {origin} should be allowed in development"

    def test_cors_unknown_origin_rejected(self, client):
        """
        Test that unknown origins are rejected.

        Only whitelisted origins should be allowed.
        """
        response = client.options(
            "/health",
            headers={
                "Origin": "https://malicious-site.com",
                "Access-Control-Request-Method": "GET"
            }
        )

        # Should NOT set Access-Control-Allow-Origin for unknown origins
        # Note: FastAPI CORSMiddleware returns "null" for rejected origins
        allowed_origin = response.headers.get("access-control-allow-origin", "")
        assert allowed_origin != "https://malicious-site.com"

    def test_cors_headers_on_actual_request(self, client):
        """Test that CORS headers are present on actual requests (not just preflight)."""
        response = client.get(
            "/health",
            headers={"Origin": "http://localhost:3000"}
        )

        assert response.status_code == 200
        assert "access-control-allow-origin" in response.headers
        assert response.headers["access-control-allow-origin"] == "http://localhost:3000"

    def test_cors_doesnt_interfere_with_non_cors_requests(self, client):
        """Test that requests without Origin header still work."""
        response = client.get("/health")

        assert response.status_code == 200
        # Access-Control headers should not be set without Origin
        # (FastAPI might still set them, but the request should succeed)

    def test_cors_post_with_credentials(self, client):
        """
        Test POST requests with credentials work correctly.

        Critical for authentication endpoints that use httpOnly cookies.
        """
        response = client.post(
            "/health",  # Using health endpoint as proxy (doesn't actually accept POST)
            headers={
                "Origin": "http://localhost:3000",
                "Content-Type": "application/json"
            },
            json={"test": "data"}
        )

        # Even if endpoint doesn't support POST, CORS headers should be present
        assert "access-control-allow-origin" in response.headers

    def test_cors_wildcard_not_used_with_credentials(self, client):
        """
        Test that wildcard origin (*) is not used when credentials are enabled.

        Security: Using allow_origin='*' with allow_credentials=True is a security risk.
        CORS spec forbids this combination.
        """
        response = client.options(
            "/health",
            headers={
                "Origin": "http://localhost:3000",
                "Access-Control-Request-Method": "GET"
            }
        )

        allowed_origin = response.headers.get("access-control-allow-origin", "")
        allow_credentials = response.headers.get("access-control-allow-credentials", "")

        if allow_credentials == "true":
            assert allowed_origin != "*", \
                "Cannot use wildcard origin with credentials=true (security violation)"

    def test_cors_configuration_matches_settings(self, client):
        """
        Meta-test to verify CORS configuration matches HIPAA-014 requirements.

        Checks all CORS settings are correctly configured.
        """
        response = client.options(
            "/health",
            headers={
                "Origin": "http://localhost:3000",
                "Access-Control-Request-Method": "POST"
            }
        )

        # All requirements from HIPAA-014
        requirements = {
            "no_wildcard_methods": "*" not in response.headers.get("access-control-allow-methods", ""),
            "explicit_methods": "POST" in response.headers.get("access-control-allow-methods", "").upper(),
            "credentials_true": response.headers.get("access-control-allow-credentials") == "true",
            "max_age_set": "access-control-max-age" in response.headers,
            # Note: expose headers only appear in actual responses, not OPTIONS preflight
        }

        failed_requirements = [k for k, v in requirements.items() if not v]
        assert not failed_requirements, f"CORS configuration missing: {failed_requirements}"


class TestCORSSecurityBestPractices:
    """Test CORS security best practices."""

    def test_cors_respects_safe_methods(self, client):
        """Test that GET/HEAD/OPTIONS are handled correctly."""
        safe_methods = ["GET", "HEAD", "OPTIONS"]

        for method in safe_methods:
            if method == "GET":
                response = client.get("/health", headers={"Origin": "http://localhost:3000"})
            elif method == "HEAD":
                response = client.head("/health", headers={"Origin": "http://localhost:3000"})
            elif method == "OPTIONS":
                response = client.options(
                    "/health",
                    headers={
                        "Origin": "http://localhost:3000",
                        "Access-Control-Request-Method": "GET"
                    }
                )

            assert "access-control-allow-origin" in response.headers

    def test_cors_preflight_before_actual_request(self, client):
        """
        Test that complex requests trigger preflight.

        DELETE/PUT/PATCH with credentials require preflight OPTIONS request.
        """
        # First: Preflight
        preflight = client.options(
            "/health",
            headers={
                "Origin": "http://localhost:3000",
                "Access-Control-Request-Method": "DELETE",
                "Access-Control-Request-Headers": "content-type"
            }
        )

        assert preflight.status_code in [200, 204]
        assert "access-control-allow-methods" in preflight.headers
        assert "DELETE" in preflight.headers["access-control-allow-methods"].upper()

        # Then: Actual request
        actual = client.delete(
            "/health",  # Using health endpoint as proxy
            headers={"Origin": "http://localhost:3000"}
        )

        assert "access-control-allow-origin" in actual.headers
