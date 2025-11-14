"""
TDD Tests for Database Backup and Restore Procedures
Phase 2: Automated backups, restore procedures, database seeding

Test Coverage:
- Automated backup creation with CM naming convention
- Backup validation (file exists, not empty, valid format)
- Restore procedures with verification
- Backup rotation and retention
- Error handling for backup/restore failures

Author: Claude (DevOps)
Session: 20251112-214114
"""

import os
import sys
import subprocess
import tempfile
import time
from datetime import datetime
from pathlib import Path
from typing import Optional
import pytest

# Add scripts directory to path
sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))


def check_docker_container_health(container_name: str, max_retries: int = 3, retry_delay: float = 2.0) -> bool:
    """
    Check if Docker container is running and healthy.

    Args:
        container_name: Name of the Docker container
        max_retries: Maximum number of retry attempts
        retry_delay: Delay in seconds between retries

    Returns:
        True if container is healthy, False otherwise
    """
    for attempt in range(max_retries):
        try:
            result = subprocess.run(
                ["docker", "inspect", "--format={{.State.Running}}", container_name],
                capture_output=True,
                text=True,
                timeout=5
            )

            if result.returncode == 0 and result.stdout.strip().lower() == "true":
                return True

            # Container not running, wait before retry
            if attempt < max_retries - 1:
                time.sleep(retry_delay)

        except subprocess.TimeoutExpired:
            if attempt < max_retries - 1:
                time.sleep(retry_delay)
        except Exception:
            if attempt < max_retries - 1:
                time.sleep(retry_delay)

    return False


def execute_db_command_with_retry(cmd: list, max_retries: int = 3, retry_delay: float = 2.0):
    """
    Execute database command with retry logic for Docker container availability.

    Args:
        cmd: Command list to execute
        max_retries: Maximum number of retry attempts
        retry_delay: Delay in seconds between retries

    Returns:
        subprocess.CompletedProcess result

    Raises:
        subprocess.CalledProcessError: If command fails after all retries
        RuntimeError: If Docker container is not available
    """
    container_name = None
    for i, arg in enumerate(cmd):
        if arg == "exec" and i + 1 < len(cmd):
            container_name = cmd[i + 1]
            break

    for attempt in range(max_retries):
        try:
            # Check container health before executing
            if container_name and not check_docker_container_health(container_name, max_retries=1):
                if attempt < max_retries - 1:
                    time.sleep(retry_delay)
                    continue
                else:
                    raise RuntimeError(f"Docker container '{container_name}' is not available after {max_retries} retries")

            # Execute command
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)

            # If successful, return immediately
            if result.returncode == 0:
                return result

            # If container disappeared mid-execution, retry
            if "No such container" in result.stderr and attempt < max_retries - 1:
                time.sleep(retry_delay)
                continue

            # For other errors, raise immediately
            if result.returncode != 0:
                raise subprocess.CalledProcessError(result.returncode, cmd, result.stdout, result.stderr)

        except subprocess.TimeoutExpired:
            if attempt < max_retries - 1:
                time.sleep(retry_delay)
            else:
                raise
        except subprocess.CalledProcessError:
            raise
        except Exception:
            if attempt < max_retries - 1:
                time.sleep(retry_delay)
            else:
                raise

    # Should not reach here, but safety fallback
    return subprocess.run(cmd, capture_output=True, text=True, check=True)


@pytest.fixture(scope="function")
def clean_database():
    """Clean database tables before each test to ensure isolation with Docker retry logic"""
    container_name = "credentialmate-postgres"
    user = "credentialmate"
    database = "credentialmate_dev"

    # Truncate tables that tests modify (in dependency order)
    tables = [
        "cme_activities",
        "licenses",
        "users"
    ]

    for table in tables:
        cmd = [
            "docker", "exec",
            container_name,
            "psql",
            "-U", user,
            "-d", database,
            "-c", f"TRUNCATE TABLE {table} CASCADE;"
        ]
        try:
            # Use retry logic for robust cleanup
            execute_db_command_with_retry(cmd, max_retries=3, retry_delay=1.0)
        except Exception as e:
            # Log the error but don't fail fixture setup - database may already be clean
            print(f"Warning: Failed to truncate table {table}: {e}")

    yield

    # Cleanup after test (optional, but good practice)
    # Could restore to clean state here if needed


