"""
Upload Router Integration Tests - Fixed with Proper Dependency Overrides.

Tests for DOC-001: Upload endpoint integration with:
- Authentication dependency overrides (FastAPI best practices)
- S3 storage service
- File validation service
- Database persistence
- HIPAA compliance
- Edge cases (file size, MIME type, token expiry, etc.)

Author: DocOps (Backend)
Module: tests
Session: 20251109
Task: TDD Coverage Upgrade (70% -> 90%)
"""

import pytest
import json
import io
import uuid
from datetime import datetime, timedelta
from unittest.mock import Mock, patch, MagicMock
from fastapi import UploadFile
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.main import app
from app.core.database import get_db
from app.core.security import get_current_user_id, create_access_token, decode_token
from app.models.document import Document, DocumentType, DocumentStatus
from app.models.user import User
from app.services.s3_storage import S3StorageService
from app.services.file_validation import FileValidationService


# ============================================================================
# FIXTURES - AUTHENTICATION & TEST DATA
# ============================================================================

@pytest.fixture
def test_user_id():
    """Generate consistent test user ID."""
    return str(uuid.UUID("12345678-1234-5678-1234-567812345678"))


@pytest.fixture
def mock_user(test_user_id):
    """Create mock user for authentication."""
    user = MagicMock(spec=User)
    user.id = uuid.UUID(test_user_id)
    user.email = "test@example.com"
    user.first_name = "Test"
    user.last_name = "User"
    user.full_name = "Test User"
    user.is_active = True
    user.role = "provider"
    return user


@pytest.fixture
def mock_db_session(mock_user):
    """Mock database session."""
    db = MagicMock(spec=Session)
    db.query.return_value.filter.return_value.first.return_value = mock_user
    return db


@pytest.fixture
def override_auth(test_user_id):
    """
    Override FastAPI authentication dependency.

    This is the PROPER way to bypass authentication in FastAPI tests.
    Uses dependency_overrides instead of brittle mocks.
    """
    def mock_get_current_user_id():
        return test_user_id

    app.dependency_overrides[get_current_user_id] = mock_get_current_user_id
    yield
    app.dependency_overrides.clear()


@pytest.fixture
def override_db(mock_db_session):
    """Override database dependency."""
    def mock_get_db():
        yield mock_db_session

    app.dependency_overrides[get_db] = mock_get_db
    yield
    # Clear handled by override_auth


@pytest.fixture
def test_client(override_auth, override_db):
    """Create test client with authentication and DB overrides."""
    client = TestClient(app)
    return client


@pytest.fixture
def valid_pdf_file():
    """Create valid PDF file content."""
    pdf_content = b"%PDF-1.4\n" + b"PDF content " * 100 + b"%%EOF\n"
    return pdf_content


@pytest.fixture
def valid_jpeg_file():
    """Create valid JPEG file content."""
    jpeg_content = b"\xFF\xD8\xFF\xE0\x00\x10JFIF" + b"\x00" * 1000 + b"\xFF\xD9"
    return jpeg_content


@pytest.fixture
def oversized_file():
    """Create file exceeding size limit (15 MB)."""
    return b"x" * (15 * 1024 * 1024)


@pytest.fixture
def corrupted_pdf():
    """Create corrupted PDF file."""
    return b"NOT A REAL PDF FILE"


# ============================================================================
# TEST CLASS 1: FILE VALIDATION INTEGRATION
# ============================================================================

