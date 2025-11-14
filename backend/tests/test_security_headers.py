"""
Tests for HIPAA-compliant security headers middleware.

Verifies that all required security headers are present in responses
and that they meet OWASP and HIPAA security requirements.

Related: HIPAA-006, OWASP A6:2017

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


class TestSecurityHeaders:
    """Test suite for security headers middleware."""

    def test_all_security_headers_present(self, client):
        """
        Test that all 7 required security headers are present in response.

        HIPAA Requirement: 45 CFR 164.312 - Technical Safeguards
        OWASP: A6:2017 Security Misconfiguration
        """
        response = client.get("/health")

        # Verify all required headers are present (case-insensitive check)
        required_headers = {
            "x-content-type-options",
            "x-frame-options",
            "x-xss-protection",
            "strict-transport-security",
            "content-security-policy",
            "referrer-policy",
            "permissions-policy"
        }

        # Convert response headers to lowercase for comparison
        response_headers_lower = {key.lower() for key in response.headers.keys()}
        missing_headers = required_headers - response_headers_lower

        assert not missing_headers, f"Missing security headers: {missing_headers}"
        assert len(required_headers) == 7, "Should have exactly 7 security headers"

    def test_x_content_type_options_nosniff(self, client):
        """Test X-Content-Type-Options is set to nosniff."""
        response = client.get("/health")
        assert response.headers["X-Content-Type-Options"] == "nosniff"

    def test_x_frame_options_deny(self, client):
        """
        Test X-Frame-Options is set to DENY.

        Prevents clickjacking attacks by preventing the page from being
        embedded in iframes.
        """
        response = client.get("/health")
        assert response.headers["X-Frame-Options"] == "DENY"

    def test_x_xss_protection_enabled(self, client):
        """Test X-XSS-Protection is enabled with blocking mode."""
        response = client.get("/health")
        assert response.headers["X-XSS-Protection"] == "1; mode=block"

    def test_strict_transport_security_hsts(self, client):
        """
        Test Strict-Transport-Security (HSTS) is properly configured.

        CRITICAL for HIPAA: Enforces HTTPS for 1 year, including subdomains.
        Prevents downgrade attacks and man-in-the-middle attacks.
        """
        response = client.get("/health")
        hsts = response.headers["Strict-Transport-Security"]

        assert "max-age=31536000" in hsts, "HSTS should be set for 1 year (31536000 seconds)"
        assert "includeSubDomains" in hsts, "HSTS should include subdomains"

    def test_content_security_policy_present(self, client):
        """
        Test Content-Security-Policy is configured.

        CSP restricts what resources can be loaded, preventing XSS attacks.
        """
        response = client.get("/health")
        csp = response.headers["Content-Security-Policy"]

        assert "default-src 'self'" in csp, "CSP should restrict default sources to same origin"
        assert "script-src" in csp, "CSP should define script sources"
        assert "style-src" in csp, "CSP should define style sources"

    def test_referrer_policy_configured(self, client):
        """
        Test Referrer-Policy controls information leakage.

        Prevents PHI from leaking through referrer headers.
        """
        response = client.get("/health")
        assert response.headers["Referrer-Policy"] == "strict-origin-when-cross-origin"

    def test_permissions_policy_restricts_features(self, client):
        """
        Test Permissions-Policy disables unnecessary browser features.

        PHI Protection: No need for geolocation, microphone, or camera
        in credential management system.
        """
        response = client.get("/health")
        permissions = response.headers["Permissions-Policy"]

        assert "geolocation=()" in permissions, "Geolocation should be disabled"
        assert "microphone=()" in permissions, "Microphone should be disabled"
        assert "camera=()" in permissions, "Camera should be disabled"

    def test_headers_on_api_endpoints(self, client):
        """Test security headers are present on API endpoints."""
        response = client.get("/")

        assert "X-Content-Type-Options" in response.headers
        assert "Strict-Transport-Security" in response.headers
        assert "Content-Security-Policy" in response.headers

    def test_headers_on_authenticated_endpoints(self, client):
        """
        Test security headers are present on protected endpoints.

        Note: This test checks headers even when endpoint returns 401
        (unauthorized), which is expected behavior.
        """
        # Try to access protected endpoint without auth
        # Should get 401 but still have security headers
        response = client.get("/api/licenses")

        # Verify security headers present regardless of auth status
        assert "X-Content-Type-Options" in response.headers
        assert "Strict-Transport-Security" in response.headers
        assert "X-Frame-Options" in response.headers

    def test_headers_on_error_responses(self, client):
        """Test security headers are present even on error responses."""
        # Request non-existent endpoint
        response = client.get("/nonexistent-endpoint")

        # Even 404 responses should have security headers
        assert response.status_code == 404
        assert "X-Content-Type-Options" in response.headers
        assert "Strict-Transport-Security" in response.headers

    def test_security_grade_compliance(self, client):
        """
        Meta-test to verify we meet security header best practices.

        This test verifies we have all headers needed for an A grade
        on securityheaders.com.
        """
        response = client.get("/health")

        # Headers required for A grade on securityheaders.com
        a_grade_headers = {
            "X-Content-Type-Options": "nosniff",
            "X-Frame-Options": "DENY",
            "Strict-Transport-Security": "max-age=31536000",
            "Content-Security-Policy": "default-src",
            "Referrer-Policy": "strict-origin-when-cross-origin"
        }

        for header, expected_value in a_grade_headers.items():
            assert header in response.headers, f"Missing A-grade header: {header}"
            assert expected_value in response.headers[header], \
                f"Header {header} doesn't contain required value: {expected_value}"

    def test_headers_do_not_leak_server_info(self, client):
        """
        Test that security headers don't leak server information.

        Verify we're not exposing technology stack details.
        """
        response = client.get("/health")

        # Headers that could leak info should not be present
        info_leak_headers = ["Server", "X-Powered-By", "X-AspNet-Version"]

        for header in info_leak_headers:
            assert header not in response.headers or \
                   response.headers[header] == "", \
                   f"Header {header} may leak server information"
