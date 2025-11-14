"""
Upload Authentication with httpOnly Cookies Tests (TDD - RED Phase).

Tests that upload endpoints properly authenticate using httpOnly cookies
following HIPAA-008 security requirements.

Author: Claude Code (Backend)
Session: 20251112-084233
Task: UPLOAD-AUTH-001 (TDD - RED Phase)
HIPAA Compliance: 45 CFR 164.312(e)(1) - Token stored in httpOnly cookies
"""

import pytest
from fastapi.testclient import TestClient
from unittest.mock import Mock, patch, MagicMock
import uuid

from app.main import app
from app.models.user import User


class TestUploadAuthenticationWithCookies:
    """Test upload endpoints authenticate via httpOnly cookies."""

    def test_parse_document_accepts_httponly_cookie_auth(self):
        """
        TEST 1 (TDD - RED): parse-document endpoint must accept httpOnly cookie authentication.

        HIPAA-008: Tokens stored in httpOnly cookies for XSS protection.

        Expected: Request with valid access_token cookie returns 200 OK.
        Expected: Request without cookie returns 401 Unauthorized.
        """
        client = TestClient(app)
        test_user_id = str(uuid.uuid4())

        # Mock token validation
        with patch('app.core.security.decode_token') as mock_decode:
            mock_decode.return_value = {"sub": test_user_id}

            # Create minimal PDF content
            pdf_content = b"%PDF-1.4\ntest content\n%%EOF"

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

                # Request WITH httpOnly cookie (should succeed)
                response_with_cookie = client.post(
                    "/api/upload/parse-document",
                    files={"file": ("test.pdf", pdf_content, "application/pdf")},
                    data={"document_type": "license"},
                    cookies={"access_token": "valid_jwt_token"}
                )

                # Request WITHOUT cookie (should fail)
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

    def test_parse_document_auto_accepts_httponly_cookie_auth(self):
        """
        TEST 2 (TDD - RED): parse-document-auto endpoint must accept httpOnly cookie authentication.

        Expected: Request with valid access_token cookie returns 200 OK.
        """
        client = TestClient(app)
        test_user_id = str(uuid.uuid4())

        with patch('app.core.security.decode_token') as mock_decode:
            mock_decode.return_value = {"sub": test_user_id}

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

    def test_save_document_accepts_httponly_cookie_auth(self):
        """
        TEST 3 (TDD - RED): save-document endpoint must accept httpOnly cookie authentication.

        Expected: Request with valid access_token cookie returns 201 Created.
        """
        client = TestClient(app)
        test_user_id = str(uuid.uuid4())

        with patch('app.core.security.decode_token') as mock_decode:
            mock_decode.return_value = {"sub": test_user_id}

            # Mock database and user
            with patch('app.routers.upload.get_db') as mock_get_db:
                mock_user = MagicMock(spec=User)
                mock_user.id = uuid.UUID(test_user_id)
                mock_user.full_name = "Test User"

                mock_db = MagicMock()
                mock_db.query.return_value.filter.return_value.first.return_value = mock_user
                mock_db.add = MagicMock()
                mock_db.commit = MagicMock()
                mock_db.refresh = MagicMock()
                mock_get_db.return_value = mock_db

                # Mock file validation and storage
                with patch('app.routers.upload.FileValidationService') as mock_validator, \
                     patch('app.routers.upload.settings') as mock_settings, \
                     patch('app.routers.upload.get_file_storage_service') as mock_storage:

                    mock_validator.return_value.validate_file.return_value = MagicMock(
                        is_valid=True, error=None
                    )
                    mock_settings.FILE_STORAGE_TYPE = "local"
                    mock_storage.return_value.save_file.return_value = ("file.pdf", "path/file.pdf")

                    pdf_content = b"%PDF-1.4\ntest\n%%EOF"

                    response = client.post(
                        "/api/upload/save-document",
                        files={"file": ("test.pdf", pdf_content, "application/pdf")},
                        data={
                            "document_type": "state_license",
                            "extracted_data": '{"state": "CA"}',
                            "confidence_score": "0.9"
                        },
                        cookies={"access_token": "valid_jwt_token"}
                    )

        assert response.status_code == 201, \
            f"Expected 201, got {response.status_code}: {response.text}"


# Run tests with pytest
if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
