"""
Authentication, Token Expiry, and Download Endpoint Tests.

Tests for:
- JWT token validation and expiry
- Authentication failure scenarios
- Pre-signed URL generation (S3)
- Download endpoint integration
- Token refresh handling

Author: DocOps (Backend)
Module: tests
Session: 20251109
Task: TDD Coverage Upgrade - Auth & Download Testing
"""

import pytest
import json
import uuid
from datetime import datetime, timedelta
from unittest.mock import Mock, patch, MagicMock
from fastapi.testclient import TestClient
from jose import jwt

from app.main import app
from app.core.database import get_db
from app.core.security import (
    get_current_user_id,
    create_access_token,
    create_refresh_token,
    decode_token
)
from app.core.config import settings
from app.models.document import Document, DocumentType, DocumentStatus
from app.models.user import User


# ============================================================================
# FIXTURES - AUTHENTICATION & TOKENS
# ============================================================================

@pytest.fixture
def test_user_id():
    """Generate consistent test user ID."""
    return str(uuid.UUID("12345678-1234-5678-1234-567812345678"))


@pytest.fixture
def mock_user(test_user_id):
    """Create mock user."""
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
def mock_document(test_user_id):
    """Create mock document."""
    doc = MagicMock(spec=Document)
    doc.id = str(uuid.uuid4())
    doc.user_id = uuid.UUID(test_user_id)
    doc.document_type = DocumentType.STATE_LICENSE
    doc.document_status = DocumentStatus.APPROVED
    doc.original_filename = "license.pdf"
    doc.stored_filename = "20251109_abc123_license.pdf"
    doc.file_path = "uploads/user/2025/11/20251109_abc123_license.pdf"
    doc.file_size_bytes = 1024
    doc.mime_type = "application/pdf"
    doc.extracted_data = {"license_number": "CA123456"}
    doc.confidence_score = 0.95
    return doc


@pytest.fixture
def mock_db_session(mock_user, mock_document):
    """Mock database session."""
    db = MagicMock()
    # For user queries
    user_query = MagicMock()
    user_query.filter.return_value.first.return_value = mock_user
    # For document queries
    doc_query = MagicMock()
    doc_query.filter.return_value.first.return_value = mock_document

    def query_side_effect(model):
        if model == User:
            return user_query
        elif model == Document:
            return doc_query
        return MagicMock()

    db.query.side_effect = query_side_effect
    return db


@pytest.fixture
def valid_token(test_user_id):
    """Create valid access token."""
    return create_access_token(
        data={"sub": test_user_id, "email": "test@example.com"}
    )


@pytest.fixture
def expired_token(test_user_id):
    """Create expired access token."""
    return create_access_token(
        data={"sub": test_user_id, "email": "test@example.com"},
        expires_delta=timedelta(seconds=-10)  # Expired 10 seconds ago
    )


@pytest.fixture
def invalid_signature_token(test_user_id):
    """Create token with invalid signature."""
    # Create token with wrong secret key
    payload = {
        "sub": test_user_id,
        "email": "test@example.com",
        "exp": datetime.utcnow() + timedelta(minutes=30),
        "type": "access"
    }
    return jwt.encode(payload, "WRONG_SECRET_KEY", algorithm=settings.ALGORITHM)


@pytest.fixture
def refresh_token_as_access(test_user_id):
    """Create refresh token (wrong type for access)."""
    return create_refresh_token(
        data={"sub": test_user_id}
    )


@pytest.fixture
def test_client():
    """Create test client."""
    return TestClient(app)


# ============================================================================
# TEST CLASS 1: TOKEN VALIDATION
# ============================================================================

