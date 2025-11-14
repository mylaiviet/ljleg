"""
Unit tests for S3 File Storage Service (TDD).

Tests for DOC-001: Document Upload & Storage with AWS S3 integration.

Tests cover:
- S3 file upload with encryption
- File download from S3
- File deletion from S3
- Pre-signed URL generation
- HIPAA compliance features (encryption, versioning, logging)
- Error handling and edge cases

Author: DocOps (Backend)
Module: tests
Session: 20251109-105829
Task: DOC-001
"""

import pytest
import io
from datetime import datetime, timedelta
from unittest.mock import Mock, patch, MagicMock
from moto import mock_s3
import boto3
from botocore.exceptions import ClientError

from app.services.s3_storage import S3StorageService


@pytest.fixture
def s3_config():
    """S3 configuration for testing."""
    return {
        "bucket_name": "credentialmate-test-uploads",
        "region": "us-east-1",
        "encryption": "AES256",  # Server-side encryption
        "versioning_enabled": True,
        "lifecycle_policy": {
            "noncurrent_version_expiration_days": 90
        }
    }


@pytest.fixture
def mock_s3_client(s3_config):
    """Create mock S3 client with test bucket."""
    with mock_s3():
        # Create S3 client
        s3_client = boto3.client("s3", region_name=s3_config["region"])

        # Create test bucket
        s3_client.create_bucket(Bucket=s3_config["bucket_name"])

        # Enable versioning (HIPAA requirement)
        s3_client.put_bucket_versioning(
            Bucket=s3_config["bucket_name"],
            VersioningConfiguration={'Status': 'Enabled'}
        )

        # Enable encryption (HIPAA requirement)
        s3_client.put_bucket_encryption(
            Bucket=s3_config["bucket_name"],
            ServerSideEncryptionConfiguration={
                'Rules': [{
                    'ApplyServerSideEncryptionByDefault': {
                        'SSEAlgorithm': 'AES256'
                    }
                }]
            }
        )

        yield s3_client


@pytest.fixture
def s3_storage_service(s3_config, mock_s3_client):
    """Create S3 storage service instance for testing."""
    service = S3StorageService(
        bucket_name=s3_config["bucket_name"],
        region=s3_config["region"],
        enable_versioning=s3_config["versioning_enabled"],
        encryption_type=s3_config["encryption"]
    )
    # Inject mock client for testing
    service.s3_client = mock_s3_client
    return service


class TestS3StorageServiceInit:
    """Test S3StorageService initialization."""

    def test_init_with_valid_config(self, s3_config):
        """Test initialization with valid configuration."""
        with mock_s3():
            service = S3StorageService(
                bucket_name=s3_config["bucket_name"],
                region=s3_config["region"],
                create_bucket_if_not_exists=True
            )

            assert service.bucket_name == s3_config["bucket_name"]
            assert service.region == s3_config["region"]
            assert service.s3_client is not None

    def test_init_creates_bucket_if_not_exists(self, s3_config):
        """Test bucket creation if it doesn't exist."""
        with mock_s3():
            service = S3StorageService(
                bucket_name="new-test-bucket",
                region=s3_config["region"],
                create_bucket_if_not_exists=True
            )

            # Verify bucket exists
            s3_client = boto3.client("s3", region_name=s3_config["region"])
            response = s3_client.list_buckets()
            bucket_names = [b["Name"] for b in response["Buckets"]]
            assert "new-test-bucket" in bucket_names

    def test_init_with_invalid_region_raises_error(self):
        """Test initialization with invalid region raises error."""
        with pytest.raises(ValueError, match="Invalid AWS region"):
            S3StorageService(
                bucket_name="test-bucket",
                region="invalid-region-xyz"
            )


