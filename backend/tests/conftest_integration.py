"""
Pytest fixtures for integration testing.

Provides fixtures that bypass authentication and database
to enable proper integration testing of business logic.

Author: DocOps (Backend)
Session: 20251109-105829
"""

import pytest
from unittest.mock import MagicMock
import uuid
from fastapi.testclient import TestClient


@pytest.fixture
def bypass_auth(monkeypatch):
    """
    Bypass authentication for testing.

    This fixture mocks the get_current_user_id dependency
    to return a test user ID without requiring actual auth.
    """
    test_user_id = str(uuid.UUID("12345678-1234-5678-1234-567812345678"))

    def mock_get_current_user_id():
        return test_user_id

    # Patch the dependency at module level
    from app.core import security
    monkeypatch.setattr(security, "get_current_user_id", lambda: test_user_id)

    return test_user_id


@pytest.fixture
def mock_db_with_user(monkeypatch):
    """
    Mock database with a test user.

    Returns a mock database session that includes a test user.
    """
    from app.models.user import User

    # Create mock user
    mock_user = MagicMock(spec=User)
    mock_user.id = uuid.UUID("12345678-1234-5678-1234-567812345678")
    mock_user.email = "test@example.com"
    mock_user.first_name = "Test"
    mock_user.last_name = "User"
    mock_user.full_name = "Test User"
    mock_user.is_active = True

    # Create mock DB session
    mock_db = MagicMock()
    mock_query = MagicMock()
    mock_query.filter.return_value.first.return_value = mock_user
    mock_db.query.return_value = mock_query

    # Mock get_db to return our mock session
    def mock_get_db():
        yield mock_db

    from app.core import database
    monkeypatch.setattr(database, "get_db", mock_get_db)

    return mock_db


@pytest.fixture
def test_client_with_auth(bypass_auth, mock_db_with_user):
    """
    FastAPI test client with authentication bypassed.

    Use this client for integration tests that need to test
    business logic without dealing with auth/DB setup.
    """
    from app.main import app
    return TestClient(app)
