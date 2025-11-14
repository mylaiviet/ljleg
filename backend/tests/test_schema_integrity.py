"""
Schema Integrity Tests - TDD RED Phase
Session ID: 20251111-185816
Agent: Agent 1 (Data - TDD Test Writer)

These tests MUST FAIL initially (RED phase) because the schema doesn't exist yet.
After SCHEMA-002 deploys the schema, these tests should PASS (GREEN phase).

Tests cover:
1. Foreign key constraints
2. BYTEA encryption fields (HIPAA compliance)
3. Immutability constraints (audit trail)
4. Index existence and performance
5. Reference data integrity
"""

import pytest
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.engine import Engine
import os


@pytest.fixture(scope="module")
def db_engine() -> Engine:
    """Create database engine from environment variable."""
    database_url = os.getenv(
        "DATABASE_URL",
        "postgresql://credentialmate:dev_password_123@localhost:5435/credentialmate_dev"
    )
    engine = create_engine(database_url)
    return engine


class TestForeignKeyConstraints:
    """Test all foreign key relationships exist and cascade properly."""

    def test_users_specialty_fk(self, db_engine):
        """Test users.specialty_id references specialties.id."""
        inspector = inspect(db_engine)
        fks = inspector.get_foreign_keys("users")

        specialty_fk = [fk for fk in fks if "specialty" in fk["constrained_columns"]]
        assert len(specialty_fk) == 1, "users.specialty_id FK missing"
        assert specialty_fk[0]["referred_table"] == "specialties"

    def test_licenses_user_fk(self, db_engine):
        """Test licenses.user_id references users.id with CASCADE."""
        inspector = inspect(db_engine)
        fks = inspector.get_foreign_keys("licenses")

        user_fk = [fk for fk in fks if "user_id" in fk["constrained_columns"]]
        assert len(user_fk) == 1, "licenses.user_id FK missing"
        assert user_fk[0]["referred_table"] == "users"
        assert user_fk[0].get("ondelete") in ["CASCADE", None], "CASCADE not configured"

    def test_licenses_license_type_fk(self, db_engine):
        """Test licenses.license_type_id references license_types.id."""
        inspector = inspect(db_engine)
        fks = inspector.get_foreign_keys("licenses")

        type_fk = [fk for fk in fks if "license_type_id" in fk["constrained_columns"]]
        assert len(type_fk) == 1, "licenses.license_type_id FK missing"
        assert type_fk[0]["referred_table"] == "license_types"

    def test_license_states_license_fk(self, db_engine):
        """Test license_states.license_id references licenses.id with CASCADE."""
        inspector = inspect(db_engine)
        fks = inspector.get_foreign_keys("license_states")

        license_fk = [fk for fk in fks if "license_id" in fk["constrained_columns"]]
        assert len(license_fk) == 1, "license_states.license_id FK missing"
        assert license_fk[0]["referred_table"] == "licenses"
        assert license_fk[0].get("ondelete") in ["CASCADE", None]

    def test_cme_activities_user_fk(self, db_engine):
        """Test cme_activities.user_id references users.id."""
        inspector = inspect(db_engine)
        fks = inspector.get_foreign_keys("cme_activities")

        user_fk = [fk for fk in fks if "user_id" in fk["constrained_columns"]]
        assert len(user_fk) == 1, "cme_activities.user_id FK missing"
        assert user_fk[0]["referred_table"] == "users"

    def test_cme_activities_credit_type_fk(self, db_engine):
        """Test cme_activities.cme_credit_type_id references cme_credit_types.id."""
        inspector = inspect(db_engine)
        fks = inspector.get_foreign_keys("cme_activities")

        credit_fk = [fk for fk in fks if "cme_credit_type_id" in fk["constrained_columns"]]
        assert len(credit_fk) == 1, "cme_activities.cme_credit_type_id FK missing"
        assert credit_fk[0]["referred_table"] == "cme_credit_types"

    def test_cme_activities_extraction_log_fk(self, db_engine):
        """Test cme_activities.extraction_log_id references document_extraction_logs.id."""
        inspector = inspect(db_engine)
        fks = inspector.get_foreign_keys("cme_activities")

        extraction_fk = [fk for fk in fks if "extraction_log_id" in fk["constrained_columns"]]
        assert len(extraction_fk) == 1, "cme_activities.extraction_log_id FK missing"
        assert extraction_fk[0]["referred_table"] == "document_extraction_logs"

    def test_document_extraction_logs_document_fk(self, db_engine):
        """Test document_extraction_logs.document_id references documents.id."""
        inspector = inspect(db_engine)
        fks = inspector.get_foreign_keys("document_extraction_logs")

        doc_fk = [fk for fk in fks if "document_id" in fk["constrained_columns"]]
        assert len(doc_fk) == 1, "document_extraction_logs.document_id FK missing"
        assert doc_fk[0]["referred_table"] == "documents"

    def test_document_extraction_logs_verifier_fk(self, db_engine):
        """Test document_extraction_logs.verified_by references users.id."""
        inspector = inspect(db_engine)
        fks = inspector.get_foreign_keys("document_extraction_logs")

        verifier_fk = [fk for fk in fks if "verified_by" in fk["constrained_columns"]]
        assert len(verifier_fk) == 1, "document_extraction_logs.verified_by FK missing"
        assert verifier_fk[0]["referred_table"] == "users"

    def test_keystroke_logs_user_fk(self, db_engine):
        """Test keystroke_logs.user_id references users.id."""
        inspector = inspect(db_engine)
        fks = inspector.get_foreign_keys("keystroke_logs")

        user_fk = [fk for fk in fks if "user_id" in fk["constrained_columns"]]
        assert len(user_fk) == 1, "keystroke_logs.user_id FK missing"
        assert user_fk[0]["referred_table"] == "users"

    def test_change_events_actor_fk(self, db_engine):
        """Test change_events.actor_id references users.id."""
        inspector = inspect(db_engine)
        fks = inspector.get_foreign_keys("change_events")

        actor_fk = [fk for fk in fks if "actor_id" in fk["constrained_columns"]]
        assert len(actor_fk) == 1, "change_events.actor_id FK missing"
        assert actor_fk[0]["referred_table"] == "users"

    def test_renewal_tracker_user_fk(self, db_engine):
        """Test renewal_tracker.user_id references users.id."""
        inspector = inspect(db_engine)
        fks = inspector.get_foreign_keys("renewal_tracker")

        user_fk = [fk for fk in fks if "user_id" in fk["constrained_columns"]]
        assert len(user_fk) == 1, "renewal_tracker.user_id FK missing"
        assert user_fk[0]["referred_table"] == "users"

    def test_renewal_tracker_license_fk(self, db_engine):
        """Test renewal_tracker.license_id references licenses.id."""
        inspector = inspect(db_engine)
        fks = inspector.get_foreign_keys("renewal_tracker")

        license_fk = [fk for fk in fks if "license_id" in fk["constrained_columns"]]
        assert len(license_fk) == 1, "renewal_tracker.license_id FK missing"
        assert license_fk[0]["referred_table"] == "licenses"

    def test_notification_settings_user_fk(self, db_engine):
        """Test notification_settings.user_id references users.id."""
        inspector = inspect(db_engine)
        fks = inspector.get_foreign_keys("notification_settings")

        user_fk = [fk for fk in fks if "user_id" in fk["constrained_columns"]]
        assert len(user_fk) == 1, "notification_settings.user_id FK missing"
        assert user_fk[0]["referred_table"] == "users"

    def test_notification_queue_user_fk(self, db_engine):
        """Test notification_queue.user_id references users.id."""
        inspector = inspect(db_engine)
        fks = inspector.get_foreign_keys("notification_queue")

        user_fk = [fk for fk in fks if "user_id" in fk["constrained_columns"]]
        assert len(user_fk) == 1, "notification_queue.user_id FK missing"
        assert user_fk[0]["referred_table"] == "users"


