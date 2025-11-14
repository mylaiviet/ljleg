"""
Pytest configuration and fixtures for CredentialMate tests.

Provides:
- Test database setup/teardown
- Test FastAPI client
- Sample user data fixtures
- Authentication token fixtures

Author: Claude Code
Module: tests
"""

import os
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import settings
from app.core.database import Base, get_db
from app.core.security import create_access_token, create_refresh_token
from app.models.user import User, UserRole
from app.core.security import hash_password
from main import app

# Use PostgreSQL test database (per ADR-002)
# Tests should use a separate test database to avoid affecting dev data
# Set TEST_DATABASE_URL environment variable or it will use DATABASE_URL with _test suffix

# Use test database URL if provided, otherwise derive from DATABASE_URL
test_db_url = os.getenv("TEST_DATABASE_URL")
if not test_db_url:
    # Derive test database URL from main DATABASE_URL
    if settings.DATABASE_URL:
        # Replace database name with test database name
        if "/" in settings.DATABASE_URL:
            base_url = settings.DATABASE_URL.rsplit("/", 1)[0]
            test_db_url = f"{base_url}/credentialmate_test"
        else:
            raise ValueError("Cannot derive test database URL from DATABASE_URL")
    else:
        raise ValueError("DATABASE_URL or TEST_DATABASE_URL must be set for tests")

engine = create_engine(
    test_db_url,
    pool_pre_ping=True,  # Verify connections before using
    pool_size=5,  # Smaller pool for tests
    max_overflow=10,
)

TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(scope="session", autouse=True)
def setup_test_database(request):
    """
    Set up the test database schema once for the entire test session.

    This fixture runs once at the start of the test session and creates
    all tables and indexes. Individual tests use transactions for isolation.

    Skipped for integration tests marked with pytest.mark.integration
    """
    # Skip for integration tests
    if 'integration' in request.keywords:
        yield
        return

    # Drop and recreate schema to ensure clean state
    with engine.begin() as conn:
        conn.exec_driver_sql("DROP SCHEMA IF EXISTS public CASCADE")
        conn.exec_driver_sql("CREATE SCHEMA public")

    # Create all tables and indexes
    # Use checkfirst=True to avoid errors if schema already exists
    # (can happen with pytest-xdist or interrupted test runs)
    Base.metadata.create_all(bind=engine, checkfirst=True)

    yield

    # Clean up after all tests
    with engine.begin() as conn:
        conn.exec_driver_sql("DROP SCHEMA IF EXISTS public CASCADE")
        conn.exec_driver_sql("CREATE SCHEMA public")


@pytest.fixture(scope="function")
def db_session():
    """
    Create a fresh database session for each test using transactions.

    This approach uses transaction rollback for test isolation, which is faster
    and more reliable than dropping/recreating the schema for each test.

    Yields:
        Database session
    """
    # Create a connection and begin a transaction
    connection = engine.connect()
    transaction = connection.begin()

    # Create a session bound to the connection
    session = TestingSessionLocal(bind=connection)

    try:
        yield session
    finally:
        session.close()
        # Roll back the transaction to undo all changes
        transaction.rollback()
        connection.close()


