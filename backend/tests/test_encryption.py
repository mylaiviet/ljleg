"""
Tests for field-level encryption service.

Tests cover:
- Encryption and decryption of PHI fields
- NPI validation and formatting
- SSN validation and formatting
- Error handling (invalid keys, corrupted data)
- Performance requirements (<10ms per operation)
- Integration with User model

Author: Agent 2 (Secrets & Encryption Specialist)
Task: HIPAA-007
"""

import pytest
import os
import time
from unittest.mock import patch, MagicMock
from cryptography.fernet import Fernet, InvalidToken

from app.services.encryption_service import (
    EncryptionService,
    EncryptionError,
    EncryptionKeyError,
    DecryptionError,
    get_encryption_service
)


# Test Fernet key for testing
TEST_FERNET_KEY = Fernet.generate_key().decode()


@pytest.fixture
def test_encryption_key(monkeypatch):
    """Set a test encryption key in environment."""
    monkeypatch.setenv('ENCRYPTION_KEY', TEST_FERNET_KEY)
    yield TEST_FERNET_KEY


@pytest.fixture
def encryption_service(test_encryption_key):
    """Create an EncryptionService instance with test key."""
    # Reset singleton
    import app.services.encryption_service as enc_module
    enc_module._encryption_service_instance = None

    return EncryptionService()


