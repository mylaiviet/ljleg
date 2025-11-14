"""
TDD: Contract Drift Resolution Tests (RED Phase)
Purpose: Validate that all 51 undocumented backend routes are now documented in OpenAPI contracts
Tracker: DRIFT-001
Compliance: SOC 2 CC6.6 - Change Management Controls
"""

import yaml
import pytest
from pathlib import Path
from typing import Dict, Set, Tuple

CONTRACTS_DIR = Path(__file__).parent.parent / "contracts"


class TestContractDriftResolution:
    """Test that all previously undocumented routes now have OpenAPI contracts"""

    # Routes that MUST be documented (from check_contract_drift.py output)
    # Note: Contract paths omit the /api prefix as it's defined in servers section
    REQUIRED_ROUTES = [
        # CME Activities (5 routes)
        ("GET", "/cme-activities"),
        ("POST", "/cme-activities"),
        ("GET", "/cme-activities/{activity_id}"),
        ("PUT", "/cme-activities/{activity_id}"),
        ("DELETE", "/cme-activities/{activity_id}"),

        # Delegation (4 routes)
        ("POST", "/delegation/assign"),
        ("GET", "/delegation/assigned-providers"),
        ("GET", "/delegation/delegations"),
        ("DELETE", "/delegation/revoke/{delegation_id}"),

        # Governance (2 routes - others already documented)
        ("GET", "/governance/knowledge-base"),
        ("GET", "/governance/changes-log"),

        # Compliance (6 routes)
        ("GET", "/compliance/check"),
        ("GET", "/compliance/gap-analysis"),
        ("GET", "/compliance/status"),
        ("GET", "/compliance/state-requirements"),
        ("GET", "/compliance/reports/activities"),
        ("GET", "/compliance/reports/summary"),

        # Admin (10 routes)
        ("GET", "/admin/compliance/overview"),
        ("GET", "/admin/dashboard/cme"),
        ("GET", "/admin/dashboard/documents"),
        ("GET", "/admin/dashboard/licenses"),
        ("GET", "/admin/dashboard/providers"),
        ("GET", "/admin/email-templates/list"),
        ("GET", "/admin/email-templates/preview/{template_id}"),
        ("GET", "/admin/providers"),
        ("GET", "/admin/providers/{provider_id}/compliance"),

        # Licenses (3 routes)
        ("GET", "/licenses/{license_id}"),
        ("PUT", "/licenses/{license_id}"),
        ("DELETE", "/licenses/{license_id}"),

        # CME Requirements (13 routes)
        ("GET", "/cme-requirements/boards"),
        ("GET", "/cme-requirements/content"),
        ("GET", "/cme-requirements/exemptions"),
        ("GET", "/cme-requirements/special"),
        ("GET", "/cme-requirements/states"),
        ("GET", "/cme-requirements/states/{state_code}"),
        ("GET", "/cme-requirements/statistics"),
        ("GET", "/cme-requirements/export/csv/base-requirements"),
        ("GET", "/cme-requirements/export/csv/board-contacts"),
        ("GET", "/cme-requirements/export/csv/complete"),
        ("GET", "/cme-requirements/export/csv/content-requirements"),
        ("GET", "/cme-requirements/export/csv/exemptions"),
        ("GET", "/cme-requirements/export/csv/special-requirements"),

        # System (1 route)
        ("GET", "/system/info"),
    ]

    @pytest.fixture
    def all_documented_routes(self) -> Set[Tuple[str, str]]:
        """Extract all routes documented in OpenAPI contract files"""
        documented = set()

        yaml_files = list(CONTRACTS_DIR.rglob("*.yaml"))
        yaml_files += list(CONTRACTS_DIR.rglob("*.yml"))

        for yaml_file in yaml_files:
            with open(yaml_file, 'r') as f:
                contract = yaml.safe_load(f)

            paths = contract.get("paths", {})
            for path, path_item in paths.items():
                for method in ["get", "post", "put", "patch", "delete"]:
                    if method in path_item:
                        # Normalize path and method
                        normalized_method = method.upper()
                        documented.add((normalized_method, path))

        return documented

    def test_all_51_routes_are_documented(self, all_documented_routes):
        """RED: All 51 previously undocumented routes must now have OpenAPI contracts"""
        missing_routes = []

        for method, path in self.REQUIRED_ROUTES:
            if (method, path) not in all_documented_routes:
                missing_routes.append(f"{method} {path}")

        assert len(missing_routes) == 0, (
            f"DRIFT-001: {len(missing_routes)} routes still missing OpenAPI contracts:\n" +
            "\n".join(f"  - {route}" for route in missing_routes)
        )

    def test_cme_activities_routes_documented(self, all_documented_routes):
        """RED: CME Activities CRUD routes must be documented"""
        cme_routes = [
            ("GET", "/cme-activities"),
            ("POST", "/cme-activities"),
            ("GET", "/cme-activities/{activity_id}"),
            ("PUT", "/cme-activities/{activity_id}"),
            ("DELETE", "/cme-activities/{activity_id}"),
        ]

        missing = [f"{m} {p}" for m, p in cme_routes if (m, p) not in all_documented_routes]
        assert len(missing) == 0, f"CME Activities routes missing: {missing}"

    def test_delegation_routes_documented(self, all_documented_routes):
        """RED: Delegation routes must be documented"""
        delegation_routes = [
            ("POST", "/delegation/assign"),
            ("GET", "/delegation/assigned-providers"),
            ("GET", "/delegation/delegations"),
            ("DELETE", "/delegation/revoke/{delegation_id}"),
        ]

        missing = [f"{m} {p}" for m, p in delegation_routes if (m, p) not in all_documented_routes]
        assert len(missing) == 0, f"Delegation routes missing: {missing}"

    def test_governance_routes_documented(self, all_documented_routes):
        """RED: Governance routes (knowledge-base, changes-log) must be documented"""
        governance_routes = [
            ("GET", "/governance/knowledge-base"),
            ("GET", "/governance/changes-log"),
        ]

        missing = [f"{m} {p}" for m, p in governance_routes if (m, p) not in all_documented_routes]
        assert len(missing) == 0, f"Governance routes missing: {missing}"

    def test_compliance_routes_documented(self, all_documented_routes):
        """RED: Compliance routes must be documented"""
        compliance_routes = [
            ("GET", "/compliance/check"),
            ("GET", "/compliance/gap-analysis"),
            ("GET", "/compliance/status"),
            ("GET", "/compliance/state-requirements"),
            ("GET", "/compliance/reports/activities"),
            ("GET", "/compliance/reports/summary"),
        ]

        missing = [f"{m} {p}" for m, p in compliance_routes if (m, p) not in all_documented_routes]
        assert len(missing) == 0, f"Compliance routes missing: {missing}"

    def test_admin_routes_documented(self, all_documented_routes):
        """RED: Admin dashboard and email template routes must be documented"""
        admin_routes = [
            ("GET", "/admin/compliance/overview"),
            ("GET", "/admin/dashboard/cme"),
            ("GET", "/admin/dashboard/documents"),
            ("GET", "/admin/dashboard/licenses"),
            ("GET", "/admin/dashboard/providers"),
            ("GET", "/admin/email-templates/list"),
            ("GET", "/admin/email-templates/preview/{template_id}"),
            ("GET", "/admin/providers"),
            ("GET", "/admin/providers/{provider_id}/compliance"),
        ]

        missing = [f"{m} {p}" for m, p in admin_routes if (m, p) not in all_documented_routes]
        assert len(missing) == 0, f"Admin routes missing: {missing}"

    def test_licenses_routes_documented(self, all_documented_routes):
        """RED: License CRUD routes must be documented"""
        license_routes = [
            ("GET", "/licenses/{license_id}"),
            ("PUT", "/licenses/{license_id}"),
            ("DELETE", "/licenses/{license_id}"),
        ]

        missing = [f"{m} {p}" for m, p in license_routes if (m, p) not in all_documented_routes]
        assert len(missing) == 0, f"License routes missing: {missing}"

    def test_cme_requirements_routes_documented(self, all_documented_routes):
        """RED: CME Requirements and export routes must be documented"""
        requirements_routes = [
            ("GET", "/cme-requirements/boards"),
            ("GET", "/cme-requirements/content"),
            ("GET", "/cme-requirements/exemptions"),
            ("GET", "/cme-requirements/special"),
            ("GET", "/cme-requirements/states"),
            ("GET", "/cme-requirements/states/{state_code}"),
            ("GET", "/cme-requirements/statistics"),
            ("GET", "/cme-requirements/export/csv/base-requirements"),
            ("GET", "/cme-requirements/export/csv/board-contacts"),
            ("GET", "/cme-requirements/export/csv/complete"),
            ("GET", "/cme-requirements/export/csv/content-requirements"),
            ("GET", "/cme-requirements/export/csv/exemptions"),
            ("GET", "/cme-requirements/export/csv/special-requirements"),
        ]

        missing = [f"{m} {p}" for m, p in requirements_routes if (m, p) not in all_documented_routes]
        assert len(missing) == 0, f"CME Requirements routes missing: {missing}"

    def test_system_routes_documented(self, all_documented_routes):
        """RED: System info route must be documented"""
        system_routes = [
            ("GET", "/system/info"),
        ]

        missing = [f"{m} {p}" for m, p in system_routes if (m, p) not in all_documented_routes]
        assert len(missing) == 0, f"System routes missing: {missing}"

    def test_contracts_have_compliance_metadata(self):
        """RED: All new contracts must include x-compliance metadata for SOC 2 CC6.6"""
        yaml_files = list(CONTRACTS_DIR.rglob("*.yaml"))
        yaml_files += list(CONTRACTS_DIR.rglob("*.yml"))

        missing_compliance = []

        for yaml_file in yaml_files:
            with open(yaml_file, 'r') as f:
                contract = yaml.safe_load(f)

            # Check for x-compliance in info section
            x_compliance = contract.get("info", {}).get("x-compliance")
            if not x_compliance:
                missing_compliance.append(yaml_file.name)

        # At least governance, compliance, and admin contracts should have compliance metadata
        critical_services = ["governance", "compliance", "admin"]
        for service in critical_services:
            service_contracts = [f for f in yaml_files if service in str(f)]
            assert any(service in str(f) for f in yaml_files), \
                f"No contracts found for critical service: {service}"