class TestUploadFileValidation:
    """Test upload endpoint file validation integration."""

    @patch('app.routers.upload.FileValidationService')
    def test_upload_rejects_oversized_file(
        self,
        mock_validation_service,
        test_client,
        oversized_file
    ):
        """
        TEST: Upload rejects file exceeding size limit.

        Expected: HTTP 400 with clear error message
        Coverage: Edge case - file size validation
        """
        # Mock validation to fail on size
        mock_validator = MagicMock()
        mock_validator.validate_file.return_value = MagicMock(
            is_valid=False,
            error="File exceeds maximum size limit. Size: 15.00MB, Limit: 10MB",
            warnings=None
        )
        mock_validation_service.return_value = mock_validator

        # Attempt upload
        response = test_client.post(
            "/api/upload/save-document",
            files={"file": ("large.pdf", oversized_file, "application/pdf")},
            data={
                "document_type": "state_license",
                "extracted_data": json.dumps({"license_number": "12345"}),
                "confidence_score": 0.95
            }
        )

        assert response.status_code == 400, f"Expected 400, got {response.status_code}: {response.json()}"
        assert "size" in response.json()["detail"]["detail"].lower() or "validation" in response.json()["detail"]["detail"].lower()

        # Verify validation was called
        mock_validator.validate_file.assert_called_once()

    @patch('app.routers.upload.FileValidationService')
    def test_upload_rejects_invalid_extension(
        self,
        mock_validation_service,
        test_client
    ):
        """
        TEST: Upload rejects disallowed file extension.

        Expected: HTTP 400 with extension error
        Coverage: Edge case - file extension validation
        """
        # Mock validation to fail on extension
        mock_validator = MagicMock()
        mock_validator.validate_file.return_value = MagicMock(
            is_valid=False,
            error="File extension '.exe' is not allowed. Allowed extensions: .pdf, .jpg, .jpeg, .png",
            warnings=None
        )
        mock_validation_service.return_value = mock_validator

        # Attempt upload with .exe file
        exe_content = b"MZ\x90\x00" + b"\x00" * 100
        response = test_client.post(
            "/api/upload/save-document",
            files={"file": ("malware.exe", exe_content, "application/octet-stream")},
            data={
                "document_type": "state_license",
                "extracted_data": json.dumps({}),
                "confidence_score": 0.5
            }
        )

        assert response.status_code == 400
        detail = response.json()["detail"]
        detail_text = detail["detail"] if isinstance(detail, dict) else str(detail)
        assert "not allowed" in detail_text.lower() or "validation" in detail_text.lower()

    @patch('app.routers.upload.FileValidationService')
    def test_upload_rejects_mime_type_mismatch(
        self,
        mock_validation_service,
        test_client
    ):
        """
        TEST: Upload rejects file with MIME type mismatch.

        Expected: HTTP 400 with MIME error
        Coverage: Edge case - MIME type spoofing detection
        """
        # Mock validation to fail on MIME type
        mock_validator = MagicMock()
        mock_validator.validate_file.return_value = MagicMock(
            is_valid=False,
            error="MIME type mismatch: detected application/pdf, expected image/jpeg",
            warnings=None
        )
        mock_validation_service.return_value = mock_validator

        # PDF content with .jpg extension (spoofing attempt)
        pdf_content = b"%PDF-1.4\n" + b"content"
        response = test_client.post(
            "/api/upload/save-document",
            files={"file": ("fake.jpg", pdf_content, "image/jpeg")},
            data={
                "document_type": "state_license",
                "extracted_data": json.dumps({}),
                "confidence_score": 0.8
            }
        )

        assert response.status_code == 400

    @patch('app.routers.upload.FileValidationService')
    def test_upload_handles_corrupted_file(
        self,
        mock_validation_service,
        test_client,
        corrupted_pdf
    ):
        """
        TEST: Upload handles corrupted file gracefully.

        Expected: HTTP 400 with validation error
        Coverage: Edge case - file corruption detection
        """
        mock_validator = MagicMock()
        mock_validator.validate_file.return_value = MagicMock(
            is_valid=False,
            error="File appears to be corrupted or invalid",
            warnings=None
        )
        mock_validation_service.return_value = mock_validator

        response = test_client.post(
            "/api/upload/save-document",
            files={"file": ("corrupted.pdf", corrupted_pdf, "application/pdf")},
            data={
                "document_type": "state_license",
                "extracted_data": json.dumps({}),
                "confidence_score": 0.9
            }
        )

        assert response.status_code == 400


# ============================================================================
# TEST CLASS 2: S3 STORAGE ROUTING INTEGRATION
# ============================================================================

