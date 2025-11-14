"""
Unit tests for License API endpoints.

Tests (TDD RED phase - all should FAIL initially):
- POST /api/licenses
- GET /api/licenses
- GET /api/licenses/{id}
- PUT /api/licenses/{id}
- DELETE /api/licenses/{id}

Author: Claude Code
Module: tests
"""

import pytest
from datetime import date, timedelta


# ===== POST /api/licenses Tests =====

def test_create_license_success(client, sample_user, auth_headers):
    """Test successful license creation."""
    license_data = {
        "state": "CA",
        "license_number": "A123456",
        "license_type": "MD",
        "issue_date": "2020-01-15",
        "expiration_date": "2026-01-15",
        "status": "active",
        "renewal_cycle_months": 24
    }

    response = client.post("/api/licenses", json=license_data, headers=auth_headers)

    assert response.status_code == 201
    data = response.json()
    assert data["state"] == "CA"
    assert data["license_number"] == "A123456"
    assert data["license_type"] == "MD"
    assert data["status"] == "active"
    assert data["renewal_cycle_months"] == 24
    assert "id" in data
    assert data["user_id"] == str(sample_user.id)


def test_create_license_duplicate_state(client, sample_user, auth_headers):
    """Test creating license with duplicate state fails."""
    license_data = {
        "state": "TX",
        "license_number": "TX123456",
        "license_type": "MD",
        "issue_date": "2020-01-15",
        "expiration_date": "2026-01-15",
        "status": "active",
        "renewal_cycle_months": 24
    }

    # Create first license
    response1 = client.post("/api/licenses", json=license_data, headers=auth_headers)
    assert response1.status_code == 201

    # Try to create second license for same state
    license_data["license_number"] = "TX654321"
    response2 = client.post("/api/licenses", json=license_data, headers=auth_headers)

    assert response2.status_code == 400
    assert "state" in response2.json()["detail"].lower()


def test_create_license_invalid_state_code(client, auth_headers):
    """Test creating license with invalid state code fails."""
    license_data = {
        "state": "ZZ",  # Invalid state code
        "license_number": "123456",
        "license_type": "MD",
        "issue_date": "2020-01-15",
        "expiration_date": "2026-01-15",
        "status": "active",
        "renewal_cycle_months": 24
    }

    response = client.post("/api/licenses", json=license_data, headers=auth_headers)

    assert response.status_code == 422


def test_create_license_expiration_before_issue(client, auth_headers):
    """Test creating license with expiration before issue date fails."""
    license_data = {
        "state": "CA",
        "license_number": "123456",
        "license_type": "MD",
        "issue_date": "2026-01-15",
        "expiration_date": "2020-01-15",  # Before issue date
        "status": "active",
        "renewal_cycle_months": 24
    }

    response = client.post("/api/licenses", json=license_data, headers=auth_headers)

    assert response.status_code == 422


def test_create_license_invalid_status(client, auth_headers):
    """Test creating license with invalid status fails."""
    license_data = {
        "state": "CA",
        "license_number": "123456",
        "license_type": "MD",
        "issue_date": "2020-01-15",
        "expiration_date": "2026-01-15",
        "status": "invalid_status",
        "renewal_cycle_months": 24
    }

    response = client.post("/api/licenses", json=license_data, headers=auth_headers)

    assert response.status_code == 422


def test_create_license_unauthorized(client):
    """Test creating license without authentication fails."""
    license_data = {
        "state": "CA",
        "license_number": "123456",
        "license_type": "MD",
        "issue_date": "2020-01-15",
        "expiration_date": "2026-01-15",
        "status": "active",
        "renewal_cycle_months": 24
    }

    response = client.post("/api/licenses", json=license_data)

    assert response.status_code == 403


# ===== GET /api/licenses Tests =====

def test_list_licenses_empty(client, auth_headers):
    """Test listing licenses when user has none."""
    response = client.get("/api/licenses", headers=auth_headers)

    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) == 0