class TestS3FileUpload:
    """Test S3 file upload functionality."""

    def test_upload_file_success(self, s3_storage_service, s3_config):
        """Test successful file upload to S3."""
        file_content = b"Test medical license document content"
        original_filename = "license.pdf"
        user_id = "123e4567-e89b-12d3-a456-426614174000"

        stored_filename, s3_key = s3_storage_service.upload_file(
            file_content=file_content,
            original_filename=original_filename,
            user_id=user_id
        )

        # Verify return values
        assert stored_filename is not None
        assert stored_filename.endswith(".pdf")
        assert s3_key.startswith(f"uploads/{user_id}/")
        assert original_filename.split(".")[0] in stored_filename

        # Verify file exists in S3
        response = s3_storage_service.s3_client.head_object(
            Bucket=s3_config["bucket_name"],
            Key=s3_key
        )
        assert response["ContentLength"] == len(file_content)

    def test_upload_file_with_encryption(self, s3_storage_service, s3_config):
        """Test file upload includes server-side encryption."""
        file_content = b"Encrypted medical document"
        original_filename = "encrypted_license.pdf"
        user_id = "test-user-123"

        stored_filename, s3_key = s3_storage_service.upload_file(
            file_content=file_content,
            original_filename=original_filename,
            user_id=user_id
        )

        # Verify encryption is applied
        response = s3_storage_service.s3_client.head_object(
            Bucket=s3_config["bucket_name"],
            Key=s3_key
        )
        assert "ServerSideEncryption" in response
        assert response["ServerSideEncryption"] == "AES256"

    def test_upload_file_with_metadata(self, s3_storage_service, s3_config):
        """Test file upload includes custom metadata for HIPAA audit trail."""
        file_content = b"Document with metadata"
        original_filename = "doc_with_metadata.pdf"
        user_id = "user-789"
        metadata = {
            "uploaded_by": user_id,
            "document_type": "state_license",
            "hipaa_category": "phi"
        }

        stored_filename, s3_key = s3_storage_service.upload_file(
            file_content=file_content,
            original_filename=original_filename,
            user_id=user_id,
            metadata=metadata
        )

        # Verify metadata is stored
        response = s3_storage_service.s3_client.head_object(
            Bucket=s3_config["bucket_name"],
            Key=s3_key
        )
        assert response["Metadata"]["uploaded_by"] == user_id
        assert response["Metadata"]["document_type"] == "state_license"
        assert response["Metadata"]["hipaa_category"] == "phi"

    def test_upload_generates_unique_filenames(self, s3_storage_service):
        """Test that multiple uploads generate unique filenames."""
        file_content = b"Test content"
        original_filename = "same_name.pdf"
        user_id = "user-123"

        # Upload same file twice
        filename1, key1 = s3_storage_service.upload_file(
            file_content, original_filename, user_id
        )
        filename2, key2 = s3_storage_service.upload_file(
            file_content, original_filename, user_id
        )

        # Filenames should be different (timestamp + UUID)
        assert filename1 != filename2
        assert key1 != key2

    def test_upload_empty_file_raises_error(self, s3_storage_service):
        """Test uploading empty file raises ValueError."""
        with pytest.raises(ValueError, match="File content cannot be empty"):
            s3_storage_service.upload_file(
                file_content=b"",
                original_filename="empty.pdf",
                user_id="user-123"
            )

    def test_upload_with_invalid_filename_raises_error(self, s3_storage_service):
        """Test uploading with invalid filename raises ValueError."""
        with pytest.raises(ValueError, match="Invalid filename"):
            s3_storage_service.upload_file(
                file_content=b"test",
                original_filename="",
                user_id="user-123"
            )


class TestS3FileDownload:
    """Test S3 file download functionality."""

    def test_download_file_success(self, s3_storage_service, s3_config):
        """Test successful file download from S3."""
        # First upload a file
        file_content = b"Test download content"
        original_filename = "download_test.pdf"
        user_id = "user-456"

        stored_filename, s3_key = s3_storage_service.upload_file(
            file_content, original_filename, user_id
        )

        # Now download it
        downloaded_content = s3_storage_service.download_file(s3_key)

        assert downloaded_content == file_content

    def test_download_nonexistent_file_raises_error(self, s3_storage_service):
        """Test downloading non-existent file raises FileNotFoundError."""
        with pytest.raises(FileNotFoundError, match="File not found in S3"):
            s3_storage_service.download_file("uploads/user-123/nonexistent.pdf")

    def test_download_file_with_version(self, s3_storage_service, s3_config):
        """Test downloading specific version of a file (HIPAA versioning requirement)."""
        # Upload file twice to create versions
        file_content_v1 = b"Version 1 content"
        file_content_v2 = b"Version 2 content"
        original_filename = "versioned.pdf"
        user_id = "user-789"

        _, s3_key = s3_storage_service.upload_file(
            file_content_v1, original_filename, user_id
        )

        # Get version ID of first upload
        response = s3_storage_service.s3_client.list_object_versions(
            Bucket=s3_config["bucket_name"],
            Prefix=s3_key
        )
        version_id_v1 = response["Versions"][0]["VersionId"]

        # Upload new version
        s3_storage_service.upload_file(
            file_content_v2, original_filename, user_id
        )

        # Download specific version
        downloaded_v1 = s3_storage_service.download_file(
            s3_key, version_id=version_id_v1
        )

        assert downloaded_v1 == file_content_v1


