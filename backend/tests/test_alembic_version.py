"""Test Alembic version tracking is correct

RED Phase: These tests should FAIL initially because:
- Alembic version shows 58d3f20f5859 (ghost version)
- Expected version is 7f8a1c2d3e4f (head)

These are integration tests that run against live Docker containers.
They bypass pytest fixtures and test database setup.
"""
import subprocess
import pytest

# Mark all tests as integration tests (skip database fixtures)
pytestmark = pytest.mark.skipif(
    False,  # Always run these
    reason="Integration tests against live containers"
)


def test_alembic_current_shows_head():
    """Test that alembic current shows the head revision

    Expected to FAIL with ghost version 58d3f20f5859
    """
    result = subprocess.run(
        ["docker", "exec", "credentialmate-backend", "alembic", "current"],
        capture_output=True,
        text=True
    )
    assert "7f8a1c2d3e4f" in result.stdout, (
        f"Expected head revision 7f8a1c2d3e4f, got: {result.stdout}"
    )
    assert "(head)" in result.stdout, "Should show (head) indicator"


def test_alembic_check_no_drift():
    """Test that schema matches models with no drift

    This should pass - schema is already correct
    """
    result = subprocess.run(
        ["docker", "exec", "credentialmate-backend", "alembic", "check"],
        capture_output=True,
        text=True
    )
    # alembic check exits 0 on success
    assert result.returncode == 0, f"Alembic check failed: {result.stderr}"


def test_all_18_tables_exist():
    """Test that all 18 expected tables exist in database

    This should pass - tables are already correct
    """
    result = subprocess.run(
        [
            "docker", "exec", "credentialmate-postgres",
            "psql", "-U", "credentialmate",
            "-d", "credentialmate_dev",
            "-t", "-c",
            "SELECT COUNT(*) FROM information_schema.tables "
            "WHERE table_schema = 'public' AND table_type = 'BASE TABLE';"
        ],
        capture_output=True,
        text=True
    )
    count = int(result.stdout.strip())
    assert count == 18, f"Expected 18 tables, found {count}"


def test_users_data_preserved():
    """Test that user data is intact after migration fix

    This should pass - data is intact
    """
    result = subprocess.run(
        [
            "docker", "exec", "credentialmate-postgres",
            "psql", "-U", "credentialmate",
            "-d", "credentialmate_dev",
            "-t", "-c", "SELECT COUNT(*) FROM users;"
        ],
        capture_output=True,
        text=True
    )
    count = int(result.stdout.strip())
    assert count >= 6, f"Expected at least 6 users, found {count}"
