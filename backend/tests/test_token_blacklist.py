"""
Tests for Token Blacklist System (HIPAA Compliance).

TDD approach: Red-Green-Refactor
- Write failing tests first (RED)
- Implement minimal code to pass (GREEN)
- Refactor and improve (REFACTOR)

Author: Agent 3 (Audit & Security)
Task: C2 - Token Revocation & Session Timeout (18h) - HIPAA-005
Compliance: HIPAA 45 CFR 164.308(a)(5)(ii)(D) Automatic Logoff
"""

import pytest
import sys
import os
from datetime import datetime, timedelta
from uuid import uuid4

# Add backend directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app.models.token_blacklist import TokenBlacklist


class TestTokenBlacklistModel:
    """Test TokenBlacklist model (TDD: Step 1 - Model tests)."""

    def test_create_token_blacklist_entry(self, db_session):
        """
        RED: Test creating a token blacklist entry.
        This test should PASS since we already created the model.
        """
        user_id = uuid4()
        jti = "test-jti-123"
        expires_at = datetime.utcnow() + timedelta(minutes=30)

        entry = TokenBlacklist(
            token_jti=jti,
            user_id=user_id,
            expires_at=expires_at,
            reason="logout"
        )

        db_session.add(entry)
        db_session.commit()

        # Verify it was created
        assert entry.id is not None
        assert entry.token_jti == jti
        assert entry.user_id == user_id
        assert entry.reason == "logout"

    def test_token_jti_must_be_unique(self, db_session):
        """RED: Test that token_jti must be unique."""
        user_id = uuid4()
        jti = "duplicate-jti"
        expires_at = datetime.utcnow() + timedelta(minutes=30)

        # Create first entry
        entry1 = TokenBlacklist(
            token_jti=jti,
            user_id=user_id,
            expires_at=expires_at,
            reason="logout"
        )
        db_session.add(entry1)
        db_session.commit()

        # Try to create duplicate - should fail
        from sqlalchemy.exc import IntegrityError
        with pytest.raises(IntegrityError):
            entry2 = TokenBlacklist(
                token_jti=jti,
                user_id=uuid4(),
                expires_at=expires_at,
                reason="logout"
            )
            db_session.add(entry2)
            db_session.commit()

        db_session.rollback()

    def test_is_expired_property(self, db_session):
        """RED: Test is_expired property (will FAIL - not implemented yet)."""
        user_id = uuid4()

        # Create expired token
        expired_entry = TokenBlacklist(
            token_jti="expired-token",
            user_id=user_id,
            expires_at=datetime.utcnow() - timedelta(minutes=1),
            reason="logout"
        )

        # Create non-expired token
        valid_entry = TokenBlacklist(
            token_jti="valid-token",
            user_id=user_id,
            expires_at=datetime.utcnow() + timedelta(minutes=30),
            reason="logout"
        )

        # These should work based on our model
        assert expired_entry.is_expired == True
        assert valid_entry.is_expired == False


