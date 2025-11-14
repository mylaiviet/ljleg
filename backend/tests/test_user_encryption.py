"""
Test suite for User model NPI/SSN encryption (INT-002).

Session ID: 20251111-213231
Agent: Agent 6 (Schema Migration)
Task: INT-002 - Integrate encryption service with User model
Compliance: HIPAA 45 CFR 164.312(a)(2)(iv) - Encryption and Decryption

This test suite verifies that:
1. NPI and SSN are encrypted at rest (not plaintext in database)
2. Encryption service integration works via @property decorators
3. Decryption works correctly (roundtrip test)
4. Invalid data is rejected with proper error messages
5. None/NULL values are handled correctly

CRITICAL: This is blocking HIPAA compliance until encryption is verified.
"""

import pytest
from sqlalchemy import text
from app.core.database import SessionLocal
from app.models.user import User
from app.services.encryption_service import encryption_service, EncryptionKeyError
import uuid


class TestUserNPIEncryption:
    """
    Test NPI encryption in User model.

    HIPAA Requirement: 45 CFR 164.312(a)(2)(iv)
    PHI at rest must be encrypted so DBAs cannot read it from database dumps.
    """

    def test_npi_encrypted_at_rest_not_plaintext(self):
        """
        Test that NPI is stored as encrypted bytes, not plaintext.

        CRITICAL: If this fails, DBAs can read NPI from database = HIPAA violation

        Expected: npi_encrypted column contains encrypted bytes, not plaintext
        """
        db = SessionLocal()
        try:
            # Create user with NPI using property setter
            test_user = User(
                email=f"test_npi_{uuid.uuid4()}@example.com",
                hashed_password="dummy_hash",
                first_name="Test",
                last_name="User",
                role="provider"
            )

            # Set NPI using the property (should trigger encryption)
            test_npi = "1234567890"
            test_user.npi_decrypted = test_npi

            db.add(test_user)
            db.commit()
            db.refresh(test_user)

            user_id = test_user.id

            # Query database directly to verify encryption
            result = db.execute(text(f"""
                SELECT npi_encrypted FROM users WHERE id = '{user_id}'
            """))
            row = result.fetchone()

            # Check that npi_encrypted is not None
            assert row[0] is not None, "npi_encrypted should not be None after setting NPI"

            # Convert memoryview to bytes if needed (psycopg2 behavior)
            encrypted_value = bytes(row[0]) if isinstance(row[0], memoryview) else row[0]

            # Check it's bytes (encrypted)
            assert isinstance(encrypted_value, bytes), "npi_encrypted should be bytes (encrypted)"

            # CRITICAL: Verify it's NOT plaintext
            assert test_npi.encode() != encrypted_value, \
                "npi_encrypted must NOT be plaintext! This is a HIPAA violation!"

            # Verify it doesn't contain the plaintext NPI
            assert test_npi not in encrypted_value.decode('utf-8', errors='ignore'), \
                "Encrypted value must not contain plaintext NPI"

            # Cleanup
            db.delete(test_user)
            db.commit()

        finally:
            db.close()

    def test_npi_encryption_decryption_roundtrip(self):
        """
        Test that NPI can be encrypted and then decrypted correctly.

        This verifies the full cycle:
        1. Set plaintext NPI via property
        2. Encrypt automatically
        3. Store in database
        4. Retrieve from database
        5. Decrypt automatically via property
        6. Get original plaintext back

        Expected: Original NPI matches decrypted NPI
        """
        db = SessionLocal()
        try:
            test_npi = "9876543210"
            test_user = User(
                email=f"test_roundtrip_{uuid.uuid4()}@example.com",
                hashed_password="dummy_hash",
                first_name="Test",
                last_name="User",
                role="provider"
            )

            # Set NPI (triggers encryption)
            test_user.npi_decrypted = test_npi

            db.add(test_user)
            db.commit()

            # Fetch fresh from database
            user_id = test_user.id
            db.expire(test_user)  # Clear SQLAlchemy cache

            fetched_user = db.query(User).filter(User.id == user_id).first()

            # Verify decryption works
            decrypted_npi = fetched_user.npi_decrypted
            assert decrypted_npi == test_npi, \
                f"Decrypted NPI '{decrypted_npi}' doesn't match original '{test_npi}'"

            # Cleanup
            db.delete(fetched_user)
            db.commit()

        finally:
            db.close()

    def test_npi_property_setter_validates_format(self):
        """
        Test that npi_decrypted setter validates NPI format.

        NPI must be exactly 10 digits.

        Expected: ValueError raised for invalid NPI formats
        """
        user = User(
            email="test@example.com",
            hashed_password="hash",
            first_name="Test",
            last_name="User",
            role="provider"
        )

        # Valid NPI (should work)
        user.npi_decrypted = "1234567890"
        assert user.npi_encrypted is not None

        # Invalid: too short
        with pytest.raises(ValueError) as exc_info:
            user.npi_decrypted = "123456789"
        assert "Invalid NPI format" in str(exc_info.value)

        # Invalid: too long
        with pytest.raises(ValueError) as exc_info:
            user.npi_decrypted = "12345678901"
        assert "Invalid NPI format" in str(exc_info.value)

        # Invalid: contains letters
        with pytest.raises(ValueError) as exc_info:
            user.npi_decrypted = "123456789A"
        assert "Invalid NPI format" in str(exc_info.value)

        # Invalid: contains special characters
        with pytest.raises(ValueError) as exc_info:
            user.npi_decrypted = "123-456-789"
        assert "Invalid NPI format" in str(exc_info.value)

    def test_npi_null_handling(self):
        """
        Test that NULL NPI is handled correctly.

        Users might not have NPI (e.g., delegates, admins).

        Expected: npi_decrypted property returns None when npi_encrypted is NULL
        """
        db = SessionLocal()
        try:
            test_user = User(
                email=f"test_null_npi_{uuid.uuid4()}@example.com",
                hashed_password="dummy_hash",
                first_name="Test",
                last_name="User",
                role="delegate"  # Delegates don't have NPI
            )

            # Don't set NPI (leave as NULL)
            db.add(test_user)
            db.commit()
            db.refresh(test_user)

            # Verify npi_decrypted returns None
            assert test_user.npi_decrypted is None, "npi_decrypted should return None when npi_encrypted is NULL"
            assert test_user.npi_encrypted is None, "npi_encrypted should be NULL"

            # Cleanup
            db.delete(test_user)
            db.commit()

        finally:
            db.close()


