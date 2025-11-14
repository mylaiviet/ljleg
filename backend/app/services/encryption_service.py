"""
Field-level encryption service for Protected Health Information (PHI).

This service provides Fernet-based encryption for sensitive PHI fields like
NPI and SSN. Encryption keys are stored in AWS Secrets Manager (HIPAA-004).

HIPAA Compliance:
- 45 CFR 164.312(a)(2)(iv): Encryption and Decryption
- NIST 800-171 3.13.11: Cryptographic Protection

Architecture:
- Uses Fernet (AES-128 CBC + HMAC-SHA256) for field-level encryption
- Keys stored in AWS Secrets Manager, not in code or .env files
- Database stores encrypted bytes (LargeBinary), not plain text
- DBAs cannot read PHI from database dumps
- Decryption only occurs on explicit property access in code

Cost: $0/month (Fernet is free, key stored in Secrets Manager)

Author: Agent 2 (Secrets & Encryption Specialist)
Task: HIPAA-007
Module: services
"""

import os
import logging
from typing import Optional
from cryptography.fernet import Fernet, InvalidToken

logger = logging.getLogger(__name__)


class EncryptionError(Exception):
    """Base exception for encryption errors."""
    pass


class EncryptionKeyError(EncryptionError):
    """Raised when encryption key is missing or invalid."""
    pass


class DecryptionError(EncryptionError):
    """Raised when decryption fails."""
    pass