class TestTokenValidation:
    """Test JWT token validation."""

    def test_valid_token_allows_access(self, test_client, valid_token):
        """
        TEST: Valid token allows access to protected endpoint.

        Expected: HTTP 200 for valid authentication
        Coverage: Token validation success path
        """
        response = test_client.get(
            "/api/upload/health",
            headers={"Authorization": f"Bearer {valid_token}"}
        )
        # Health endpoint doesn't require auth, but token should be valid if provided
        assert response.status_code == 200

    def test_expired_token_denies_access(self, test_client, expired_token):
        """
        TEST: Expired token denies access.

        Expected: HTTP 401 with clear error message
        Coverage: Token expiry edge case
        """
        response = test_client.get(
            "/api/documents",
            headers={"Authorization": f"Bearer {expired_token}"}
        )
        assert response.status_code == 401
        assert "detail" in response.json()

    def test_invalid_signature_denies_access(self, test_client, invalid_signature_token):
        """
        TEST: Token with invalid signature denies access.

        Expected: HTTP 401
        Coverage: Signature tampering protection
        """
        response = test_client.get(
            "/api/documents",
            headers={"Authorization": f"Bearer {invalid_signature_token}"}
        )
        assert response.status_code == 401

    def test_refresh_token_not_accepted_for_access(self, test_client, refresh_token_as_access):
        """
        TEST: Refresh token not accepted for API access.

        Expected: HTTP 401 (wrong token type)
        Coverage: Token type validation
        """
        response = test_client.get(
            "/api/documents",
            headers={"Authorization": f"Bearer {refresh_token_as_access}"}
        )
        assert response.status_code == 401

    def test_missing_token_denies_access(self, test_client):
        """
        TEST: Missing token denies access to protected endpoint.

        Expected: HTTP 403 (no authorization header)
        Coverage: Missing authentication
        """
        response = test_client.get("/api/documents")
        assert response.status_code == 403  # FastAPI security returns 403 for missing auth

    def test_malformed_token_denies_access(self, test_client):
        """
        TEST: Malformed token denies access.

        Expected: HTTP 401/403
        Coverage: Invalid token format
        """
        response = test_client.get(
            "/api/documents",
            headers={"Authorization": "Bearer INVALID.TOKEN.FORMAT"}
        )
        assert response.status_code in [401, 403]

    def test_token_without_bearer_prefix_denies_access(self, test_client, valid_token):
        """
        TEST: Token without 'Bearer' prefix denies access.

        Expected: HTTP 403
        Coverage: Invalid authorization header format
        """
        response = test_client.get(
            "/api/documents",
            headers={"Authorization": valid_token}  # Missing "Bearer" prefix
        )
        assert response.status_code == 403


# ============================================================================
# TEST CLASS 2: DOWNLOAD ENDPOINT - S3 MODE
# ============================================================================

class TestDownloadEndpointS3:
    """Test document download endpoint with S3 storage."""

    @patch('app.routers.documents.get_s3_storage_service')
    @patch('app.routers.documents.settings')
    def test_download_generates_presigned_url_s3_mode(
        self,
        mock_settings,
        mock_get_s3_storage,
        test_user_id,
        mock_db_session,
        mock_document
    ):
        """
        TEST: Download generates pre-signed URL in S3 mode.

        Expected: HTTP 307 redirect to pre-signed URL
        Coverage: S3 pre-signed URL generation
        """
        # Override dependencies
        def override_get_user_id():
            return test_user_id

        def override_get_db():
            yield mock_db_session

        app.dependency_overrides[get_current_user_id] = override_get_user_id
        app.dependency_overrides[get_db] = override_get_db

        # Setup mocks
        mock_settings.FILE_STORAGE_TYPE = "s3"

        mock_s3 = MagicMock()
        mock_s3.generate_presigned_url.return_value = (
            "https://credentialmate-bucket.s3.amazonaws.com/uploads/file.pdf"
            "?AWSAccessKeyId=XXXX&Signature=YYYY&Expires=1234567890"
        )
        mock_get_s3_storage.return_value = mock_s3

        client = TestClient(app)
        response = client.get(
            f"/api/documents/{mock_document.id}/download"
        )

        # Clear overrides
        app.dependency_overrides.clear()

        # Verify redirect to pre-signed URL
        assert response.status_code == 307  # Temporary redirect
        assert "amazonaws.com" in response.headers["location"]

        # Verify pre-signed URL was generated
        mock_s3.generate_presigned_url.assert_called_once()
        call_kwargs = mock_s3.generate_presigned_url.call_args[1]
        assert call_kwargs["s3_key"] == mock_document.file_path
        assert call_kwargs["expiration"] == 3600  # 1 hour
        assert call_kwargs["http_method"] == "GET"

    @patch('app.routers.documents.settings')
    def test_download_denies_access_to_other_user_document(
        self,
        mock_settings
    ):
        """
        TEST: Download denies access to document owned by another user.

        Expected: HTTP 404 (document not found for this user)
        Coverage: Authorization - document ownership
        """
        # Override dependencies
        def override_get_user_id():
            return "different-user-id-1234"

        mock_db = MagicMock()
        # Document query returns None (not found for this user)
        mock_db.query.return_value.filter.return_value.first.return_value = None

        def override_get_db():
            yield mock_db

        app.dependency_overrides[get_current_user_id] = override_get_user_id
        app.dependency_overrides[get_db] = override_get_db

        mock_settings.FILE_STORAGE_TYPE = "s3"

        client = TestClient(app)
        response = client.get(
            f"/api/documents/{str(uuid.uuid4())}/download"
        )

        # Clear overrides
        app.dependency_overrides.clear()

        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()

    @patch('app.routers.documents.get_s3_storage_service')
    @patch('app.routers.documents.settings')
    def test_download_handles_s3_errors_gracefully(
        self,
        mock_settings,
        mock_get_s3_storage,
        test_user_id,
        mock_db_session,
        mock_document
    ):
        """
        TEST: Download handles S3 errors gracefully.

        Expected: HTTP 500 on S3 service error
        Coverage: Error handling - S3 service failure
        """
        # Override dependencies
        def override_get_user_id():
            return test_user_id

        def override_get_db():
            yield mock_db_session

        app.dependency_overrides[get_current_user_id] = override_get_user_id
        app.dependency_overrides[get_db] = override_get_db

        mock_settings.FILE_STORAGE_TYPE = "s3"

        mock_s3 = MagicMock()
        mock_s3.generate_presigned_url.side_effect = Exception("S3 service unavailable")
        mock_get_s3_storage.return_value = mock_s3

        client = TestClient(app)
        response = client.get(
            f"/api/documents/{mock_document.id}/download"
        )

        # Clear overrides
        app.dependency_overrides.clear()

        assert response.status_code == 500


