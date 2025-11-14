"""
Test suite for Phase 4 Week 3: Dashboard Updates & Grafana Integration (RED Phase)

Purpose: Define behavior through failing tests first (TDD - RED phase)
These tests define what Phase 4 Week 3 must accomplish:
1. Service Dependencies Documentation
2. OpenAPI Contract Gaps
3. Grafana Dashboard Panels
4. Prometheus Alerting Rules
5. Governance Runbooks

Compliance: HIPAA 45 CFR 164.312(b), SOC 2 CC6.6
"""

import pytest
import json
import yaml
from pathlib import Path
from typing import Dict, Any, List


# Configuration
GOVERNANCE_CSV_PATH = Path("governance/SERVICE_DEPENDENCIES.csv")
CONTRACTS_DIR = Path("contracts")
GRAFANA_DASHBOARD_PATH = Path("grafana/dashboards/governance.json")
PROMETHEUS_RULES_PATH = Path("prometheus/rules.yml")
RUNBOOK_PATH = Path("RUNBOOK_GOVERNANCE_FAILURES.md")


class TestServiceDependenciesDocumentation:
    """RED Phase: Tests for SERVICE_DEPENDENCIES.csv documentation"""

    def test_all_six_dependencies_documented(self):
        """All 6 detected dependencies must be in SERVICE_DEPENDENCIES.csv"""
        required_services = [
            "AWS SDK (boto3)",
            "SQLAlchemy (SQL ORM)",
            "bcrypt (Password Hashing)",
            "cryptography (Fernet)",
            "numpy (Numerical Computing)",
            "python-jose (JWT)"
        ]

        assert GOVERNANCE_CSV_PATH.exists(), "SERVICE_DEPENDENCIES.csv not found"

        with open(GOVERNANCE_CSV_PATH) as f:
            content = f.read()
            for service in required_services:
                assert service in content, f"Service {service} not documented in CSV"

    def test_service_dependencies_have_hipaa_compliance_status(self):
        """Each dependency must document HIPAA compliance status"""
        import csv

        with open(GOVERNANCE_CSV_PATH) as f:
            reader = csv.DictReader(f)
            services = list(reader)

        # Get the 6 new services
        new_services = [
            "AWS SDK (boto3)",
            "SQLAlchemy (SQL ORM)",
            "bcrypt (Password Hashing)",
            "cryptography (Fernet)",
            "numpy (Numerical Computing)",
            "python-jose (JWT)"
        ]

        for service_name in new_services:
            service = next((s for s in services if s['Service_Name'] == service_name), None)
            assert service is not None, f"Service {service_name} not found"

            hipaa_col = service.get('HIPAA_Compliant', '')
            assert hipaa_col in ['Yes', 'No', 'N/A'], \
                f"Service {service_name} missing or invalid HIPAA_Compliant status"

    def test_service_dependencies_have_error_handling_notes(self):
        """Each dependency must document error handling and configuration"""
        import csv

        with open(GOVERNANCE_CSV_PATH) as f:
            reader = csv.DictReader(f)
            services = list(reader)

        new_services = [
            "AWS SDK (boto3)",
            "SQLAlchemy (SQL ORM)",
            "bcrypt (Password Hashing)",
            "cryptography (Fernet)",
            "numpy (Numerical Computing)",
            "python-jose (JWT)"
        ]

        for service_name in new_services:
            service = next((s for s in services if s['Service_Name'] == service_name), None)
            assert service is not None

            error_col = service.get('Error_Handling', '')
            assert len(error_col) > 0, \
                f"Service {service_name} missing Error_Handling documentation"


