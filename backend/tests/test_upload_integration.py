"""
Integration tests for Document Upload with S3 Storage and File Validation.

Tests for DOC-001: Upload endpoint integration with:
- S3 storage service
- File validation service
- Database persistence
- HIPAA compliance

Author: DocOps (Backend)
Module: tests
Session: 20251109-105829
Task: DOC-001 (Integration)
"""

import pytest
import json
import io
from datetime import datetime
from unittest.mock import Mock, patch, MagicMock
from fastapi import UploadFile
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.main import app
from app.core.database import get_db
from app.core.security import get_current_user_id
from app.models.document import Document, DocumentType, DocumentStatus
from app.models.user import User
from app.services.s3_storage import S3StorageService
from app.services.file_validation import FileValidationService


# Test client
client = TestClient(app)


@pytest.fixture
def mock_db_session():
    """Mock database session."""
    db = MagicMock(spec=Session)
    return db


@pytest.fixture
def mock_user():
    """Create mock user for authentication."""
    import uuid
    user = MagicMock(spec=User)
    user.id = uuid.UUID("12345678-1234-5678-1234-567812345678")
    user.email = "test@example.com"
    user.first_name = "Test"
    user.last_name = "User"
    user.full_name = "Test User"
    user.is_active = True
    user.role = "provider"
    return user


@pytest.fixture
def mock_auth():
    """Mock authentication to return test user ID."""
    import uuid
    test_user_id = uuid.UUID("12345678-1234-5678-1234-567812345678")

    def override_get_current_user_id():
        return str(test_user_id)

    app.dependency_overrides[get_current_user_id] = override_get_current_user_id
    yield
    app.dependency_overrides.clear()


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
def invalid_file():
    """Create invalid file (too large)."""
    # 15 MB file (exceeds 10 MB limit)
    large_content = b"x" * (15 * 1024 * 1024)
    return large_content


class TestUploadWithFileValidation:
    """Test upload endpoint with file validation."""

    @patch('app.routers.upload.FileValidationService')
    def test_upload_rejects_invalid_file_size(
        self,
        mock_validation_service,
        mock_auth,
        invalid_file
    ):
        """Test upload rejects file exceeding size limit."""
        # Mock validation to fail
        mock_validator = MagicMock()
        mock_validator.validate_file.return_value = MagicMock(
            is_valid=False,
            error="File exceeds maximum size limit. Size: 15.00MB, Limit: 10MB"
        )
        mock_validation_service.return_value = mock_validator

        # Attempt upload
        response = client.post(
            "/api/upload/save-document",
            files={"file": ("large.pdf", invalid_file, "application/pdf")},
            data={
                "document_type": "state_license",
                "extracted_data": json.dumps({"license_number": "12345"}),
                "confidence_score": 0.95
            }
        )

        assert response.status_code == 400
        assert "size limit" in response.json()["detail"].lower()

    @patch('app.routers.upload.FileValidationService')
    def test_upload_rejects_invalid_extension(
        self,
        mock_validation_service,
        mock_auth
    ):
        """Test upload rejects disallowed file extension."""
        # Mock validation to fail on extension
        mock_validator = MagicMock()
        mock_validator.validate_file.return_value = MagicMock(
            is_valid=False,
            error="File extension '.exe' is not allowed. Allowed extensions: .pdf, .jpg, .jpeg, .png"
        )
        mock_validation_service.return_value = mock_validator

        # Attempt upload with .exe file
        exe_content = b"MZ\x90\x00" + b"\x00" * 100
        response = client.post(
            "/api/upload/save-document",
            files={"file": ("malware.exe", exe_content, "application/octet-stream")},
            data={
                "document_type": "state_license",
                "extracted_data": json.dumps({}),
                "confidence_score": 0.5
            }
        )

        assert response.status_code == 400
        assert "not allowed" in response.json()["detail"].lower()

    @patch('app.routers.upload.FileValidationService')
    def test_upload_rejects_mime_type_mismatch(
        self,
        mock_validation_service,
        mock_auth
    ):
        """Test upload rejects file with MIME type mismatch."""
        # Mock validation to fail on MIME type
        mock_validator = MagicMock()
        mock_validator.validate_file.return_value = MagicMock(
            is_valid=False,
            error="File type not allowed. Detected: application/pdf, Expected: image/jpeg"
        )
        mock_validation_service.return_value = mock_validator

        # PDF content with .jpg extension
        pdf_content = b"%PDF-1.4\n" + b"content"
        response = client.post(
            "/api/upload/save-document",
            files={"file": ("fake.jpg", pdf_content, "image/jpeg")},
            data={
                "document_type": "state_license",
                "extracted_data": json.dumps({}),
                "confidence_score": 0.8
            }
        )

        assert response.status_code == 400


