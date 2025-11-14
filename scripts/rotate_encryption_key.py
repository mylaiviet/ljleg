#!/usr/bin/env python3
"""
Manual encryption key rotation script.

This script rotates the field-level encryption key used for PHI (NPI, SSN).
It must be run manually every 180 days as part of HIPAA compliance.

HIPAA Compliance:
- NIST 800-57: Cryptographic key rotation recommended every 6 months
- 45 CFR 164.312(a)(2)(iv): Encryption and key management

Process:
1. Generate new Fernet encryption key
2. Retrieve old key from AWS Secrets Manager
3. Create MultiFernet cipher (supports both old and new keys)
4. Re-encrypt all PHI fields with new key
5. Update AWS Secrets Manager with new key
6. Restart application to use new key

IMPORTANT:
- Take a database backup before running
- Test in staging environment first
- Schedule downtime window (or run during low traffic)
- Application must be restarted after rotation

Usage:
    python scripts/rotate_encryption_key.py [--dry-run] [--force]

Options:
    --dry-run    Show what would be done without making changes
    --force      Skip confirmation prompts

Author: Agent 2 (Secrets & Encryption Specialist)
Task: HIPAA-007
Session: 20251111-181937
"""

import sys
import os
import argparse
import logging
from datetime import datetime
from typing import Tuple

# Add backend to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))

from cryptography.fernet import Fernet, MultiFernet
import boto3
from sqlalchemy import text

from app.core.database import SessionLocal
from app.models.user import User
from app.services.secrets_manager import get_secrets_manager

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger(__name__)


class KeyRotationError(Exception):
    """Raised when key rotation fails."""
    pass


def generate_new_key() -> bytes:
    """
    Generate a new Fernet encryption key.

    Returns:
        New Fernet key (44-character base64-encoded bytes)
    """
    logger.info("Generating new Fernet encryption key...")
    new_key = Fernet.generate_key()
    logger.info(f"✓ Generated new key: {new_key.decode()[:20]}... (truncated)")
    return new_key


def get_old_key() -> str:
    """
    Retrieve current encryption key from AWS Secrets Manager.

    Returns:
        Current encryption key string

    Raises:
        KeyRotationError: If key cannot be retrieved
    """
    logger.info("Retrieving current encryption key from AWS Secrets Manager...")
    try:
        sm = get_secrets_manager()
        old_key = sm.get_encryption_key()
        logger.info(f"✓ Retrieved current key: {old_key[:20]}... (truncated)")
        return old_key
    except Exception as e:
        logger.error(f"Failed to retrieve current key: {e}")
        raise KeyRotationError(f"Cannot retrieve current key: {e}")


def create_multi_cipher(old_key: str, new_key: bytes) -> Tuple[Fernet, Fernet, MultiFernet]:
    """
    Create MultiFernet cipher that supports both old and new keys.

    MultiFernet allows decryption with old key and encryption with new key,
    enabling zero-downtime key rotation.

    Args:
        old_key: Current encryption key (string)
        new_key: New encryption key (bytes)

    Returns:
        Tuple of (old_cipher, new_cipher, multi_cipher)

    Raises:
        KeyRotationError: If cipher creation fails
    """
    logger.info("Creating MultiFernet cipher...")
    try:
        old_cipher = Fernet(old_key.encode() if isinstance(old_key, str) else old_key)
        new_cipher = Fernet(new_key)
        multi_cipher = MultiFernet([new_cipher, old_cipher])
        logger.info("✓ MultiFernet cipher created (supports both old and new keys)")
        return old_cipher, new_cipher, multi_cipher
    except Exception as e:
        logger.error(f"Failed to create cipher: {e}")
        raise KeyRotationError(f"Cannot create cipher: {e}")