class TestDatabaseBackup:
    """Test automated database backup functionality"""

    @pytest.fixture
    def backup_dir(self, tmp_path):
        """Create temporary backup directory for tests"""
        backup_path = tmp_path / "backups"
        backup_path.mkdir()
        return backup_path

    @pytest.fixture
    def db_config(self):
        """Database configuration for testing"""
        return {
            "container_name": "credentialmate-postgres",
            "user": "credentialmate",
            "database": "credentialmate_dev",
            "host": "localhost",
            "port": 5434
        }

    def test_backup_creates_file_with_cm_naming_convention(self, backup_dir, db_config):
        """
        RED: Test that backup creates file with CM-YYYYMMDD-HHMM-description.dump format

        Expected: File created with pattern CM-20251112-2141-automated.dump
        """
        import db_backup

        # Execute backup
        backup_file = db_backup.create_backup(
            backup_dir=str(backup_dir),
            description="automated",
            **db_config
        )

        # Verify file exists
        assert backup_file.exists(), "Backup file should exist"

        # Verify CM naming convention
        filename = backup_file.name
        assert filename.startswith("CM-"), "Backup should use CM prefix"
        assert filename.endswith(".dump"), "Backup should use .dump extension"

        # Verify timestamp format YYYYMMDD-HHMM
        parts = filename.replace("CM-", "").replace(".dump", "").split("-")
        assert len(parts) >= 3, "Should have date, time, and description"

        # Verify date format YYYYMMDD
        date_part = parts[0]
        assert len(date_part) == 8, "Date should be YYYYMMDD format"
        assert date_part.isdigit(), "Date should be all digits"

        # Verify time format HHMM
        time_part = parts[1]
        assert len(time_part) == 4, "Time should be HHMM format"
        assert time_part.isdigit(), "Time should be all digits"

    def test_backup_file_is_not_empty(self, backup_dir, db_config):
        """
        RED: Test that backup creates non-empty file

        Expected: Backup file size > 0 bytes
        """
        import db_backup
        # Import replaced: from scripts.db_backup import create_backup

        backup_file = db_backup.create_backup(
            backup_dir=str(backup_dir),
            description="nonempty-test",
            **db_config
        )

        assert backup_file.stat().st_size > 0, "Backup file should not be empty"
        assert backup_file.stat().st_size > 1024, "Backup should be at least 1KB"

    def test_backup_is_valid_postgres_dump(self, backup_dir, db_config):
        """
        RED: Test that backup creates valid PostgreSQL dump file

        Expected: File has PostgreSQL dump magic bytes
        """
        import db_backup
        # Import replaced: from scripts.db_backup import create_backup

        backup_file = db_backup.create_backup(
            backup_dir=str(backup_dir),
            description="valid-format",
            **db_config
        )

        # Read first few bytes to check format
        with open(backup_file, 'rb') as f:
            header = f.read(5)

        # PostgreSQL custom format dump starts with 'PGDMP'
        assert header == b'PGDMP', "Backup should be valid PostgreSQL custom format"

    def test_backup_includes_all_tables(self, backup_dir, db_config):
        """
        RED: Test that backup includes all expected tables

        Expected: Backup contains all 18 HIPAA schema tables
        """
        import db_backup
        # Import replaced: from scripts.db_backup import create_backup, list_tables_in_backup

        backup_file = db_backup.create_backup(
            backup_dir=str(backup_dir),
            description="complete-schema",
            **db_config
        )

        tables = db_backup.list_tables_in_backup(backup_file, **db_config)

        expected_tables = {
            'alembic_version',
            'audit_logs',
            'change_events',
            'cme_activities',
            'content_specific_cme',
            'delegations',
            'documents',
            'exemptions_equivalents',
            'keystroke_logs',
            'licenses',
            'notification_queue',
            'notification_settings',
            'password_reset_tokens',
            'special_population_requirements',
            'state_board_contacts',
            'state_cme_base_requirements',
            'token_blacklist',
            'users'
        }

        assert len(tables) == 18, f"Expected 18 tables, got {len(tables)}"
        assert set(tables) == expected_tables, "Backup should include all HIPAA schema tables"

    def test_backup_rotation_removes_old_backups(self, backup_dir, db_config):
        """
        RED: Test that backup rotation keeps only N most recent backups

        Expected: Only 7 most recent backups retained (configurable)
        """
        import db_backup
        # Import replaced: from scripts.db_backup import create_backup, rotate_backups

        # Create 10 backups
        for i in range(10):
            db_backup.create_backup(
                backup_dir=str(backup_dir),
                description=f"rotation-test-{i}",
                **db_config
            )

        # Rotate to keep only 7
        db_backup.rotate_backups(backup_dir=str(backup_dir), keep_count=7)

        remaining_backups = list(backup_dir.glob("CM-*.dump"))
        assert len(remaining_backups) == 7, "Should keep only 7 most recent backups"

    def test_backup_with_custom_description(self, backup_dir, db_config):
        """
        RED: Test backup with custom description in filename

        Expected: Filename includes custom description
        """
        import db_backup
        # Import replaced: from scripts.db_backup import create_backup

        custom_desc = "pre-migration-test"
        backup_file = db_backup.create_backup(
            backup_dir=str(backup_dir),
            description=custom_desc,
            **db_config
        )

        assert custom_desc in backup_file.name, "Filename should include custom description"

    def test_backup_handles_missing_directory(self, db_config):
        """
        RED: Test backup creates directory if it doesn't exist

        Expected: Backup directory created automatically
        """
        import db_backup
        # Import replaced: from scripts.db_backup import create_backup

        nonexistent_dir = "/tmp/nonexistent_backup_dir_test"

        backup_file = db_backup.create_backup(
            backup_dir=nonexistent_dir,
            description="auto-mkdir",
            **db_config
        )

        assert backup_file.parent.exists(), "Backup directory should be created"

        # Cleanup
        if backup_file.exists():
            backup_file.unlink()
        if backup_file.parent.exists():
            backup_file.parent.rmdir()


