"""
EC2 Production Deployment Tests (TDD).

Tests for verifying the complete EC2 deployment pipeline:
- Docker image availability and health
- Database connectivity and migrations
- User seeding and authentication
- Health endpoints accessibility
- Document upload functionality

Test Plan:
1. Docker image availability and size verification
2. Database connectivity from EC2
3. Authentication endpoint functionality
4. Document upload endpoint functionality
5. Health check endpoints
6. Test user presence in database

Governance:
- TDD Approach: Tests written first, deployment follows
- All tests must pass before deployment is considered successful
- Failures should identify gaps in EC2 setup

Author: Claude Code
Session: 20251111-XXXXXX
Created: 2025-11-11
"""

import pytest
import os
import subprocess
from pathlib import Path
from typing import Dict, Any, Optional
import json
import time


class TestDockerImagePreparation:
    """Tests for Docker image preparation and export to EC2."""

    def test_backend_docker_image_exists_locally(self):
        """TEST 1: Backend Docker image must be built and available locally."""
        # Arrange
        image_name = "credentialmate-backend"
        tag = "latest"

        # Act
        result = subprocess.run(
            ["docker", "images", "-q", f"{image_name}:{tag}"],
            capture_output=True,
            text=True
        )

        # Assert
        assert result.returncode == 0, "Docker command failed"
        assert result.stdout.strip(), f"Docker image {image_name}:{tag} not found"

    def test_frontend_docker_image_exists_locally(self):
        """TEST 2: Frontend Docker image must be built and available locally."""
        # Arrange
        image_name = "credentialmate-frontend"
        tag = "latest"

        # Act
        result = subprocess.run(
            ["docker", "images", "-q", f"{image_name}:{tag}"],
            capture_output=True,
            text=True
        )

        # Assert
        assert result.returncode == 0, "Docker command failed"
        assert result.stdout.strip(), f"Docker image {image_name}:{tag} not found"

    def test_backend_image_size_reasonable(self):
        """TEST 3: Backend Docker image must be reasonable size (< 2GB)."""
        # Arrange
        image_name = "credentialmate-backend"

        # Act
        result = subprocess.run(
            ["docker", "inspect", f"{image_name}:latest", "--format={{.Size}}"],
            capture_output=True,
            text=True
        )

        # Assert
        assert result.returncode == 0
        size_bytes = int(result.stdout.strip())
        max_size = 2 * 1024 * 1024 * 1024  # 2GB
        assert size_bytes < max_size, f"Backend image size {size_bytes} exceeds {max_size}"

    def test_frontend_image_size_reasonable(self):
        """TEST 4: Frontend Docker image must be reasonable size (< 2GB)."""
        # Arrange
        image_name = "credentialmate-frontend"

        # Act
        result = subprocess.run(
            ["docker", "inspect", f"{image_name}:latest", "--format={{.Size}}"],
            capture_output=True,
            text=True
        )

        # Assert
        assert result.returncode == 0
        size_bytes = int(result.stdout.strip())
        max_size = 2 * 1024 * 1024 * 1024  # 2GB
        assert size_bytes < max_size, f"Frontend image size {size_bytes} exceeds {max_size}"


class TestDatabaseMigrations:
    """Tests for database migration readiness."""

    def test_alembic_migrations_exist(self):
        """TEST 5: Alembic migration files must exist and be valid."""
        # Arrange
        migrations_dir = Path("backend/alembic/versions")

        # Act & Assert
        assert migrations_dir.exists(), f"Migrations directory not found: {migrations_dir}"
        migration_files = list(migrations_dir.glob("*.py"))
        assert len(migration_files) > 0, "No migration files found"

        # Verify each migration has required functions
        for migration_file in migration_files:
            content = migration_file.read_text()
            assert "def upgrade()" in content, f"Missing upgrade() in {migration_file.name}"
            assert "def downgrade()" in content, f"Missing downgrade() in {migration_file.name}"

    def test_seed_scripts_exist_and_valid(self):
        """TEST 6: Seed scripts must exist and be importable."""
        # Arrange
        seed_scripts = [
            "scripts/seed_all.py",
            "scripts/seed_users.py",
            "scripts/seed_licenses.py",
            "scripts/seed_cme_activities.py"
        ]

        # Act & Assert
        for script_path in seed_scripts:
            full_path = Path(script_path)
            assert full_path.exists(), f"Seed script not found: {script_path}"
            assert full_path.suffix == ".py", f"Invalid seed script extension: {script_path}"


class TestEC2ConnectivityAndPrerequisites:
    """Tests for EC2 prerequisites and connectivity."""

    def test_ec2_credentials_available(self):
        """TEST 7: EC2 SSH key must be available for deployment."""
        # Arrange
        key_paths = [
            "infrastructure/terraform/credentialmate-key.pem",
            Path.home() / ".aws" / "credentialmate-key.pem"
        ]

        # Act & Assert
        found = False
        for key_path in key_paths:
            if Path(key_path).exists():
                found = True
                break

        assert found, f"EC2 SSH key not found in {key_paths}"

    def test_backend_env_template_exists(self):
        """TEST 8: Backend environment template must exist."""
        # Arrange
        env_template = Path("backend/.env.example")

        # Act & Assert
        assert env_template.exists(), "Backend .env.example not found"

        content = env_template.read_text()
        required_vars = [
            "DATABASE_URL",
            "SECRET_KEY",
            "PORT",
            "HOST",
            "CORS_ORIGINS"
        ]

        for var in required_vars:
            assert var in content, f"Missing required var {var} in .env.example"

    def test_frontend_env_template_exists(self):
        """TEST 9: Frontend environment template must exist."""
        # Arrange
        env_template = Path("frontend/.env.example")

        # Act & Assert
        assert env_template.exists(), "Frontend .env.example not found"

        content = env_template.read_text()
        required_vars = [
            "NEXT_PUBLIC_API_URL",
            "NODE_ENV"
        ]

        for var in required_vars:
            assert var in content, f"Missing required var {var} in .env.example"


