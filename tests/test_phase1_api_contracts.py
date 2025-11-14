"""
TDD: Phase 1 API Contracts Validation Tests
RED phase - tests that validate API contract structure and compliance
"""

import yaml
import pytest
from pathlib import Path

CONTRACTS_DIR = Path(__file__).parent.parent / "contracts"


class TestContractStructure:
    """Tests for API contract YAML structure and schema"""

    @pytest.fixture
    def contract_files(self):
        """Find all normalized governance contract YAML files"""
        governance_contracts_dir = CONTRACTS_DIR / "governance"
        if governance_contracts_dir.exists():
            return list(governance_contracts_dir.rglob("*.yaml")) + list(governance_contracts_dir.rglob("*.yml"))
        return []

    def test_contracts_directory_exists(self):
        """RED: Contracts directory should exist"""
        assert CONTRACTS_DIR.exists(), f"Contracts directory not found at {CONTRACTS_DIR}"

    def test_at_least_5_contracts_exist(self, contract_files):
        """RED: At least 5 endpoint contracts should be created"""
        assert len(contract_files) >= 5, f"Expected at least 5 contracts, found {len(contract_files)}"

    def test_contract_files_are_valid_yaml(self, contract_files):
        """RED: All contract files must be valid YAML"""
        for contract_file in contract_files:
            with open(contract_file, 'r') as f:
                try:
                    yaml.safe_load(f)
                except yaml.YAMLError as e:
                    pytest.fail(f"Invalid YAML in {contract_file}: {e}")

    def test_contract_has_required_fields(self, contract_files):
        """RED: Each contract must have required fields"""
        required_fields = [
            'endpoint',
            'method',
            'path',
            'auth_required',
            'owner',
            'version',
            'description'
        ]

        for contract_file in contract_files:
            with open(contract_file, 'r') as f:
                contract = yaml.safe_load(f)
                assert contract is not None, f"Contract {contract_file} is empty"
                for field in required_fields:
                    assert field in contract, \
                        f"Contract {contract_file} missing required field: {field}"

    def test_contract_method_is_valid(self, contract_files):
        """RED: HTTP method must be valid"""
        valid_methods = {'GET', 'POST', 'PUT', 'DELETE', 'PATCH', 'HEAD', 'OPTIONS'}
        for contract_file in contract_files:
            with open(contract_file, 'r') as f:
                contract = yaml.safe_load(f)
                method = contract.get('method', '').upper()
                assert method in valid_methods, \
                    f"Contract {contract_file}: Invalid HTTP method '{method}'"

    def test_contract_auth_required_is_boolean(self, contract_files):
        """RED: auth_required must be boolean or string yes/no"""
        for contract_file in contract_files:
            with open(contract_file, 'r') as f:
                contract = yaml.safe_load(f)
                auth = contract.get('auth_required')
                assert isinstance(auth, bool) or auth in ['yes', 'no'], \
                    f"Contract {contract_file}: auth_required must be boolean or 'yes'/'no'"

    def test_contract_has_request_response_schemas(self, contract_files):
        """RED: Contracts should document request/response models"""
        for contract_file in contract_files:
            with open(contract_file, 'r') as f:
                contract = yaml.safe_load(f)
                assert 'request_schema' in contract or contract.get('method') == 'GET', \
                    f"Contract {contract_file}: Non-GET must have request_schema"
                assert 'response_schema' in contract, \
                    f"Contract {contract_file}: Must have response_schema"

    def test_contract_has_security_fields(self, contract_files):
        """RED: Contracts should document security requirements"""
        for contract_file in contract_files:
            with open(contract_file, 'r') as f:
                contract = yaml.safe_load(f)
                if contract.get('auth_required') in [True, 'yes']:
                    assert 'security' in contract or 'auth_dependency' in contract, \
                        f"Contract {contract_file}: Authenticated endpoint must document security"

    def test_contract_path_format_is_valid(self, contract_files):
        """RED: Contract path must start with /api"""
        for contract_file in contract_files:
            with open(contract_file, 'r') as f:
                contract = yaml.safe_load(f)
                path = contract.get('path', '')
                assert path.startswith('/api'), \
                    f"Contract {contract_file}: Path must start with /api, got '{path}'"