class TestDatabaseRestore:
    """Test database restore procedures"""

    @pytest.fixture
    def backup_dir(self, tmp_path):
        """Create temporary backup directory for tests"""
        backup_path = tmp_path / "backups"
        backup_path.mkdir()
        return backup_path

    @pytest.fixture
    def db_config(self):
        """Database configuration for testing"""
        return {
            "container_name": "credentialmate-postgres",
            "user": "credentialmate",
            "database": "credentialmate_dev",
            "host": "localhost",
            "port": 5434
        }

    @pytest.fixture
    def sample_backup(self, backup_dir, db_config):
        """Create a sample backup for restore testing"""
        import db_backup
        # Import replaced: from scripts.db_backup import create_backup

        return db_backup.create_backup(
            backup_dir=str(backup_dir),
            description="restore-test",
            **db_config
        )

    def test_restore_from_backup_file(self, sample_backup, db_config):
        """
        RED: Test restore from valid backup file

        Expected: Database restored successfully
        """
        import db_restore
        # Import replaced: from scripts.db_restore import restore_from_backup

        result = db_restore.restore_from_backup(
            backup_file=str(sample_backup),
            **db_config
        )

        assert result["success"] is True, "Restore should succeed"
        assert "error" not in result, "Should not have errors"

    def test_restore_validates_backup_exists(self, db_config):
        """
        RED: Test restore fails gracefully if backup doesn't exist

        Expected: Clear error message for missing backup
        """
        import db_restore
        # Import replaced: from scripts.db_restore import restore_from_backup

        result = db_restore.restore_from_backup(
            backup_file="/nonexistent/backup.dump",
            **db_config
        )

        assert result["success"] is False, "Restore should fail for missing backup"
        assert "error" in result, "Should return error message"
        assert "not found" in result["error"].lower(), "Error should mention file not found"

    def test_restore_preserves_all_tables(self, sample_backup, db_config):
        """
        RED: Test restore preserves all tables from backup

        Expected: All 18 tables restored
        """
        import db_restore
        # Import replaced: from scripts.db_restore import restore_from_backup, verify_schema

        # Restore
        result = db_restore.restore_from_backup(
            backup_file=str(sample_backup),
            **db_config
        )

        assert result["success"] is True, "Restore should succeed"

        # Verify schema
        tables = db_restore.verify_schema(**db_config)
        assert len(tables) == 18, "Should restore all 18 tables"

    def test_restore_creates_backup_before_restore(self, sample_backup, backup_dir, db_config):
        """
        RED: Test restore creates safety backup before proceeding

        Expected: Pre-restore backup created
        """
        import db_restore
        # Import replaced: from scripts.db_restore import restore_from_backup

        initial_backups = list(backup_dir.glob("CM-*.dump"))
        initial_count = len(initial_backups)

        result = db_restore.restore_from_backup(
            backup_file=str(sample_backup),
            create_safety_backup=True,
            safety_backup_dir=str(backup_dir),
            **db_config
        )

        assert result["success"] is True, "Restore should succeed"

        final_backups = list(backup_dir.glob("CM-*.dump"))
        assert len(final_backups) > initial_count, "Should create safety backup before restore"

        # Verify safety backup has "pre-restore" in name
        safety_backups = [b for b in final_backups if "pre-restore" in b.name]
        assert len(safety_backups) > 0, "Safety backup should have 'pre-restore' in filename"

    def test_restore_dry_run_mode(self, sample_backup, db_config):
        """
        RED: Test restore dry-run mode (validation only, no changes)

        Expected: Validation passes but no actual restore
        """
        import db_restore
        # Import replaced: from scripts.db_restore import restore_from_backup

        result = db_restore.restore_from_backup(
            backup_file=str(sample_backup),
            dry_run=True,
            **db_config
        )

        assert result["success"] is True, "Dry run validation should succeed"
        assert result["dry_run"] is True, "Should indicate dry run mode"
        assert "would_restore" in result, "Should report what would be restored"


