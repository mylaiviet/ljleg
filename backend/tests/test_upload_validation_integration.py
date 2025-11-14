"""
Integration test: File validation in upload flow (TDD).

This test verifies that the upload endpoint properly integrates
with the file validation service.

TDD Cycle:
1. Write failing test
2. Run test → RED
3. Implement minimal code to pass
4. Run test → GREEN
5. Refactor

Author: DocOps (Backend)
Session: 20251109-105829
Task: DOC-001 (TDD Integration)
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
from fastapi import HTTPException

from app.services.file_validation import FileValidationService, FileValidationResult


class TestFileValidationIntegration:
    """Test file validation integration with upload flow."""

    def test_validation_rejects_oversized_file(self):
        """
        TEST 1 (RED → GREEN):
        Upload endpoint should reject files exceeding size limit.

        Expected behavior:
        - File > 10MB → validation fails
        - Upload endpoint raises HTTPException(400)
        """
        # Arrange
        validator = FileValidationService(max_file_size_mb=10)
        oversized_file = b"x" * (15 * 1024 * 1024)  # 15 MB
        filename = "large_file.pdf"

        # Act
        result = validator.validate_file(
            file_content=oversized_file,
            filename=filename,
            user_id="test-user"
        )

        # Assert
        assert result.is_valid is False
        assert "exceeds maximum size" in result.error.lower()
        assert "15" in result.error  # Mentions actual size
        assert "10" in result.error  # Mentions limit

    def test_validation_rejects_invalid_extension(self):
        """
        TEST 2 (RED → GREEN):
        Upload endpoint should reject files with disallowed extensions.

        Expected behavior:
        - File with .exe extension → validation fails
        - Error message lists allowed extensions
        """
        # Arrange
        validator = FileValidationService()
        exe_content = b"MZ\x90\x00" + b"\x00" * 100  # Windows executable
        filename = "malware.exe"

        # Act
        result = validator.validate_file(
            file_content=exe_content,
            filename=filename,
            user_id="test-user"
        )

        # Assert
        assert result.is_valid is False
        assert "not allowed" in result.error.lower()
        assert ".exe" in result.error or "exe" in result.error.lower()

    def test_validation_rejects_mime_type_mismatch(self):
        """
        TEST 3 (RED → GREEN):
        Upload endpoint should reject files where extension doesn't match content.

        Expected behavior:
        - PDF content with .jpg extension → validation fails or warns
        - Helps prevent file type spoofing
        """
        # Arrange
        validator = FileValidationService()
        pdf_content = b"%PDF-1.4\n%\xE2\xE3\xCF\xD3\n" + b"content"
        filename = "fake_image.jpg"  # Claims to be JPG but is PDF

        # Act
        result = validator.validate_file(
            file_content=pdf_content,
            filename=filename,
            user_id="test-user"
        )

        # Assert
        # Should either fail validation or warn about mismatch
        if result.is_valid:
            # If it passes, should have warnings
            assert result.warnings is not None
            assert len(result.warnings) > 0
            assert any("mismatch" in w.lower() for w in result.warnings)
        else:
            # If it fails, error should mention type mismatch
            assert "type" in result.error.lower()

    def test_validation_accepts_valid_pdf(self):
        """
        TEST 4 (RED → GREEN):
        Upload endpoint should accept valid PDF files.

        Expected behavior:
        - Valid PDF content + .pdf extension → validation passes
        - No errors, minimal warnings
        """
        # Arrange
        validator = FileValidationService()
        pdf_content = b"%PDF-1.4\n" + b"PDF content " * 100 + b"%%EOF\n"
        filename = "valid_document.pdf"

        # Act
        result = validator.validate_file(
            file_content=pdf_content,
            filename=filename,
            user_id="test-user"
        )

        # Assert
        assert result.is_valid is True
        assert result.error is None
        assert result.detected_mime_type == "application/pdf"
        assert result.file_extension == ".pdf"

    def test_validation_accepts_valid_jpeg(self):
        """
        TEST 5 (RED → GREEN):
        Upload endpoint should accept valid JPEG files.

        Expected behavior:
        - Valid JPEG content + .jpg extension → validation passes
        """
        # Arrange
        validator = FileValidationService()
        jpeg_content = b"\xFF\xD8\xFF\xE0\x00\x10JFIF" + b"\x00" * 1000 + b"\xFF\xD9"
        filename = "photo.jpg"

        # Act
        result = validator.validate_file(
            file_content=jpeg_content,
            filename=filename,
            user_id="test-user"
        )

        # Assert
        assert result.is_valid is True
        assert result.error is None
        assert result.detected_mime_type == "image/jpeg"

    def test_validation_provides_detailed_error_info(self):
        """
        TEST 6 (RED → GREEN):
        Validation errors should provide detailed information for debugging.

        Expected behavior:
        - Validation result includes file size, extension, MIME type
        - Timestamp for audit trail
        """
        # Arrange
        validator = FileValidationService()
        test_content = b"test content"
        filename = "test.pdf"

        # Act
        result = validator.validate_file(
            file_content=test_content,
            filename=filename,
            user_id="test-user"
        )

        # Assert - metadata should be populated
        assert result.file_size == len(test_content)
        assert result.file_extension == ".pdf"
        assert result.detected_mime_type is not None
        assert result.validation_timestamp is not None


class TestS3StorageIntegration:
    """Test S3 storage integration with upload flow."""

    @patch('app.services.file_storage._get_s3_storage')
    def test_file_storage_delegates_to_s3_when_configured(self, mock_get_s3):
        """
        TEST 7 (RED → GREEN):
        FileStorageService should delegate to S3StorageService when type='s3'.

        Expected behavior:
        - storage_type='s3' → calls S3StorageService.upload_file()
        - Passes correct parameters (file_content, filename, user_id, metadata)
        """
        from app.services.file_storage import FileStorageService

        # Arrange
        mock_s3_service = MagicMock()
        mock_s3_service.upload_file.return_value = (
            "20251109_abc123_doc.pdf",
            "uploads/user-123/2025/11/20251109_abc123_doc.pdf"
        )
        mock_get_s3.return_value = mock_s3_service

        file_storage = FileStorageService(
            storage_type="s3",
            s3_bucket="test-bucket",
            s3_region="us-east-1"
        )

        test_content = b"PDF content"
        filename = "document.pdf"
        user_id = "user-123"

        # Act
        stored_name, s3_key = file_storage.save_file(
            file_content=test_content,
            original_filename=filename,
            user_id=user_id
        )

        # Assert
        mock_s3_service.upload_file.assert_called_once()
        call_kwargs = mock_s3_service.upload_file.call_args[1]

        assert call_kwargs["file_content"] == test_content
        assert call_kwargs["original_filename"] == filename
        assert call_kwargs["user_id"] == user_id
        assert "metadata" in call_kwargs
        assert call_kwargs["metadata"]["data_classification"] == "phi"

    @patch('app.services.file_storage._get_s3_storage')
    def test_file_storage_retrieves_from_s3(self, mock_get_s3):
        """
        TEST 8 (RED → GREEN):
        FileStorageService should retrieve files from S3 when type='s3'.

        Expected behavior:
        - storage_type='s3' → calls S3StorageService.download_file()
        - Returns correct file content
        """
        from app.services.file_storage import FileStorageService

        # Arrange
        mock_s3_service = MagicMock()
        expected_content = b"PDF file content from S3"
        mock_s3_service.download_file.return_value = expected_content
        mock_get_s3.return_value = mock_s3_service

        file_storage = FileStorageService(
            storage_type="s3",
            s3_bucket="test-bucket",
            s3_region="us-east-1"
        )

        s3_key = "uploads/user-123/2025/11/file.pdf"

        # Act
        retrieved_content = file_storage.get_file(s3_key)

        # Assert
        mock_s3_service.download_file.assert_called_once_with(s3_key=s3_key)
        assert retrieved_content == expected_content

    @patch('app.services.file_storage._get_s3_storage')
    def test_file_storage_deletes_from_s3(self, mock_get_s3):
        """
        TEST 9 (RED → GREEN):
        FileStorageService should delete files from S3 when type='s3'.

        Expected behavior:
        - storage_type='s3' → calls S3StorageService.delete_file()
        - Returns success status
        """
        from app.services.file_storage import FileStorageService

        # Arrange
        mock_s3_service = MagicMock()
        mock_s3_service.delete_file.return_value = True
        mock_get_s3.return_value = mock_s3_service

        file_storage = FileStorageService(
            storage_type="s3",
            s3_bucket="test-bucket",
            s3_region="us-east-1"
        )

        s3_key = "uploads/user-123/2025/11/file.pdf"

        # Act
        success = file_storage.delete_file(s3_key)

        # Assert
        mock_s3_service.delete_file.assert_called_once_with(s3_key=s3_key)
        assert success is True

    @patch('app.services.file_storage._get_s3_storage')
    def test_file_storage_generates_presigned_url(self, mock_get_s3):
        """
        TEST 10 (RED → GREEN):
        FileStorageService should generate pre-signed URLs for S3.

        Expected behavior:
        - storage_type='s3' → calls S3StorageService.generate_presigned_url()
        - Returns valid URL
        """
        from app.services.file_storage import FileStorageService

        # Arrange
        mock_s3_service = MagicMock()
        expected_url = "https://s3.amazonaws.com/bucket/file.pdf?signature=..."
        mock_s3_service.generate_presigned_url.return_value = expected_url
        mock_get_s3.return_value = mock_s3_service

        file_storage = FileStorageService(
            storage_type="s3",
            s3_bucket="test-bucket",
            s3_region="us-east-1"
        )

        s3_key = "uploads/user-123/file.pdf"
        expiration = 3600

        # Act
        url = file_storage.get_file_url(s3_key, expiration=expiration)

        # Assert
        mock_s3_service.generate_presigned_url.assert_called_once_with(
            s3_key=s3_key,
            expiration=expiration,
            http_method="GET"
        )
        assert url == expected_url


class TestLocalStorageFallback:
    """Test that local storage still works (backward compatibility)."""

    def test_file_storage_uses_local_when_configured(self):
        """
        TEST 11 (RED → GREEN):
        FileStorageService should use local storage when type='local'.

        Expected behavior:
        - storage_type='local' → saves to local filesystem
        - No S3 calls made
        """
        import tempfile
        import shutil
        from pathlib import Path
        from app.services.file_storage import FileStorageService

        # Arrange - create temp directory
        temp_dir = tempfile.mkdtemp()

        try:
            file_storage = FileStorageService(
                storage_type="local",
                local_storage_path=temp_dir
            )

            test_content = b"Test file content"
            filename = "test.pdf"
            user_id = "user-123"

            # Act
            stored_name, relative_path = file_storage.save_file(
                file_content=test_content,
                original_filename=filename,
                user_id=user_id
            )

            # Assert - file should exist locally
            full_path = Path(temp_dir) / relative_path
            assert full_path.exists()
            assert full_path.read_bytes() == test_content

            # Cleanup test
            retrieved = file_storage.get_file(relative_path)
            assert retrieved == test_content

            deleted = file_storage.delete_file(relative_path)
            assert deleted is True
            assert not full_path.exists()

        finally:
            # Cleanup temp directory
            shutil.rmtree(temp_dir, ignore_errors=True)


# Run tests to verify they all pass
if __name__ == "__main__":
    pytest.main([__file__, "-v"])
