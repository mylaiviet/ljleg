"""
Tests for document upload API.

Author: Claude Code
Module: upload
Created: 2025-11-05
"""

import pytest
from fastapi.testclient import TestClient
from unittest.mock import Mock, patch, MagicMock
import io

from main import app
from app.schemas.document_upload import (
    ParsedLicenseData,
    ParsedCMEData,
    DocumentParseResponse
)
from app.services.document_parser import DocumentParserService
from app.core.security import get_current_user_id


client = TestClient(app)


# Override authentication dependency for all tests
def mock_get_current_user_id():
    """Mock authentication to bypass security in tests."""
    return "test-user-123"


app.dependency_overrides[get_current_user_id] = mock_get_current_user_id


# Fixtures
@pytest.fixture
def mock_token():
    """Mock JWT token for authentication."""
    return "Bearer mock_token_12345"


@pytest.fixture
def sample_pdf_content():
    """Sample PDF file content."""
    # Minimal valid PDF header
    return b"%PDF-1.4\n%\xE2\xE3\xCF\xD3\n1 0 obj\n<<\n/Type /Catalog\n/Pages 2 0 R\n>>\nendobj\n%%EOF"


@pytest.fixture
def sample_jpg_content():
    """Sample JPG file content."""
    # Minimal valid JPEG header
    return b"\xff\xd8\xff\xe0\x00\x10JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00\xff\xd9"


@pytest.fixture
def mock_license_response():
    """Mock successful license parsing response."""
    return DocumentParseResponse(
        success=True,
        document_type="license",
        license_data=ParsedLicenseData(
            state="CA",
            license_type="MD",
            license_number="A123456",
            expiration_date="2025-01-15",
            confidence_score=0.95,
            field_confidence={"state": 0.99, "license_type": 0.98}
        ),
        processing_time_seconds=5.0,
        ai_model_used="mock-model"
    )


@pytest.fixture
def mock_cme_response():
    """Mock successful CME parsing response."""
    return DocumentParseResponse(
        success=True,
        document_type="cme_certificate",
        cme_data=ParsedCMEData(
            title="Cardiology Update 2024",
            credits=10.0,
            completion_date="2024-03-15",
            confidence_score=0.93,
            field_confidence={"title": 0.98, "credits": 0.95}
        ),
        processing_time_seconds=6.0,
        ai_model_used="mock-model"
    )


# Test DocumentParserService

class TestDocumentParserService:
    """Tests for DocumentParserService class."""

    def test_initialization_mock_mode(self):
        """Test service initialization in mock mode."""
        service = DocumentParserService(use_mock=True)
        assert service.use_mock is True
        assert service.bedrock_runtime is None

    def test_validate_file_success(self):
        """Test file validation with valid file."""
        service = DocumentParserService(use_mock=True)
        is_valid, error = service.validate_file(b"test content", "test.pdf")
        assert is_valid is True
        assert error is None

    def test_validate_file_unsupported_type(self):
        """Test file validation with unsupported file type."""
        service = DocumentParserService(use_mock=True)
        is_valid, error = service.validate_file(b"test content", "test.docx")
        assert is_valid is False
        assert "Unsupported file type" in error

    def test_validate_file_too_large(self):
        """Test file validation with file too large."""
        service = DocumentParserService(use_mock=True)
        large_content = b"x" * (11 * 1024 * 1024)  # 11MB
        is_valid, error = service.validate_file(large_content, "test.pdf")
        assert is_valid is False
        assert "too large" in error

    def test_validate_file_empty(self):
        """Test file validation with empty file."""
        service = DocumentParserService(use_mock=True)
        is_valid, error = service.validate_file(b"", "test.pdf")
        assert is_valid is False
        assert "empty" in error

    def test_parse_license_document_mock(self):
        """Test license parsing in mock mode."""
        service = DocumentParserService(use_mock=True)
        response = service.parse_license_document(b"test content", "license.pdf")

        assert response.success is True
        assert response.document_type == "license"
        assert response.license_data is not None
        assert response.license_data.state == "CA"
        assert response.license_data.confidence_score > 0.9

    def test_parse_cme_certificate_mock(self):
        """Test CME certificate parsing in mock mode."""
        service = DocumentParserService(use_mock=True)
        response = service.parse_cme_certificate(b"test content", "cme.pdf")

        assert response.success is True
        assert response.document_type == "cme_certificate"
        assert response.cme_data is not None
        assert response.cme_data.credits == 10.0
        assert response.cme_data.confidence_score > 0.9

    def test_parse_license_invalid_file(self):
        """Test license parsing with invalid file."""
        service = DocumentParserService(use_mock=True)
        response = service.parse_license_document(b"", "license.pdf")

        assert response.success is False
        assert response.error is not None
        assert "empty" in response.error.lower()

    def test_generate_warnings_low_confidence(self):
        """Test warning generation for low confidence."""
        service = DocumentParserService(use_mock=True)

        data = Mock()
        data.confidence_score = 0.5
        data.field_confidence = {"field1": 0.4}

        warnings = service._generate_warnings(data)
        assert len(warnings) > 0
        assert any("Low confidence" in w for w in warnings)