class TestUserSSNEncryption:
    """
    Test SSN encryption in User model.

    HIPAA Requirement: 45 CFR 164.312(a)(2)(iv)
    SSN is highly sensitive PHI and must be encrypted at rest.
    """

    def test_ssn_encrypted_at_rest_not_plaintext(self):
        """
        Test that SSN is stored as encrypted bytes, not plaintext.

        CRITICAL: If this fails, SSN is exposed to DBAs = HIPAA violation

        Expected: ssn_encrypted column contains encrypted bytes, not plaintext
        """
        db = SessionLocal()
        try:
            test_user = User(
                email=f"test_ssn_{uuid.uuid4()}@example.com",
                hashed_password="dummy_hash",
                first_name="Test",
                last_name="User",
                role="provider"
            )

            # Set SSN using property (should trigger encryption)
            test_ssn = "123-45-6789"
            test_user.ssn_decrypted = test_ssn

            db.add(test_user)
            db.commit()
            db.refresh(test_user)

            user_id = test_user.id

            # Query database directly to verify encryption
            result = db.execute(text(f"""
                SELECT ssn_encrypted FROM users WHERE id = '{user_id}'
            """))
            row = result.fetchone()

            # Check that ssn_encrypted is not None
            assert row[0] is not None, "ssn_encrypted should not be None after setting SSN"

            # Convert memoryview to bytes if needed
            encrypted_value = bytes(row[0]) if isinstance(row[0], memoryview) else row[0]

            # Check it's bytes (encrypted)
            assert isinstance(encrypted_value, bytes), "ssn_encrypted should be bytes (encrypted)"

            # CRITICAL: Verify it's NOT plaintext
            # Check both with and without dashes
            assert test_ssn.encode() != encrypted_value, \
                "ssn_encrypted must NOT be plaintext with dashes!"
            assert test_ssn.replace("-", "").encode() != encrypted_value, \
                "ssn_encrypted must NOT be plaintext without dashes!"

            # Cleanup
            db.delete(test_user)
            db.commit()

        finally:
            db.close()

    def test_ssn_encryption_decryption_roundtrip(self):
        """
        Test that SSN can be encrypted and decrypted correctly.

        Expected: Original SSN matches decrypted SSN (with dashes)
        """
        db = SessionLocal()
        try:
            test_ssn = "987-65-4321"
            test_user = User(
                email=f"test_ssn_roundtrip_{uuid.uuid4()}@example.com",
                hashed_password="dummy_hash",
                first_name="Test",
                last_name="User",
                role="provider"
            )

            # Set SSN (triggers encryption)
            test_user.ssn_decrypted = test_ssn

            db.add(test_user)
            db.commit()

            # Fetch fresh from database
            user_id = test_user.id
            db.expire(test_user)

            fetched_user = db.query(User).filter(User.id == user_id).first()

            # Verify decryption works (should have dashes)
            decrypted_ssn = fetched_user.ssn_decrypted
            assert decrypted_ssn == test_ssn, \
                f"Decrypted SSN '{decrypted_ssn}' doesn't match original '{test_ssn}'"

            # Cleanup
            db.delete(fetched_user)
            db.commit()

        finally:
            db.close()

    def test_ssn_accepts_both_formats(self):
        """
        Test that SSN setter accepts both formats (with/without dashes).

        Expected: Both "123456789" and "123-45-6789" work correctly
        """
        user = User(
            email="test@example.com",
            hashed_password="hash",
            first_name="Test",
            last_name="User",
            role="provider"
        )

        # Format with dashes
        user.ssn_decrypted = "123-45-6789"
        assert user.ssn_encrypted is not None

        # Format without dashes (should also work)
        user.ssn_decrypted = "987654321"
        assert user.ssn_encrypted is not None

    def test_ssn_null_handling(self):
        """
        Test that NULL SSN is handled correctly.

        SSN is optional (not all users provide it).

        Expected: ssn_decrypted property returns None when ssn_encrypted is NULL
        """
        db = SessionLocal()
        try:
            test_user = User(
                email=f"test_null_ssn_{uuid.uuid4()}@example.com",
                hashed_password="dummy_hash",
                first_name="Test",
                last_name="User",
                role="provider"
            )

            # Don't set SSN (leave as NULL)
            db.add(test_user)
            db.commit()
            db.refresh(test_user)

            # Verify ssn_decrypted returns None
            assert test_user.ssn_decrypted is None, "ssn_decrypted should return None when ssn_encrypted is NULL"
            assert test_user.ssn_encrypted is None, "ssn_encrypted should be NULL"

            # Cleanup
            db.delete(test_user)
            db.commit()

        finally:
            db.close()