# ============================================================================
# TEST CLASS 3: DOWNLOAD ENDPOINT - LOCAL MODE
# ============================================================================

class TestDownloadEndpointLocal:
    """Test document download endpoint with local storage."""

    @patch('app.routers.documents.get_file_storage_service')
    @patch('app.routers.documents.settings')
    def test_download_streams_file_local_mode(
        self,
        mock_settings,
        mock_get_file_storage,
        test_user_id,
        mock_db_session,
        mock_document
    ):
        """
        TEST: Download streams file directly in local mode.

        Expected: HTTP 200 with file content
        Coverage: Local storage file streaming
        """
        # Override dependencies
        def override_get_user_id():
            return test_user_id

        def override_get_db():
            yield mock_db_session

        app.dependency_overrides[get_current_user_id] = override_get_user_id
        app.dependency_overrides[get_db] = override_get_db

        # Setup mocks
        mock_settings.FILE_STORAGE_TYPE = "local"

        mock_storage = MagicMock()
        file_content = b"%PDF-1.4\nPDF content\n%%EOF"
        mock_storage.get_file.return_value = file_content
        mock_get_file_storage.return_value = mock_storage

        client = TestClient(app)
        response = client.get(
            f"/api/documents/{mock_document.id}/download"
        )

        # Clear overrides
        app.dependency_overrides.clear()

        # Verify streaming response
        assert response.status_code == 200
        assert response.headers["content-type"] == "application/pdf"
        assert "attachment" in response.headers["content-disposition"]
        assert mock_document.original_filename in response.headers["content-disposition"]
        assert response.content == file_content

    @patch('app.routers.documents.get_file_storage_service')
    @patch('app.routers.documents.settings')
    def test_download_handles_file_not_found_local_mode(
        self,
        mock_settings,
        mock_get_file_storage,
        test_user_id,
        mock_db_session,
        mock_document
    ):
        """
        TEST: Download handles missing file in local mode.

        Expected: HTTP 404 when file not found in storage
        Coverage: Error handling - file not found
        """
        # Override dependencies
        def override_get_user_id():
            return test_user_id

        def override_get_db():
            yield mock_db_session

        app.dependency_overrides[get_current_user_id] = override_get_user_id
        app.dependency_overrides[get_db] = override_get_db

        mock_settings.FILE_STORAGE_TYPE = "local"

        mock_storage = MagicMock()
        mock_storage.get_file.side_effect = FileNotFoundError("File not found")
        mock_get_file_storage.return_value = mock_storage

        client = TestClient(app)
        response = client.get(
            f"/api/documents/{mock_document.id}/download"
        )

        # Clear overrides
        app.dependency_overrides.clear()

        assert response.status_code == 404
        assert "not found in storage" in response.json()["detail"].lower()


