"""
Document Router Integration Tests - DOC-001 & DOC-003.

Tests for document management API endpoints using app.dependency_overrides.
Demonstrates KB-020: Protected Resources pattern (FastAPI best practice).

Endpoints tested:
- GET /api/documents - List documents with pagination and filters
- GET /api/documents/{id} - Get document details
- PATCH /api/documents/{id} - Update document status/metadata
- DELETE /api/documents/{id} - Delete document
- GET /api/documents/{id}/download - Download document file

Authentication: Uses conftest.py `client` fixture which:
1. Sets up mock database session
2. Creates real test user in DB
3. Overrides get_db dependency automatically
4. Ready to test protected endpoints

Author: Claude Code (Backend)
Module: tests
Session: 20251111-020229
Task: ISSUE-023 - Router integration test fixes (4-6 hours)
"""

import pytest
import uuid
from datetime import datetime, timedelta
from unittest.mock import patch, MagicMock

from app.models.document import Document, DocumentType, DocumentStatus
from app.core.security import get_current_user_id
from app.main import app


# ============================================================================
# AUTH OVERRIDE FIXTURE (KB-020: Protected Resources Pattern)
# ============================================================================

@pytest.fixture
def auth_client(client, sample_user):
    """
    Test client with authenticated user.

    Overrides get_current_user_id to return the sample_user from conftest.
    This is the PROPER way to test protected endpoints in FastAPI.

    Pattern: app.dependency_overrides[dependency] = override_function
    Docs: https://fastapi.tiangolo.com/advanced/testing-dependencies/
    """
    async def mock_get_current_user_id():
        return str(sample_user.id)

    app.dependency_overrides[get_current_user_id] = mock_get_current_user_id
    yield client
    app.dependency_overrides.clear()


# ============================================================================
# FIXTURES - TEST DOCUMENTS
# ============================================================================

@pytest.fixture
def sample_document(db_session, sample_user):
    """Create a sample document in the database."""
    doc = Document(
        id=str(uuid.uuid4()),
        user_id=sample_user.id,
        document_type=DocumentType.CME,
        document_status=DocumentStatus.PARSED,
        original_filename="CME_Certificate.pdf",
        stored_filename="stored_cme_12345.pdf",
        file_path="/storage/cme/stored_cme_12345.pdf",
        file_size_bytes=50000,
        mime_type="application/pdf",
        extracted_data={
            "title": "CME Certificate",
            "provider": "ACCME",
            "credits": 10.0,
            "completion_date": "2025-06-15"
        },
        confidence_score=0.95,
        parsing_method="hybrid",
        uploaded_by_name="Test User",
        uploaded_at=datetime.utcnow(),
        parsed_at=datetime.utcnow(),
        reviewed_at=None,
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow(),
        document_metadata={"source": "test"}
    )
    db_session.add(doc)
    db_session.commit()
    db_session.refresh(doc)
    return doc


@pytest.fixture
def sample_documents(db_session, sample_user):
    """Create multiple sample documents for list testing."""
    docs = []
    for i in range(5):
        doc = Document(
            id=str(uuid.uuid4()),
            user_id=sample_user.id,
            document_type=DocumentType.CME if i % 2 == 0 else DocumentType.MEDICAL_LICENSE,
            document_status=DocumentStatus.PARSED,
            original_filename=f"Document_{i}.pdf",
            stored_filename=f"stored_doc_{i}.pdf",
            file_path=f"/storage/doc_{i}.pdf",
            file_size_bytes=50000 + (i * 10000),
            mime_type="application/pdf",
            extracted_data={"title": f"Document {i}"},
            confidence_score=0.9 + (i * 0.01),
            parsing_method="hybrid",
            uploaded_by_name="Test User",
            uploaded_at=datetime.utcnow() - timedelta(days=i),
            parsed_at=datetime.utcnow(),
            reviewed_at=None,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow(),
            document_metadata={}
        )
        db_session.add(doc)
        docs.append(doc)
    db_session.commit()
    return docs


# ============================================================================
# TEST CLASS 1: LIST DOCUMENTS (GET /api/documents)
# ============================================================================