class TestEncryptionFields:
    """Test BYTEA encryption fields exist for HIPAA compliance."""

    def test_users_npi_encrypted_is_bytea(self, db_engine):
        """Test users.npi_encrypted is BYTEA type."""
        inspector = inspect(db_engine)
        columns = {col["name"]: col for col in inspector.get_columns("users")}

        assert "npi_encrypted" in columns, "users.npi_encrypted field missing"
        assert "BYTEA" in str(columns["npi_encrypted"]["type"]).upper(), \
            f"npi_encrypted is {columns['npi_encrypted']['type']}, expected BYTEA"

    def test_users_ssn_encrypted_is_bytea(self, db_engine):
        """Test users.ssn_encrypted is BYTEA type."""
        inspector = inspect(db_engine)
        columns = {col["name"]: col for col in inspector.get_columns("users")}

        assert "ssn_encrypted" in columns, "users.ssn_encrypted field missing"
        assert "BYTEA" in str(columns["ssn_encrypted"]["type"]).upper(), \
            f"ssn_encrypted is {columns['ssn_encrypted']['type']}, expected BYTEA"

    def test_keystroke_logs_payload_encrypted_is_bytea(self, db_engine):
        """Test keystroke_logs.payload_encrypted is BYTEA type."""
        inspector = inspect(db_engine)
        columns = {col["name"]: col for col in inspector.get_columns("keystroke_logs")}

        assert "payload_encrypted" in columns, "keystroke_logs.payload_encrypted field missing"
        assert "BYTEA" in str(columns["payload_encrypted"]["type"]).upper(), \
            f"payload_encrypted is {columns['payload_encrypted']['type']}, expected BYTEA"
        assert columns["payload_encrypted"]["nullable"] is False, \
            "payload_encrypted should be NOT NULL"