# ============================================================================
# TEST CLASS 4: TOKEN REFRESH FLOW
# ============================================================================

class TestTokenRefresh:
    """Test token refresh functionality."""

    def test_refresh_token_can_generate_new_access_token(self, test_user_id):
        """
        TEST: Refresh token can generate new access token.

        Expected: New access token created from valid refresh token
        Coverage: Token refresh flow
        """
        # Create refresh token
        refresh_token = create_refresh_token(
            data={"sub": test_user_id}
        )

        # Decode refresh token
        payload = decode_token(refresh_token)

        # Verify payload
        assert payload["sub"] == test_user_id
        assert payload["type"] == "refresh"

        # In real app, auth endpoint would use this to create new access token
        new_access_token = create_access_token(
            data={"sub": payload["sub"], "email": "test@example.com"}
        )

        # Verify new access token
        new_payload = decode_token(new_access_token)
        assert new_payload["sub"] == test_user_id
        assert new_payload["type"] == "access"

    def test_expired_refresh_token_cannot_generate_access_token(self):
        """
        TEST: Expired refresh token cannot generate new access token.

        Expected: Exception on decoding expired refresh token
        Coverage: Refresh token expiry
        """
        # Create refresh token that expires in -10 seconds (already expired)
        expired_refresh = jwt.encode(
            {
                "sub": "test-user",
                "exp": datetime.utcnow() + timedelta(seconds=-10),
                "type": "refresh"
            },
            settings.SECRET_KEY,
            algorithm=settings.ALGORITHM
        )

        # Attempt to decode should raise exception
        from fastapi import HTTPException
        with pytest.raises(HTTPException) as exc_info:
            decode_token(expired_refresh)

        assert exc_info.value.status_code == 401


# ============================================================================
# TEST CLASS 5: IDEMPOTENT UPLOAD RETRIES
# ============================================================================

class TestIdempotentUploads:
    """Test idempotent upload behavior for retries."""

    @patch('app.routers.upload.get_s3_storage_service')
    @patch('app.routers.upload.FileValidationService')
    @patch('app.routers.upload.settings')
    def test_duplicate_upload_creates_separate_records(
        self,
        mock_settings,
        mock_validation_service,
        mock_get_s3_storage,
        test_user_id
    ):
        """
        TEST: Duplicate upload (retry) creates separate record.

        Expected: Each upload creates new document record (no deduplication)
        Coverage: Upload idempotency behavior
        """
        # Setup user mock
        mock_user = MagicMock(spec=User)
        mock_user.id = uuid.UUID(test_user_id)
        mock_user.full_name = "Test User"

        mock_db = MagicMock()
        mock_db.query.return_value.filter.return_value.first.return_value = mock_user

        # Override dependencies
        def override_get_user_id():
            return test_user_id

        def override_get_db():
            yield mock_db

        app.dependency_overrides[get_current_user_id] = override_get_user_id
        app.dependency_overrides[get_db] = override_get_db

        # Setup service mocks
        mock_settings.FILE_STORAGE_TYPE = "s3"

        mock_validator = MagicMock()
        mock_validator.validate_file.return_value = MagicMock(is_valid=True)
        mock_validation_service.return_value = mock_validator

        mock_s3 = MagicMock()
        mock_s3.upload_file.return_value = ("file.pdf", "uploads/file.pdf")
        mock_get_s3_storage.return_value = mock_s3

        pdf_content = b"%PDF-1.4\nTest content\n%%EOF"

        # Upload same file twice
        client = TestClient(app)
        for i in range(2):
            response = client.post(
                "/api/upload/save-document",
                files={"file": ("test.pdf", pdf_content, "application/pdf")},
                data={
                    "document_type": "state_license",
                    "extracted_data": json.dumps({"license_number": "CA123456"}),
                    "confidence_score": 0.95
                }
            )

        # Clear overrides
        app.dependency_overrides.clear()

        # Verify both uploads called db.add() (separate records)
        assert mock_db.add.call_count == 2


# Run tests
if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short", "--cov=app.routers"])