class TestListDocuments:
    """Test GET /api/documents endpoint."""

    def test_list_documents_requires_auth(self, client):
        """Test: Unauthenticated request is rejected."""
        response = client.get("/api/documents")
        assert response.status_code in [401, 403]

    def test_list_documents_authenticated_returns_empty(self, auth_client):
        """Test: Authenticated user gets empty list (no documents)."""
        response = auth_client.get("/api/documents")
        assert response.status_code == 200
        data = response.json()
        assert data["documents"] == []
        assert data["total"] == 0

    def test_list_documents_with_documents(self, auth_client, sample_documents):
        """Test: List documents returns user's documents."""
        response = auth_client.get("/api/documents")
        assert response.status_code == 200
        data = response.json()
        assert data["total"] == len(sample_documents)
        assert len(data["documents"]) == len(sample_documents)

    def test_list_documents_pagination(self, auth_client, sample_documents):
        """Test: Pagination parameters work correctly."""
        page_size = 2
        response = auth_client.get(f"/api/documents?page=1&page_size={page_size}")
        assert response.status_code == 200
        data = response.json()
        assert data["page"] == 1
        assert data["page_size"] == page_size
        assert len(data["documents"]) == page_size

    def test_list_documents_second_page(self, auth_client, sample_documents):
        """Test: Second page pagination."""
        page_size = 2
        response = auth_client.get(f"/api/documents?page=2&page_size={page_size}")
        assert response.status_code == 200
        data = response.json()
        assert data["page"] == 2
        assert len(data["documents"]) == page_size

    def test_list_documents_filter_by_type(self, auth_client, sample_documents):
        """Test: Filter by document type."""
        response = auth_client.get(f"/api/documents?document_type={DocumentType.CME.value}")
        assert response.status_code == 200
        data = response.json()
        # Should have 3 CME documents (indices 0, 2, 4)
        assert data["total"] == 3

    def test_list_documents_filter_by_status(self, auth_client, sample_documents):
        """Test: Filter by document status."""
        response = auth_client.get(f"/api/documents?document_status={DocumentStatus.PARSED.value}")
        assert response.status_code == 200
        data = response.json()
        assert data["total"] == len(sample_documents)

    def test_list_documents_search_by_filename(self, auth_client, sample_documents):
        """Test: Search documents by filename."""
        response = auth_client.get("/api/documents?search=Document_0")
        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 1
        assert "Document_0" in data["documents"][0]["original_filename"]


# ============================================================================
# TEST CLASS 2: GET DOCUMENT DETAILS (GET /api/documents/{id})
# ============================================================================

class TestGetDocumentDetails:
    """Test GET /api/documents/{id} endpoint."""

    def test_get_document_requires_auth(self, client, sample_document):
        """Test: Unauthenticated request is rejected."""
        response = client.get(f"/api/documents/{sample_document.id}")
        assert response.status_code in [401, 403]

    def test_get_document_returns_200(self, auth_client, sample_document):
        """Test: Get document returns 200 with correct data."""
        response = auth_client.get(f"/api/documents/{sample_document.id}")
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == sample_document.id
        assert data["original_filename"] == sample_document.original_filename
        assert data["document_type"] == sample_document.document_type.value
        assert data["confidence_score"] == 0.95

    def test_get_document_not_found_returns_404(self, auth_client):
        """Test: Non-existent document returns 404."""
        fake_id = str(uuid.uuid4())
        response = auth_client.get(f"/api/documents/{fake_id}")
        assert response.status_code == 404

    def test_get_document_unauthorized_access(self, auth_client, sample_user, db_session):
        """Test: Cannot access another user's document."""
        # Create document for different user
        other_user = MagicMock()
        other_user.id = uuid.uuid4()

        other_doc = Document(
            id=str(uuid.uuid4()),
            user_id=other_user.id,
            document_type=DocumentType.CME,
            document_status=DocumentStatus.PARSED,
            original_filename="Other_User_Doc.pdf",
            stored_filename="other_doc.pdf",
            file_path="/storage/other_doc.pdf",
            file_size_bytes=30000,
            mime_type="application/pdf",
            extracted_data={},
            confidence_score=0.9,
            parsing_method="hybrid",
            uploaded_by_name="Other User",
            uploaded_at=datetime.utcnow(),
            parsed_at=datetime.utcnow(),
            reviewed_at=None,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow(),
            document_metadata={}
        )
        db_session.add(other_doc)
        db_session.commit()

        # Try to access other user's document
        response = auth_client.get(f"/api/documents/{other_doc.id}")
        assert response.status_code == 404


# ============================================================================
# TEST CLASS 3: UPDATE DOCUMENT (PATCH /api/documents/{id})
# ============================================================================