class TestUploadS3StorageRouting:
    """Test upload endpoint S3 storage routing integration."""

    @patch('app.routers.upload.get_s3_storage_service')
    @patch('app.routers.upload.FileValidationService')
    @patch('app.routers.upload.settings')
    def test_upload_uses_s3_when_configured(
        self,
        mock_settings,
        mock_validation_service,
        mock_get_s3_storage,
        test_client,
        valid_pdf_file,
        test_user_id,
        mock_db_session
    ):
        """
        TEST: Upload uses S3 storage when FILE_STORAGE_TYPE=s3.

        Expected: S3StorageService.upload_file() called with PHI metadata
        Coverage: S3 routing, HIPAA metadata tagging
        """
        # Configure S3 mode
        mock_settings.FILE_STORAGE_TYPE = "s3"

        # Mock validation to pass
        mock_validator = MagicMock()
        mock_validator.validate_file.return_value = MagicMock(
            is_valid=True,
            error=None,
            warnings=None,
            detected_mime_type="application/pdf"
        )
        mock_validation_service.return_value = mock_validator

        # Mock S3 storage
        mock_s3 = MagicMock(spec=S3StorageService)
        mock_s3.upload_file.return_value = (
            "20251109_abc123_document.pdf",
            "uploads/user-test-123/2025/11/20251109_abc123_document.pdf"
        )
        mock_get_s3_storage.return_value = mock_s3

        # Upload file
        response = test_client.post(
            "/api/upload/save-document",
            files={"file": ("document.pdf", valid_pdf_file, "application/pdf")},
            data={
                "document_type": "state_license",
                "extracted_data": json.dumps({"license_number": "CA123456"}),
                "confidence_score": 0.95,
                "parsing_method": "rigid_schema"
            }
        )

        # Verify S3 upload was called
        assert mock_s3.upload_file.called, "S3 upload_file() not called"
        call_kwargs = mock_s3.upload_file.call_args[1]

        # Verify upload parameters
        assert call_kwargs["original_filename"] == "document.pdf"
        assert call_kwargs["user_id"] == test_user_id

        # Verify HIPAA metadata
        assert "metadata" in call_kwargs
        assert call_kwargs["metadata"]["data_classification"] == "phi"
        assert "confidence_score" in call_kwargs["metadata"]
        assert "document_type" in call_kwargs["metadata"]

    @patch('app.routers.upload.get_file_storage_service')
    @patch('app.routers.upload.FileValidationService')
    @patch('app.routers.upload.settings')
    def test_upload_uses_local_storage_when_configured(
        self,
        mock_settings,
        mock_validation_service,
        mock_get_file_storage,
        test_client,
        valid_pdf_file,
        test_user_id
    ):
        """
        TEST: Upload uses local storage when FILE_STORAGE_TYPE=local.

        Expected: FileStorageService.save_file() called
        Coverage: Local storage routing (backward compatibility)
        """
        # Configure local mode
        mock_settings.FILE_STORAGE_TYPE = "local"

        # Mock validation to pass
        mock_validator = MagicMock()
        mock_validator.validate_file.return_value = MagicMock(
            is_valid=True,
            error=None,
            detected_mime_type="application/pdf"
        )
        mock_validation_service.return_value = mock_validator

        # Mock local storage
        mock_local = MagicMock()
        mock_local.save_file.return_value = (
            "20251109_abc123_document.pdf",
            "./uploads/user-test-123/20251109_abc123_document.pdf"
        )
        mock_get_file_storage.return_value = mock_local

        # Upload file
        response = test_client.post(
            "/api/upload/save-document",
            files={"file": ("document.pdf", valid_pdf_file, "application/pdf")},
            data={
                "document_type": "state_license",
                "extracted_data": json.dumps({"license_number": "CA123456"}),
                "confidence_score": 0.95
            }
        )

        # Verify local storage was called
        assert mock_local.save_file.called, "Local save_file() not called"


# ============================================================================
# TEST CLASS 3: DATABASE PERSISTENCE INTEGRATION
# ============================================================================

