"""
Unit tests for Authentication Service.

Tests:
- User registration
- User authentication
- Token generation
- Token refresh
- User retrieval

Author: Claude Code
Module: tests
"""

import pytest
from fastapi import HTTPException
from app.services.auth_service import AuthService
from app.schemas.user import UserRegister, UserLogin
from app.core.security import verify_password, create_refresh_token


def test_register_user_success(db_session, sample_user_data):
    """Test successful user registration."""
    auth_service = AuthService(db_session)
    user_data = UserRegister(**sample_user_data)

    user = auth_service.register_user(user_data)

    assert user.id is not None
    assert user.email == sample_user_data["email"]
    assert user.npi_decrypted == sample_user_data["npi"]
    assert user.first_name == sample_user_data["first_name"]
    assert user.last_name == sample_user_data["last_name"]
    assert user.is_active is True
    assert verify_password(sample_user_data["password"], user.hashed_password)


def test_register_user_duplicate_email(db_session, sample_user, sample_user_data):
    """Test registration with duplicate email fails."""
    auth_service = AuthService(db_session)
    # Use same email as sample_user
    duplicate_data = sample_user_data.copy()
    duplicate_data["npi"] = "9999999999"  # Different NPI
    user_data = UserRegister(**duplicate_data)

    with pytest.raises(HTTPException) as exc_info:
        auth_service.register_user(user_data)

    assert exc_info.value.status_code == 400
    assert "Email already registered" in str(exc_info.value.detail)


def test_register_user_duplicate_npi(db_session, sample_user, sample_user_data):
    """Test registration with duplicate NPI fails."""
    auth_service = AuthService(db_session)
    # Use same NPI as sample_user
    duplicate_data = sample_user_data.copy()
    duplicate_data["email"] = "different@example.com"  # Different email
    user_data = UserRegister(**duplicate_data)

    with pytest.raises(HTTPException) as exc_info:
        auth_service.register_user(user_data)

    assert exc_info.value.status_code == 400
    assert "NPI already registered" in str(exc_info.value.detail)


def test_authenticate_user_success(db_session, sample_user, sample_user_data):
    """Test successful user authentication."""
    auth_service = AuthService(db_session)
    login_data = UserLogin(
        email=sample_user_data["email"],
        password=sample_user_data["password"]
    )

    authenticated_user = auth_service.authenticate_user(login_data)

    assert authenticated_user is not None
    assert authenticated_user.id == sample_user.id
    assert authenticated_user.email == sample_user.email


def test_authenticate_user_wrong_password(db_session, sample_user, sample_user_data):
    """Test authentication with wrong password fails."""
    auth_service = AuthService(db_session)
    login_data = UserLogin(
        email=sample_user_data["email"],
        password="WrongPassword123"
    )

    authenticated_user = auth_service.authenticate_user(login_data)

    assert authenticated_user is None


def test_authenticate_user_nonexistent_email(db_session):
    """Test authentication with non-existent email fails."""
    auth_service = AuthService(db_session)
    login_data = UserLogin(
        email="nonexistent@example.com",
        password="TestPass123"
    )

    authenticated_user = auth_service.authenticate_user(login_data)

    assert authenticated_user is None


def test_authenticate_inactive_user(db_session, inactive_user):
    """Test authentication with inactive user fails."""
    auth_service = AuthService(db_session)
    login_data = UserLogin(
        email=inactive_user.email,
        password="InactivePass123"
    )

    authenticated_user = auth_service.authenticate_user(login_data)

    assert authenticated_user is None


def test_login_success(db_session, sample_user, sample_user_data):
    """Test successful login returns tokens."""
    auth_service = AuthService(db_session)
    login_data = UserLogin(
        email=sample_user_data["email"],
        password=sample_user_data["password"]
    )

    token_response = auth_service.login(login_data)

    assert token_response.access_token is not None
    assert token_response.refresh_token is not None
    assert token_response.token_type == "bearer"
    assert token_response.expires_in > 0


def test_login_failure(db_session, sample_user):
    """Test login with wrong credentials raises exception."""
    auth_service = AuthService(db_session)
    login_data = UserLogin(
        email=sample_user.email,
        password="WrongPassword123"
    )

    with pytest.raises(HTTPException) as exc_info:
        auth_service.login(login_data)

    assert exc_info.value.status_code == 401
    assert "Incorrect email or password" in str(exc_info.value.detail)


def test_refresh_access_token_success(db_session, sample_user):
    """Test successful token refresh."""
    auth_service = AuthService(db_session)
    refresh_token = create_refresh_token(data={"sub": str(sample_user.id)})

    token_response = auth_service.refresh_access_token(refresh_token)

    assert token_response.access_token is not None
    assert token_response.refresh_token is not None
    assert token_response.token_type == "bearer"


def test_refresh_access_token_invalid(db_session):
    """Test token refresh with invalid token fails."""
    auth_service = AuthService(db_session)
    invalid_token = "invalid.token.here"

    with pytest.raises(HTTPException) as exc_info:
        auth_service.refresh_access_token(invalid_token)

    assert exc_info.value.status_code == 401


def test_refresh_access_token_nonexistent_user(db_session):
    """Test token refresh with non-existent user fails."""
    auth_service = AuthService(db_session)
    # Create token for non-existent user
    refresh_token = create_refresh_token(data={"sub": "00000000-0000-0000-0000-000000000000"})

    with pytest.raises(HTTPException) as exc_info:
        auth_service.refresh_access_token(refresh_token)

    assert exc_info.value.status_code == 401
    assert "User not found" in str(exc_info.value.detail)


def test_get_user_by_id(db_session, sample_user):
    """Test getting user by ID."""
    auth_service = AuthService(db_session)

    user = auth_service.get_user_by_id(str(sample_user.id))

    assert user is not None
    assert user.id == sample_user.id


def test_get_user_by_id_not_found(db_session):
    """Test getting non-existent user by ID returns None."""
    auth_service = AuthService(db_session)

    user = auth_service.get_user_by_id("00000000-0000-0000-0000-000000000000")

    assert user is None


def test_get_current_user_success(db_session, sample_user):
    """Test getting current user."""
    auth_service = AuthService(db_session)

    user = auth_service.get_current_user(str(sample_user.id))

    assert user is not None
    assert user.id == sample_user.id


def test_get_current_user_not_found(db_session):
    """Test getting current user with invalid ID raises exception."""
    auth_service = AuthService(db_session)

    with pytest.raises(HTTPException) as exc_info:
        auth_service.get_current_user("00000000-0000-0000-0000-000000000000")

    assert exc_info.value.status_code == 404


def test_get_current_user_inactive(db_session, inactive_user):
    """Test getting inactive current user raises exception."""
    auth_service = AuthService(db_session)

    with pytest.raises(HTTPException) as exc_info:
        auth_service.get_current_user(str(inactive_user.id))

    assert exc_info.value.status_code == 403
    assert "inactive" in str(exc_info.value.detail).lower()