class TestUpdateDocument:
    """Test PATCH /api/documents/{id} endpoint."""

    def test_update_document_requires_auth(self, client, sample_document):
        """Test: Unauthenticated request is rejected."""
        response = client.patch(
            f"/api/documents/{sample_document.id}",
            json={"document_status": DocumentStatus.REVIEWED.value}
        )
        assert response.status_code in [401, 403]

    def test_update_document_status_returns_200(self, auth_client, sample_document):
        """Test: Update document status returns 200."""
        response = auth_client.patch(
            f"/api/documents/{sample_document.id}",
            json={"document_status": DocumentStatus.REVIEWED.value}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == sample_document.id

    def test_update_document_metadata(self, auth_client, sample_document):
        """Test: Update document metadata."""
        new_metadata = {"custom_field": "custom_value"}
        response = auth_client.patch(
            f"/api/documents/{sample_document.id}",
            json={"document_metadata": new_metadata}
        )
        assert response.status_code == 200

    def test_update_nonexistent_document_returns_404(self, auth_client):
        """Test: Update non-existent document returns 404."""
        fake_id = str(uuid.uuid4())
        response = auth_client.patch(
            f"/api/documents/{fake_id}",
            json={"document_status": DocumentStatus.REVIEWED.value}
        )
        assert response.status_code == 404

    def test_update_extracted_data(self, auth_client, sample_document):
        """Test: Update extracted data."""
        new_data = {"title": "Updated Title", "credits": 15.0}
        response = auth_client.patch(
            f"/api/documents/{sample_document.id}",
            json={"extracted_data": new_data}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["extracted_data"]["title"] == "Updated Title"


# ============================================================================
# TEST CLASS 4: DELETE DOCUMENT (DELETE /api/documents/{id})
# ============================================================================

class TestDeleteDocument:
    """Test DELETE /api/documents/{id} endpoint."""

    def test_delete_document_requires_auth(self, client, sample_document):
        """Test: Unauthenticated request is rejected."""
        response = client.delete(f"/api/documents/{sample_document.id}")
        assert response.status_code in [401, 403]

    @patch('app.routers.documents.get_file_storage_service')
    def test_delete_document_returns_204(self, mock_get_storage, auth_client, sample_document):
        """Test: Delete document returns 204."""
        # Mock storage service to avoid actual file deletion
        mock_storage = MagicMock()
        mock_get_storage.return_value = mock_storage
        mock_storage.delete_file.return_value = True

        response = auth_client.delete(f"/api/documents/{sample_document.id}")
        assert response.status_code == 204

    def test_delete_nonexistent_document_returns_404(self, auth_client):
        """Test: Delete non-existent document returns 404."""
        fake_id = str(uuid.uuid4())
        response = auth_client.delete(f"/api/documents/{fake_id}")
        assert response.status_code == 404


# ============================================================================
# TEST CLASS 5: DOWNLOAD DOCUMENT (GET /api/documents/{id}/download)
# ============================================================================

class TestDownloadDocument:
    """Test GET /api/documents/{id}/download endpoint."""

    def test_download_document_requires_auth(self, client, sample_document):
        """Test: Unauthenticated request is rejected."""
        response = client.get(f"/api/documents/{sample_document.id}/download")
        assert response.status_code in [401, 403]

    @patch('app.routers.documents.get_file_storage_service')
    def test_download_document_local_storage(self, mock_get_storage, auth_client, sample_document):
        """Test: Download document returns file content (local storage)."""
        # Mock storage service
        mock_storage = MagicMock()
        mock_get_storage.return_value = mock_storage
        mock_storage.get_file.return_value = b"PDF content"

        response = auth_client.get(f"/api/documents/{sample_document.id}/download")
        assert response.status_code == 200
        # Should have attachment header
        assert "Content-Disposition" in response.headers
        assert "attachment" in response.headers["Content-Disposition"]

    @patch('app.routers.documents.get_s3_storage_service')
    def test_download_document_s3_storage(self, mock_get_s3_storage, auth_client, sample_document):
        """Test: Download document with S3 storage returns redirect."""
        with patch('app.routers.documents.settings.FILE_STORAGE_TYPE', 's3'):
            # Mock S3 storage service
            mock_s3_storage = MagicMock()
            mock_get_s3_storage.return_value = mock_s3_storage
            mock_s3_storage.generate_presigned_url.return_value = "https://s3.example.com/presigned-url"

            response = auth_client.get(f"/api/documents/{sample_document.id}/download", follow_redirects=False)
            # Should redirect (307 or 308)
            assert response.status_code in [307, 308]

    def test_download_nonexistent_document_returns_404(self, auth_client):
        """Test: Download non-existent document returns 404."""
        fake_id = str(uuid.uuid4())
        response = auth_client.get(f"/api/documents/{fake_id}/download")
        assert response.status_code == 404


# ============================================================================
# INTEGRATION TEST PATTERNS
# ============================================================================

class TestDocumentRouterIntegrationPatterns:
    """Test authentication and dependency override patterns."""

    def test_dependency_override_cleanup(self):
        """Test: Dependency overrides are properly cleaned up after fixture."""
        # After all auth_client tests, overrides should be empty
        assert len(app.dependency_overrides) == 0

    def test_isolation_between_users(self, auth_client, db_session, sample_user):
        """Test: Fixture isolation - each test gets its own data."""
        # Documents created in one test shouldn't be in another
        response = auth_client.get("/api/documents")
        assert response.status_code == 200
        data = response.json()
        # Should see no documents since we didn't create any in this test
        assert data["total"] == 0