def test_list_licenses_with_data(client, sample_user, auth_headers):
    """Test listing licenses returns user's licenses."""
    # Create two licenses
    license_data_1 = {
        "state": "CA",
        "license_number": "CA123456",
        "license_type": "MD",
        "issue_date": "2020-01-15",
        "expiration_date": "2026-01-15",
        "status": "active",
        "renewal_cycle_months": 24
    }
    license_data_2 = {
        "state": "TX",
        "license_number": "TX123456",
        "license_type": "MD",
        "issue_date": "2021-03-01",
        "expiration_date": "2027-03-01",
        "status": "active",
        "renewal_cycle_months": 24
    }

    client.post("/api/licenses", json=license_data_1, headers=auth_headers)
    client.post("/api/licenses", json=license_data_2, headers=auth_headers)

    # List licenses
    response = client.get("/api/licenses", headers=auth_headers)

    assert response.status_code == 200
    data = response.json()
    assert len(data) == 2
    assert any(lic["state"] == "CA" for lic in data)
    assert any(lic["state"] == "TX" for lic in data)


def test_list_licenses_unauthorized(client):
    """Test listing licenses without authentication fails."""
    response = client.get("/api/licenses")

    assert response.status_code == 403


def test_list_licenses_only_own(client, sample_user, sample_admin, auth_headers):
    """Test users only see their own licenses."""
    # Create license for sample_user
    license_data = {
        "state": "CA",
        "license_number": "CA123456",
        "license_type": "MD",
        "issue_date": "2020-01-15",
        "expiration_date": "2026-01-15",
        "status": "active",
        "renewal_cycle_months": 24
    }
    client.post("/api/licenses", json=license_data, headers=auth_headers)

    # List licenses (should only see sample_user's license)
    response = client.get("/api/licenses", headers=auth_headers)

    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert all(lic["user_id"] == str(sample_user.id) for lic in data)


# ===== GET /api/licenses/{id} Tests =====

def test_get_license_by_id_success(client, auth_headers):
    """Test getting license by ID."""
    # Create license
    license_data = {
        "state": "CA",
        "license_number": "CA123456",
        "license_type": "MD",
        "issue_date": "2020-01-15",
        "expiration_date": "2026-01-15",
        "status": "active",
        "renewal_cycle_months": 24
    }
    create_response = client.post("/api/licenses", json=license_data, headers=auth_headers)
    license_id = create_response.json()["id"]

    # Get license by ID
    response = client.get(f"/api/licenses/{license_id}", headers=auth_headers)

    assert response.status_code == 200
    data = response.json()
    assert data["id"] == license_id
    assert data["state"] == "CA"


def test_get_license_not_found(client, auth_headers):
    """Test getting non-existent license returns 404."""
    fake_id = "00000000-0000-0000-0000-000000000000"
    response = client.get(f"/api/licenses/{fake_id}", headers=auth_headers)

    assert response.status_code == 404


def test_get_license_unauthorized(client):
    """Test getting license without authentication fails."""
    fake_id = "00000000-0000-0000-0000-000000000000"
    response = client.get(f"/api/licenses/{fake_id}")

    assert response.status_code == 403


# ===== PUT /api/licenses/{id} Tests =====

def test_update_license_success(client, auth_headers):
    """Test updating license."""
    # Create license
    license_data = {
        "state": "CA",
        "license_number": "CA123456",
        "license_type": "MD",
        "issue_date": "2020-01-15",
        "expiration_date": "2026-01-15",
        "status": "active",
        "renewal_cycle_months": 24
    }
    create_response = client.post("/api/licenses", json=license_data, headers=auth_headers)
    license_id = create_response.json()["id"]

    # Update license
    update_data = {
        "state": "CA",
        "license_number": "CA123456",
        "license_type": "MD",
        "issue_date": "2020-01-15",
        "expiration_date": "2028-01-15",  # Extended expiration
        "status": "active",
        "renewal_cycle_months": 24
    }
    response = client.put(f"/api/licenses/{license_id}", json=update_data, headers=auth_headers)

    assert response.status_code == 200
    data = response.json()
    assert data["expiration_date"] == "2028-01-15"