class TestContractCompliance:
    """Tests for HIPAA/SOC2 compliance in contracts"""

    @pytest.fixture
    def contract_files(self):
        governance_contracts_dir = CONTRACTS_DIR / "governance"
        if governance_contracts_dir.exists():
            return list(governance_contracts_dir.rglob("*.yaml")) + list(governance_contracts_dir.rglob("*.yml"))
        return []

    def test_contracts_document_hipaa_requirements(self, contract_files):
        """RED: Contracts should reference HIPAA requirements if handling PHI"""
        for contract_file in contract_files:
            with open(contract_file, 'r') as f:
                contract = yaml.safe_load(f)
                # Only required if handling sensitive data
                # This is informational - we log if missing
                if 'hipaa' in str(contract_file).lower() or 'license' in str(contract_file).lower():
                    if 'compliance' not in contract:
                        print(f"Note: {contract_file} should document compliance requirements")

    def test_contracts_document_owner(self, contract_files):
        """RED: All contracts must have documented owner/team"""
        for contract_file in contract_files:
            with open(contract_file, 'r') as f:
                contract = yaml.safe_load(f)
                assert 'owner' in contract, f"Contract {contract_file} missing owner field"
                assert contract.get('owner'), f"Contract {contract_file} owner is empty"


class TestContractVersioning:
    """Tests for contract versioning and compatibility"""

    @pytest.fixture
    def contract_files(self):
        governance_contracts_dir = CONTRACTS_DIR / "governance"
        if governance_contracts_dir.exists():
            return list(governance_contracts_dir.rglob("*.yaml")) + list(governance_contracts_dir.rglob("*.yml"))
        return []

    def test_contracts_have_version(self, contract_files):
        """RED: Contracts must specify API version"""
        for contract_file in contract_files:
            with open(contract_file, 'r') as f:
                contract = yaml.safe_load(f)
                assert 'version' in contract, f"Contract {contract_file} missing version"
                version = contract.get('version')
                assert isinstance(version, str), f"Contract {contract_file}: version must be string"

    def test_contracts_have_last_updated(self, contract_files):
        """RED: Contracts should document when they were last updated"""
        for contract_file in contract_files:
            with open(contract_file, 'r') as f:
                contract = yaml.safe_load(f)
                # This is informational - we check but don't fail if missing
                if 'last_updated' not in contract:
                    print(f"Note: {contract_file} should have last_updated timestamp")


class TestContractRegistry:
    """Tests for API registry generation from contracts"""

    @pytest.fixture
    def registry_path(self):
        return Path(__file__).parent.parent / "governance" / "API_REGISTRY.csv"

    def test_api_registry_exists(self, registry_path):
        """RED: API registry CSV should be generated from contracts"""
        assert registry_path.exists(), f"API_REGISTRY.csv not found at {registry_path}"

    def test_api_registry_has_required_columns(self, registry_path):
        """RED: Registry must have columns matching contracts"""
        import csv
        with open(registry_path, 'r') as f:
            reader = csv.DictReader(f)
            required_columns = [
                'endpoint',
                'method',
                'path',
                'owner',
                'version',
                'auth_required',
                'status'
            ]
            assert reader.fieldnames is not None
            for col in required_columns:
                assert col in reader.fieldnames, f"Missing column in registry: {col}"

    def test_api_registry_has_minimum_entries(self, registry_path):
        """RED: Registry should have at least 5 endpoints"""
        import csv
        with open(registry_path, 'r') as f:
            reader = csv.DictReader(f)
            rows = list(reader)
            assert len(rows) >= 5, f"Expected at least 5 entries in registry, found {len(rows)}"
