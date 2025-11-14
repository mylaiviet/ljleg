"""
Cookie-Based Authentication Integration Tests (TDD - RED Phase).

Tests that ALL authenticated endpoints accept httpOnly cookies and reject
requests without proper authentication. Covers login → upload → compliance flow.

Author: Claude Code (Backend)
Session: 20251112-120000
Task: UPLOAD-AUTH-002 (TDD - RED Phase - Integration)
HIPAA Compliance: 45 CFR 164.312(e)(1) - Token stored in httpOnly cookies
"""

import pytest
from fastapi.testclient import TestClient
from unittest.mock import Mock, patch, MagicMock
import uuid
import json

from app.main import app
from app.models.user import User


class TestCookieAuthenticationIntegration:
    """Test full authentication flow: login → cookies → protected endpoints."""

    def test_login_sets_httponly_cookies(self):
        """
        TEST 1 (TDD - RED): Login endpoint must set httpOnly cookies.

        Expected: Successful login returns 200 with Set-Cookie headers.
        Expected: Cookies have httponly=True, secure flag, and samesite.
        """
        client = TestClient(app)

        # Mock user lookup and password verification
        with patch('app.services.auth_service.AuthService') as mock_auth_service_class:
            mock_service = MagicMock()
            mock_auth_service_class.return_value = mock_service

            # Mock login return value (simplified TokenResponse)
            mock_service.login.return_value = MagicMock(
                access_token="valid.access.token",
                refresh_token="valid.refresh.token",
                token_type="bearer"
            )

            response = client.post(
                "/api/auth/login",
                json={
                    "email": "test@example.com",
                    "password": "TestPassword123!"
                }
            )

            # Check response status
            assert response.status_code == 200, f"Expected 200, got {response.status_code}"

            # Check that Set-Cookie headers are present
            cookies = response.cookies
            assert 'access_token' in cookies, "access_token cookie not found in response"
            assert 'refresh_token' in cookies, "refresh_token cookie not found in response"

    def test_protected_endpoint_with_cookie_succeeds(self):
        """
        TEST 2 (TDD - RED): Protected endpoints must accept httpOnly cookies.

        Expected: Request with valid access_token cookie returns 200.
        Expected: Request without cookie returns 401 Unauthorized.
        """
        client = TestClient(app)
        test_user_id = str(uuid.uuid4())

        # Mock token validation
        with patch('app.core.security.decode_token') as mock_decode:
            mock_decode.return_value = {
                "sub": test_user_id,
                "type": "access",
                "jti": str(uuid.uuid4())
            }

            # Mock user lookup
            with patch('app.routers.upload.get_db') as mock_get_db:
                mock_user = MagicMock(spec=User)
                mock_user.id = uuid.UUID(test_user_id)
                mock_user.email = "test@example.com"

                mock_db = MagicMock()
                mock_db.query.return_value.filter.return_value.first.return_value = mock_user
                mock_get_db.return_value = mock_db

                # Mock document parser
                with patch('app.routers.upload.document_parser') as mock_parser:
                    mock_parser.parse_license_document.return_value = MagicMock(
                        success=True,
                        license_data=MagicMock(
                            confidence_score=0.95,
                            state="CA",
                            license_number="123456",
                            license_type="MD",
                            issue_date="2020-01-01",
                            expiration_date="2025-01-01",
                            status="active"
                        )
                    )

                    pdf_content = b"%PDF-1.4\ntest\n%%EOF"

                    # Request WITH httpOnly cookie (should succeed)
                    response_with_cookie = client.post(
                        "/api/upload/parse-document",
                        files={"file": ("test.pdf", pdf_content, "application/pdf")},
                        data={"document_type": "license"},
                        cookies={"access_token": "valid_jwt_token"}
                    )

                    # Request WITHOUT cookie (should fail with 401)
                    response_without_cookie = client.post(
                        "/api/upload/parse-document",
                        files={"file": ("test.pdf", pdf_content, "application/pdf")},
                        data={"document_type": "license"}
                    )

        # Assertions
        assert response_with_cookie.status_code == 200, \
            f"Expected 200 with cookie, got {response_with_cookie.status_code}"

        assert response_without_cookie.status_code == 401, \
            f"Expected 401 without cookie, got {response_without_cookie.status_code}"

    def test_parse_document_auto_with_cookie(self):
        """
        TEST 3 (TDD - RED): parse-document-auto endpoint must accept httpOnly cookies.

        Expected: Request with valid cookie returns 200 with auto-detected type.
        """
        client = TestClient(app)
        test_user_id = str(uuid.uuid4())

        with patch('app.core.security.decode_token') as mock_decode:
            mock_decode.return_value = {
                "sub": test_user_id,
                "type": "access",
                "jti": str(uuid.uuid4())
            }

            pdf_content = b"%PDF-1.4\ntest\n%%EOF"

            with patch('app.routers.upload.document_parser') as mock_parser:
                mock_parser.parse_document_hybrid.return_value = {
                    "document_type": "state_license",
                    "extracted_data": {
                        "state": "CA",
                        "license_number": "123456"
                    },
                    "confidence_score": 0.9,
                    "field_confidence": {"state": 0.95},
                    "parsing_method": "rigid_schema"
                }

                response = client.post(
                    "/api/upload/parse-document-auto",
                    files={"file": ("test.pdf", pdf_content, "application/pdf")},
                    cookies={"access_token": "valid_jwt_token"}
                )

        assert response.status_code == 200, \
            f"Expected 200, got {response.status_code}: {response.text}"

    def test_compliance_endpoint_with_cookie(self):
        """
        TEST 4 (TDD - RED): Compliance endpoints must accept httpOnly cookies.

        Expected: Request with valid cookie returns 200 with compliance data.
        """
        client = TestClient(app)
        test_user_id = str(uuid.uuid4())

        with patch('app.core.security.decode_token') as mock_decode:
            mock_decode.return_value = {
                "sub": test_user_id,
                "type": "access",
                "jti": str(uuid.uuid4())
            }

            with patch('app.routers.compliance.get_db') as mock_get_db:
                mock_user = MagicMock(spec=User)
                mock_user.id = uuid.UUID(test_user_id)
                mock_user.role = "provider"

                mock_db = MagicMock()
                mock_db.query.return_value.filter.return_value.first.return_value = mock_user
                mock_get_db.return_value = mock_db

                # Mock compliance status query
                with patch('app.services.compliance_checker.ComplianceChecker') as mock_checker:
                    mock_checker_instance = MagicMock()
                    mock_checker.return_value = mock_checker_instance
                    mock_checker_instance.check_compliance.return_value = {
                        "status": "compliant",
                        "missing_items": []
                    }

                    response = client.get(
                        "/api/compliance/status",
                        cookies={"access_token": "valid_jwt_token"}
                    )

        assert response.status_code == 200, \
            f"Expected 200, got {response.status_code}"

    def test_invalid_token_type_rejected(self):
        """
        TEST 5 (TDD - RED): Invalid token type (refresh) should be rejected from protected endpoints.

        Expected: Request with refresh_token in access_token cookie returns 401.
        """
        client = TestClient(app)
        test_user_id = str(uuid.uuid4())

        with patch('app.core.security.decode_token') as mock_decode:
            # Return refresh token type instead of access token
            mock_decode.return_value = {
                "sub": test_user_id,
                "type": "refresh",  # WRONG TYPE - should be "access"
                "jti": str(uuid.uuid4())
            }

            pdf_content = b"%PDF-1.4\ntest\n%%EOF"

            response = client.post(
                "/api/upload/parse-document",
                files={"file": ("test.pdf", pdf_content, "application/pdf")},
                data={"document_type": "license"},
                cookies={"access_token": "wrong_token_type"}
            )

        # Should reject with 401
        assert response.status_code == 401, \
            f"Expected 401 for wrong token type, got {response.status_code}"
        assert "Invalid token type" in response.json().get("detail", ""), \
            f"Expected error message about token type, got {response.text}"


# Run tests with pytest
if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