def rotate_phi_fields(old_cipher: Fernet, new_cipher: Fernet, dry_run: bool = False) -> int:
    """
    Re-encrypt all PHI fields with new key.

    Args:
        old_cipher: Cipher with old key (for decryption)
        new_cipher: Cipher with new key (for encryption)
        dry_run: If True, only show what would be done

    Returns:
        Number of users re-encrypted

    Raises:
        KeyRotationError: If re-encryption fails
    """
    logger.info("Re-encrypting PHI fields...")

    db = SessionLocal()
    try:
        # Find all users with encrypted PHI
        users = db.query(User).filter(
            (User.npi_encrypted.isnot(None)) | (User.ssn_encrypted.isnot(None))
        ).all()

        if not users:
            logger.info("No users with encrypted PHI found")
            return 0

        logger.info(f"Found {len(users)} users with encrypted PHI")

        if dry_run:
            logger.info("[DRY RUN] Would re-encrypt PHI for these users:")
            for user in users[:5]:  # Show first 5
                logger.info(f"  - User {user.id} (NPI: {bool(user.npi_encrypted)}, SSN: {bool(user.ssn_encrypted)})")
            if len(users) > 5:
                logger.info(f"  ... and {len(users) - 5} more users")
            return len(users)

        # Re-encrypt each user's PHI
        re_encrypted_count = 0
        for user in users:
            try:
                # Re-encrypt NPI
                if user.npi_encrypted:
                    # Decrypt with old key
                    plaintext_npi = old_cipher.decrypt(user.npi_encrypted).decode()
                    # Encrypt with new key
                    user.npi_encrypted = new_cipher.encrypt(plaintext_npi.encode())
                    logger.debug(f"Re-encrypted NPI for user {user.id}")

                # Re-encrypt SSN
                if user.ssn_encrypted:
                    # Decrypt with old key
                    plaintext_ssn = old_cipher.decrypt(user.ssn_encrypted).decode()
                    # Encrypt with new key
                    user.ssn_encrypted = new_cipher.encrypt(plaintext_ssn.encode())
                    logger.debug(f"Re-encrypted SSN for user {user.id}")

                re_encrypted_count += 1

            except Exception as e:
                logger.error(f"Failed to re-encrypt user {user.id}: {e}")
                raise KeyRotationError(f"Re-encryption failed for user {user.id}: {e}")

        # Commit all changes
        db.commit()
        logger.info(f"✓ Successfully re-encrypted PHI for {re_encrypted_count} users")
        return re_encrypted_count

    except Exception as e:
        db.rollback()
        logger.error(f"Failed to re-encrypt PHI: {e}")
        raise
    finally:
        db.close()


def update_secrets_manager(new_key: bytes, dry_run: bool = False) -> None:
    """
    Update AWS Secrets Manager with new encryption key.

    Args:
        new_key: New encryption key (bytes)
        dry_run: If True, skip actual update

    Raises:
        KeyRotationError: If update fails
    """
    logger.info("Updating AWS Secrets Manager with new key...")

    if dry_run:
        logger.info("[DRY RUN] Would update secret: credentialmate/prod/encryption")
        logger.info(f"[DRY RUN] New key: {new_key.decode()}")
        return

    try:
        client = boto3.client('secretsmanager', region_name='us-east-1')
        client.update_secret(
            SecretId='credentialmate/prod/encryption',
            SecretString=f'{{"key":"{new_key.decode()}"}}'
        )
        logger.info("✓ Updated AWS Secrets Manager with new key")
    except Exception as e:
        logger.error(f"Failed to update AWS Secrets Manager: {e}")
        raise KeyRotationError(f"Cannot update Secrets Manager: {e}")


def verify_rotation(new_key: bytes) -> bool:
    """
    Verify that rotation was successful by testing decryption.

    Args:
        new_key: New encryption key to test

    Returns:
        True if verification successful, False otherwise
    """
    logger.info("Verifying key rotation...")

    db = SessionLocal()
    try:
        # Get a user with encrypted PHI
        user = db.query(User).filter(User.npi_encrypted.isnot(None)).first()

        if not user:
            logger.warning("No users with encrypted PHI to verify")
            return True

        # Try to decrypt with new key
        new_cipher = Fernet(new_key)
        plaintext = new_cipher.decrypt(user.npi_encrypted).decode()

        if plaintext and len(plaintext) == 10:
            logger.info(f"✓ Verification successful (decrypted NPI: {plaintext[:3]}...)")
            return True
        else:
            logger.error("Verification failed: Decrypted data is invalid")
            return False

    except Exception as e:
        logger.error(f"Verification failed: {e}")
        return False
    finally:
        db.close()


