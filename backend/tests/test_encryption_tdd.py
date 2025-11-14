"""
TDD Integration Tests for Field-Level Encryption.

Following proper TDD methodology:
1. RED: Write failing test
2. GREEN: Make it pass
3. REFACTOR: Clean up

This tests the ACTUAL database integration, not mocks.

Author: Agent 2 (Secrets & Encryption Specialist)
Task: HIPAA-007 TDD Verification
"""

import pytest
import os
from cryptography.fernet import Fernet
from sqlalchemy import text

# Set up test encryption key
TEST_FERNET_KEY = Fernet.generate_key().decode()
os.environ['ENCRYPTION_KEY'] = TEST_FERNET_KEY
os.environ['DATABASE_URL'] = os.environ.get('DATABASE_URL', 'postgresql://postgres:postgres@localhost:5432/credentialmate')


class TestUserEncryptionIntegration:
    """Integration tests for User model with encrypted PHI fields."""

    def test_user_table_has_encrypted_columns(self, db_session):
        """
        TDD Step 1: Verify encrypted columns exist in database.

        Expected: FAIL if migration not run
        After migration: PASS
        """
        # Query database schema
        result = db_session.execute(text("""
            SELECT column_name, data_type
            FROM information_schema.columns
            WHERE table_name = 'users'
            AND column_name IN ('npi_encrypted', 'ssn_encrypted')
            ORDER BY column_name
        """))

        columns = {row[0]: row[1] for row in result}

        # Assert encrypted columns exist
        assert 'npi_encrypted' in columns, "npi_encrypted column missing - run migration!"
        assert 'ssn_encrypted' in columns, "ssn_encrypted column missing - run migration!"

        # Assert correct data type (bytea = binary)
        assert columns['npi_encrypted'] == 'bytea', "npi_encrypted should be bytea"
        assert columns['ssn_encrypted'] == 'bytea', "ssn_encrypted should be bytea"

    def test_create_user_with_encrypted_npi(self, db_session):
        """
        TDD Step 2: Test creating user with encrypted NPI.

        Expected: FAIL if User model doesn't have npi_decrypted property
        After implementation: PASS
        """
        from app.models.user import User, UserRole

        # Create user with encrypted NPI
        user = User(
            email=f"test_npi_{os.urandom(4).hex()}@example.com",
            hashed_password="hashed_password_123",
            first_name="Test",
            last_name="Doctor",
            role=UserRole.PROVIDER
        )

        # Set NPI using encrypted property
        user.npi_decrypted = "1234567890"

        db_session.add(user)
        db_session.commit()
        db_session.refresh(user)

        # Verify NPI is encrypted in database (binary data)
        assert user.npi_encrypted is not None
        assert isinstance(user.npi_encrypted, bytes)
        assert len(user.npi_encrypted) > 10  # Encrypted data is longer

        # Verify plain text NPI is NOT in encrypted data
        assert b"1234567890" not in user.npi_encrypted

    def test_decrypt_npi_from_database(self, db_session):
        """
        TDD Step 3: Test decrypting NPI from database.

        Expected: FAIL if decryption doesn't work
        After implementation: PASS
        """
        from app.models.user import User, UserRole

        # Create and save user
        user = User(
            email=f"test_decrypt_{os.urandom(4).hex()}@example.com",
            hashed_password="hashed_password_123",
            first_name="Test",
            last_name="Doctor",
            role=UserRole.PROVIDER
        )
        user.npi_decrypted = "9876543210"

        db_session.add(user)
        db_session.commit()
        user_id = user.id

        # Clear session to force fresh query
        db_session.expire_all()

        # Query user back from database
        found_user = db_session.query(User).filter_by(id=user_id).first()

        assert found_user is not None
        assert found_user.npi_decrypted == "9876543210"

    def test_query_user_without_accessing_encrypted_fields(self, db_session):
        """
        TDD Step 4: Test querying user without triggering decryption.

        This tests that SQLAlchemy can query User even if we don't
        access the encrypted fields.

        Expected: FAIL if schema mismatch
        After migration: PASS
        """
        from app.models.user import User, UserRole

        # Create user
        user = User(
            email=f"test_query_{os.urandom(4).hex()}@example.com",
            hashed_password="hashed_password_123",
            first_name="Query",
            last_name="Test",
            role=UserRole.PROVIDER
        )
        user.npi_decrypted = "5555555555"

        db_session.add(user)
        db_session.commit()

        # Query without accessing encrypted fields
        found = db_session.query(User).filter_by(email=user.email).first()

        assert found is not None
        assert found.first_name == "Query"
        assert found.last_name == "Test"
        # Don't access npi_decrypted - just verify query works

    def test_ssn_encryption_with_dashes(self, db_session):
        """
        TDD Step 5: Test SSN encryption with dash formatting.

        Expected: FAIL if SSN encryption not implemented
        After implementation: PASS
        """
        from app.models.user import User, UserRole

        user = User(
            email=f"test_ssn_{os.urandom(4).hex()}@example.com",
            hashed_password="hashed_password_123",
            first_name="SSN",
            last_name="Test",
            role=UserRole.PROVIDER
        )

        # Set SSN with dashes
        user.ssn_decrypted = "123-45-6789"

        db_session.add(user)
        db_session.commit()
        db_session.refresh(user)

        # Verify encrypted
        assert user.ssn_encrypted is not None
        assert isinstance(user.ssn_encrypted, bytes)
        assert b"123-45-6789" not in user.ssn_encrypted
        assert b"123456789" not in user.ssn_encrypted

        # Verify decryption returns formatted SSN
        assert user.ssn_decrypted == "123-45-6789"

    def test_ssn_encryption_without_dashes(self, db_session):
        """
        TDD Step 6: Test SSN encryption without dashes.

        Expected: PASS (should normalize to with-dashes format)
        """
        from app.models.user import User, UserRole

        user = User(
            email=f"test_ssn_nodash_{os.urandom(4).hex()}@example.com",
            hashed_password="hashed_password_123",
            first_name="SSN",
            last_name="NoDash",
            role=UserRole.PROVIDER
        )

        # Set SSN without dashes
        user.ssn_decrypted = "987654321"

        db_session.add(user)
        db_session.commit()
        db_session.refresh(user)

        # Verify decryption returns formatted SSN
        assert user.ssn_decrypted == "987-65-4321"

    def test_multiple_users_different_encrypted_values(self, db_session):
        """
        TDD Step 7: Test that same NPI encrypts to different values.

        This verifies that Fernet uses random IV, providing semantic security.

        Expected: PASS
        """
        from app.models.user import User, UserRole

        # Create two users with same NPI
        user1 = User(
            email=f"test_user1_{os.urandom(4).hex()}@example.com",
            hashed_password="hashed",
            first_name="User",
            last_name="One",
            role=UserRole.PROVIDER
        )
        user1.npi_decrypted = "1111111111"

        user2 = User(
            email=f"test_user2_{os.urandom(4).hex()}@example.com",
            hashed_password="hashed",
            first_name="User",
            last_name="Two",
            role=UserRole.PROVIDER
        )
        user2.npi_decrypted = "1111111111"

        db_session.add_all([user1, user2])
        db_session.commit()

        # Encrypted values should be different (random IV)
        assert user1.npi_encrypted != user2.npi_encrypted

        # But decrypted values should be same
        assert user1.npi_decrypted == user2.npi_decrypted == "1111111111"

    def test_update_encrypted_npi(self, db_session):
        """
        TDD Step 8: Test updating encrypted NPI.

        Expected: PASS
        """
        from app.models.user import User, UserRole

        # Create user
        user = User(
            email=f"test_update_{os.urandom(4).hex()}@example.com",
            hashed_password="hashed",
            first_name="Update",
            last_name="Test",
            role=UserRole.PROVIDER
        )
        user.npi_decrypted = "1111111111"

        db_session.add(user)
        db_session.commit()

        old_encrypted = user.npi_encrypted

        # Update NPI
        user.npi_decrypted = "2222222222"
        db_session.commit()

        # Verify encrypted value changed
        assert user.npi_encrypted != old_encrypted

        # Verify new value decrypts correctly
        assert user.npi_decrypted == "2222222222"

    def test_null_encrypted_fields(self, db_session):
        """
        TDD Step 9: Test that NULL encrypted fields work correctly.

        Expected: PASS
        """
        from app.models.user import User, UserRole

        # Create user without NPI or SSN
        user = User(
            email=f"test_null_{os.urandom(4).hex()}@example.com",
            hashed_password="hashed",
            first_name="No",
            last_name="PHI",
            role=UserRole.ADMIN  # Admins don't need NPI
        )

        db_session.add(user)
        db_session.commit()
        db_session.refresh(user)

        # Verify NULL fields
        assert user.npi_encrypted is None
        assert user.npi_decrypted is None
        assert user.ssn_encrypted is None
        assert user.ssn_decrypted is None


# Pytest fixtures
@pytest.fixture(scope="session")
def db_engine():
    """Create database engine for testing."""
    from sqlalchemy import create_engine
    from app.core.config import settings

    engine = create_engine(settings.DATABASE_URL)
    yield engine
    engine.dispose()


@pytest.fixture(scope="function")
def db_session(db_engine):
    """Create a new database session for each test."""
    from sqlalchemy.orm import sessionmaker

    Session = sessionmaker(bind=db_engine)
    session = Session()

    yield session

    # Rollback after each test
    session.rollback()
    session.close()