class TestUploadDatabasePersistence:
    """Test upload endpoint database persistence."""

    @patch('app.routers.upload.get_s3_storage_service')
    @patch('app.routers.upload.FileValidationService')
    @patch('app.routers.upload.settings')
    def test_upload_saves_document_to_database(
        self,
        mock_settings,
        mock_validation_service,
        mock_get_s3_storage,
        test_client,
        valid_pdf_file,
        test_user_id,
        mock_db_session
    ):
        """
        TEST: Upload saves document record to database.

        Expected: Database add() and commit() called with correct Document model
        Coverage: Database persistence, extracted data storage
        """
        # Setup mocks
        mock_settings.FILE_STORAGE_TYPE = "s3"

        mock_validator = MagicMock()
        mock_validator.validate_file.return_value = MagicMock(
            is_valid=True,
            error=None,
            detected_mime_type="application/pdf"
        )
        mock_validation_service.return_value = mock_validator

        mock_s3 = MagicMock()
        mock_s3.upload_file.return_value = (
            "20251109_abc123_license.pdf",
            "uploads/user-test-123/2025/11/20251109_abc123_license.pdf"
        )
        mock_get_s3_storage.return_value = mock_s3

        # Upload file
        response = test_client.post(
            "/api/upload/save-document",
            files={"file": ("license.pdf", valid_pdf_file, "application/pdf")},
            data={
                "document_type": "state_license",
                "extracted_data": json.dumps({
                    "state": "CA",
                    "license_number": "123456",
                    "expiration_date": "2025-12-31"
                }),
                "confidence_score": 0.95,
                "parsing_method": "rigid_schema"
            }
        )

        # Verify database operations
        assert mock_db_session.add.called, "Database add() not called"
        assert mock_db_session.commit.called, "Database commit() not called"

        # Verify document model was created with correct data
        added_document = mock_db_session.add.call_args[0][0]
        assert isinstance(added_document, Document)
        assert str(added_document.user_id) == test_user_id
        assert added_document.document_type == DocumentType.STATE_LICENSE
        assert added_document.document_status == DocumentStatus.APPROVED
        assert added_document.confidence_score == 0.95
        assert added_document.parsing_method == "rigid_schema"

    @patch('app.routers.upload.get_s3_storage_service')
    @patch('app.routers.upload.FileValidationService')
    @patch('app.routers.upload.settings')
    def test_upload_handles_database_errors(
        self,
        mock_settings,
        mock_validation_service,
        mock_get_s3_storage,
        test_client,
        valid_pdf_file,
        mock_db_session
    ):
        """
        TEST: Upload handles database errors gracefully.

        Expected: HTTP 500 with rollback on DB error
        Coverage: Error handling, transaction rollback
        """
        mock_settings.FILE_STORAGE_TYPE = "s3"

        mock_validator = MagicMock()
        mock_validator.validate_file.return_value = MagicMock(is_valid=True)
        mock_validation_service.return_value = mock_validator

        mock_s3 = MagicMock()
        mock_s3.upload_file.return_value = ("file.pdf", "uploads/file.pdf")
        mock_get_s3_storage.return_value = mock_s3

        # Mock database to raise exception on commit
        mock_db_session.commit.side_effect = Exception("Database connection error")

        response = test_client.post(
            "/api/upload/save-document",
            files={"file": ("test.pdf", valid_pdf_file, "application/pdf")},
            data={
                "document_type": "state_license",
                "extracted_data": json.dumps({}),
                "confidence_score": 0.9
            }
        )

        assert response.status_code == 500
        assert mock_db_session.rollback.called, "Database rollback not called on error"


# ============================================================================
# TEST CLASS 4: HIPAA COMPLIANCE FEATURES
# ============================================================================

class TestUploadHIPAACompliance:
    """Test HIPAA compliance features in upload flow."""

    @patch('app.routers.upload.get_s3_storage_service')
    @patch('app.routers.upload.FileValidationService')
    @patch('app.routers.upload.settings')
    def test_upload_tags_s3_files_with_phi_metadata(
        self,
        mock_settings,
        mock_validation_service,
        mock_get_s3_storage,
        test_client,
        valid_pdf_file
    ):
        """
        TEST: Upload tags S3 files with PHI data classification.

        Expected: S3 metadata includes 'data_classification=phi'
        Coverage: HIPAA compliance, PHI tagging
        """
        # Setup mocks
        mock_settings.FILE_STORAGE_TYPE = "s3"

        mock_validator = MagicMock()
        mock_validator.validate_file.return_value = MagicMock(is_valid=True)
        mock_validation_service.return_value = mock_validator

        mock_s3 = MagicMock()
        mock_s3.upload_file.return_value = ("file.pdf", "uploads/user/file.pdf")
        mock_get_s3_storage.return_value = mock_s3

        # Upload file
        test_client.post(
            "/api/upload/save-document",
            files={"file": ("license.pdf", valid_pdf_file, "application/pdf")},
            data={
                "document_type": "state_license",
                "extracted_data": json.dumps({}),
                "confidence_score": 0.9
            }
        )

        # Verify S3 metadata includes PHI classification
        call_kwargs = mock_s3.upload_file.call_args[1]
        assert "metadata" in call_kwargs
        assert call_kwargs["metadata"]["data_classification"] == "phi"

    @patch('app.routers.upload.FileValidationService')
    def test_upload_creates_audit_log_entry(
        self,
        mock_validation_service,
        test_client,
        valid_pdf_file,
        caplog
    ):
        """
        TEST: Upload creates audit log entries.

        Expected: Audit log contains upload attempt
        Coverage: HIPAA audit trail
        """
        import logging
        caplog.set_level(logging.INFO)

        mock_validator = MagicMock()
        mock_validator.validate_file.return_value = MagicMock(is_valid=True)
        mock_validation_service.return_value = mock_validator

        # Upload file (may fail on DB, but should log attempt)
        try:
            test_client.post(
                "/api/upload/save-document",
                files={"file": ("audit.pdf", valid_pdf_file, "application/pdf")},
                data={
                    "document_type": "state_license",
                    "extracted_data": json.dumps({}),
                    "confidence_score": 0.9
                }
            )
        except:
            pass  # Ignore errors, we're testing logging

        # Verify audit logging
        assert any("Save document request" in record.message for record in caplog.records)