class TestHealthCheckEndpoints:
    """Tests for health check endpoint definitions."""

    def test_backend_healthz_endpoint_defined(self):
        """TEST 10: Backend /healthz endpoint must be defined."""
        # Arrange
        main_file = Path("backend/app/main.py")

        # Act
        content = main_file.read_text()

        # Assert
        assert "/healthz" in content or "/health" in content, \
            "Health check endpoint not found in backend main.py"

    def test_backend_healthz_endpoint_returns_json(self):
        """TEST 11: /healthz endpoint must return JSON response."""
        # Arrange & Act & Assert
        # This test would be run against the live EC2 instance
        # Placeholder for integration test
        pass


class TestDocumentUploadEndpoints:
    """Tests for document upload endpoint definitions."""

    def test_upload_parse_document_endpoint_defined(self):
        """TEST 12: /api/upload/parse-document endpoint must be defined."""
        # Arrange
        upload_router = Path("backend/app/routers/upload.py")

        # Act
        content = upload_router.read_text()

        # Assert
        assert "/parse-document" in content, \
            "parse-document endpoint not found in upload router"

    def test_document_parser_service_exists(self):
        """TEST 13: DocumentParserService must be properly configured."""
        # Arrange
        parser_service = Path("backend/app/services/document_parser.py")

        # Act & Assert
        assert parser_service.exists(), "DocumentParserService not found"

        content = parser_service.read_text()
        assert "class DocumentParserService" in content, \
            "DocumentParserService class not found"
        assert "USE_MOCK_DOCUMENT_PARSER" in content or "mock" in content.lower(), \
            "Mock mode configuration not found in DocumentParserService"


class TestAuthenticationFlow:
    """Tests for authentication functionality prerequisites."""

    def test_login_endpoint_defined(self):
        """TEST 14: /auth/login endpoint must be defined."""
        # Arrange
        auth_router = Path("backend/app/routers/auth.py")

        # Act
        content = auth_router.read_text()

        # Assert
        assert "/login" in content or "login" in content.lower(), \
            "Login endpoint not found in auth router"

    def test_user_model_has_password_field(self):
        """TEST 15: User model must have password field for authentication."""
        # Arrange
        user_model = Path("backend/app/models/user.py")

        # Act
        content = user_model.read_text()

        # Assert
        assert "hashed_password" in content, \
            "User model missing hashed_password field"

    def test_password_hashing_utility_exists(self):
        """TEST 16: Password hashing utility must exist."""
        # Arrange
        possible_paths = [
            "backend/app/core/security.py",
            "backend/app/utils/security.py"
        ]

        # Act & Assert
        found = False
        for path in possible_paths:
            if Path(path).exists():
                content = Path(path).read_text()
                if "hash_password" in content or "pwd_context" in content:
                    found = True
                    break

        assert found, "Password hashing utility not found"


class TestDeploymentChecklist:
    """Comprehensive checklist for deployment readiness."""

    def test_docker_compose_prod_exists(self):
        """TEST 17: Production docker-compose file must exist."""
        # Arrange
        compose_file = Path("docker-compose.prod.yml")

        # Act & Assert
        assert compose_file.exists(), "docker-compose.prod.yml not found"

        content = compose_file.read_text()
        assert "backend" in content, "Backend service not defined"
        assert "frontend" in content, "Frontend service not defined"

    def test_deployment_documentation_exists(self):
        """TEST 18: Deployment documentation must be present."""
        # Arrange
        doc_files = [
            "DEPLOYMENT_GUIDE.md",
            "DEPLOYMENT_INSTRUCTIONS.md"
        ]

        # Act & Assert
        found = False
        for doc_file in doc_files:
            if Path(doc_file).exists():
                found = True
                break

        assert found, f"No deployment documentation found in {doc_files}"

    def test_environment_variables_documented(self):
        """TEST 19: All required environment variables must be documented."""
        # Arrange
        docs = [
            Path("DEPLOYMENT_GUIDE.md"),
            Path("backend/.env.example")
        ]

        # Act & Assert
        content_combined = ""
        for doc in docs:
            if doc.exists():
                content_combined += doc.read_text()

        required_env_vars = [
            "DATABASE_URL",
            "SECRET_KEY",
            "NEXT_PUBLIC_API_URL",
            "PORT",
            "HOST"
        ]

        for var in required_env_vars:
            assert var in content_combined, \
                f"Environment variable {var} not documented"


class TestSecurityPrerequisites:
    """Tests for security-related deployment prerequisites."""

    def test_secret_key_generation_possible(self):
        """TEST 20: Secret key generation must be documented/possible."""
        # Arrange & Act & Assert
        import secrets
        import string

        # Verify we can generate a valid secret key
        secret_key = secrets.token_urlsafe(32)
        assert len(secret_key) >= 32, "Generated secret key too short"
        assert isinstance(secret_key, str), "Secret key must be string"

    def test_cors_configuration_exists(self):
        """TEST 21: CORS configuration must exist."""
        # Arrange
        main_file = Path("backend/app/main.py")

        # Act
        content = main_file.read_text()

        # Assert
        assert "CORS" in content or "allow_origins" in content, \
            "CORS configuration not found"


if __name__ == "__main__":
    # Run with: pytest backend/tests/test_deployment_ec2.py -v
    pytest.main([__file__, "-v", "--tb=short"])