@pytest.fixture(scope="function")
def client(db_session):
    """
    Create a test client with database session override.

    Args:
        db_session: Database session fixture

    Yields:
        FastAPI TestClient
    """
    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db

    # Configure audit middleware to use test session factory
    # This ensures audit logs are written to the same test transaction
    # NOTE: We return the session directly (not create a new one) because
    # the middleware will call close() on it, which is harmless for our test session
    def test_session_factory():
        # Return the same session instance - closing it won't affect the test transaction
        # because we control the transaction rollback in the db_session fixture
        return db_session

    # Replace middleware with test-configured version
    # We need to rebuild the middleware stack before TestClient initializes
    from app.middleware.audit_middleware import AuditLoggingMiddleware

    # Remove existing middleware and clear the built middleware stack
    middleware_found = False
    for i, middleware in enumerate(list(app.user_middleware)):
        if middleware.cls.__name__ == "AuditLoggingMiddleware":
            app.user_middleware.pop(i)
            middleware_found = True
            break

    # Clear the middleware stack to allow rebuilding
    if hasattr(app, 'middleware_stack'):
        app.middleware_stack = None

    # Add middleware with test session factory
    if middleware_found:
        app.add_middleware(AuditLoggingMiddleware, session_factory=test_session_factory)

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()

    # Restore original middleware for next test
    if middleware_found:
        for i, middleware in enumerate(list(app.user_middleware)):
            if middleware.cls.__name__ == "AuditLoggingMiddleware":
                app.user_middleware.pop(i)
                break
        if hasattr(app, 'middleware_stack'):
            app.middleware_stack = None
        app.add_middleware(AuditLoggingMiddleware)


@pytest.fixture
def sample_user_data():
    """
    Sample user registration data.

    Returns:
        Dictionary with user data
    """
    return {
        "email": "test@example.com",
        "password": "TestPass123",
        "npi": "1234567890",
        "first_name": "Test",
        "last_name": "User",
        "role": "provider"
    }


@pytest.fixture
def sample_user(db_session, sample_user_data):
    """
    Create a sample user in the database.

    Args:
        db_session: Database session
        sample_user_data: Sample user data

    Returns:
        User object
    """
    user = User(
        email=sample_user_data["email"],
        hashed_password=hash_password(sample_user_data["password"]),
        first_name=sample_user_data["first_name"],
        last_name=sample_user_data["last_name"],
        role=UserRole.PROVIDER,
        is_active=True,
        is_verified=False
    )
    # Set encrypted NPI using property setter
    user.npi_decrypted = sample_user_data["npi"]
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


@pytest.fixture
def sample_admin_data():
    """
    Sample admin user registration data.

    Returns:
        Dictionary with admin user data
    """
    return {
        "email": "admin@example.com",
        "password": "AdminPass123",
        "npi": "9876543210",
        "first_name": "Admin",
        "last_name": "User",
        "role": "admin"
    }


@pytest.fixture
def sample_admin(db_session, sample_admin_data):
    """
    Create a sample admin user in the database.

    Args:
        db_session: Database session
        sample_admin_data: Sample admin data

    Returns:
        User object
    """
    user = User(
        email=sample_admin_data["email"],
        hashed_password=hash_password(sample_admin_data["password"]),
        first_name=sample_admin_data["first_name"],
        last_name=sample_admin_data["last_name"],
        role=UserRole.ADMIN,
        is_active=True,
        is_verified=True
    )
    # Set encrypted NPI using property setter
    user.npi_decrypted = sample_admin_data["npi"]
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


@pytest.fixture
def access_token(sample_user):
    """
    Create an access token for sample user.

    Args:
        sample_user: Sample user object

    Returns:
        JWT access token string
    """
    return create_access_token(data={"sub": str(sample_user.id), "email": sample_user.email})


@pytest.fixture
def refresh_token(sample_user):
    """
    Create a refresh token for sample user.

    Args:
        sample_user: Sample user object

    Returns:
        JWT refresh token string
    """
    return create_refresh_token(data={"sub": str(sample_user.id)})


@pytest.fixture
def auth_headers(access_token):
    """
    Create authorization headers with access token.

    Args:
        access_token: JWT access token

    Returns:
        Dictionary with Authorization header
    """
    return {"Authorization": f"Bearer {access_token}"}


@pytest.fixture
def inactive_user(db_session):
    """
    Create an inactive user in the database.

    Args:
        db_session: Database session

    Returns:
        User object
    """
    user = User(
        email="inactive@example.com",
        hashed_password=hash_password("InactivePass123"),
        first_name="Inactive",
        last_name="User",
        role=UserRole.PROVIDER,
        is_active=False,
        is_verified=False
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user
