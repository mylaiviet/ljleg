"""
Tests for Delegation API endpoints.

Following TDD RED phase: These tests are written BEFORE implementation.
They define the expected behavior of the delegation API.
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from uuid import uuid4

from main import app
from app.models.user import User, UserRole
from app.models.delegation import Delegation
from app.core.security import create_access_token


@pytest.fixture
def provider_user(db_session: Session):
    """Create a provider user for testing."""
    user = User(
        id=uuid4(),
        email="provider@example.com",
        first_name="John",
        last_name="Smith",
        hashed_password="$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewY5GyWAhqKHxDAe",  # "password123"
        role=UserRole.PROVIDER,
        npi="1234567890",
        metadata={}
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


@pytest.fixture
def provider_token(provider_user):
    """Create JWT token for provider."""
    return create_access_token({"sub": str(provider_user.id)})


@pytest.fixture
def delegate_user(db_session: Session):
    """Create a delegate user for testing."""
    user = User(
        id=uuid4(),
        email="delegate@example.com",
        first_name="Mary",
        last_name="Johnson",
        hashed_password="$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewY5GyWAhqKHxDAe",
        role=UserRole.DELEGATE,
        metadata={}
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


@pytest.fixture
def delegate_token(delegate_user):
    """Create JWT token for delegate."""
    return create_access_token({"sub": str(delegate_user.id)})


class TestAssignDelegate:
    """Tests for POST /api/delegation/assign endpoint."""

    def test_assign_delegate_success(self, client: TestClient, provider_token: str, db_session: Session):
        """Test successful delegation assignment."""
        response = client.post(
            "/api/delegation/assign",
            headers={"Authorization": f"Bearer {provider_token}"},
            json={
                "delegate_email": "assistant@example.com",
                "delegate_name": "Mary Johnson",
                "permissions": ["view_licenses", "manage_cme"]
            }
        )

        assert response.status_code == 201
        data = response.json()
        assert data["delegate_email"] == "assistant@example.com"
        assert data["delegate_name"] == "Mary Johnson"
        assert "view_licenses" in data["permissions"]
        assert "manage_cme" in data["permissions"]
        assert "id" in data
        assert "provider_id" in data
        assert "created_at" in data

    def test_assign_delegate_duplicate(self, client: TestClient, provider_token: str, db_session: Session, provider_user: User):
        """Test assigning same delegate twice fails."""
        # First assignment
        client.post(
            "/api/delegation/assign",
            headers={"Authorization": f"Bearer {provider_token}"},
            json={
                "delegate_email": "assistant@example.com",
                "delegate_name": "Mary Johnson",
                "permissions": ["view_licenses"]
            }
        )

        # Second assignment (should fail)
        response = client.post(
            "/api/delegation/assign",
            headers={"Authorization": f"Bearer {provider_token}"},
            json={
                "delegate_email": "assistant@example.com",
                "delegate_name": "Mary Johnson",
                "permissions": ["manage_cme"]
            }
        )

        assert response.status_code == 400
        assert "already assigned" in response.json()["detail"].lower()

    def test_assign_delegate_invalid_permissions(self, client: TestClient, provider_token: str):
        """Test assigning delegate with invalid permissions fails."""
        response = client.post(
            "/api/delegation/assign",
            headers={"Authorization": f"Bearer {provider_token}"},
            json={
                "delegate_email": "assistant@example.com",
                "delegate_name": "Mary Johnson",
                "permissions": ["invalid_permission", "delete_everything"]
            }
        )

        assert response.status_code == 422

    def test_assign_delegate_empty_permissions(self, client: TestClient, provider_token: str):
        """Test assigning delegate with no permissions fails."""
        response = client.post(
            "/api/delegation/assign",
            headers={"Authorization": f"Bearer {provider_token}"},
            json={
                "delegate_email": "assistant@example.com",
                "delegate_name": "Mary Johnson",
                "permissions": []
            }
        )

        assert response.status_code == 422

    def test_assign_delegate_invalid_email(self, client: TestClient, provider_token: str):
        """Test assigning delegate with invalid email fails."""
        response = client.post(
            "/api/delegation/assign",
            headers={"Authorization": f"Bearer {provider_token}"},
            json={
                "delegate_email": "not-an-email",
                "delegate_name": "Mary Johnson",
                "permissions": ["view_licenses"]
            }
        )

        assert response.status_code == 422

    def test_assign_delegate_unauthorized(self, client: TestClient):
        """Test assigning delegate without authentication fails."""
        response = client.post(
            "/api/delegation/assign",
            json={
                "delegate_email": "assistant@example.com",
                "delegate_name": "Mary Johnson",
                "permissions": ["view_licenses"]
            }
        )

        assert response.status_code == 401

    def test_assign_delegate_as_delegate_forbidden(self, client: TestClient, delegate_token: str):
        """Test delegate cannot create delegations."""
        response = client.post(
            "/api/delegation/assign",
            headers={"Authorization": f"Bearer {delegate_token}"},
            json={
                "delegate_email": "another@example.com",
                "delegate_name": "Someone Else",
                "permissions": ["view_licenses"]
            }
        )

        assert response.status_code == 403


class TestRevokeDelegation:
    """Tests for DELETE /api/delegation/revoke/{delegation_id} endpoint."""

    def test_revoke_delegation_success(self, client: TestClient, provider_token: str, provider_user: User, db_session: Session):
        """Test successful delegation revocation."""
        # First create a delegation
        delegation = Delegation(
            id=uuid4(),
            provider_id=provider_user.id,
            delegate_email="assistant@example.com",
            delegate_name="Mary Johnson",
            permissions=["view_licenses"]
        )
        db_session.add(delegation)
        db_session.commit()

        # Revoke it
        response = client.delete(
            f"/api/delegation/revoke/{delegation.id}",
            headers={"Authorization": f"Bearer {provider_token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["message"] == "Delegation revoked successfully"
        assert data["delegation_id"] == str(delegation.id)

        # Verify it's deleted
        db_session.refresh(delegation)
        assert db_session.query(Delegation).filter(Delegation.id == delegation.id).first() is None

    def test_revoke_delegation_not_found(self, client: TestClient, provider_token: str):
        """Test revoking non-existent delegation fails."""
        fake_id = uuid4()
        response = client.delete(
            f"/api/delegation/revoke/{fake_id}",
            headers={"Authorization": f"Bearer {provider_token}"}
        )

        assert response.status_code == 404

    def test_revoke_delegation_not_owner(self, client: TestClient, delegate_token: str, provider_user: User, db_session: Session):
        """Test user cannot revoke another user's delegation."""
        # Create delegation owned by provider
        delegation = Delegation(
            id=uuid4(),
            provider_id=provider_user.id,
            delegate_email="assistant@example.com",
            delegate_name="Mary Johnson",
            permissions=["view_licenses"]
        )
        db_session.add(delegation)
        db_session.commit()

        # Try to revoke as different user
        response = client.delete(
            f"/api/delegation/revoke/{delegation.id}",
            headers={"Authorization": f"Bearer {delegate_token}"}
        )

        assert response.status_code == 403

    def test_revoke_delegation_unauthorized(self, client: TestClient):
        """Test revoking delegation without authentication fails."""
        fake_id = uuid4()
        response = client.delete(f"/api/delegation/revoke/{fake_id}")

        assert response.status_code == 401


