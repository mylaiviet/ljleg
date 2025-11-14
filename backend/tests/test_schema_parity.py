"""
Schema Parity Tests - DEV vs PROD Comparison
Session ID: 20251111-185816
Agent: Agent 1 (Data - TDD Test Writer)

These tests verify that DEV and PROD schemas are identical.
Used in SCHEMA-005 (PROD replication) to ensure zero drift.

Tests can be run against either DEV or PROD by setting DATABASE_URL env var.
"""

import pytest
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.engine import Engine
import os
import hashlib
import json


@pytest.fixture(scope="module")
def db_engine() -> Engine:
    """Create database engine from environment variable."""
    database_url = os.getenv(
        "DATABASE_URL",
        "postgresql://credentialmate:dev_password_123@localhost:5435/credentialmate_dev"
    )
    engine = create_engine(database_url)
    return engine


def get_table_structure_hash(db_engine: Engine, table_name: str) -> str:
    """
    Generate a hash of table structure (columns, types, constraints).

    Returns consistent hash for identical table structures.
    """
    inspector = inspect(db_engine)

    # Get columns with types
    columns = inspector.get_columns(table_name)
    column_defs = []
    for col in sorted(columns, key=lambda x: x["name"]):
        column_defs.append({
            "name": col["name"],
            "type": str(col["type"]),
            "nullable": col["nullable"],
            "default": str(col.get("default")) if col.get("default") else None
        })

    # Get foreign keys
    fks = inspector.get_foreign_keys(table_name)
    fk_defs = []
    for fk in sorted(fks, key=lambda x: x.get("name", "")):
        fk_defs.append({
            "constrained_columns": sorted(fk["constrained_columns"]),
            "referred_table": fk["referred_table"],
            "referred_columns": sorted(fk["referred_columns"])
        })

    # Get indexes
    indexes = inspector.get_indexes(table_name)
    index_defs = []
    for idx in sorted(indexes, key=lambda x: x["name"]):
        index_defs.append({
            "name": idx["name"],
            "columns": sorted(idx["column_names"]),
            "unique": idx.get("unique", False)
        })

    # Combine all structure info
    structure = {
        "table": table_name,
        "columns": column_defs,
        "foreign_keys": fk_defs,
        "indexes": index_defs
    }

    # Generate hash
    structure_json = json.dumps(structure, sort_keys=True)
    return hashlib.md5(structure_json.encode()).hexdigest()


def get_all_table_structures(db_engine: Engine) -> dict:
    """Get structure hashes for all tables in public schema."""
    inspector = inspect(db_engine)
    tables = [t for t in inspector.get_table_names() if t != "alembic_version"]

    structures = {}
    for table in sorted(tables):
        structures[table] = get_table_structure_hash(db_engine, table)

    return structures


class TestSchemaParity:
    """Test schema parity between environments."""

    def test_critical_tables_exist(self, db_engine):
        """Test all critical tables exist (baseline check)."""
        inspector = inspect(db_engine)
        tables = inspector.get_table_names()

        critical_tables = [
            "users",
            "licenses",
            "cme_activities",
            "specialties",
            "license_types",
            "cme_credit_types",
            "state_license_requirements",
            "license_states",
            "keystroke_logs",
            "change_events",
            "audit_immutable_index"
        ]

        missing = [t for t in critical_tables if t not in tables]
        assert len(missing) == 0, f"Missing critical tables: {missing}"

    def test_users_table_structure(self, db_engine):
        """Test users table has expected columns including encrypted fields."""
        inspector = inspect(db_engine)
        columns = {col["name"]: col for col in inspector.get_columns("users")}

        expected_columns = [
            "id", "email", "hashed_password", "first_name", "last_name",
            "role", "is_active", "is_verified",
            "npi_encrypted", "ssn_encrypted", "specialty_id",
            "created_at", "updated_at", "last_login", "user_metadata"
        ]

        missing = [c for c in expected_columns if c not in columns]
        assert len(missing) == 0, f"users table missing columns: {missing}"

    def test_licenses_table_structure(self, db_engine):
        """Test licenses table has expected columns including license_type_id."""
        inspector = inspect(db_engine)
        columns = {col["name"]: col for col in inspector.get_columns("licenses")}

        expected_columns = [
            "id", "user_id", "license_type_id", "license_number",
            "issuing_board", "issued_at", "state_code",
            "created_at", "updated_at"
        ]

        missing = [c for c in expected_columns if c not in columns]
        assert len(missing) == 0, f"licenses table missing columns: {missing}"

    def test_keystroke_logs_table_structure(self, db_engine):
        """Test keystroke_logs immutable audit table structure."""
        inspector = inspect(db_engine)
        columns = {col["name"]: col for col in inspector.get_columns("keystroke_logs")}

        expected_columns = [
            "event_id", "user_id", "username", "session_id", "timestamp",
            "target_table", "target_id", "action_type", "field_name",
            "payload_encrypted", "client_ip", "user_agent",
            "integrity_hash", "created_at"
        ]

        missing = [c for c in expected_columns if c not in columns]
        assert len(missing) == 0, f"keystroke_logs missing columns: {missing}"

    def test_change_events_table_structure(self, db_engine):
        """Test change_events event sourcing table structure."""
        inspector = inspect(db_engine)
        columns = {col["name"]: col for col in inspector.get_columns("change_events")}

        expected_columns = [
            "event_id", "aggregate_type", "aggregate_id", "event_seq",
            "event_type", "event_payload", "actor_id", "created_at"
        ]

        missing = [c for c in expected_columns if c not in columns]
        assert len(missing) == 0, f"change_events missing columns: {missing}"

    def test_reference_tables_exist(self, db_engine):
        """Test all reference tables exist."""
        inspector = inspect(db_engine)
        tables = inspector.get_table_names()

        reference_tables = [
            "specialties",
            "license_types",
            "cme_credit_types",
            "state_license_requirements"
        ]

        missing = [t for t in reference_tables if t not in tables]
        assert len(missing) == 0, f"Missing reference tables: {missing}"


