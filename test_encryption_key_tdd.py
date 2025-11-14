#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TDD Test Script: Encryption Key Generation
Phase 1.1 - RED phase test

This test validates Fernet encryption key generation for HIPAA PHI encryption.
Following TDD methodology: RED → GREEN → REFACTOR → VERIFY

Session: 20251112-DEPLOY-A
Governance: CSV-first + TDD
"""

from cryptography.fernet import Fernet
import sys
import os

# Fix Windows console encoding
if sys.platform == 'win32':
    os.system('chcp 65001 > nul')
    sys.stdout.reconfigure(encoding='utf-8')


def test_encryption_key_generation():
    """
    RED Phase: Test that Fernet key generation works correctly

    Requirements:
    - Key must be bytes type
    - Key must be 44 characters (base64 encoded 32-byte key)
    - Key must successfully encrypt/decrypt test data
    """
    print("=" * 70)
    print("TDD Test: Encryption Key Generation")
    print("=" * 70)

    # RED: Generate key (this should work, but we're validating format)
    print("\n[RED] Testing key generation...")
    key = Fernet.generate_key()

    # Validate key format
    assert isinstance(key, bytes), f"❌ Key must be bytes, got {type(key)}"
    print(f"✅ Key type: {type(key).__name__}")

    assert len(key) == 44, f"❌ Key must be 44 chars, got {len(key)}"
    print(f"✅ Key length: {len(key)} characters")

    # Display key (first 20 chars only for security)
    print(f"✅ Generated key: {key[:20].decode()}... (truncated)")

    # GREEN: Test encryption/decryption works
    print("\n[GREEN] Testing encryption/decryption...")
    cipher = Fernet(key)

    # Test with NPI (typical PHI data)
    test_npi = b"1234567890"
    encrypted_npi = cipher.encrypt(test_npi)
    decrypted_npi = cipher.decrypt(encrypted_npi)

    assert decrypted_npi == test_npi, "❌ Decryption failed"
    print(f"✅ NPI encryption: {test_npi.decode()} → {encrypted_npi[:30]}... → {decrypted_npi.decode()}")

    # Test with SSN (typical PHI data)
    test_ssn = b"123-45-6789"
    encrypted_ssn = cipher.encrypt(test_ssn)
    decrypted_ssn = cipher.decrypt(encrypted_ssn)

    assert decrypted_ssn == test_ssn, "❌ Decryption failed"
    print(f"✅ SSN encryption: {test_ssn.decode()} → {encrypted_ssn[:30]}... → {decrypted_ssn.decode()}")

    # VERIFY: Test key persistence (decode/encode cycle)
    print("\n[VERIFY] Testing key persistence...")
    key_string = key.decode('utf-8')
    key_restored = key_string.encode('utf-8')

    assert key_restored == key, "❌ Key persistence failed"
    print(f"✅ Key persists through encode/decode cycle")

    # Test with restored key
    cipher_restored = Fernet(key_restored)
    test_data = b"test-persistence"
    encrypted = cipher_restored.encrypt(test_data)
    decrypted = cipher_restored.decrypt(encrypted)

    assert decrypted == test_data, "❌ Restored key doesn't work"
    print(f"✅ Restored key works correctly")

    print("\n" + "=" * 70)
    print("✅ ALL TESTS PASSED - Encryption key generation validated")
    print("=" * 70)

    return key


def generate_production_key():
    """
    Generate production encryption key for AWS Secrets Manager
    """
    print("\n" + "=" * 70)
    print("PRODUCTION KEY GENERATION")
    print("=" * 70)

    key = Fernet.generate_key()
    key_string = key.decode('utf-8')

    print(f"\n🔑 Production Encryption Key:")
    print(f"   {key_string}")
    print(f"\n⚠️  SECURITY NOTICE:")
    print(f"   - Store this key in AWS Secrets Manager")
    print(f"   - Never commit to git")
    print(f"   - Never log in plaintext")
    print(f"   - Key will be used for PHI encryption (NPI, SSN)")

    return key_string


if __name__ == "__main__":
    try:
        # Run TDD tests
        test_key = test_encryption_key_generation()

        # Generate production key
        production_key = generate_production_key()

        print("\n" + "=" * 70)
        print("✅ Phase 1.1 TDD: RED → GREEN → VERIFY COMPLETE")
        print("=" * 70)

        sys.exit(0)

    except AssertionError as e:
        print(f"\n❌ TEST FAILED: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        sys.exit(1)
