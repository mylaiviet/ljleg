"""
Unit tests for CMEActivity model.

Tests for the CMEActivity model's creation, validation, and properties.
Following TDD Red-Green-Refactor cycle.

Author: Claude Code
Module: cme
"""

import pytest
from datetime import date, datetime
from sqlalchemy.exc import IntegrityError

from app.models.cme_activity import CMEActivity
from app.models.user import User


class TestCMEActivityModel:
    """Test suite for CMEActivity model."""

    def test_cme_activity_creation(self, db_session, sample_user):
        """Test creating a basic CME activity."""
        activity_data = {
            "user_id": sample_user.id,
            "title": "Pain Management Course",
            "provider": "American Medical Association",
            "activity_type": "Course",
            "category": "Pain Management",
            "credits": 5.0,
            "completion_date": date(2024, 6, 15),
        }

        activity = CMEActivity(**activity_data)
        db_session.add(activity)
        db_session.commit()

        assert activity.id is not None
        assert activity.user_id == sample_user.id
        assert activity.title == "Pain Management Course"
        assert activity.provider == "American Medical Association"
        assert activity.activity_type == "Course"
        assert activity.category == "Pain Management"
        assert activity.credits == 5.0
        assert activity.completion_date == date(2024, 6, 15)

    def test_cme_activity_requires_user_id(self, db_session):
        """Test that user_id is required."""
        activity = CMEActivity(
            title="Test Course",
            provider="Test Provider",
            activity_type="Course",
            category="General",
            credits=2.0,
            completion_date=date(2024, 1, 1),
        )
        db_session.add(activity)

        with pytest.raises(IntegrityError):
            db_session.commit()

    def test_cme_activity_requires_title(self, db_session, sample_user):
        """Test that title is required."""
        activity = CMEActivity(
            user_id=sample_user.id,
            provider="Test Provider",
            activity_type="Course",
            category="General",
            credits=2.0,
            completion_date=date(2024, 1, 1),
        )
        db_session.add(activity)

        with pytest.raises(IntegrityError):
            db_session.commit()

    def test_cme_activity_requires_credits(self, db_session, sample_user):
        """Test that credits is required."""
        activity = CMEActivity(
            user_id=sample_user.id,
            title="Test Course",
            provider="Test Provider",
            activity_type="Course",
            category="General",
            completion_date=date(2024, 1, 1),
        )
        db_session.add(activity)

        with pytest.raises(IntegrityError):
            db_session.commit()

    def test_cme_activity_credits_positive(self, db_session, sample_user):
        """Test that credits must be positive."""
        activity = CMEActivity(
            user_id=sample_user.id,
            title="Test Course",
            provider="Test Provider",
            activity_type="Course",
            category="General",
            credits=-5.0,  # Negative credits
            completion_date=date(2024, 1, 1),
        )
        db_session.add(activity)

        with pytest.raises(IntegrityError):
            db_session.commit()

    def test_cme_activity_state_specific(self, db_session, sample_user):
        """Test creating state-specific CME activity."""
        activity = CMEActivity(
            user_id=sample_user.id,
            title="Texas Ethics Course",
            provider="Texas Medical Board",
            activity_type="Course",
            category="Ethics",
            credits=2.0,
            completion_date=date(2024, 3, 1),
            state="TX",
        )
        db_session.add(activity)
        db_session.commit()

        assert activity.state == "TX"

    def test_cme_activity_with_notes(self, db_session, sample_user):
        """Test CME activity with notes field."""
        activity = CMEActivity(
            user_id=sample_user.id,
            title="Test Course",
            provider="Test Provider",
            activity_type="Course",
            category="General",
            credits=3.0,
            completion_date=date(2024, 1, 1),
            notes="Completed online, certificate received",
        )
        db_session.add(activity)
        db_session.commit()

        assert activity.notes == "Completed online, certificate received"

    def test_cme_activity_with_certificate_url(self, db_session, sample_user):
        """Test CME activity with certificate URL."""
        activity = CMEActivity(
            user_id=sample_user.id,
            title="Test Course",
            provider="Test Provider",
            activity_type="Course",
            category="General",
            credits=3.0,
            completion_date=date(2024, 1, 1),
            certificate_url="https://s3.amazonaws.com/certs/cert123.pdf",
        )
        db_session.add(activity)
        db_session.commit()

        assert activity.certificate_url == "https://s3.amazonaws.com/certs/cert123.pdf"

    def test_cme_activity_timestamps(self, db_session, sample_user):
        """Test that created_at and updated_at are set automatically."""
        activity = CMEActivity(
            user_id=sample_user.id,
            title="Test Course",
            provider="Test Provider",
            activity_type="Course",
            category="General",
            credits=2.0,
            completion_date=date(2024, 1, 1),
        )
        db_session.add(activity)
        db_session.commit()

        assert activity.created_at is not None
        assert activity.updated_at is not None
        assert isinstance(activity.created_at, datetime)
        assert isinstance(activity.updated_at, datetime)

    def test_cme_activity_metadata_jsonb(self, db_session, sample_user):
        """Test that metadata can store JSONB data."""
        metadata = {
            "accreditation_number": "ACC123456",
            "accrediting_body": "ACCME",
            "tags": ["pain management", "ethics"]
        }

        activity = CMEActivity(
            user_id=sample_user.id,
            title="Test Course",
            provider="Test Provider",
            activity_type="Course",
            category="General",
            credits=2.0,
            completion_date=date(2024, 1, 1),
            cme_metadata=metadata,
        )
        db_session.add(activity)
        db_session.commit()

        assert activity.cme_metadata == metadata

    def test_cme_activity_relationship_with_user(self, db_session, sample_user):
        """Test CMEActivity has relationship with User."""
        activity = CMEActivity(
            user_id=sample_user.id,
            title="Test Course",
            provider="Test Provider",
            activity_type="Course",
            category="General",
            credits=2.0,
            completion_date=date(2024, 1, 1),
        )
        db_session.add(activity)
        db_session.commit()

        # Access relationship
        assert activity.user.id == sample_user.id
        assert activity.user.email == sample_user.email

    def test_cme_activity_user_cascade_delete(self, db_session, sample_user):
        """Test that deleting user deletes associated CME activities."""
        activity = CMEActivity(
            user_id=sample_user.id,
            title="Test Course",
            provider="Test Provider",
            activity_type="Course",
            category="General",
            credits=2.0,
            completion_date=date(2024, 1, 1),
        )
        db_session.add(activity)
        db_session.commit()

        activity_id = activity.id

        # Delete user
        db_session.delete(sample_user)
        db_session.commit()

        # Activity should be deleted
        deleted_activity = db_session.query(CMEActivity).filter_by(id=activity_id).first()
        assert deleted_activity is None

    def test_cme_activity_repr(self, db_session, sample_user):
        """Test CMEActivity __repr__ doesn't expose PHI."""
        activity = CMEActivity(
            user_id=sample_user.id,
            title="Pain Management Course",
            provider="Test Provider",
            activity_type="Course",
            category="Pain Management",
            credits=5.0,
            completion_date=date(2024, 6, 15),
        )
        db_session.add(activity)
        db_session.commit()

        repr_str = repr(activity)

        # Should contain ID and category but not title
        assert str(activity.id) in repr_str
        assert activity.category in repr_str
        assert activity.title not in repr_str

    def test_cme_activity_multiple_per_user(self, db_session, sample_user):
        """Test user can have multiple CME activities."""
        activity1 = CMEActivity(
            user_id=sample_user.id,
            title="Course 1",
            provider="Provider A",
            activity_type="Course",
            category="General",
            credits=2.0,
            completion_date=date(2024, 1, 1),
        )
        activity2 = CMEActivity(
            user_id=sample_user.id,
            title="Course 2",
            provider="Provider B",
            activity_type="Conference",
            category="Ethics",
            credits=3.0,
            completion_date=date(2024, 2, 1),
        )

        db_session.add(activity1)
        db_session.add(activity2)
        db_session.commit()

        assert activity1.id is not None
        assert activity2.id is not None
        assert activity1.id != activity2.id