def test_update_license_not_found(client, auth_headers):
    """Test updating non-existent license returns 404."""
    fake_id = "00000000-0000-0000-0000-000000000000"
    update_data = {
        "state": "CA",
        "license_number": "CA123456",
        "license_type": "MD",
        "issue_date": "2020-01-15",
        "expiration_date": "2028-01-15",
        "status": "active",
        "renewal_cycle_months": 24
    }
    response = client.put(f"/api/licenses/{fake_id}", json=update_data, headers=auth_headers)

    assert response.status_code == 404


def test_update_license_unauthorized(client):
    """Test updating license without authentication fails."""
    fake_id = "00000000-0000-0000-0000-000000000000"
    update_data = {
        "state": "CA",
        "license_number": "CA123456",
        "license_type": "MD",
        "issue_date": "2020-01-15",
        "expiration_date": "2028-01-15",
        "status": "active",
        "renewal_cycle_months": 24
    }
    response = client.put(f"/api/licenses/{fake_id}", json=update_data)

    assert response.status_code == 403


# ===== DELETE /api/licenses/{id} Tests =====

def test_delete_license_success(client, auth_headers):
    """Test deleting license."""
    # Create license
    license_data = {
        "state": "CA",
        "license_number": "CA123456",
        "license_type": "MD",
        "issue_date": "2020-01-15",
        "expiration_date": "2026-01-15",
        "status": "active",
        "renewal_cycle_months": 24
    }
    create_response = client.post("/api/licenses", json=license_data, headers=auth_headers)
    license_id = create_response.json()["id"]

    # Delete license
    response = client.delete(f"/api/licenses/{license_id}", headers=auth_headers)

    assert response.status_code == 204

    # Verify deleted
    get_response = client.get(f"/api/licenses/{license_id}", headers=auth_headers)
    assert get_response.status_code == 404


def test_delete_license_not_found(client, auth_headers):
    """Test deleting non-existent license returns 404."""
    fake_id = "00000000-0000-0000-0000-000000000000"
    response = client.delete(f"/api/licenses/{fake_id}", headers=auth_headers)

    assert response.status_code == 404


def test_delete_license_unauthorized(client):
    """Test deleting license without authentication fails."""
    fake_id = "00000000-0000-0000-0000-000000000000"
    response = client.delete(f"/api/licenses/{fake_id}")

    assert response.status_code == 403


# ===== Integration Tests =====

def test_full_license_crud_flow(client, auth_headers):
    """Test complete CRUD flow for licenses."""
    # Create
    license_data = {
        "state": "CA",
        "license_number": "CA123456",
        "license_type": "MD",
        "issue_date": "2020-01-15",
        "expiration_date": "2026-01-15",
        "status": "active",
        "renewal_cycle_months": 24
    }
    create_response = client.post("/api/licenses", json=license_data, headers=auth_headers)
    assert create_response.status_code == 201
    license_id = create_response.json()["id"]

    # Read
    get_response = client.get(f"/api/licenses/{license_id}", headers=auth_headers)
    assert get_response.status_code == 200

    # Update
    update_data = license_data.copy()
    update_data["status"] = "expired"
    update_response = client.put(f"/api/licenses/{license_id}", json=update_data, headers=auth_headers)
    assert update_response.status_code == 200
    assert update_response.json()["status"] == "expired"

    # Delete
    delete_response = client.delete(f"/api/licenses/{license_id}", headers=auth_headers)
    assert delete_response.status_code == 204


def test_multi_state_licenses(client, auth_headers):
    """Test user can have licenses in multiple states."""
    states = ["CA", "TX", "NY", "FL"]

    for state in states:
        license_data = {
            "state": state,
            "license_number": f"{state}123456",
            "license_type": "MD",
            "issue_date": "2020-01-15",
            "expiration_date": "2026-01-15",
            "status": "active",
            "renewal_cycle_months": 24
        }
        response = client.post("/api/licenses", json=license_data, headers=auth_headers)
        assert response.status_code == 201

    # List all licenses
    list_response = client.get("/api/licenses", headers=auth_headers)
    assert list_response.status_code == 200
    licenses = list_response.json()
    assert len(licenses) == 4
    assert set(lic["state"] for lic in licenses) == set(states)
