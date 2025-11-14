"""
Unit tests for License model.

Tests for the License model's creation, validation, and properties.
Following TDD Red-Green-Refactor cycle.

Author: Claude Code
Module: licenses
"""

import pytest
from datetime import date, datetime, timedelta
from sqlalchemy.exc import IntegrityError

from app.models.license import License, LicenseStatus
from app.models.user import User, UserRole


class TestLicenseModel:
    """Test suite for License model."""

    def test_license_creation(self, db_session, sample_user):
        """Test creating a basic license."""
        license_data = {
            "user_id": sample_user.id,
            "state": "TX",
            "license_number": "TX12345678",
            "license_type": "MD",
            "issue_date": date(2020, 1, 1),
            "expiration_date": date(2025, 1, 1),
            "status": LicenseStatus.ACTIVE,
            "renewal_cycle_months": 24,
        }

        license = License(**license_data)
        db_session.add(license)
        db_session.commit()

        assert license.id is not None
        assert license.user_id == sample_user.id
        assert license.state == "TX"
        assert license.license_number == "TX12345678"
        assert license.license_type == "MD"
        assert license.status == LicenseStatus.ACTIVE
        assert license.renewal_cycle_months == 24

    def test_license_requires_user_id(self, db_session):
        """Test that user_id is required."""
        license = License(
            state="CA",
            license_number="CA123456",
            license_type="MD",
            issue_date=date(2020, 1, 1),
            expiration_date=date(2025, 1, 1),
            status=LicenseStatus.ACTIVE,
        )
        db_session.add(license)

        with pytest.raises(IntegrityError):
            db_session.commit()

    def test_license_requires_state(self, db_session, sample_user):
        """Test that state is required."""
        license = License(
            user_id=sample_user.id,
            license_number="TX123456",
            license_type="MD",
            issue_date=date(2020, 1, 1),
            expiration_date=date(2025, 1, 1),
            status=LicenseStatus.ACTIVE,
        )
        db_session.add(license)

        with pytest.raises(IntegrityError):
            db_session.commit()

    def test_license_requires_license_number(self, db_session, sample_user):
        """Test that license_number is required."""
        license = License(
            user_id=sample_user.id,
            state="TX",
            license_type="MD",
            issue_date=date(2020, 1, 1),
            expiration_date=date(2025, 1, 1),
            status=LicenseStatus.ACTIVE,
        )
        db_session.add(license)

        with pytest.raises(IntegrityError):
            db_session.commit()

    def test_license_unique_user_state(self, db_session, sample_user):
        """Test that user can only have one active license per state."""
        # Create first license
        license1 = License(
            user_id=sample_user.id,
            state="TX",
            license_number="TX123456",
            license_type="MD",
            issue_date=date(2020, 1, 1),
            expiration_date=date(2025, 1, 1),
            status=LicenseStatus.ACTIVE,
            renewal_cycle_months=24,
        )
        db_session.add(license1)
        db_session.commit()

        # Try to create second license for same user and state
        license2 = License(
            user_id=sample_user.id,
            state="TX",
            license_number="TX999999",
            license_type="DO",
            issue_date=date(2021, 1, 1),
            expiration_date=date(2026, 1, 1),
            status=LicenseStatus.ACTIVE,
            renewal_cycle_months=24,
        )
        db_session.add(license2)

        with pytest.raises(IntegrityError):
            db_session.commit()

    def test_license_allows_multiple_states(self, db_session, sample_user):
        """Test that user can have licenses in multiple states."""
        license_tx = License(
            user_id=sample_user.id,
            state="TX",
            license_number="TX123456",
            license_type="MD",
            issue_date=date(2020, 1, 1),
            expiration_date=date(2025, 1, 1),
            status=LicenseStatus.ACTIVE,
            renewal_cycle_months=24,
        )
        license_ca = License(
            user_id=sample_user.id,
            state="CA",
            license_number="CA987654",
            license_type="MD",
            issue_date=date(2020, 6, 1),
            expiration_date=date(2025, 6, 1),
            status=LicenseStatus.ACTIVE,
            renewal_cycle_months=24,
        )

        db_session.add(license_tx)
        db_session.add(license_ca)
        db_session.commit()

        assert license_tx.id is not None
        assert license_ca.id is not None

    def test_license_status_enum_values(self, db_session, sample_user):
        """Test all valid license status values."""
        statuses = [
            LicenseStatus.ACTIVE,
            LicenseStatus.EXPIRED,
            LicenseStatus.INACTIVE,
            LicenseStatus.SUSPENDED,
        ]

        for status in statuses:
            license = License(
                user_id=sample_user.id,
                state=f"S{statuses.index(status)}",
                license_number=f"LIC{statuses.index(status)}",
                license_type="MD",
                issue_date=date(2020, 1, 1),
                expiration_date=date(2025, 1, 1),
                status=status,
                renewal_cycle_months=24,
            )
            db_session.add(license)
            db_session.commit()

            assert license.status == status
            db_session.rollback()

    def test_license_timestamps(self, db_session, sample_user):
        """Test that created_at and updated_at are set automatically."""
        license = License(
            user_id=sample_user.id,
            state="TX",
            license_number="TX123456",
            license_type="MD",
            issue_date=date(2020, 1, 1),
            expiration_date=date(2025, 1, 1),
            status=LicenseStatus.ACTIVE,
            renewal_cycle_months=24,
        )
        db_session.add(license)
        db_session.commit()

        assert license.created_at is not None
        assert license.updated_at is not None
        assert isinstance(license.created_at, datetime)
        assert isinstance(license.updated_at, datetime)

    def test_license_metadata_jsonb(self, db_session, sample_user):
        """Test that metadata can store JSONB data."""
        metadata = {
            "board_actions": [],
            "specializations": ["Family Medicine", "Emergency Medicine"],
            "notes": "Example metadata"
        }

        license = License(
            user_id=sample_user.id,
            state="TX",
            license_number="TX123456",
            license_type="MD",
            issue_date=date(2020, 1, 1),
            expiration_date=date(2025, 1, 1),
            status=LicenseStatus.ACTIVE,
            renewal_cycle_months=24,
            license_metadata=metadata,
        )
        db_session.add(license)
        db_session.commit()

        assert license.license_metadata == metadata

    def test_license_relationship_with_user(self, db_session, sample_user):
        """Test License has relationship with User."""
        license = License(
            user_id=sample_user.id,
            state="TX",
            license_number="TX123456",
            license_type="MD",
            issue_date=date(2020, 1, 1),
            expiration_date=date(2025, 1, 1),
            status=LicenseStatus.ACTIVE,
            renewal_cycle_months=24,
        )
        db_session.add(license)
        db_session.commit()

        # Access relationship
        assert license.user.id == sample_user.id
        assert license.user.email == sample_user.email

    def test_license_user_cascade_delete(self, db_session, sample_user):
        """Test that deleting user deletes associated licenses."""
        license = License(
            user_id=sample_user.id,
            state="TX",
            license_number="TX123456",
            license_type="MD",
            issue_date=date(2020, 1, 1),
            expiration_date=date(2025, 1, 1),
            status=LicenseStatus.ACTIVE,
            renewal_cycle_months=24,
        )
        db_session.add(license)
        db_session.commit()

        license_id = license.id

        # Delete user
        db_session.delete(sample_user)
        db_session.commit()

        # License should be deleted
        deleted_license = db_session.query(License).filter_by(id=license_id).first()
        assert deleted_license is None

    def test_license_repr(self, db_session, sample_user):
        """Test License __repr__ doesn't expose PHI."""
        license = License(
            user_id=sample_user.id,
            state="TX",
            license_number="TX123456",
            license_type="MD",
            issue_date=date(2020, 1, 1),
            expiration_date=date(2025, 1, 1),
            status=LicenseStatus.ACTIVE,
            renewal_cycle_months=24,
        )
        db_session.add(license)
        db_session.commit()

        repr_str = repr(license)

        # Should contain ID and state but not license number
        assert str(license.id) in repr_str
        assert license.state in repr_str
        assert license.license_number not in repr_str