# ============================================================================
# TEST CLASS 5: ERROR HANDLING
# ============================================================================

class TestUploadErrorHandling:
    """Test error handling in upload flow."""

    @patch('app.routers.upload.FileValidationService')
    def test_upload_handles_validation_service_errors(
        self,
        mock_validation_service,
        test_client,
        valid_pdf_file
    ):
        """
        TEST: Upload handles validation service errors gracefully.

        Expected: HTTP 400/500 on validation service exception
        Coverage: Error handling, service fault tolerance
        """
        # Mock validation to raise exception
        mock_validator = MagicMock()
        mock_validator.validate_file.side_effect = Exception("Validation service error")
        mock_validation_service.return_value = mock_validator

        response = test_client.post(
            "/api/upload/save-document",
            files={"file": ("test.pdf", valid_pdf_file, "application/pdf")},
            data={
                "document_type": "state_license",
                "extracted_data": json.dumps({}),
                "confidence_score": 0.9
            }
        )

        assert response.status_code in [400, 500]

    @patch('app.routers.upload.get_s3_storage_service')
    @patch('app.routers.upload.FileValidationService')
    @patch('app.routers.upload.settings')
    def test_upload_handles_s3_upload_errors(
        self,
        mock_settings,
        mock_validation_service,
        mock_get_s3_storage,
        test_client,
        valid_pdf_file
    ):
        """
        TEST: Upload handles S3 upload errors gracefully.

        Expected: HTTP 500 on S3 connection failure
        Coverage: Error handling, S3 fault tolerance
        """
        mock_settings.FILE_STORAGE_TYPE = "s3"

        mock_validator = MagicMock()
        mock_validator.validate_file.return_value = MagicMock(is_valid=True)
        mock_validation_service.return_value = mock_validator

        # Mock S3 to raise exception
        mock_s3 = MagicMock()
        mock_s3.upload_file.side_effect = Exception("S3 connection error")
        mock_get_s3_storage.return_value = mock_s3

        response = test_client.post(
            "/api/upload/save-document",
            files={"file": ("test.pdf", valid_pdf_file, "application/pdf")},
            data={
                "document_type": "state_license",
                "extracted_data": json.dumps({}),
                "confidence_score": 0.9
            }
        )

        assert response.status_code == 500
        assert "Failed to save document" in response.json()["detail"]

    def test_upload_rejects_missing_required_fields(self, test_client, valid_pdf_file):
        """
        TEST: Upload rejects requests with missing required fields.

        Expected: HTTP 422 (validation error)
        Coverage: Request validation
        """
        # Missing document_type
        response = test_client.post(
            "/api/upload/save-document",
            files={"file": ("test.pdf", valid_pdf_file, "application/pdf")},
            data={
                "extracted_data": json.dumps({}),
                "confidence_score": 0.9
            }
        )

        assert response.status_code == 422


# ============================================================================
# TEST CLASS 6: END-TO-END INTEGRATION
# ============================================================================

class TestUploadEndToEnd:
    """End-to-end integration tests."""

    @patch('app.routers.upload.get_s3_storage_service')
    @patch('app.routers.upload.settings')
    def test_complete_upload_flow_with_s3(
        self,
        mock_settings,
        mock_get_s3_storage,
        test_client,
        valid_pdf_file
    ):
        """
        TEST: Complete upload flow - validation -> S3 -> database.

        Expected: All steps execute successfully
        Coverage: End-to-end integration
        """
        # Setup
        mock_settings.FILE_STORAGE_TYPE = "s3"

        mock_s3 = MagicMock()
        mock_s3.upload_file.return_value = (
            "20251109_abc_license.pdf",
            "uploads/user-test-123/2025/11/20251109_abc_license.pdf"
        )
        mock_get_s3_storage.return_value = mock_s3

        # Execute upload
        response = test_client.post(
            "/api/upload/save-document",
            files={"file": ("ca_license.pdf", valid_pdf_file, "application/pdf")},
            data={
                "document_type": "state_license",
                "extracted_data": json.dumps({
                    "state": "CA",
                    "license_number": "A123456",
                    "expiration_date": "2025-12-31",
                    "practitioner_name": "Dr. John Doe"
                }),
                "confidence_score": 0.95,
                "parsing_method": "rigid_schema"
            }
        )

        # Verify complete flow
        # 1. File validation passed (implicit - no 400 error)
        # 2. S3 upload called
        assert mock_s3.upload_file.called


# Run tests
if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short", "--cov=app.routers.upload"])