class TestEncryptionServiceIntegration:
    """
    Test that EncryptionService is properly integrated and working.
    """

    def test_encryption_service_initialized(self):
        """
        Test that encryption service is initialized and has a cipher.

        This verifies that:
        1. EncryptionService can be imported
        2. encryption_service instance exists
        3. Cipher is initialized (key loaded from env or Secrets Manager)

        Expected: No errors during initialization
        """
        # Import should work
        from app.services.encryption_service import encryption_service

        # Service should have cipher
        assert hasattr(encryption_service, 'cipher'), "EncryptionService must have cipher attribute"
        assert encryption_service.cipher is not None, "Cipher must be initialized"

    def test_encryption_service_can_encrypt_decrypt(self):
        """
        Test basic encryption/decryption functionality.

        Expected: encrypt_field() and decrypt_field() work correctly
        """
        plaintext = "test_data_1234567890"

        # Encrypt
        encrypted = encryption_service.encrypt_field(plaintext)
        assert encrypted is not None, "Encrypted data should not be None"
        assert isinstance(encrypted, bytes), "Encrypted data should be bytes"
        assert plaintext.encode() != encrypted, "Encrypted data must not be plaintext"

        # Decrypt
        decrypted = encryption_service.decrypt_field(encrypted)
        assert decrypted == plaintext, "Decrypted data should match original"

    def test_encryption_handles_unicode(self):
        """
        Test that encryption handles Unicode characters correctly.

        Expected: Unicode strings encrypt/decrypt without corruption
        """
        plaintext = "Test™️ Üñíçödé 你好 🔒"

        encrypted = encryption_service.encrypt_field(plaintext)
        decrypted = encryption_service.decrypt_field(encrypted)

        assert decrypted == plaintext, "Unicode characters should be preserved"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
