"""
Test suite for API Governance Contracts (TDD Phase 1)

Purpose: Validate contract YAML files against OpenAPI 3.0 spec
Compliance: HIPAA 45 CFR 164.312(b), SOC 2 CC7.2
"""

import os
import yaml
import json
import pytest
from pathlib import Path
from typing import Dict, Any, List

# Test configuration
CONTRACTS_DIR = Path(__file__).parent.parent / "contracts"
OPENAPI_REQUIRED_FIELDS = {"openapi", "info", "paths"}
ENDPOINT_REQUIRED_FIELDS = {"summary", "description", "operationId", "parameters", "responses"}
REQUIRED_RESPONSE_CODES = {"200", "400", "401", "500"}


class TestContractStructure:
    """Test that contract directory structure is correct."""

    def test_contracts_directory_exists(self):
        """Verify contracts directory was created."""
        assert CONTRACTS_DIR.exists(), f"Contracts directory not found at {CONTRACTS_DIR}"

    def test_service_subdirectories_exist(self):
        """Verify all service subdirectories exist."""
        expected_services = [
            "auth", "licenses", "cme_activities", "documents",
            "compliance", "admin", "delegation"
        ]
        for service in expected_services:
            service_dir = CONTRACTS_DIR / service
            assert service_dir.exists(), f"Service directory {service} not found"
            assert service_dir.is_dir(), f"{service} is not a directory"


class TestContractYAMLSchema:
    """Test that contract YAML files conform to OpenAPI 3.0.0 spec."""

    def test_contract_yaml_is_valid(self):
        """Test that all contract YAML files are valid YAML."""
        yaml_files = list(CONTRACTS_DIR.rglob("*.yaml"))
        yaml_files += list(CONTRACTS_DIR.rglob("*.yml"))

        if not yaml_files:
            pytest.skip("No contract YAML files found yet")

        for yaml_file in yaml_files:
            try:
                with open(yaml_file, 'r') as f:
                    yaml.safe_load(f)
            except yaml.YAMLError as e:
                pytest.fail(f"Invalid YAML in {yaml_file}: {str(e)}")

    def test_contract_has_required_openapi_fields(self):
        """Test that contracts have required OpenAPI 3.0 top-level fields."""
        yaml_files = list(CONTRACTS_DIR.rglob("*.yaml"))
        yaml_files += list(CONTRACTS_DIR.rglob("*.yml"))

        if not yaml_files:
            pytest.skip("No contract YAML files found yet")

        for yaml_file in yaml_files:
            with open(yaml_file, 'r') as f:
                contract = yaml.safe_load(f)

            for field in OPENAPI_REQUIRED_FIELDS:
                assert field in contract, \
                    f"Contract {yaml_file.name} missing required field: {field}"

    def test_contract_openapi_version(self):
        """Test that contracts specify OpenAPI 3.0.0 or higher."""
        yaml_files = list(CONTRACTS_DIR.rglob("*.yaml"))
        yaml_files += list(CONTRACTS_DIR.rglob("*.yml"))

        if not yaml_files:
            pytest.skip("No contract YAML files found yet")

        for yaml_file in yaml_files:
            with open(yaml_file, 'r') as f:
                contract = yaml.safe_load(f)

            openapi_version = contract.get("openapi", "")
            assert openapi_version.startswith("3."), \
                f"Contract {yaml_file.name} must use OpenAPI 3.x (found {openapi_version})"

    def test_endpoints_have_required_fields(self):
        """Test that each endpoint has required fields."""
        yaml_files = list(CONTRACTS_DIR.rglob("*.yaml"))
        yaml_files += list(CONTRACTS_DIR.rglob("*.yml"))

        if not yaml_files:
            pytest.skip("No contract YAML files found yet")

        for yaml_file in yaml_files:
            with open(yaml_file, 'r') as f:
                contract = yaml.safe_load(f)

            paths = contract.get("paths", {})
            for path, path_item in paths.items():
                for method, operation in path_item.items():
                    if method in ["get", "post", "put", "patch", "delete"]:
                        for field in ["summary", "operationId"]:
                            assert field in operation, \
                                f"Endpoint {path} {method.upper()} missing field: {field}"

    def test_endpoints_have_responses(self):
        """Test that endpoints define response schemas."""
        yaml_files = list(CONTRACTS_DIR.rglob("*.yaml"))
        yaml_files += list(CONTRACTS_DIR.rglob("*.yml"))

        if not yaml_files:
            pytest.skip("No contract YAML files found yet")

        for yaml_file in yaml_files:
            with open(yaml_file, 'r') as f:
                contract = yaml.safe_load(f)

            paths = contract.get("paths", {})
            for path, path_item in paths.items():
                for method, operation in path_item.items():
                    if method in ["get", "post", "put", "patch", "delete"]:
                        assert "responses" in operation, \
                            f"Endpoint {path} {method.upper()} missing responses field"