class TestListDelegations:
    """Tests for GET /api/delegation/delegations endpoint."""

    def test_list_delegations_success(self, client: TestClient, provider_token: str, provider_user: User, db_session: Session):
        """Test listing delegations for provider."""
        # Create some delegations
        delegation1 = Delegation(
            id=uuid4(),
            provider_id=provider_user.id,
            delegate_email="assistant1@example.com",
            delegate_name="Mary Johnson",
            permissions=["view_licenses", "manage_cme"]
        )
        delegation2 = Delegation(
            id=uuid4(),
            provider_id=provider_user.id,
            delegate_email="assistant2@example.com",
            delegate_name="John Doe",
            permissions=["view_compliance"]
        )
        db_session.add_all([delegation1, delegation2])
        db_session.commit()

        response = client.get(
            "/api/delegation/delegations",
            headers={"Authorization": f"Bearer {provider_token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 2
        assert len(data["delegations"]) == 2

        # Check delegation structure
        del1 = data["delegations"][0]
        assert "id" in del1
        assert "delegate_email" in del1
        assert "delegate_name" in del1
        assert "permissions" in del1
        assert "provider_name" in del1

    def test_list_delegations_empty(self, client: TestClient, provider_token: str):
        """Test listing delegations when none exist."""
        response = client.get(
            "/api/delegation/delegations",
            headers={"Authorization": f"Bearer {provider_token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 0
        assert len(data["delegations"]) == 0

    def test_list_delegations_unauthorized(self, client: TestClient):
        """Test listing delegations without authentication fails."""
        response = client.get("/api/delegation/delegations")

        assert response.status_code == 401

    def test_list_delegations_only_own(self, client: TestClient, provider_token: str, provider_user: User, db_session: Session):
        """Test user only sees their own delegations."""
        # Create delegation for current provider
        delegation_own = Delegation(
            id=uuid4(),
            provider_id=provider_user.id,
            delegate_email="assistant1@example.com",
            delegate_name="Mary Johnson",
            permissions=["view_licenses"]
        )

        # Create delegation for another provider
        other_provider = User(
            id=uuid4(),
            email="other_provider@example.com",
            first_name="Jane",
            last_name="Doe",
            hashed_password="hash",
            role=UserRole.PROVIDER,
            metadata={}
        )
        delegation_other = Delegation(
            id=uuid4(),
            provider_id=other_provider.id,
            delegate_email="assistant2@example.com",
            delegate_name="John Doe",
            permissions=["view_licenses"]
        )

        db_session.add_all([other_provider, delegation_own, delegation_other])
        db_session.commit()

        response = client.get(
            "/api/delegation/delegations",
            headers={"Authorization": f"Bearer {provider_token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 1  # Only own delegation
        assert data["delegations"][0]["delegate_email"] == "assistant1@example.com"


class TestAssignedProviders:
    """Tests for GET /api/delegation/assigned-providers endpoint."""

    def test_get_assigned_providers_success(self, client: TestClient, provider_user: User, delegate_token: str, db_session: Session):
        """Test delegate can see assigned providers."""
        # Create delegation
        delegation = Delegation(
            id=uuid4(),
            provider_id=provider_user.id,
            delegate_email="delegate@example.com",
            delegate_name="Mary Johnson",
            permissions=["view_licenses", "manage_cme"]
        )
        db_session.add(delegation)
        db_session.commit()

        response = client.get(
            "/api/delegation/assigned-providers",
            headers={"Authorization": f"Bearer {delegate_token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 1
        assert len(data["providers"]) == 1

        provider = data["providers"][0]
        assert provider["id"] == str(provider_user.id)
        assert provider["first_name"] == "John"
        assert provider["last_name"] == "Smith"
        assert provider["email"] == "provider@example.com"
        assert provider["npi"] == "1234567890"
        assert "view_licenses" in provider["permissions"]
        assert "delegation_id" in provider
        assert "delegated_at" in provider

    def test_get_assigned_providers_empty(self, client: TestClient, delegate_token: str):
        """Test delegate with no assignments gets empty list."""
        response = client.get(
            "/api/delegation/assigned-providers",
            headers={"Authorization": f"Bearer {delegate_token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 0
        assert len(data["providers"]) == 0

    def test_get_assigned_providers_unauthorized(self, client: TestClient):
        """Test getting assigned providers without authentication fails."""
        response = client.get("/api/delegation/assigned-providers")

        assert response.status_code == 401

    def test_get_assigned_providers_multiple(self, client: TestClient, delegate_token: str, db_session: Session):
        """Test delegate can see multiple assigned providers."""
        # Create multiple providers
        provider1 = User(
            id=uuid4(),
            email="provider1@example.com",
            first_name="John",
            last_name="Smith",
            hashed_password="hash",
            role=UserRole.PROVIDER,
            npi="1111111111",
            metadata={}
        )
        provider2 = User(
            id=uuid4(),
            email="provider2@example.com",
            first_name="Jane",
            last_name="Doe",
            hashed_password="hash",
            role=UserRole.PROVIDER,
            npi="2222222222",
            metadata={}
        )

        delegation1 = Delegation(
            id=uuid4(),
            provider_id=provider1.id,
            delegate_email="delegate@example.com",
            delegate_name="Mary Johnson",
            permissions=["view_licenses"]
        )
        delegation2 = Delegation(
            id=uuid4(),
            provider_id=provider2.id,
            delegate_email="delegate@example.com",
            delegate_name="Mary Johnson",
            permissions=["manage_cme"]
        )

        db_session.add_all([provider1, provider2, delegation1, delegation2])
        db_session.commit()

        response = client.get(
            "/api/delegation/assigned-providers",
            headers={"Authorization": f"Bearer {delegate_token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 2
        assert len(data["providers"]) == 2