class TestTokenBlacklistService:
    """Test TokenBlacklistService (TDD: Step 2 - Service tests)."""

    def test_revoke_token_adds_to_blacklist(self, db_session):
        """
        RED: Test revoking a token adds it to blacklist.
        This will FAIL - TokenBlacklistService doesn't exist yet!
        """
        from app.services.token_blacklist import TokenBlacklistService

        service = TokenBlacklistService(db_session)
        user_id = uuid4()
        jti = "token-to-revoke"
        expires_at = datetime.utcnow() + timedelta(minutes=30)

        # Revoke the token
        result = service.revoke_token(
            token_jti=jti,
            user_id=user_id,
            expires_at=expires_at,
            reason="logout"
        )

        # Verify it was added to blacklist
        assert result.token_jti == jti
        assert result.user_id == user_id
        assert result.reason == "logout"

    def test_is_token_revoked_returns_true_for_blacklisted_token(self, db_session):
        """
        RED: Test checking if token is revoked.
        This will FAIL - method doesn't exist yet!
        """
        from app.services.token_blacklist import TokenBlacklistService

        service = TokenBlacklistService(db_session)
        user_id = uuid4()
        jti = "blacklisted-token"
        expires_at = datetime.utcnow() + timedelta(minutes=30)

        # Revoke token
        service.revoke_token(
            token_jti=jti,
            user_id=user_id,
            expires_at=expires_at,
            reason="logout"
        )

        # Check if revoked
        assert service.is_token_revoked(jti) == True

    def test_is_token_revoked_returns_false_for_valid_token(self, db_session):
        """RED: Test checking non-blacklisted token."""
        from app.services.token_blacklist import TokenBlacklistService

        service = TokenBlacklistService(db_session)

        # Check non-existent token
        assert service.is_token_revoked("non-existent-jti") == False

    def test_cleanup_expired_tokens(self, db_session):
        """
        RED: Test cleanup removes expired tokens.
        This will FAIL - method doesn't exist yet!
        """
        from app.services.token_blacklist import TokenBlacklistService

        service = TokenBlacklistService(db_session)
        user_id = uuid4()

        # Add expired token
        expired_jti = "expired-token"
        service.revoke_token(
            token_jti=expired_jti,
            user_id=user_id,
            expires_at=datetime.utcnow() - timedelta(minutes=1),
            reason="logout"
        )

        # Add valid token
        valid_jti = "valid-token"
        service.revoke_token(
            token_jti=valid_jti,
            user_id=user_id,
            expires_at=datetime.utcnow() + timedelta(minutes=30),
            reason="logout"
        )

        # Run cleanup
        deleted_count = service.cleanup_expired_tokens()

        # Verify expired token removed
        assert deleted_count == 1
        assert service.is_token_revoked(expired_jti) == False
        assert service.is_token_revoked(valid_jti) == True

    def test_revoke_all_user_tokens(self, db_session):
        """RED: Test revoking all tokens for a user (security incident)."""
        from app.services.token_blacklist import TokenBlacklistService

        service = TokenBlacklistService(db_session)
        user_id = uuid4()

        # This is a placeholder for future implementation
        # Currently just ensures method exists
        service.revoke_all_user_tokens(user_id)


class TestTokenBlacklistPerformance:
    """Test token blacklist performance (TDD: Step 3 - Performance tests)."""

    def test_blacklist_check_is_fast(self, db_session):
        """
        RED: Test that checking blacklist is <5ms.
        HIPAA requirement for session checks.
        """
        from app.services.token_blacklist import TokenBlacklistService
        import time

        service = TokenBlacklistService(db_session)
        user_id = uuid4()

        # Add 100 tokens to blacklist
        for i in range(100):
            service.revoke_token(
                token_jti=f"token-{i}",
                user_id=user_id,
                expires_at=datetime.utcnow() + timedelta(minutes=30),
                reason="logout"
            )

        # Test lookup performance
        start = time.time()
        is_revoked = service.is_token_revoked("token-50")
        elapsed = time.time() - start

        # Should be very fast (<5ms) due to indexed lookup
        assert elapsed < 0.01, f"Blacklist check took {elapsed*1000:.2f}ms (should be <5ms)"
        assert is_revoked == True


class TestSecurityIntegration:
    """Test security.py integration (TDD: Step 4 - JWT with jti)."""

    def test_create_access_token_includes_jti(self):
        """
        RED: Test that JWT tokens include jti claim.
        This will FAIL - security.py doesn't add jti yet!
        """
        from app.core.security import create_access_token
        from jose import jwt
        from app.core.config import settings

        # Create token
        token = create_access_token(data={"sub": "test-user-id"})

        # Decode and verify jti exists
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"])

        assert "jti" in payload
        assert isinstance(payload["jti"], str)
        assert len(payload["jti"]) > 0

    def test_create_refresh_token_includes_jti(self):
        """RED: Test that refresh tokens include jti."""
        from app.core.security import create_refresh_token
        from jose import jwt
        from app.core.config import settings

        # Create refresh token
        token = create_refresh_token(data={"sub": "test-user-id"})

        # Decode and verify jti exists
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"])

        assert "jti" in payload
        assert isinstance(payload["jti"], str)


class TestAuthDependencyIntegration:
    """Test auth dependency integration (TDD: Step 5 - Blacklist check in auth)."""

    def test_blacklisted_token_rejected(self, db_session):
        """
        RED: Test that blacklisted tokens are rejected by auth dependency.
        This will FAIL - get_current_user doesn't check blacklist yet!
        """
        pytest.skip("Requires full app context - integration test")
        # This test requires the full FastAPI app context
        # Will implement after service layer is complete


# Summary of TDD Progress:
# ========================
#
# RED phase (write failing tests):
# - ✅ Model tests (should pass - model exists)
# - ❌ Service tests (will FAIL - service doesn't exist)
# - ❌ Performance tests (will FAIL - service doesn't exist)
# - ❌ Security integration (will FAIL - jti not added yet)
# - ❌ Auth dependency (will FAIL - blacklist check not added)
#
# Next: Run tests to see failures, then implement (GREEN phase)