class TestEncryptionService:
    """Test suite for EncryptionService."""

    def test_initialization_with_env_var(self, test_encryption_key):
        """Test service initializes with ENCRYPTION_KEY from environment."""
        service = EncryptionService()
        assert service.cipher is not None

    def test_initialization_without_key_raises_error(self, monkeypatch):
        """Test service raises error when encryption key is missing."""
        monkeypatch.delenv('ENCRYPTION_KEY', raising=False)
        monkeypatch.setenv('ENVIRONMENT', 'testing')  # Skip Secrets Manager

        with patch('app.services.encryption_service.get_secrets_manager', side_effect=Exception("No key")):
            with pytest.raises(EncryptionKeyError) as exc_info:
                EncryptionService()
            assert 'not found' in str(exc_info.value).lower()

    def test_initialization_with_invalid_key_raises_error(self, monkeypatch):
        """Test service raises error when encryption key is invalid."""
        monkeypatch.setenv('ENCRYPTION_KEY', 'invalid-key-format')

        with pytest.raises(EncryptionKeyError) as exc_info:
            EncryptionService()
        assert 'invalid' in str(exc_info.value).lower()

    def test_encrypt_field_success(self, encryption_service):
        """Test successful field encryption."""
        plaintext = "1234567890"
        encrypted = encryption_service.encrypt_field(plaintext)

        assert encrypted is not None
        assert isinstance(encrypted, bytes)
        assert encrypted != plaintext.encode()  # Should be encrypted, not plain bytes
        assert len(encrypted) > len(plaintext)  # Encrypted data is longer

    def test_encrypt_field_none_returns_none(self, encryption_service):
        """Test encrypting None returns None."""
        assert encryption_service.encrypt_field(None) is None

    def test_encrypt_field_empty_string_returns_none(self, encryption_service):
        """Test encrypting empty string returns None."""
        assert encryption_service.encrypt_field("") is None

    def test_decrypt_field_success(self, encryption_service):
        """Test successful field decryption."""
        plaintext = "1234567890"
        encrypted = encryption_service.encrypt_field(plaintext)
        decrypted = encryption_service.decrypt_field(encrypted)

        assert decrypted == plaintext

    def test_decrypt_field_none_returns_none(self, encryption_service):
        """Test decrypting None returns None."""
        assert encryption_service.decrypt_field(None) is None

    def test_decrypt_field_with_wrong_key_raises_error(self, encryption_service):
        """Test decryption fails with wrong key."""
        # Encrypt with current key
        plaintext = "1234567890"
        encrypted = encryption_service.encrypt_field(plaintext)

        # Create new service with different key
        different_key = Fernet.generate_key().decode()
        with patch.dict(os.environ, {'ENCRYPTION_KEY': different_key}):
            # Reset singleton
            import app.services.encryption_service as enc_module
            enc_module._encryption_service_instance = None

            different_service = EncryptionService()

            # Try to decrypt with wrong key
            with pytest.raises(DecryptionError) as exc_info:
                different_service.decrypt_field(encrypted)
            assert 'wrong key' in str(exc_info.value).lower()

    def test_decrypt_field_with_corrupted_data_raises_error(self, encryption_service):
        """Test decryption fails with corrupted data."""
        # Create corrupted data (not valid Fernet token)
        corrupted_data = b"corrupted_encrypted_data_123456"

        with pytest.raises(DecryptionError) as exc_info:
            encryption_service.decrypt_field(corrupted_data)
        assert 'decrypt' in str(exc_info.value).lower()

    def test_encrypt_npi_valid_format(self, encryption_service):
        """Test NPI encryption with valid format."""
        npi = "1234567890"
        encrypted = encryption_service.encrypt_npi(npi)

        assert encrypted is not None
        assert isinstance(encrypted, bytes)

        # Verify can be decrypted
        decrypted = encryption_service.decrypt_npi(encrypted)
        assert decrypted == npi

    def test_encrypt_npi_invalid_format_raises_error(self, encryption_service):
        """Test NPI encryption rejects invalid formats."""
        # Too short
        with pytest.raises(ValueError) as exc_info:
            encryption_service.encrypt_npi("123456789")
        assert 'invalid npi' in str(exc_info.value).lower()

        # Too long
        with pytest.raises(ValueError) as exc_info:
            encryption_service.encrypt_npi("12345678901")
        assert 'invalid npi' in str(exc_info.value).lower()

        # Contains letters
        with pytest.raises(ValueError) as exc_info:
            encryption_service.encrypt_npi("123456789A")
        assert 'invalid npi' in str(exc_info.value).lower()

        # Contains dashes
        with pytest.raises(ValueError) as exc_info:
            encryption_service.encrypt_npi("123-456-7890")
        assert 'invalid npi' in str(exc_info.value).lower()

    def test_encrypt_npi_none_returns_none(self, encryption_service):
        """Test encrypting None NPI returns None."""
        assert encryption_service.encrypt_npi(None) is None

    def test_decrypt_npi_success(self, encryption_service):
        """Test NPI decryption."""
        npi = "1234567890"
        encrypted = encryption_service.encrypt_npi(npi)
        decrypted = encryption_service.decrypt_npi(encrypted)

        assert decrypted == npi
        assert len(decrypted) == 10

    def test_encrypt_ssn_with_dashes(self, encryption_service):
        """Test SSN encryption with dashes."""
        ssn = "123-45-6789"
        encrypted = encryption_service.encrypt_ssn(ssn)

        assert encrypted is not None
        assert isinstance(encrypted, bytes)

        # Verify can be decrypted
        decrypted = encryption_service.decrypt_ssn(encrypted)
        assert decrypted == ssn  # Should return with dashes

    def test_encrypt_ssn_without_dashes(self, encryption_service):
        """Test SSN encryption without dashes."""
        ssn = "123456789"
        encrypted = encryption_service.encrypt_ssn(ssn)

        assert encrypted is not None

        # Verify can be decrypted (with dashes by default)
        decrypted = encryption_service.decrypt_ssn(encrypted)
        assert decrypted == "123-45-6789"

    def test_encrypt_ssn_invalid_format_raises_error(self, encryption_service):
        """Test SSN encryption rejects invalid formats."""
        # Too short
        with pytest.raises(ValueError) as exc_info:
            encryption_service.encrypt_ssn("12345678")
        assert 'invalid ssn' in str(exc_info.value).lower()

        # Too long
        with pytest.raises(ValueError) as exc_info:
            encryption_service.encrypt_ssn("1234567890")
        assert 'invalid ssn' in str(exc_info.value).lower()

        # Contains letters
        with pytest.raises(ValueError) as exc_info:
            encryption_service.encrypt_ssn("123-45-678A")
        assert 'invalid ssn' in str(exc_info.value).lower()

    def test_encrypt_ssn_none_returns_none(self, encryption_service):
        """Test encrypting None SSN returns None."""
        assert encryption_service.encrypt_ssn(None) is None

    def test_decrypt_ssn_with_formatting(self, encryption_service):
        """Test SSN decryption with dash formatting."""
        ssn = "123456789"
        encrypted = encryption_service.encrypt_ssn(ssn)
        decrypted = encryption_service.decrypt_ssn(encrypted, format_dashes=True)

        assert decrypted == "123-45-6789"

    def test_decrypt_ssn_without_formatting(self, encryption_service):
        """Test SSN decryption without dash formatting."""
        ssn = "123-45-6789"
        encrypted = encryption_service.encrypt_ssn(ssn)
        decrypted = encryption_service.decrypt_ssn(encrypted, format_dashes=False)

        assert decrypted == "123456789"

    def test_encrypt_decrypt_round_trip(self, encryption_service):
        """Test full encryption/decryption round trip."""
        test_data = [
            "1234567890",
            "test@example.com",
            "sensitive data 123",
            "NPI: 9876543210",
        ]

        for plaintext in test_data:
            encrypted = encryption_service.encrypt_field(plaintext)
            decrypted = encryption_service.decrypt_field(encrypted)
            assert decrypted == plaintext

    def test_encryption_performance(self, encryption_service):
        """Test encryption/decryption meets performance requirements (<10ms)."""
        plaintext = "1234567890"

        # Test encryption performance
        start = time.time()
        for _ in range(100):
            encrypted = encryption_service.encrypt_field(plaintext)
        encryption_time = (time.time() - start) / 100 * 1000  # ms per operation

        assert encryption_time < 10, f"Encryption too slow: {encryption_time:.2f}ms"

        # Test decryption performance
        start = time.time()
        for _ in range(100):
            decrypted = encryption_service.decrypt_field(encrypted)
        decryption_time = (time.time() - start) / 100 * 1000  # ms per operation

        assert decryption_time < 10, f"Decryption too slow: {decryption_time:.2f}ms"

    def test_encrypted_data_is_different_each_time(self, encryption_service):
        """Test that encrypting same plaintext produces different ciphertext (due to IV)."""
        plaintext = "1234567890"

        encrypted1 = encryption_service.encrypt_field(plaintext)
        encrypted2 = encryption_service.encrypt_field(plaintext)

        # Should be different (Fernet uses random IV)
        assert encrypted1 != encrypted2

        # But both should decrypt to same plaintext
        assert encryption_service.decrypt_field(encrypted1) == plaintext
        assert encryption_service.decrypt_field(encrypted2) == plaintext

    def test_get_encryption_service_singleton(self, test_encryption_key):
        """Test singleton pattern for get_encryption_service."""
        # Reset singleton
        import app.services.encryption_service as enc_module
        enc_module._encryption_service_instance = None

        # First call creates instance
        service1 = get_encryption_service()
        # Second call returns same instance
        service2 = get_encryption_service()

        assert service1 is service2