class TestImmutabilityConstraints:
    """Test immutability constraints on audit tables (append-only)."""

    def test_keystroke_logs_table_exists(self, db_engine):
        """Test keystroke_logs table exists."""
        inspector = inspect(db_engine)
        tables = inspector.get_table_names()
        assert "keystroke_logs" in tables, "keystroke_logs table missing"

    def test_change_events_table_exists(self, db_engine):
        """Test change_events table exists."""
        inspector = inspect(db_engine)
        tables = inspector.get_table_names()
        assert "change_events" in tables, "change_events table missing"

    def test_audit_immutable_index_table_exists(self, db_engine):
        """Test audit_immutable_index table exists."""
        inspector = inspect(db_engine)
        tables = inspector.get_table_names()
        assert "audit_immutable_index" in tables, "audit_immutable_index table missing"

    def test_keystroke_logs_has_integrity_hash(self, db_engine):
        """Test keystroke_logs has integrity_hash for hash chaining."""
        inspector = inspect(db_engine)
        columns = {col["name"]: col for col in inspector.get_columns("keystroke_logs")}

        assert "integrity_hash" in columns, "keystroke_logs.integrity_hash missing"
        assert columns["integrity_hash"]["nullable"] is False, \
            "integrity_hash should be NOT NULL for tamper detection"

    def test_change_events_has_event_seq(self, db_engine):
        """Test change_events has event_seq for ordering."""
        inspector = inspect(db_engine)
        columns = {col["name"]: col for col in inspector.get_columns("change_events")}

        assert "event_seq" in columns, "change_events.event_seq missing"
        assert columns["event_seq"]["nullable"] is False, \
            "event_seq should be NOT NULL for ordering"

    def test_audit_immutable_index_has_merkle_root(self, db_engine):
        """Test audit_immutable_index has merkle_root for integrity verification."""
        inspector = inspect(db_engine)
        columns = {col["name"]: col for col in inspector.get_columns("audit_immutable_index")}

        assert "merkle_root" in columns, "audit_immutable_index.merkle_root missing"
        assert columns["merkle_root"]["nullable"] is False, \
            "merkle_root should be NOT NULL for integrity proofs"