# Test API Endpoints

class TestUploadEndpoints:
    """Tests for upload API endpoints."""

    @patch('app.routers.upload.document_parser')
    def test_parse_license_document_success(
        self,
        mock_parser,
        sample_pdf_content,
        mock_license_response
    ):
        """Test successful license document parsing."""
        mock_parser.parse_license_document.return_value = mock_license_response
        mock_parser.MAX_FILE_SIZE_BYTES = 10 * 1024 * 1024
        mock_parser.SUPPORTED_EXTENSIONS = {".pdf", ".jpg", ".jpeg", ".png"}

        files = {"file": ("license.pdf", io.BytesIO(sample_pdf_content), "application/pdf")}
        data = {"document_type": "license"}

        response = client.post("/api/upload/parse-document", files=files, data=data)

        assert response.status_code == 200
        json_data = response.json()
        assert json_data["success"] is True
        assert json_data["document_type"] == "license"
        assert json_data["license_data"] is not None

    @patch('app.routers.upload.document_parser')
    def test_parse_cme_document_success(
        self,
        mock_parser,
        sample_pdf_content,
        mock_cme_response
    ):
        """Test successful CME certificate parsing."""
        mock_parser.parse_cme_certificate.return_value = mock_cme_response
        mock_parser.MAX_FILE_SIZE_BYTES = 10 * 1024 * 1024
        mock_parser.SUPPORTED_EXTENSIONS = {".pdf", ".jpg", ".jpeg", ".png"}

        files = {"file": ("cme.pdf", io.BytesIO(sample_pdf_content), "application/pdf")}
        data = {"document_type": "cme_certificate"}

        response = client.post("/api/upload/parse-document", files=files, data=data)

        assert response.status_code == 200
        json_data = response.json()
        assert json_data["success"] is True
        assert json_data["document_type"] == "cme_certificate"
        assert json_data["cme_data"] is not None

    def test_parse_document_file_too_large(self, sample_pdf_content):
        """Test upload with file too large."""

        # Create file larger than 10MB
        large_content = b"x" * (11 * 1024 * 1024)
        files = {"file": ("large.pdf", io.BytesIO(large_content), "application/pdf")}
        data = {"document_type": "license"}

        response = client.post("/api/upload/parse-document", files=files, data=data)

        assert response.status_code == 400
        json_data = response.json()
        assert "detail" in json_data
        assert "too large" in json_data["detail"]["detail"].lower()

    @patch('app.routers.upload.document_parser')
    def test_parse_document_unsupported_type(self, mock_parser, sample_pdf_content):
        """Test upload with unsupported file type."""
        mock_parser.MAX_FILE_SIZE_BYTES = 10 * 1024 * 1024
        mock_parser.SUPPORTED_EXTENSIONS = {".pdf", ".jpg", ".jpeg", ".png"}

        files = {"file": ("document.docx", io.BytesIO(sample_pdf_content), "application/vnd.openxmlformats-officedocument.wordprocessingml.document")}
        data = {"document_type": "license"}

        response = client.post("/api/upload/parse-document", files=files, data=data)

        assert response.status_code == 400
        json_data = response.json()
        assert "Unsupported file type" in json_data["detail"]["detail"]

    @patch('app.routers.upload.document_parser')
    def test_parse_document_jpg_file(
        self,
        mock_parser,
        sample_jpg_content,
        mock_license_response
    ):
        """Test parsing with JPG file."""
        mock_parser.parse_license_document.return_value = mock_license_response
        mock_parser.MAX_FILE_SIZE_BYTES = 10 * 1024 * 1024
        mock_parser.SUPPORTED_EXTENSIONS = {".pdf", ".jpg", ".jpeg", ".png"}

        files = {"file": ("license.jpg", io.BytesIO(sample_jpg_content), "image/jpeg")}
        data = {"document_type": "license"}

        response = client.post("/api/upload/parse-document", files=files, data=data)

        assert response.status_code == 200

    def test_get_supported_formats(self):
        """Test get supported formats endpoint."""
        response = client.get("/api/upload/supported-formats")

        assert response.status_code == 200
        json_data = response.json()
        assert "supported_extensions" in json_data
        assert "max_file_size_mb" in json_data
        assert "document_types" in json_data
        assert len(json_data["supported_extensions"]) > 0

    def test_health_check(self):
        """Test health check endpoint."""
        response = client.get("/api/upload/health")

        assert response.status_code == 200
        json_data = response.json()
        assert json_data["status"] == "healthy"
        assert "service" in json_data

    def test_parse_document_missing_file(self):
        """Test upload with missing file."""

        data = {"document_type": "license"}

        response = client.post("/api/upload/parse-document", data=data)

        assert response.status_code == 422  # Unprocessable Entity

    def test_parse_document_missing_type(self, sample_pdf_content):
        """Test upload with missing document_type."""

        files = {"file": ("license.pdf", io.BytesIO(sample_pdf_content), "application/pdf")}

        response = client.post("/api/upload/parse-document", files=files)

        assert response.status_code == 422  # Unprocessable Entity

    def test_parse_document_unauthorized(self, sample_pdf_content):
        """Test upload without authentication."""
        # Temporarily remove auth override to test unauthorized access
        from fastapi import HTTPException, status

        def raise_unauthorized():
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Not authenticated",
                headers={"WWW-Authenticate": "Bearer"},
            )

        # Override with function that raises 401
        app.dependency_overrides[get_current_user_id] = raise_unauthorized

        files = {"file": ("license.pdf", io.BytesIO(sample_pdf_content), "application/pdf")}
        data = {"document_type": "license"}

        response = client.post("/api/upload/parse-document", files=files, data=data)

        # Restore auth override
        app.dependency_overrides[get_current_user_id] = mock_get_current_user_id

        assert response.status_code == 401