class TestUserModelIntegration:
    """Integration tests with User model."""

    def test_user_npi_encrypted_property(self, test_encryption_key, db_session):
        """Test User model npi_decrypted property."""
        from app.models.user import User, UserRole

        # Create user with encrypted NPI
        user = User(
            email="test@example.com",
            hashed_password="hashed",
            first_name="Test",
            last_name="User",
            role=UserRole.PROVIDER
        )
        user.npi_decrypted = "1234567890"

        # Verify encrypted in database
        assert user.npi_encrypted is not None
        assert isinstance(user.npi_encrypted, bytes)

        # Verify decryption works
        assert user.npi_decrypted == "1234567890"

    def test_user_ssn_encrypted_property(self, test_encryption_key, db_session):
        """Test User model ssn_decrypted property."""
        from app.models.user import User, UserRole

        # Create user with encrypted SSN
        user = User(
            email="test@example.com",
            hashed_password="hashed",
            first_name="Test",
            last_name="User",
            role=UserRole.PROVIDER
        )
        user.ssn_decrypted = "123-45-6789"

        # Verify encrypted in database
        assert user.ssn_encrypted is not None
        assert isinstance(user.ssn_encrypted, bytes)

        # Verify decryption works (with dashes)
        assert user.ssn_decrypted == "123-45-6789"

    def test_database_stores_binary_data(self, test_encryption_key, db_session):
        """Test that database actually stores binary data, not plain text."""
        from app.models.user import User, UserRole

        # Create user
        user = User(
            email="test@example.com",
            hashed_password="hashed",
            first_name="Test",
            last_name="User",
            role=UserRole.PROVIDER
        )
        user.npi_decrypted = "1234567890"
        db_session.add(user)
        db_session.commit()

        # Verify npi_encrypted is binary
        assert user.npi_encrypted is not None
        assert isinstance(user.npi_encrypted, bytes)

        # Verify plain text NPI is NOT in the binary data
        assert b"1234567890" not in user.npi_encrypted


# Pytest fixtures for database testing
@pytest.fixture
def db_session():
    """
    Provide a test database session.

    Note: This is a placeholder. In your actual test suite, you should
    set up a test database with proper fixtures.
    """
    from app.core.database import SessionLocal
    session = SessionLocal()
    yield session
    session.close()


class TestSecurityAudit:
    """Security-focused tests for HIPAA compliance."""

    def test_no_plaintext_in_logs(self, encryption_service, caplog):
        """Test that plaintext PHI is never logged."""
        import logging
        caplog.set_level(logging.DEBUG)

        plaintext = "1234567890"
        encrypted = encryption_service.encrypt_field(plaintext)
        decrypted = encryption_service.decrypt_field(encrypted)

        # Check logs don't contain plaintext
        for record in caplog.records:
            assert plaintext not in record.message

    def test_encryption_key_never_logged(self, test_encryption_key, caplog):
        """Test that encryption key is never logged."""
        import logging
        caplog.set_level(logging.DEBUG)

        service = EncryptionService()

        # Check logs don't contain encryption key
        for record in caplog.records:
            assert TEST_FERNET_KEY not in record.message

    def test_encrypted_data_cannot_be_decoded_as_utf8(self, encryption_service):
        """Test that encrypted data is truly binary (not accidentally readable)."""
        plaintext = "1234567890"
        encrypted = encryption_service.encrypt_field(plaintext)

        # Try to decode as UTF-8 (should fail or produce gibberish)
        try:
            decoded = encrypted.decode('utf-8')
            # If it decodes, it should NOT match plaintext
            assert decoded != plaintext
            # And should contain non-readable characters
            assert any(ord(c) > 127 or ord(c) < 32 for c in decoded if c not in '\n\r\t')
        except UnicodeDecodeError:
            # Expected - binary data cannot be decoded as UTF-8
            pass