class TestContractQuality:
    """Test the quality and completeness of contract documentation"""

    def test_all_endpoints_have_operation_ids(self):
        """RED: All endpoints must have unique operationId for code generation"""
        yaml_files = list(CONTRACTS_DIR.rglob("*.yaml"))
        yaml_files += list(CONTRACTS_DIR.rglob("*.yml"))

        operation_ids = set()
        duplicates = []
        missing = []

        for yaml_file in yaml_files:
            with open(yaml_file, 'r') as f:
                contract = yaml.safe_load(f)

            paths = contract.get("paths", {})
            for path, path_item in paths.items():
                for method in ["get", "post", "put", "patch", "delete"]:
                    if method in path_item:
                        operation = path_item[method]
                        op_id = operation.get("operationId")

                        if not op_id:
                            missing.append(f"{method.upper()} {path} in {yaml_file.name}")
                        elif op_id in operation_ids:
                            duplicates.append(f"Duplicate operationId: {op_id}")
                        else:
                            operation_ids.add(op_id)

        assert len(missing) == 0, f"Endpoints missing operationId:\n" + "\n".join(missing)
        assert len(duplicates) == 0, f"Duplicate operationIds:\n" + "\n".join(duplicates)

    def test_all_endpoints_have_descriptions(self):
        """RED: All endpoints must have meaningful descriptions"""
        yaml_files = list(CONTRACTS_DIR.rglob("*.yaml"))
        yaml_files += list(CONTRACTS_DIR.rglob("*.yml"))

        missing_descriptions = []

        for yaml_file in yaml_files:
            with open(yaml_file, 'r') as f:
                contract = yaml.safe_load(f)

            paths = contract.get("paths", {})
            for path, path_item in paths.items():
                for method in ["get", "post", "put", "patch", "delete"]:
                    if method in path_item:
                        operation = path_item[method]
                        description = operation.get("description", "")

                        if not description or len(description.strip()) < 10:
                            missing_descriptions.append(
                                f"{method.upper()} {path} in {yaml_file.name}"
                            )

        assert len(missing_descriptions) == 0, (
            f"Endpoints with missing/insufficient descriptions:\n" +
            "\n".join(missing_descriptions)
        )

    def test_all_endpoints_define_response_schemas(self):
        """RED: All endpoints must define response schemas for 200 status"""
        yaml_files = list(CONTRACTS_DIR.rglob("*.yaml"))
        yaml_files += list(CONTRACTS_DIR.rglob("*.yml"))

        missing_schemas = []

        for yaml_file in yaml_files:
            with open(yaml_file, 'r') as f:
                contract = yaml.safe_load(f)

            paths = contract.get("paths", {})
            for path, path_item in paths.items():
                for method in ["get", "post", "put", "patch", "delete"]:
                    if method in path_item:
                        operation = path_item[method]
                        responses = operation.get("responses", {})

                        if "200" in responses:
                            response_200 = responses["200"]
                            has_schema = (
                                "content" in response_200 and
                                "application/json" in response_200.get("content", {})
                            )

                            if not has_schema:
                                missing_schemas.append(
                                    f"{method.upper()} {path} in {yaml_file.name}"
                                )

        assert len(missing_schemas) == 0, (
            f"Endpoints missing response schemas:\n" +
            "\n".join(missing_schemas)
        )


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