class EncryptionService:
    """
    Service for field-level encryption of PHI using Fernet.

    Fernet provides symmetric encryption using:
    - AES-128 CBC mode for encryption
    - HMAC-SHA256 for authentication
    - Base64 encoding for storage

    Usage:
        # Encrypt
        encrypted = encryption_service.encrypt_field("1234567890")
        # Store encrypted bytes in database

        # Decrypt
        plaintext = encryption_service.decrypt_field(encrypted)

    Performance: <10ms per operation

    Security:
    - Keys never logged or stored in code
    - Keys loaded from AWS Secrets Manager
    - Failed decryption logged but doesn't expose data
    - Automatic integrity verification via HMAC
    """

    def __init__(self):
        """
        Initialize encryption service with key from AWS Secrets Manager.

        The key is loaded in this order:
        1. ENCRYPTION_KEY environment variable (set by settings in production)
        2. Direct load from Secrets Manager (fallback)
        3. Raise error if neither available

        Raises:
            EncryptionKeyError: If encryption key is missing or invalid
        """
        # Try environment variable first (set by config.py from Secrets Manager)
        key = os.environ.get('ENCRYPTION_KEY')

        # Fallback: Load directly from Secrets Manager
        if not key:
            try:
                from app.core.config import settings
                key = settings.ENCRYPTION_KEY
            except Exception:
                pass

        # Last resort: Load from Secrets Manager directly
        if not key:
            try:
                from app.services.secrets_manager import get_secrets_manager
                sm = get_secrets_manager()
                key = sm.get_encryption_key()
                logger.info("Loaded encryption key directly from AWS Secrets Manager")
            except Exception as e:
                logger.error(f"Failed to load encryption key: {e}")
                raise EncryptionKeyError(
                    "ENCRYPTION_KEY not found. Ensure it's set in environment or AWS Secrets Manager."
                )

        # Validate key format
        if not key:
            raise EncryptionKeyError("ENCRYPTION_KEY is empty")

        # Create Fernet cipher
        try:
            self.cipher = Fernet(key.encode() if isinstance(key, str) else key)
            logger.info("EncryptionService initialized successfully")
        except Exception as e:
            logger.error(f"Invalid encryption key format: {e}")
            raise EncryptionKeyError(
                f"Invalid Fernet key format. Generate a new key with: "
                f"python -c \"from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())\""
            )

    def encrypt_field(self, plaintext: Optional[str]) -> Optional[bytes]:
        """
        Encrypt a string field to bytes.

        Args:
            plaintext: Plain text string to encrypt (or None)

        Returns:
            Encrypted bytes suitable for database storage (LargeBinary)
            Returns None if input is None or empty

        Raises:
            EncryptionError: If encryption fails

        Example:
            user.npi_encrypted = encryption_service.encrypt_field("1234567890")

        Security:
        - Input is never logged
        - Output is binary (cannot be accidentally displayed as text)
        - HMAC ensures integrity
        """
        if not plaintext:
            return None

        try:
            # Encrypt and return bytes
            encrypted = self.cipher.encrypt(plaintext.encode('utf-8'))
            logger.debug(f"Encrypted field (length: {len(plaintext)} chars)")
            return encrypted

        except Exception as e:
            logger.error(f"Encryption failed: {type(e).__name__}")
            raise EncryptionError(f"Failed to encrypt field: {str(e)}")

    def decrypt_field(self, ciphertext: Optional[bytes]) -> Optional[str]:
        """
        Decrypt bytes back to string.

        Args:
            ciphertext: Encrypted bytes from database (or None)

        Returns:
            Decrypted plaintext string
            Returns None if input is None

        Raises:
            DecryptionError: If decryption fails or data is corrupted

        Example:
            npi = encryption_service.decrypt_field(user.npi_encrypted)

        Security:
        - Automatic integrity verification via HMAC
        - Fails if data has been tampered with
        - Fails if wrong key is used
        """
        if not ciphertext:
            return None

        try:
            # Decrypt and return string
            decrypted = self.cipher.decrypt(ciphertext)
            plaintext = decrypted.decode('utf-8')
            logger.debug(f"Decrypted field (length: {len(plaintext)} chars)")
            return plaintext

        except InvalidToken:
            logger.error("Decryption failed: Invalid token (wrong key or corrupted data)")
            raise DecryptionError(
                "Failed to decrypt field. This may indicate:\n"
                "1. Data was encrypted with a different key\n"
                "2. Data has been corrupted or tampered with\n"
                "3. Encryption key was rotated but data wasn't re-encrypted"
            )
        except Exception as e:
            logger.error(f"Decryption failed: {type(e).__name__}")
            raise DecryptionError(f"Failed to decrypt field: {str(e)}")

    def encrypt_npi(self, npi: Optional[str]) -> Optional[bytes]:
        """
        Encrypt an NPI (National Provider Identifier).

        NPI Format: 10-digit number
        Example: "1234567890"

        Args:
            npi: NPI string (10 digits)

        Returns:
            Encrypted bytes

        Raises:
            ValueError: If NPI format is invalid
            EncryptionError: If encryption fails

        Note:
            This is a convenience method that validates NPI format before encryption.
        """
        if not npi:
            return None

        # Validate NPI format (10 digits)
        if not npi.isdigit() or len(npi) != 10:
            raise ValueError(f"Invalid NPI format: {npi}. NPI must be exactly 10 digits.")

        return self.encrypt_field(npi)

    def decrypt_npi(self, ciphertext: Optional[bytes]) -> Optional[str]:
        """
        Decrypt an NPI from encrypted bytes.

        Args:
            ciphertext: Encrypted NPI bytes

        Returns:
            Decrypted NPI string (10 digits)

        Raises:
            DecryptionError: If decryption fails
        """
        return self.decrypt_field(ciphertext)

    def encrypt_ssn(self, ssn: Optional[str]) -> Optional[bytes]:
        """
        Encrypt a Social Security Number.

        SSN Format: "XXX-XX-XXXX" or "XXXXXXXXX"
        Example: "123-45-6789" or "123456789"

        Args:
            ssn: SSN string (with or without dashes)

        Returns:
            Encrypted bytes

        Raises:
            ValueError: If SSN format is invalid
            EncryptionError: If encryption fails

        Note:
            This method normalizes SSN format before encryption.
        """
        if not ssn:
            return None

        # Normalize SSN (remove dashes)
        normalized = ssn.replace('-', '')

        # Validate SSN format (9 digits)
        if not normalized.isdigit() or len(normalized) != 9:
            raise ValueError(
                f"Invalid SSN format: {ssn}. SSN must be 9 digits (with or without dashes)."
            )

        return self.encrypt_field(normalized)

    def decrypt_ssn(self, ciphertext: Optional[bytes], format_dashes: bool = True) -> Optional[str]:
        """
        Decrypt an SSN from encrypted bytes.

        Args:
            ciphertext: Encrypted SSN bytes
            format_dashes: If True, return as "XXX-XX-XXXX", else "XXXXXXXXX"

        Returns:
            Decrypted SSN string (formatted or raw)

        Raises:
            DecryptionError: If decryption fails

        Example:
            ssn = encryption_service.decrypt_ssn(user.ssn_encrypted)
            # Returns: "123-45-6789"

            ssn_raw = encryption_service.decrypt_ssn(user.ssn_encrypted, format_dashes=False)
            # Returns: "123456789"
        """
        plaintext = self.decrypt_field(ciphertext)

        if not plaintext:
            return None

        # Format with dashes if requested
        if format_dashes and len(plaintext) == 9:
            return f"{plaintext[:3]}-{plaintext[3:5]}-{plaintext[5:]}"

        return plaintext


# Singleton instance for application-wide use
_encryption_service_instance: Optional[EncryptionService] = None


def get_encryption_service() -> EncryptionService:
    """
    Get or create the singleton EncryptionService instance.

    Returns:
        EncryptionService instance

    Usage:
        from app.services.encryption_service import get_encryption_service
        encryption = get_encryption_service()
        encrypted = encryption.encrypt_field("sensitive data")
    """
    global _encryption_service_instance

    if _encryption_service_instance is None:
        _encryption_service_instance = EncryptionService()

    return _encryption_service_instance


# Export commonly used instance
encryption_service = get_encryption_service()