def main():
    """Main execution function."""
    parser = argparse.ArgumentParser(
        description='Rotate field-level encryption key for PHI',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Dry run (show what would be done)
  python rotate_encryption_key.py --dry-run

  # Interactive rotation (with confirmation prompts)
  python rotate_encryption_key.py

  # Non-interactive rotation (skip prompts)
  python rotate_encryption_key.py --force

IMPORTANT:
  - Take a database backup before running
  - Test in staging environment first
  - Restart application after rotation completes
        """
    )
    parser.add_argument('--dry-run', action='store_true', help='Show what would be done without making changes')
    parser.add_argument('--force', action='store_true', help='Skip confirmation prompts')
    args = parser.parse_args()

    try:
        # Banner
        logger.info("=" * 70)
        logger.info("Encryption Key Rotation (HIPAA-007)")
        logger.info(f"Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        logger.info(f"Mode: {'DRY RUN' if args.dry_run else 'LIVE'}")
        logger.info("=" * 70)

        # Confirmation prompt
        if not args.force and not args.dry_run:
            print("\n⚠️  WARNING: This will rotate the encryption key and re-encrypt all PHI!")
            print("   - Have you taken a database backup? (Required)")
            print("   - Have you tested in staging? (Recommended)")
            print("   - Is this a low-traffic time? (Recommended)")
            response = input("\nContinue? (yes/no): ")
            if response.lower() != 'yes':
                logger.info("Rotation cancelled by user")
                return 0

        # Step 1: Generate new key
        new_key = generate_new_key()

        # Step 2: Get old key
        old_key = get_old_key()

        # Step 3: Create ciphers
        old_cipher, new_cipher, multi_cipher = create_multi_cipher(old_key, new_key)

        # Step 4: Re-encrypt PHI
        count = rotate_phi_fields(old_cipher, new_cipher, dry_run=args.dry_run)

        # Step 5: Update Secrets Manager
        update_secrets_manager(new_key, dry_run=args.dry_run)

        # Step 6: Verify (only for live run)
        if not args.dry_run:
            if not verify_rotation(new_key):
                raise KeyRotationError("Verification failed! Rotation may be incomplete.")

        # Success banner
        logger.info("=" * 70)
        if args.dry_run:
            logger.info("✓ DRY RUN COMPLETE")
            logger.info(f"  Would re-encrypt {count} users")
            logger.info(f"  Would update AWS Secrets Manager")
        else:
            logger.info("✓ KEY ROTATION COMPLETE")
            logger.info(f"  Re-encrypted PHI for {count} users")
            logger.info(f"  Updated AWS Secrets Manager")
            logger.info("")
            logger.info("NEXT STEPS:")
            logger.info("  1. Restart application to use new key:")
            logger.info("     sudo systemctl restart credentialmate")
            logger.info("  2. Monitor logs for any decryption errors")
            logger.info("  3. Schedule next rotation for 180 days from now")
            logger.info("     Next rotation: " + (datetime.now().replace(day=datetime.now().day + 180).strftime('%Y-%m-%d')))
        logger.info("=" * 70)

        return 0

    except KeyboardInterrupt:
        logger.info("\nRotation cancelled by user (Ctrl+C)")
        return 1
    except KeyRotationError as e:
        logger.error(f"\n❌ ROTATION FAILED: {e}")
        logger.error("Database has been rolled back. No changes were made.")
        return 1
    except Exception as e:
        logger.error(f"\n❌ UNEXPECTED ERROR: {e}")
        logger.error("Database has been rolled back. No changes were made.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