class TestUploadWithS3Storage:
    """Test upload endpoint with S3 storage integration."""

    @patch('app.routers.upload.get_s3_storage_service')
    @patch('app.routers.upload.FileValidationService')
    @patch('app.routers.upload.settings')
    @patch('app.routers.upload.get_db')
    def test_upload_uses_s3_when_configured(
        self,
        mock_get_db,
        mock_settings,
        mock_validation_service,
        mock_get_s3_storage,
        mock_auth,
        valid_pdf_file,
        mock_user,
        mock_db_session
    ):
        """Test upload uses S3 storage when FILE_STORAGE_TYPE=s3."""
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

        # Mock database
        mock_db_session.query.return_value.filter.return_value.first.return_value = mock_user
        mock_get_db.return_value = mock_db_session

        # Upload file
        response = client.post(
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
        mock_s3.upload_file.assert_called_once()
        call_args = mock_s3.upload_file.call_args

        assert call_args[1]["original_filename"] == "document.pdf"
        assert call_args[1]["user_id"] == "12345678-1234-5678-1234-567812345678"
        assert "metadata" in call_args[1]
        assert call_args[1]["metadata"]["data_classification"] == "phi"

    @patch('app.routers.upload.get_file_storage_service')
    @patch('app.routers.upload.FileValidationService')
    @patch('app.routers.upload.settings')
    @patch('app.routers.upload.get_db')
    def test_upload_uses_local_storage_when_configured(
        self,
        mock_get_db,
        mock_settings,
        mock_validation_service,
        mock_get_file_storage,
        mock_auth,
        valid_pdf_file,
        mock_user,
        mock_db_session
    ):
        """Test upload uses local storage when FILE_STORAGE_TYPE=local."""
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

        # Mock database
        mock_db_session.query.return_value.filter.return_value.first.return_value = mock_user
        mock_get_db.return_value = mock_db_session

        # Upload file
        response = client.post(
            "/api/upload/save-document",
            files={"file": ("document.pdf", valid_pdf_file, "application/pdf")},
            data={
                "document_type": "state_license",
                "extracted_data": json.dumps({"license_number": "CA123456"}),
                "confidence_score": 0.95
            }
        )

        # Verify local storage was called
        mock_local.save_file.assert_called_once()


class TestUploadDatabasePersistence:
    """Test upload endpoint database persistence."""

    @patch('app.routers.upload.get_s3_storage_service')
    @patch('app.routers.upload.FileValidationService')
    @patch('app.routers.upload.settings')
    @patch('app.routers.upload.get_db')
    def test_upload_saves_document_to_database(
        self,
        mock_get_db,
        mock_settings,
        mock_validation_service,
        mock_get_s3_storage,
        mock_auth,
        valid_pdf_file,
        mock_user,
        mock_db_session
    ):
        """Test upload saves document record to database."""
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

        # Mock database
        mock_db_session.query.return_value.filter.return_value.first.return_value = mock_user
        mock_get_db.return_value = mock_db_session

        # Upload file
        response = client.post(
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
        mock_db_session.add.assert_called_once()
        mock_db_session.commit.assert_called_once()

        # Verify document model was created with correct data
        added_document = mock_db_session.add.call_args[0][0]
        assert isinstance(added_document, Document)
        assert str(added_document.user_id) == "12345678-1234-5678-1234-567812345678"
        assert added_document.document_type == DocumentType.STATE_LICENSE
        assert added_document.document_status == DocumentStatus.APPROVED
        assert added_document.confidence_score == 0.95
        assert added_document.parsing_method == "rigid_schema"


class TestUploadHIPAACompliance:
    """Test HIPAA compliance features in upload flow."""

    @patch('app.routers.upload.get_s3_storage_service')
    @patch('app.routers.upload.FileValidationService')
    @patch('app.routers.upload.settings')
    @patch('app.routers.upload.get_db')
    def test_upload_tags_s3_files_with_phi_metadata(
        self,
        mock_get_db,
        mock_settings,
        mock_validation_service,
        mock_get_s3_storage,
        mock_auth,
        valid_pdf_file,
        mock_user,
        mock_db_session
    ):
        """Test upload tags S3 files with PHI data classification."""
        # Setup mocks
        mock_settings.FILE_STORAGE_TYPE = "s3"

        mock_validator = MagicMock()
        mock_validator.validate_file.return_value = MagicMock(is_valid=True)
        mock_validation_service.return_value = mock_validator

        mock_s3 = MagicMock()
        mock_s3.upload_file.return_value = ("file.pdf", "uploads/user/file.pdf")
        mock_get_s3_storage.return_value = mock_s3

        mock_db_session.query.return_value.filter.return_value.first.return_value = mock_user
        mock_get_db.return_value = mock_db_session

        # Upload file
        client.post(
            "/api/upload/save-document",
            files={"file": ("license.pdf", valid_pdf_file, "application/pdf")},
            data={
                "document_type": "state_license",
                "extracted_data": json.dumps({}),
                "confidence_score": 0.9
            }
        )

        # Verify S3 metadata includes PHI classification
        call_args = mock_s3.upload_file.call_args
        assert "metadata" in call_args[1]
        assert call_args[1]["metadata"]["data_classification"] == "phi"

    @patch('app.routers.upload.FileValidationService')
    def test_upload_logs_audit_trail(
        self,
        mock_validation_service,
        mock_auth,
        valid_pdf_file,
        caplog
    ):
        """Test upload creates audit log entries."""
        import logging
        caplog.set_level(logging.INFO)

        mock_validator = MagicMock()
        mock_validator.validate_file.return_value = MagicMock(is_valid=True)
        mock_validation_service.return_value = mock_validator

        # Upload file (may fail on DB, but should log attempt)
        try:
            client.post(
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


class TestUploadErrorHandling:
    """Test error handling in upload flow."""

    @patch('app.routers.upload.FileValidationService')
    def test_upload_handles_validation_errors_gracefully(
        self,
        mock_validation_service,
        mock_auth,
        valid_pdf_file
    ):
        """Test upload handles validation service errors."""
        # Mock validation to raise exception
        mock_validator = MagicMock()
        mock_validator.validate_file.side_effect = Exception("Validation service error")
        mock_validation_service.return_value = mock_validator

        response = client.post(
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
        mock_auth,
        valid_pdf_file
    ):
        """Test upload handles S3 upload errors."""
        mock_settings.FILE_STORAGE_TYPE = "s3"

        mock_validator = MagicMock()
        mock_validator.validate_file.return_value = MagicMock(is_valid=True)
        mock_validation_service.return_value = mock_validator

        # Mock S3 to raise exception
        mock_s3 = MagicMock()
        mock_s3.upload_file.side_effect = Exception("S3 connection error")
        mock_get_s3_storage.return_value = mock_s3

        response = client.post(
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


class TestUploadEndToEnd:
    """End-to-end integration tests."""

    @patch('app.routers.upload.get_s3_storage_service')
    @patch('app.routers.upload.settings')
    @patch('app.routers.upload.get_db')
    def test_complete_upload_flow_with_s3(
        self,
        mock_get_db,
        mock_settings,
        mock_get_s3_storage,
        mock_auth,
        valid_pdf_file,
        mock_user,
        mock_db_session
    ):
        """Test complete upload flow: validation -> S3 -> database."""
        # Setup
        mock_settings.FILE_STORAGE_TYPE = "s3"

        mock_s3 = MagicMock()
        mock_s3.upload_file.return_value = (
            "20251109_abc_license.pdf",
            "uploads/user-test-123/2025/11/20251109_abc_license.pdf"
        )
        mock_get_s3_storage.return_value = mock_s3

        mock_db_session.query.return_value.filter.return_value.first.return_value = mock_user
        mock_get_db.return_value = mock_db_session

        # Execute upload
        response = client.post(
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

        # 3. Database save called
        assert mock_db_session.add.called
        assert mock_db_session.commit.called