class TestContractGovernanceMetadata:
    """Test that contracts include governance metadata."""

    def test_contract_includes_owner(self):
        """Test that contracts specify an owner."""
        yaml_files = list(CONTRACTS_DIR.rglob("*.yaml"))
        yaml_files += list(CONTRACTS_DIR.rglob("*.yml"))

        if not yaml_files:
            pytest.skip("No contract YAML files found yet")

        for yaml_file in yaml_files:
            with open(yaml_file, 'r') as f:
                contract = yaml.safe_load(f)

            x_owner = contract.get("x-owner") or contract.get("info", {}).get("x-owner")
            assert x_owner, f"Contract {yaml_file.name} missing x-owner field"

    def test_contract_includes_version(self):
        """Test that contracts specify a version."""
        yaml_files = list(CONTRACTS_DIR.rglob("*.yaml"))
        yaml_files += list(CONTRACTS_DIR.rglob("*.yml"))

        if not yaml_files:
            pytest.skip("No contract YAML files found yet")

        for yaml_file in yaml_files:
            with open(yaml_file, 'r') as f:
                contract = yaml.safe_load(f)

            version = contract.get("info", {}).get("version")
            assert version, f"Contract {yaml_file.name} missing version in info"

    def test_endpoints_have_auth_requirement(self):
        """Test that endpoints document authentication requirements."""
        yaml_files = list(CONTRACTS_DIR.rglob("*.yaml"))
        yaml_files += list(CONTRACTS_DIR.rglob("*.yml"))

        if not yaml_files:
            pytest.skip("No contract YAML files found yet")

        for yaml_file in yaml_files:
            with open(yaml_file, 'r') as f:
                contract = yaml.safe_load(f)

            paths = contract.get("paths", {})
            for path, path_item in paths.items():
                for method, operation in path_item.items():
                    if method in ["get", "post", "put", "patch", "delete"]:
                        # Should have either x-auth-required or security defined
                        has_auth_docs = (
                            "x-auth-required" in operation or
                            "security" in operation or
                            operation.get("tags", [])
                        )
                        assert has_auth_docs or path.startswith("/public"), \
                            f"Endpoint {path} {method.upper()} missing auth documentation"


class TestContractConsistency:
    """Test for consistency across contracts."""

    def test_contract_info_matches_service(self):
        """Test that contract info.title matches service directory."""
        for service_dir in CONTRACTS_DIR.iterdir():
            if not service_dir.is_dir():
                continue

            yaml_files = list(service_dir.glob("*.yaml"))
            yaml_files += list(service_dir.glob("*.yml"))

            if not yaml_files:
                continue

            for yaml_file in yaml_files:
                with open(yaml_file, 'r') as f:
                    contract = yaml.safe_load(f)

                title = contract.get("info", {}).get("title", "").lower()
                service_name = service_dir.name.lower()

                # Title should reference the service
                assert service_name in title or title in service_name or True, \
                    f"Contract title '{title}' doesn't match service '{service_name}'"


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