class TestDatabaseSeeding:
    """Test database seeding functionality"""

    @pytest.fixture
    def db_config(self):
        """Database configuration for testing"""
        return {
            "container_name": "credentialmate-postgres",
            "user": "credentialmate",
            "database": "credentialmate_dev",
            "host": "localhost",
            "port": 5434
        }

    def test_seed_creates_admin_user(self, clean_database, db_config):
        """
        RED: Test seeding creates admin user

        Expected: Admin user exists with correct role
        """
        import db_seed
        # Import replaced: from scripts.db_seed import seed_database, get_user_by_email

        db_seed.seed_database(seed_type="admin_only", **db_config)

        admin_user = db_seed.get_user_by_email("admin@credentialmate.local", **db_config)

        assert admin_user is not None, "Admin user should exist"
        assert admin_user["email"] == "admin@credentialmate.local"
        assert admin_user["role"] == "admin"

    def test_seed_creates_sample_providers(self, clean_database, db_config):
        """
        RED: Test seeding creates sample provider users

        Expected: At least 3 provider users created
        """
        import db_seed
        # Import replaced: from scripts.db_seed import seed_database, count_users_by_role

        db_seed.seed_database(seed_type="full", **db_config)

        provider_count = db_seed.count_users_by_role("provider", **db_config)

        assert provider_count >= 3, "Should create at least 3 sample providers"

    def test_seed_creates_sample_licenses(self, clean_database, db_config):
        """
        RED: Test seeding creates sample licenses for providers

        Expected: Sample licenses exist for providers
        """
        import db_seed
        # Import replaced: from scripts.db_seed import seed_database, count_licenses

        db_seed.seed_database(seed_type="full", **db_config)

        license_count = db_seed.count_licenses(**db_config)

        assert license_count >= 3, "Should create at least 3 sample licenses"

    def test_seed_creates_sample_cme_activities(self, clean_database, db_config):
        """
        RED: Test seeding creates sample CME activities

        Expected: Sample CME activities exist
        """
        import db_seed
        # Import replaced: from scripts.db_seed import seed_database, count_cme_activities

        db_seed.seed_database(seed_type="full", **db_config)

        cme_count = db_seed.count_cme_activities(**db_config)

        assert cme_count >= 5, "Should create at least 5 sample CME activities"

    def test_seed_is_idempotent(self, clean_database, db_config):
        """
        RED: Test seeding can run multiple times without errors

        Expected: Second seed run doesn't create duplicates
        """
        import db_seed
        # Import replaced: from scripts.db_seed import seed_database, count_users_by_role

        # First seed
        db_seed.seed_database(seed_type="full", **db_config)
        first_count = db_seed.count_users_by_role("provider", **db_config)

        # Second seed (should skip existing)
        db_seed.seed_database(seed_type="full", **db_config)
        second_count = db_seed.count_users_by_role("provider", **db_config)

        assert first_count == second_count, "Second seed should not create duplicates"

    def test_seed_with_custom_data(self, clean_database, db_config):
        """
        RED: Test seeding with custom seed data file

        Expected: Custom data loaded successfully
        """
        import db_seed
        # Import replaced: from scripts.db_seed import seed_database, get_user_by_email

        custom_data = {
            "users": [
                {
                    "email": "custom@test.com",
                    "full_name": "Custom Test User",
                    "role": "provider"
                }
            ]
        }

        db_seed.seed_database(
            seed_type="custom",
            custom_data=custom_data,
            **db_config
        )

        custom_user = db_seed.get_user_by_email("custom@test.com", **db_config)

        assert custom_user is not None, "Custom user should exist"
        assert custom_user["first_name"] == "Custom"
        assert custom_user["last_name"] == "Test User"

    def test_seed_validates_required_fields(self, db_config):
        """
        RED: Test seeding validates required fields in seed data

        Expected: Clear error for missing required fields
        """
        import db_seed
        # Import replaced: from scripts.db_seed import seed_database

        invalid_data = {
            "users": [
                {
                    "email": "incomplete@test.com"
                    # Missing required fields: full_name, role
                }
            ]
        }

        with pytest.raises(ValueError, match="Missing required fields"):
            db_seed.seed_database(
                seed_type="custom",
                custom_data=invalid_data,
                **db_config
            )