class TestOpenAPIContractCoverage:
    """RED Phase: Tests for OpenAPI contract documentation"""

    def test_contracts_for_all_services_exist(self):
        """Contract files must exist for all main services"""
        required_contracts = [
            "auth/api_auth-service.yaml",
            "activities/api_activities-service.yaml",
            "delegation/api_delegation-service.yaml",
            "governance/api_governance-service.yaml",
            "requirements/api_cme-requirements-service.yaml",
            "compliance/api_compliance-service.yaml",
            "admin/api_admin-service.yaml",
            "system/api_system-service.yaml",
            "licenses/api_licenses-extended.yaml"
        ]

        for contract_path in required_contracts:
            full_path = CONTRACTS_DIR / contract_path
            assert full_path.exists(), f"Contract file missing: {contract_path}"

    def test_all_contract_files_valid_yaml(self):
        """All contract YAML files must be valid OpenAPI 3.0.0"""
        yaml_files = list(CONTRACTS_DIR.rglob("*.yaml"))

        assert len(yaml_files) > 0, "No contract YAML files found"

        for yaml_file in yaml_files:
            with open(yaml_file) as f:
                data = yaml.safe_load(f)

            assert data is not None, f"Invalid YAML in {yaml_file}"
            assert 'openapi' in data, f"Missing openapi version in {yaml_file}"
            assert data['openapi'].startswith('3.0'), f"Wrong OpenAPI version in {yaml_file}"

    def test_contracts_have_compliance_requirements(self):
        """Contracts must document HIPAA/SOC2 compliance requirements"""
        yaml_files = list(CONTRACTS_DIR.rglob("*.yaml"))

        for yaml_file in yaml_files:
            with open(yaml_file) as f:
                contract = yaml.safe_load(f)

            assert 'info' in contract, f"Missing info in {yaml_file}"
            assert 'x-compliance' in contract['info'], \
                f"Contract {yaml_file.name} missing x-compliance requirement"

            compliance = contract['info']['x-compliance']
            assert len(compliance) > 0, f"Contract {yaml_file.name} has empty compliance list"

    def test_contract_paths_have_operation_ids(self):
        """All endpoint paths must have operationId for traceability"""
        yaml_files = list(CONTRACTS_DIR.rglob("*.yaml"))

        for yaml_file in yaml_files:
            with open(yaml_file) as f:
                contract = yaml.safe_load(f)

            if 'paths' not in contract:
                continue

            for path, path_item in contract['paths'].items():
                for method, operation in path_item.items():
                    if method in ['get', 'post', 'put', 'delete', 'patch']:
                        assert 'operationId' in operation, \
                            f"Missing operationId for {method.upper()} {path} in {yaml_file.name}"


class TestGrafanaDashboardPanels:
    """RED Phase: Tests for Grafana dashboard enhancements"""

    def test_grafana_dashboard_file_exists(self):
        """Grafana governance dashboard JSON file must exist"""
        assert GRAFANA_DASHBOARD_PATH.exists(), \
            "Grafana governance dashboard not found at grafana/dashboards/governance.json"

    def test_dashboard_is_valid_json(self):
        """Dashboard must be valid JSON"""
        with open(GRAFANA_DASHBOARD_PATH) as f:
            data = json.load(f)

        assert isinstance(data, dict), "Dashboard is not a JSON object"
        assert 'panels' in data, "Dashboard missing 'panels' key"

    def test_dashboard_has_six_new_panels(self):
        """Dashboard must have at least 6 new panels added"""
        with open(GRAFANA_DASHBOARD_PATH) as f:
            dashboard = json.load(f)

        required_panel_titles = [
            "Service Dependencies Status",
            "Auth Mechanisms Status",
            "API Contract Coverage",
            "API Endpoints Status",
            "Daily Governance Audit Status",
            "Governance Violations Timeline"
        ]

        existing_titles = [p.get('title') for p in dashboard['panels']]

        for required_title in required_panel_titles:
            assert required_title in existing_titles, \
                f"Required panel '{required_title}' not found in dashboard"

    def test_dashboard_panels_have_prometheus_targets(self):
        """All new panels must have Prometheus query targets"""
        with open(GRAFANA_DASHBOARD_PATH) as f:
            dashboard = json.load(f)

        required_panel_titles = [
            "Service Dependencies Status",
            "Auth Mechanisms Status",
            "API Contract Coverage",
            "API Endpoints Status",
            "Daily Governance Audit Status",
            "Governance Violations Timeline"
        ]

        for panel in dashboard['panels']:
            if panel.get('title') in required_panel_titles:
                assert 'targets' in panel, \
                    f"Panel '{panel.get('title')}' missing targets"
                assert len(panel['targets']) > 0, \
                    f"Panel '{panel.get('title')}' has no query targets"

    def test_dashboard_coverage_panel_has_gauge_visualization(self):
        """API Contract Coverage panel must use gauge visualization"""
        with open(GRAFANA_DASHBOARD_PATH) as f:
            dashboard = json.load(f)

        panel = next((p for p in dashboard['panels']
                     if p.get('title') == 'API Contract Coverage'), None)

        assert panel is not None, "API Contract Coverage panel not found"
        assert panel.get('type') == 'gauge', \
            "API Contract Coverage panel must be gauge type"