class TestS3FileDelete:
    """Test S3 file deletion functionality."""

    def test_delete_file_success(self, s3_storage_service, s3_config):
        """Test successful file deletion from S3."""
        # Upload a file first
        file_content = b"File to delete"
        original_filename = "delete_me.pdf"
        user_id = "user-delete"

        stored_filename, s3_key = s3_storage_service.upload_file(
            file_content, original_filename, user_id
        )

        # Delete the file
        result = s3_storage_service.delete_file(s3_key)

        assert result is True

        # Verify file is deleted (should raise error)
        with pytest.raises(ClientError):
            s3_storage_service.s3_client.head_object(
                Bucket=s3_config["bucket_name"],
                Key=s3_key
            )

    def test_delete_nonexistent_file_returns_false(self, s3_storage_service):
        """Test deleting non-existent file returns False."""
        result = s3_storage_service.delete_file("uploads/user-123/nonexistent.pdf")
        assert result is False

    def test_delete_preserves_versions(self, s3_storage_service, s3_config):
        """Test deletion creates delete marker but preserves versions (HIPAA requirement)."""
        # Upload file
        file_content = b"File with versions"
        original_filename = "versioned_delete.pdf"
        user_id = "user-version"

        _, s3_key = s3_storage_service.upload_file(
            file_content, original_filename, user_id
        )

        # Delete file
        s3_storage_service.delete_file(s3_key)

        # Verify versions still exist
        response = s3_storage_service.s3_client.list_object_versions(
            Bucket=s3_config["bucket_name"],
            Prefix=s3_key
        )

        # Should have delete marker AND version
        assert "DeleteMarkers" in response
        assert "Versions" in response
        assert len(response["Versions"]) > 0


class TestS3PreSignedURLs:
    """Test S3 pre-signed URL generation."""

    def test_generate_presigned_download_url(self, s3_storage_service):
        """Test generating pre-signed URL for secure file download."""
        s3_key = "uploads/user-123/test_file.pdf"
        expiration = 3600  # 1 hour

        url = s3_storage_service.generate_presigned_url(
            s3_key=s3_key,
            expiration=expiration,
            http_method="GET"
        )

        assert url is not None
        assert s3_key in url
        # AWS signature params (either v4 or v2 format)
        assert ("X-Amz-Algorithm" in url or "AWSAccessKeyId" in url)
        assert ("X-Amz-Expires" in url or "Expires" in url)

    def test_generate_presigned_upload_url(self, s3_storage_service):
        """Test generating pre-signed URL for direct browser upload."""
        s3_key = "uploads/user-456/upload_target.pdf"
        expiration = 1800  # 30 minutes

        url = s3_storage_service.generate_presigned_url(
            s3_key=s3_key,
            expiration=expiration,
            http_method="PUT"
        )

        assert url is not None
        # AWS signature params (either v4 or v2 format)
        assert ("X-Amz-Algorithm" in url or "AWSAccessKeyId" in url)

    def test_presigned_url_expires(self, s3_storage_service):
        """Test pre-signed URL includes expiration time."""
        s3_key = "uploads/user-789/expiring.pdf"
        expiration = 300  # 5 minutes

        url = s3_storage_service.generate_presigned_url(
            s3_key=s3_key,
            expiration=expiration
        )

        # Verify expiration is in URL
        assert f"X-Amz-Expires={expiration}" in url or f"Expires=" in url


