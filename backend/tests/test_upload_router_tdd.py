"""
Upload Router Integration Tests (TDD - Fixed).

This file properly tests the upload router integration with:
- File validation
- S3 storage routing
- Database persistence

Tests bypass authentication to focus on business logic.

Author: DocOps (Backend)
Session: 20251109-105829
Task: DOC-001 (TDD - Completed)
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
import uuid
from io import BytesIO


class TestUploadValidationIntegration:
    """Test that upload router properly integrates with file validation."""

    @patch('app.routers.upload.get_db')
    @patch('app.routers.upload.get_current_user_id')
    @patch('app.routers.upload.FileValidationService')
    def test_upload_validates_file_before_saving(
        self,
        mock_validator_class,
        mock_get_user_id,
        mock_get_db
    ):
        """
        TEST 1 (TDD): Upload must validate files before attempting to save.

        Expected: FileValidationService.validate_file() is called
        """
        from fastapi.testclient import TestClient
        from app.main import app
        from app.models.user import User

        # Arrange - Mock auth
        test_user_id = str(uuid.uuid4())
        mock_get_user_id.return_value = test_user_id

        # Mock user in DB
        mock_user = MagicMock(spec=User)
        mock_user.id = uuid.UUID(test_user_id)
        mock_user.full_name = "Test User"

        mock_db = MagicMock()
        mock_db.query.return_value.filter.return_value.first.return_value = mock_user
        mock_get_db.return_value = mock_db

        # Mock validation to pass
        mock_validator = MagicMock()
        mock_validator.validate_file.return_value = MagicMock(
            is_valid=True,
            error=None,
            warnings=None,
            detected_mime_type="application/pdf"
        )
        mock_validator_class.return_value = mock_validator

        client = TestClient(app)
        pdf_content = b"%PDF-1.4\n" + b"content"

        # Act
        with patch('app.routers.upload.settings') as mock_settings, \
             patch('app.routers.upload.get_file_storage_service') as mock_storage:

            mock_settings.FILE_STORAGE_TYPE = "local"
            mock_storage.return_value.save_file.return_value = ("file.pdf", "path/file.pdf")

            try:
                response = client.post(
                    "/api/upload/save-document",
                    files={"file": ("test.pdf", pdf_content, "application/pdf")},
                    data={
                        "document_type": "state_license",
                        "extracted_data": "{}",
                        "confidence_score": "0.9"
                    }
                )
            except Exception:
                pass  # Ignore any errors

        # Assert - Validation MUST have been called
        assert mock_validator_class.called, "FileValidationService not instantiated"
        assert mock_validator.validate_file.called, "validate_file() not called"

        call_kwargs = mock_validator.validate_file.call_args[1]
        assert call_kwargs["filename"] == "test.pdf"
        assert call_kwargs["user_id"] == test_user_id

    @patch('app.routers.upload.get_db')
    @patch('app.routers.upload.get_current_user_id')
    @patch('app.routers.upload.FileValidationService')
    def test_upload_rejects_files_that_fail_validation(
        self,
        mock_validator_class,
        mock_get_user_id,
        mock_get_db
    ):
        """
        TEST 2 (TDD): Upload must return 400 if validation fails.

        Expected: HTTP 400 with validation error details
        """
        from fastapi.testclient import TestClient
        from app.main import app
        from app.models.user import User

        # Arrange - Mock auth
        test_user_id = str(uuid.uuid4())
        mock_get_user_id.return_value = test_user_id

        mock_user = MagicMock(spec=User)
        mock_user.id = uuid.UUID(test_user_id)
        mock_user.full_name = "Test User"

        mock_db = MagicMock()
        mock_db.query.return_value.filter.return_value.first.return_value = mock_user
        mock_get_db.return_value = mock_db

        # Mock validation to FAIL
        mock_validator = MagicMock()
        mock_validator.validate_file.return_value = MagicMock(
            is_valid=False,
            error="File exceeds maximum size limit. Size: 15.00MB, Limit: 10MB",
            warnings=None
        )
        mock_validator_class.return_value = mock_validator

        client = TestClient(app)
        large_file = b"x" * 1000

        # Act
        response = client.post(
            "/api/upload/save-document",
            files={"file": ("huge.pdf", large_file, "application/pdf")},
            data={
                "document_type": "state_license",
                "extracted_data": "{}",
                "confidence_score": "0.9"
            }
        )

        # Assert
        assert response.status_code == 400, f"Expected 400, got {response.status_code}"

        data = response.json()
        assert "detail" in data
        # Validation error should be in response
        detail_lower = str(data["detail"]).lower()
        assert "size" in detail_lower or "validation" in detail_lower


class TestUploadS3RoutingIntegration:
    """Test that upload router routes to correct storage based on config."""

    @patch('app.routers.upload.get_db')
    @patch('app.routers.upload.get_current_user_id')
    @patch('app.routers.upload.FileValidationService')
    @patch('app.routers.upload.get_s3_storage_service')
    @patch('app.routers.upload.settings')
    def test_upload_uses_s3_storage_when_configured(
        self,
        mock_settings,
        mock_get_s3,
        mock_validator_class,
        mock_get_user_id,
        mock_get_db
    ):
        """
        TEST 3 (TDD): Upload must use S3 when FILE_STORAGE_TYPE='s3'.

        Expected: S3StorageService.upload_file() is called with PHI metadata
        """
        from fastapi.testclient import TestClient
        from app.main import app
        from app.models.user import User

        # Arrange
        mock_settings.FILE_STORAGE_TYPE = "s3"

        test_user_id = str(uuid.uuid4())
        mock_get_user_id.return_value = test_user_id

        mock_user = MagicMock(spec=User)
        mock_user.id = uuid.UUID(test_user_id)
        mock_user.full_name = "Test User"

        mock_db = MagicMock()
        mock_db.query.return_value.filter.return_value.first.return_value = mock_user
        mock_get_db.return_value = mock_db

        # Mock validation to pass
        mock_validator = MagicMock()
        mock_validator.validate_file.return_value = MagicMock(
            is_valid=True,
            error=None
        )
        mock_validator_class.return_value = mock_validator

        # Mock S3 storage
        mock_s3 = MagicMock()
        mock_s3.upload_file.return_value = ("file.pdf", "uploads/user/file.pdf")
        mock_get_s3.return_value = mock_s3

        client = TestClient(app)
        pdf_content = b"%PDF-1.4\n" + b"content"

        # Act
        try:
            response = client.post(
                "/api/upload/save-document",
                files={"file": ("doc.pdf", pdf_content, "application/pdf")},
                data={
                    "document_type": "state_license",
                    "extracted_data": "{}",
                    "confidence_score": "0.95"
                }
            )
        except Exception:
            pass  # Ignore DB commit errors

        # Assert - S3 upload MUST have been called
        assert mock_s3.upload_file.called, "S3 upload_file() not called when FILE_STORAGE_TYPE='s3'"

        call_kwargs = mock_s3.upload_file.call_args[1]
        assert call_kwargs["original_filename"] == "doc.pdf"
        assert call_kwargs["user_id"] == test_user_id

        # Verify HIPAA metadata
        assert "metadata" in call_kwargs
        assert call_kwargs["metadata"]["data_classification"] == "phi"

    @patch('app.routers.upload.get_db')
    @patch('app.routers.upload.get_current_user_id')
    @patch('app.routers.upload.FileValidationService')
    @patch('app.routers.upload.get_file_storage_service')
    @patch('app.routers.upload.settings')
    def test_upload_uses_local_storage_when_configured(
        self,
        mock_settings,
        mock_get_file_storage,
        mock_validator_class,
        mock_get_user_id,
        mock_get_db
    ):
        """
        TEST 4 (TDD): Upload must use local storage when FILE_STORAGE_TYPE='local'.

        Expected: FileStorageService.save_file() is called
        """
        from fastapi.testclient import TestClient
        from app.main import app
        from app.models.user import User

        # Arrange
        mock_settings.FILE_STORAGE_TYPE = "local"

        test_user_id = str(uuid.uuid4())
        mock_get_user_id.return_value = test_user_id

        mock_user = MagicMock(spec=User)
        mock_user.id = uuid.UUID(test_user_id)
        mock_user.full_name = "Test User"

        mock_db = MagicMock()
        mock_db.query.return_value.filter.return_value.first.return_value = mock_user
        mock_get_db.return_value = mock_db

        # Mock validation
        mock_validator = MagicMock()
        mock_validator.validate_file.return_value = MagicMock(is_valid=True, error=None)
        mock_validator_class.return_value = mock_validator

        # Mock local storage
        mock_storage = MagicMock()
        mock_storage.save_file.return_value = ("file.pdf", "2025/11/file.pdf")
        mock_get_file_storage.return_value = mock_storage

        client = TestClient(app)
        pdf_content = b"%PDF-1.4\n" + b"content"

        # Act
        try:
            response = client.post(
                "/api/upload/save-document",
                files={"file": ("doc.pdf", pdf_content, "application/pdf")},
                data={
                    "document_type": "state_license",
                    "extracted_data": "{}",
                    "confidence_score": "0.95"
                }
            )
        except Exception:
            pass

        # Assert - Local storage MUST have been called
        assert mock_storage.save_file.called, \
            "Local save_file() not called when FILE_STORAGE_TYPE='local'"

        call_kwargs = mock_storage.save_file.call_args[1]
        assert call_kwargs["original_filename"] == "doc.pdf"
        assert call_kwargs["user_id"] == test_user_id


# Run tests
if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