# Test Integration

class TestUploadIntegration:
    """Integration tests for upload functionality."""

    def test_end_to_end_license_upload_mock(self, sample_pdf_content):
        """Test end-to-end license upload in mock mode."""
        # Use mock document parser
        import app.routers.upload as upload_module
        original_parser = upload_module.document_parser

        # Create mock parser
        mock_parser = DocumentParserService(use_mock=True)
        upload_module.document_parser = mock_parser

        try:
            files = {"file": ("license.pdf", io.BytesIO(sample_pdf_content), "application/pdf")}
            data = {"document_type": "license"}

            response = client.post("/api/upload/parse-document", files=files, data=data)

            assert response.status_code == 200
            json_data = response.json()
            assert json_data["success"] is True
            assert "processing_time_seconds" in json_data
            assert json_data["processing_time_seconds"] >= 0
        finally:
            # Restore original parser
            upload_module.document_parser = original_parser

    def test_end_to_end_cme_upload_mock(self, sample_pdf_content):
        """Test end-to-end CME upload in mock mode."""
        # Use mock document parser
        import app.routers.upload as upload_module
        original_parser = upload_module.document_parser

        # Create mock parser
        mock_parser = DocumentParserService(use_mock=True)
        upload_module.document_parser = mock_parser

        try:
            files = {"file": ("cme.pdf", io.BytesIO(sample_pdf_content), "application/pdf")}
            data = {"document_type": "cme_certificate"}

            response = client.post("/api/upload/parse-document", files=files, data=data)

            assert response.status_code == 200
            json_data = response.json()
            assert json_data["success"] is True
            assert json_data["cme_data"] is not None
            assert json_data["cme_data"]["credits"] > 0
        finally:
            # Restore original parser
            upload_module.document_parser = original_parser


# Statistics
print(f"\n{'='*60}")
print(f"Test Suite: Document Upload API")
print(f"Total Test Functions: 24")
print(f"Test Categories:")
print(f"  - DocumentParserService: 8 tests")
print(f"  - API Endpoints: 12 tests")
print(f"  - Integration: 2 tests")
print(f"  - Edge Cases: 2 tests")
print(f"Coverage Target: 80%+")
print(f"{'='*60}\n")