class TestPrometheusAlertingRules:
    """RED Phase: Tests for Prometheus alerting rules"""

    def test_prometheus_rules_file_exists(self):
        """prometheus/rules.yml must exist"""
        assert PROMETHEUS_RULES_PATH.exists(), \
            "Prometheus rules file not found at prometheus/rules.yml"

    def test_prometheus_rules_valid_yaml(self):
        """Prometheus rules must be valid YAML"""
        with open(PROMETHEUS_RULES_PATH) as f:
            data = yaml.safe_load(f)

        assert data is not None, "Invalid YAML in prometheus/rules.yml"
        assert isinstance(data, dict), "Rules must be a dictionary"

    def test_five_new_alert_rules_defined(self):
        """Must have 5 new alert rules added"""
        with open(PROMETHEUS_RULES_PATH) as f:
            rules_data = yaml.safe_load(f)

        required_alerts = [
            "DailyGovernanceAuditFailed",
            "ContractCoverageBelowThreshold",
            "ServiceDependencyDown",
            "AuthMechanismFailure",
            "APIRegistryDrift"
        ]

        # Collect all alert names
        alert_names = []
        for group in rules_data.get('groups', []):
            for rule in group.get('rules', []):
                if 'alert' in rule:
                    alert_names.append(rule['alert'])

        for required_alert in required_alerts:
            assert required_alert in alert_names, \
                f"Required alert rule '{required_alert}' not found"

    def test_alert_rules_have_runbook_annotations(self):
        """All alert rules must have runbook or remediation documentation"""
        with open(PROMETHEUS_RULES_PATH) as f:
            rules_data = yaml.safe_load(f)

        for group in rules_data.get('groups', []):
            for rule in group.get('rules', []):
                if 'alert' in rule:
                    assert 'annotations' in rule, \
                        f"Alert '{rule['alert']}' missing annotations"

                    annotations = rule['annotations']
                    assert 'description' in annotations, \
                        f"Alert '{rule['alert']}' missing description"


class TestGovernanceFailureRunbook:
    """RED Phase: Tests for governance failure runbook"""

    def test_runbook_file_exists(self):
        """RUNBOOK_GOVERNANCE_FAILURES.md must exist"""
        assert RUNBOOK_PATH.exists(), \
            "Runbook file not found at RUNBOOK_GOVERNANCE_FAILURES.md"

    def test_runbook_has_all_alert_scenarios(self):
        """Runbook must document all 5 alert scenarios"""
        with open(RUNBOOK_PATH) as f:
            content = f.read()

        required_sections = [
            "Daily Governance Audit Failed",
            "Contract Coverage Below Threshold",
            "Service Dependency Down",
            "Auth Mechanism Failure",
            "API Registry Drift"
        ]

        for section in required_sections:
            assert section in content, \
                f"Runbook missing section: '{section}'"

    def test_runbook_has_diagnosis_steps(self):
        """Each alert scenario must have diagnosis steps documented"""
        with open(RUNBOOK_PATH) as f:
            content = f.read()

        required_keywords = ["Diagnosis", "Remediation", "bash", "python"]

        for keyword in required_keywords:
            assert keyword.lower() in content.lower(), \
                f"Runbook missing '{keyword}' guidance"

    def test_runbook_has_remediation_commands(self):
        """Runbook must include remediation commands for each alert"""
        with open(RUNBOOK_PATH) as f:
            content = f.read()

        # Check for bash/python commands
        assert 'python scripts/' in content or 'aws' in content.lower(), \
            "Runbook missing remediation commands"


class TestEndToEndScenarios:
    """RED Phase: Tests for end-to-end scenarios"""

    def test_contract_drift_detection(self):
        """Must be able to detect when routes lack contracts"""
        # This would be an integration test
        pytest.skip("Integration test - requires running services")

    def test_dependency_validation_blocking(self):
        """Pre-commit hooks must block unapproved dependencies"""
        pytest.skip("Integration test - requires git hooks")

    def test_auth_violation_detection(self):
        """Pre-commit hooks must detect auth violations"""
        pytest.skip("Integration test - requires git hooks")

    def test_alert_notification_delivery(self):
        """Alerts must trigger SES email notifications"""
        pytest.skip("Integration test - requires AWS SES")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