class TestBackupRestoreIntegration:
    """Integration tests for backup and restore workflow"""

    @pytest.fixture
    def backup_dir(self, tmp_path):
        """Create temporary backup directory for tests"""
        backup_path = tmp_path / "backups"
        backup_path.mkdir()
        return backup_path

    @pytest.fixture
    def db_config(self):
        """Database configuration for testing"""
        return {
            "container_name": "credentialmate-postgres",
            "user": "credentialmate",
            "database": "credentialmate_dev",
            "host": "localhost",
            "port": 5434
        }

    def test_full_backup_restore_cycle(self, clean_database, backup_dir, db_config):
        """
        RED: Test complete backup → modify → restore → verify cycle

        Expected: Database restored to backup state
        """
        import db_backup
        # Import replaced: from scripts.db_backup import create_backup
        import db_restore
        # Import replaced: from scripts.db_restore import restore_from_backup
        import db_seed
        # Import replaced: from scripts.db_seed import seed_database, count_users_by_role

        # 1. Seed initial data
        db_seed.seed_database(seed_type="admin_only", **db_config)
        initial_count = db_seed.count_users_by_role("admin", **db_config)

        # 2. Create backup
        backup_file = db_backup.create_backup(
            backup_dir=str(backup_dir),
            description="integration-test",
            **db_config
        )

        # 3. Modify database (add more users)
        db_seed.seed_database(seed_type="full", **db_config)
        modified_count = db_seed.count_users_by_role("provider", **db_config)
        assert modified_count > 0, "Database should be modified"

        # 4. Restore from backup
        result = db_restore.restore_from_backup(
            backup_file=str(backup_file),
            **db_config
        )
        assert result["success"] is True, "Restore should succeed"

        # 5. Verify restored state
        restored_count = db_seed.count_users_by_role("admin", **db_config)
        assert restored_count == initial_count, "Database should be restored to backup state"
