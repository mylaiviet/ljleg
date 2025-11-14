"""
Unit tests for User model.

Tests:
- User creation
- User properties
- User methods
- User validation

Author: Claude Code
Module: tests
"""

import pytest
from datetime import datetime
from app.models.user import User, UserRole
from app.core.security import hash_password


def test_create_user(db_session):
    """Test creating a user with valid data."""
    user = User(
        email="test@example.com",
        hashed_password=hash_password("TestPass123"),
        npi="1234567890",
        first_name="Test",
        last_name="User",
        role=UserRole.PROVIDER
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    assert user.id is not None
    assert user.email == "test@example.com"
    assert user.npi == "1234567890"
    assert user.first_name == "Test"
    assert user.last_name == "User"
    assert user.role == UserRole.PROVIDER
    assert user.is_active is True
    assert user.is_verified is False
    assert user.created_at is not None
    assert user.updated_at is not None
    assert user.last_login is None


def test_user_full_name(sample_user):
    """Test user full_name property."""
    assert sample_user.full_name == "Test User"


def test_user_to_dict_without_sensitive(sample_user):
    """Test user to_dict method without sensitive data."""
    user_dict = sample_user.to_dict(include_sensitive=False)

    assert user_dict["id"] == str(sample_user.id)
    assert user_dict["email"] == sample_user.email
    assert user_dict["first_name"] == sample_user.first_name
    assert user_dict["last_name"] == sample_user.last_name
    assert user_dict["role"] == sample_user.role.value
    assert user_dict["is_active"] is True
    assert user_dict["is_verified"] is False
    assert "npi" not in user_dict
    assert "metadata" not in user_dict
    assert "hashed_password" not in user_dict


def test_user_to_dict_with_sensitive(sample_user):
    """Test user to_dict method with sensitive data."""
    user_dict = sample_user.to_dict(include_sensitive=True)

    assert user_dict["npi"] == sample_user.npi
    assert "metadata" in user_dict
    assert "hashed_password" not in user_dict


def test_user_repr(sample_user):
    """Test user __repr__ method doesn't leak PHI."""
    repr_str = repr(sample_user)

    assert "User" in repr_str
    assert str(sample_user.id) in repr_str
    assert sample_user.role.value in repr_str
    # Ensure no PHI in repr
    assert sample_user.email not in repr_str
    assert sample_user.npi not in repr_str
    assert sample_user.first_name not in repr_str


def test_user_provider_role(sample_user):
    """Test user with provider role."""
    assert sample_user.role == UserRole.PROVIDER


def test_user_admin_role(sample_admin):
    """Test user with admin role."""
    assert sample_admin.role == UserRole.ADMIN


def test_user_timestamps(sample_user):
    """Test user timestamps are set correctly."""
    assert isinstance(sample_user.created_at, datetime)
    assert isinstance(sample_user.updated_at, datetime)
    assert sample_user.created_at <= sample_user.updated_at


def test_user_unique_email(db_session, sample_user):
    """Test that duplicate email is not allowed."""
    duplicate_user = User(
        email=sample_user.email,  # Same email
        hashed_password=hash_password("AnotherPass123"),
        npi="9999999999",  # Different NPI
        first_name="Another",
        last_name="User",
        role=UserRole.PROVIDER
    )
    db_session.add(duplicate_user)

    with pytest.raises(Exception):  # SQLAlchemy will raise IntegrityError
        db_session.commit()


def test_user_unique_npi(db_session, sample_user):
    """Test that duplicate NPI is not allowed."""
    duplicate_user = User(
        email="another@example.com",  # Different email
        hashed_password=hash_password("AnotherPass123"),
        npi=sample_user.npi,  # Same NPI
        first_name="Another",
        last_name="User",
        role=UserRole.PROVIDER
    )
    db_session.add(duplicate_user)

    with pytest.raises(Exception):  # SQLAlchemy will raise IntegrityError
        db_session.commit()


def test_inactive_user(inactive_user):
    """Test inactive user has is_active=False."""
    assert inactive_user.is_active is False


def test_verified_user(sample_admin):
    """Test verified user has is_verified=True."""
    assert sample_admin.is_verified is True