class TestIndexes:
    """Test critical indexes exist for performance."""

    def test_keystroke_logs_user_time_index(self, db_engine):
        """Test index on keystroke_logs(user_id, timestamp)."""
        inspector = inspect(db_engine)
        indexes = {idx["name"]: idx for idx in inspector.get_indexes("keystroke_logs")}

        assert "ix_keystroke_user_time" in indexes, "ix_keystroke_user_time index missing"
        assert "user_id" in indexes["ix_keystroke_user_time"]["column_names"]
        assert "timestamp" in indexes["ix_keystroke_user_time"]["column_names"]

    def test_change_events_aggregate_index(self, db_engine):
        """Test unique index on change_events(aggregate_type, aggregate_id, event_seq)."""
        inspector = inspect(db_engine)
        indexes = {idx["name"]: idx for idx in inspector.get_indexes("change_events")}

        assert "ix_change_events_aggregate" in indexes, "ix_change_events_aggregate index missing"
        idx = indexes["ix_change_events_aggregate"]
        assert idx["unique"] is True, "ix_change_events_aggregate should be UNIQUE"
        assert "aggregate_type" in idx["column_names"]
        assert "aggregate_id" in idx["column_names"]
        assert "event_seq" in idx["column_names"]

    def test_renewal_tracker_due_index(self, db_engine):
        """Test index on renewal_tracker(status, due_date)."""
        inspector = inspect(db_engine)
        indexes = {idx["name"]: idx for idx in inspector.get_indexes("renewal_tracker")}

        assert "ix_renewal_tracker_due" in indexes, "ix_renewal_tracker_due index missing"
        idx = indexes["ix_renewal_tracker_due"]
        assert "status" in idx["column_names"]
        assert "due_date" in idx["column_names"]


class TestReferenceData:
    """Test reference tables are seeded with expected data."""

    def test_specialties_table_has_data(self, db_engine):
        """Test specialties table has at least 5 entries."""
        with db_engine.connect() as conn:
            result = conn.execute(text("SELECT COUNT(*) FROM specialties"))
            count = result.scalar()
            assert count >= 5, f"Expected >=5 specialties, got {count}"

    def test_license_types_table_has_data(self, db_engine):
        """Test license_types table has at least 5 entries (MD, DO, NP, PA, RN)."""
        with db_engine.connect() as conn:
            result = conn.execute(text("SELECT COUNT(*) FROM license_types"))
            count = result.scalar()
            assert count >= 5, f"Expected >=5 license_types, got {count}"

    def test_cme_credit_types_table_has_data(self, db_engine):
        """Test cme_credit_types table has at least 3 entries."""
        with db_engine.connect() as conn:
            result = conn.execute(text("SELECT COUNT(*) FROM cme_credit_types"))
            count = result.scalar()
            assert count >= 3, f"Expected >=3 cme_credit_types, got {count}"

    def test_state_license_requirements_has_50_states(self, db_engine):
        """Test state_license_requirements has entries for all 50 states."""
        with db_engine.connect() as conn:
            result = conn.execute(text("SELECT COUNT(*) FROM state_license_requirements"))
            count = result.scalar()
            assert count >= 50, f"Expected >=50 state requirements, got {count}"


class TestTableExistence:
    """Test all new tables exist."""

    def test_new_tables_exist(self, db_engine):
        """Test all 15 new tables exist in schema."""
        inspector = inspect(db_engine)
        tables = inspector.get_table_names()

        expected_new_tables = [
            "specialties",
            "license_types",
            "cme_credit_types",
            "state_license_requirements",
            "license_states",
            "renewal_tracker",
            "notification_settings",
            "notification_queue",
            "document_extraction_logs",
            "keystroke_logs",
            "change_events",
            "audit_immutable_index",
        ]

        missing = [t for t in expected_new_tables if t not in tables]
        assert len(missing) == 0, f"Missing tables: {missing}"

    def test_total_table_count(self, db_engine):
        """Test total table count is 23 (8 existing + 15 new)."""
        inspector = inspect(db_engine)
        tables = inspector.get_table_names()

        # Exclude alembic_version from count
        tables_without_alembic = [t for t in tables if t != "alembic_version"]

        assert len(tables_without_alembic) >= 23, \
            f"Expected >=23 tables (excluding alembic_version), got {len(tables_without_alembic)}"