class TestSchemaChecksum:
    """Generate and validate schema checksums for parity verification."""

    def test_generate_schema_checksum(self, db_engine):
        """Generate MD5 checksum of entire schema structure."""
        structures = get_all_table_structures(db_engine)

        # Generate combined hash
        combined_json = json.dumps(structures, sort_keys=True)
        schema_hash = hashlib.md5(combined_json.encode()).hexdigest()

        # This test always passes but outputs the hash for manual comparison
        print(f"\n\nSCHEMA CHECKSUM: {schema_hash}")
        print(f"Table count: {len(structures)}")
        print(f"Tables: {sorted(structures.keys())}")

        assert schema_hash is not None

    def test_table_structure_hashes(self, db_engine):
        """Generate structure hash for each table (for detailed comparison)."""
        structures = get_all_table_structures(db_engine)

        print("\n\nTABLE STRUCTURE HASHES:")
        for table, hash_value in sorted(structures.items()):
            print(f"  {table:40s} {hash_value}")

        assert len(structures) > 0


@pytest.fixture
def dev_engine():
    """DEV database engine."""
    return create_engine(
        "postgresql://credentialmate:dev_password_123@localhost:5435/credentialmate_dev"
    )


@pytest.fixture
def prod_engine():
    """PROD database engine (requires PROD connection details)."""
    prod_url = os.getenv("PROD_DATABASE_URL")
    if not prod_url:
        pytest.skip("PROD_DATABASE_URL not set - skipping PROD comparison tests")
    return create_engine(prod_url)


class TestDEVvsPRODParity:
    """Compare DEV and PROD schemas directly (requires both connections)."""

    def test_table_count_matches(self, dev_engine, prod_engine):
        """Test DEV and PROD have same number of tables."""
        dev_inspector = inspect(dev_engine)
        prod_inspector = inspect(prod_engine)

        dev_tables = [t for t in dev_inspector.get_table_names() if t != "alembic_version"]
        prod_tables = [t for t in prod_inspector.get_table_names() if t != "alembic_version"]

        assert len(dev_tables) == len(prod_tables), \
            f"Table count mismatch: DEV={len(dev_tables)}, PROD={len(prod_tables)}"

    def test_table_names_match(self, dev_engine, prod_engine):
        """Test DEV and PROD have identical table names."""
        dev_inspector = inspect(dev_engine)
        prod_inspector = inspect(prod_engine)

        dev_tables = set([t for t in dev_inspector.get_table_names() if t != "alembic_version"])
        prod_tables = set([t for t in prod_inspector.get_table_names() if t != "alembic_version"])

        missing_in_prod = dev_tables - prod_tables
        extra_in_prod = prod_tables - dev_tables

        assert len(missing_in_prod) == 0, f"Tables in DEV but not PROD: {missing_in_prod}"
        assert len(extra_in_prod) == 0, f"Tables in PROD but not DEV: {extra_in_prod}"

    def test_table_structures_match(self, dev_engine, prod_engine):
        """Test all table structures match between DEV and PROD (CRITICAL TEST)."""
        dev_structures = get_all_table_structures(dev_engine)
        prod_structures = get_all_table_structures(prod_engine)

        mismatches = []
        for table in sorted(dev_structures.keys()):
            if table not in prod_structures:
                mismatches.append(f"{table}: missing in PROD")
            elif dev_structures[table] != prod_structures[table]:
                mismatches.append(
                    f"{table}: structure differs "
                    f"(DEV: {dev_structures[table]}, PROD: {prod_structures[table]})"
                )

        for table in prod_structures.keys():
            if table not in dev_structures:
                mismatches.append(f"{table}: extra table in PROD")

        assert len(mismatches) == 0, \
            f"Schema parity failures:\n" + "\n".join(mismatches)

    def test_schema_checksums_match(self, dev_engine, prod_engine):
        """Test overall schema checksums match (zero drift verification)."""
        dev_structures = get_all_table_structures(dev_engine)
        prod_structures = get_all_table_structures(prod_engine)

        dev_json = json.dumps(dev_structures, sort_keys=True)
        prod_json = json.dumps(prod_structures, sort_keys=True)

        dev_hash = hashlib.md5(dev_json.encode()).hexdigest()
        prod_hash = hashlib.md5(prod_json.encode()).hexdigest()

        print(f"\n\nDEV Schema Hash:  {dev_hash}")
        print(f"PROD Schema Hash: {prod_hash}")

        assert dev_hash == prod_hash, \
            f"Schema checksums DO NOT MATCH - drift detected!\n" \
            f"DEV:  {dev_hash}\n" \
            f"PROD: {prod_hash}"