class TestS3HIPAACompliance:
    """Test HIPAA compliance features."""

    def test_bucket_versioning_enabled(self, s3_storage_service, s3_config):
        """Test bucket has versioning enabled (HIPAA requirement)."""
        response = s3_storage_service.s3_client.get_bucket_versioning(
            Bucket=s3_config["bucket_name"]
        )

        assert response["Status"] == "Enabled"

    def test_bucket_encryption_enabled(self, s3_storage_service, s3_config):
        """Test bucket has encryption enabled (HIPAA requirement)."""
        response = s3_storage_service.s3_client.get_bucket_encryption(
            Bucket=s3_config["bucket_name"]
        )

        rules = response["ServerSideEncryptionConfiguration"]["Rules"]
        assert len(rules) > 0
        assert rules[0]["ApplyServerSideEncryptionByDefault"]["SSEAlgorithm"] == "AES256"

    def test_file_upload_logs_audit_trail(self, s3_storage_service, caplog):
        """Test file uploads are logged for HIPAA audit trail."""
        import logging
        caplog.set_level(logging.INFO)

        file_content = b"PHI document"
        original_filename = "phi_doc.pdf"
        user_id = "user-phi"

        s3_storage_service.upload_file(
            file_content, original_filename, user_id
        )

        # Verify audit log entry
        assert any("File uploaded to S3" in record.message for record in caplog.records)
        assert any(user_id in record.message for record in caplog.records)

    def test_access_control_metadata(self, s3_storage_service, s3_config):
        """Test files include access control metadata for HIPAA."""
        file_content = b"Protected health information"
        original_filename = "protected.pdf"
        user_id = "user-protected"
        metadata = {
            "data_classification": "phi",
            "hipaa_protected": "true",
            "access_level": "restricted"
        }

        _, s3_key = s3_storage_service.upload_file(
            file_content, original_filename, user_id, metadata=metadata
        )

        response = s3_storage_service.s3_client.head_object(
            Bucket=s3_config["bucket_name"],
            Key=s3_key
        )

        assert response["Metadata"]["data_classification"] == "phi"
        assert response["Metadata"]["hipaa_protected"] == "true"


class TestS3ErrorHandling:
    """Test error handling and edge cases."""

    def test_upload_handles_s3_client_error(self, s3_storage_service):
        """Test graceful handling of S3 client errors."""
        # Mock S3 client to raise error
        with patch.object(s3_storage_service.s3_client, 'put_object', side_effect=ClientError(
            {"Error": {"Code": "AccessDenied", "Message": "Access Denied"}},
            "PutObject"
        )):
            with pytest.raises(IOError, match="Failed to upload file to S3"):
                s3_storage_service.upload_file(
                    b"test", "test.pdf", "user-123"
                )

    def test_download_handles_network_error(self, s3_storage_service):
        """Test graceful handling of network errors during download."""
        with patch.object(s3_storage_service.s3_client, 'get_object', side_effect=Exception("Network timeout")):
            with pytest.raises(IOError, match="Failed to download file from S3"):
                s3_storage_service.download_file("uploads/user-123/test.pdf")

    def test_service_validates_bucket_exists(self, s3_config):
        """Test service validates bucket exists on initialization."""
        with mock_s3():
            with pytest.raises(ValueError, match="Bucket .* does not exist"):
                S3StorageService(
                    bucket_name="nonexistent-bucket",
                    region=s3_config["region"],
                    create_bucket_if_not_exists=False
                )


class TestS3FileOrganization:
    """Test file organization and naming conventions."""

    def test_files_organized_by_user_and_date(self, s3_storage_service):
        """Test files are organized by user ID and date."""
        file_content = b"Test organization"
        original_filename = "organized.pdf"
        user_id = "user-org-123"

        _, s3_key = s3_storage_service.upload_file(
            file_content, original_filename, user_id
        )

        # Key format: uploads/{user_id}/{YYYY}/{MM}/filename
        assert s3_key.startswith(f"uploads/{user_id}/")

        # Should include year and month for organization
        now = datetime.utcnow()
        expected_year_month = f"{now.year}/{now.month:02d}"
        assert expected_year_month in s3_key

    def test_filename_includes_timestamp_and_uuid(self, s3_storage_service):
        """Test generated filename includes timestamp and UUID for uniqueness."""
        file_content = b"Unique filename test"
        original_filename = "test.pdf"
        user_id = "user-456"

        stored_filename, _ = s3_storage_service.upload_file(
            file_content, original_filename, user_id
        )

        # Format: YYYYMMDD_UUID_originalname.ext
        parts = stored_filename.split("_")
        assert len(parts) >= 3

        # First part should be date (8 digits)
        assert len(parts[0]) == 8
        assert parts[0].isdigit()

        # Second part should be UUID (hex characters)
        assert len(parts[1]) == 8  # Short UUID
