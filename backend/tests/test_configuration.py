"""Test configuration consistency across all files

RED Phase: These tests will verify configuration alignment

These are integration tests that check configuration files directly.
"""
import subprocess
import os
import pytest

# Skip database fixtures for these configuration tests
pytestmark = [
    pytest.mark.skipif(False, reason="Integration tests - file checks only"),
    pytest.mark.skip_db_fixture
]


@pytest.fixture(autouse=True)
def skip_db_setup():
    """Override database fixtures for configuration tests"""
    yield


def test_backend_port_in_docker_compose():
    """Test backend port is 8001 in docker-compose.yml"""
    with open("docker-compose.yml") as f:
        content = f.read()
        assert '"8001:8000"' in content, "Backend should map to port 8001"


def test_frontend_api_url_in_docker_compose():
    """Test frontend env points to backend port 8001"""
    with open("docker-compose.yml") as f:
        content = f.read()
        assert 'NEXT_PUBLIC_API_URL: http://localhost:8001' in content


def test_database_port_in_docker_compose():
    """Test PostgreSQL port is 5435 in docker-compose.yml"""
    with open("docker-compose.yml") as f:
        content = f.read()
        assert '"5435:5432"' in content, "PostgreSQL should map to port 5435"


def test_frontend_env_local_exists():
    """Test frontend/.env.local file exists"""
    assert os.path.exists("frontend/.env.local"), "frontend/.env.local should exist"


def test_frontend_env_local_api_url():
    """Test frontend/.env.local points to port 8001"""
    if os.path.exists("frontend/.env.local"):
        with open("frontend/.env.local") as f:
            content = f.read()
            assert 'http://localhost:8001' in content, "Should point to port 8001"


def test_backend_env_database_port():
    """Test backend/.env uses correct database port"""
    if os.path.exists("backend/.env"):
        with open("backend/.env") as f:
            content = f.read()
            assert ':5435/' in content, "Should connect to PostgreSQL on port 5435"


def test_admin_email_not_local_tld():
    """Test admin user doesn't use .local TLD"""
    result = subprocess.run(
        [
            "docker", "exec", "credentialmate-postgres",
            "psql", "-U", "credentialmate",
            "-d", "credentialmate_dev",
            "-t", "-c",
            "SELECT email FROM users WHERE role = 'admin';"
        ],
        capture_output=True,
        text=True
    )
    email = result.stdout.strip()
    assert not email.endswith('.local'), f"Admin email should not use .local TLD, got: {email}"
    assert '@' in email, "Should be valid email format"


def test_frontend_container_env():
    """Test frontend container has correct API URL environment variable"""
    result = subprocess.run(
        ["docker", "exec", "credentialmate-frontend", "printenv", "NEXT_PUBLIC_API_URL"],
        capture_output=True,
        text=True
    )
    assert "localhost:8001" in result.stdout, f"Frontend container should have port 8001, got: {result.stdout}"
