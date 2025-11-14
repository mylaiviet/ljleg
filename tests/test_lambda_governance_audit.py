"""
Unit tests for AWS Lambda Daily Governance Audit

Tests the 15 governance validation checks for Phase 4.

TDD Phase: RED (Tests written first)
Compliance: HIPAA 45 CFR 164.312(b), SOC 2 CC6.6
"""

import json
import pytest
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime, timedelta
from pathlib import Path
import sys

# Add scripts directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))


@pytest.fixture
def lambda_context():
    """Mock AWS Lambda context object."""
    context = Mock()
    context.function_name = "credentialmate-daily-governance-audit"
    context.function_version = "1"
    context.invoked_function_arn = "arn:aws:lambda:us-east-1:123456789:function:test"
    context.memory_limit_in_mb = 512
    context.aws_request_id = "test-request-id-12345"
    return context


@pytest.fixture
def governance_csv_data():
    """Mock Phase 0 governance CSV data."""
    return {
        "service_dependencies": [
            {
                "Service_Name": "AWS S3",
                "Service_Type": "AWS",
                "HIPAA_Compliant": "Yes",
                "Current_Status": "Active"
            },
            {
                "Service_Name": "AWS Bedrock (Claude 3)",
                "Service_Type": "AWS",
                "HIPAA_Compliant": "Yes",
                "Current_Status": "Active"
            },
            {
                "Service_Name": "PostgreSQL",
                "Service_Type": "Database",
                "HIPAA_Compliant": "Yes",
                "Current_Status": "Active"
            }
        ],
        "auth_map": [
            {
                "Auth_Mechanism": "JWT Access Token",
                "Type": "JWT",
                "HIPAA_Compliance": "HIPAA-005 (Session Timeout)",
                "Status": "Active"
            },
            {
                "Auth_Mechanism": "JWT Refresh Token",
                "Type": "JWT",
                "HIPAA_Compliance": "HIPAA-005 (Session Timeout)",
                "Status": "Active"
            },
            {
                "Auth_Mechanism": "Audit Logging",
                "Type": "Audit Trail",
                "HIPAA_Compliance": "HIPAA-001 (45 CFR 164.312(b))",
                "Status": "Active"
            }
        ],
        "api_census": [
            {
                "Service_Name": "Auth Service",
                "Path": "/auth/register",
                "Method": "POST",
                "Contract_File": "contracts/auth/api_auth-service.yaml",
                "Compliance_Level": "HIPAA SOC2",
                "Status": "ACTIVE"
            },
            {
                "Service_Name": "Auth Service",
                "Path": "/auth/login",
                "Method": "POST",
                "Contract_File": "contracts/auth/api_auth-service.yaml",
                "Compliance_Level": "HIPAA SOC2",
                "Status": "ACTIVE"
            }
        ]
    }


@pytest.fixture
def openapi_contracts():
    """Mock OpenAPI contract data."""
    return {
        "contracts/auth/api_auth-service.yaml": {
            "openapi": "3.0.0",
            "info": {"title": "Auth Service", "version": "1.0.0"},
            "paths": {
                "/auth/register": {
                    "post": {
                        "operationId": "registerUser",
                        "summary": "Register new user"
                    }
                },
                "/auth/login": {
                    "post": {
                        "operationId": "loginUser",
                        "summary": "Login user"
                    }
                }
            }
        }
    }


class TestCheck1ContractCoverage:
    """Test Check #1: All backend routes have OpenAPI contracts (100% coverage)."""

    def test_contract_coverage_100_percent_passes(self, governance_csv_data):
        """Test that 100% contract coverage passes validation."""
        from lambda_daily_governance_audit import check_contract_coverage

        result = check_contract_coverage(governance_csv_data["api_census"])

        assert result["passed"] is True
        assert result["coverage_percent"] == 100.0
        assert result["total_endpoints"] == 2
        assert result["covered_endpoints"] == 2
        assert "100.00%" in result["message"]

    def test_contract_coverage_below_100_percent_fails(self, governance_csv_data):
        """Test that <100% contract coverage fails validation."""
        from lambda_daily_governance_audit import check_contract_coverage

        # Add an endpoint without a contract
        governance_csv_data["api_census"].append({
            "Service_Name": "Unknown Service",
            "Path": "/unknown/endpoint",
            "Method": "GET",
            "Contract_File": "",  # Missing contract
            "Status": "ACTIVE"
        })

        result = check_contract_coverage(governance_csv_data["api_census"])

        assert result["passed"] is False
        assert result["coverage_percent"] < 100.0
        assert result["total_endpoints"] == 3
        assert result["covered_endpoints"] == 2
        assert "66.67%" in result["message"]


class TestCheck2ContractValidation:
    """Test Check #2: All contracts pass OpenAPI schema validation."""

    @patch("lambda_daily_governance_audit.yaml.safe_load")
    @patch("lambda_daily_governance_audit.Path")
    def test_valid_contracts_pass(self, mock_path, mock_yaml, openapi_contracts):
        """Test that valid OpenAPI contracts pass validation."""
        from lambda_daily_governance_audit import check_contract_validation

        mock_yaml.return_value = openapi_contracts["contracts/auth/api_auth-service.yaml"]
        mock_path.return_value.exists.return_value = True

        result = check_contract_validation(["contracts/auth/api_auth-service.yaml"])

        assert result["passed"] is True
        assert result["total_contracts"] == 1
        assert result["valid_contracts"] == 1
        assert "0 validation errors" in result["message"]

    @patch("lambda_daily_governance_audit.yaml.safe_load")
    @patch("lambda_daily_governance_audit.Path")
    def test_invalid_contracts_fail(self, mock_path, mock_yaml):
        """Test that invalid OpenAPI contracts fail validation."""
        from lambda_daily_governance_audit import check_contract_validation

        # Mock invalid contract (missing required fields)
        mock_yaml.return_value = {"invalid": "contract"}
        mock_path.return_value.exists.return_value = True

        result = check_contract_validation(["contracts/invalid.yaml"])

        assert result["passed"] is False
        assert result["total_contracts"] == 1
        assert result["valid_contracts"] == 0
        assert "validation errors" in result["message"]


class TestCheck3ServiceHIPAACompliance:
    """Test Check #3: All external services are HIPAA-compliant."""

    def test_all_services_hipaa_compliant_passes(self, governance_csv_data):
        """Test that 100% HIPAA compliance passes validation."""
        from lambda_daily_governance_audit import check_service_hipaa_compliance

        result = check_service_hipaa_compliance(governance_csv_data["service_dependencies"])

        assert result["passed"] is True
        assert result["compliant_services"] == 3
        assert result["total_services"] == 3
        assert "100% HIPAA-compliant" in result["message"]

    def test_non_compliant_service_fails(self, governance_csv_data):
        """Test that non-HIPAA-compliant services fail validation."""
        from lambda_daily_governance_audit import check_service_hipaa_compliance

        # Add non-compliant service
        governance_csv_data["service_dependencies"].append({
            "Service_Name": "Non-Compliant Service",
            "Service_Type": "External",
            "HIPAA_Compliant": "No",
            "Current_Status": "Active"
        })

        result = check_service_hipaa_compliance(governance_csv_data["service_dependencies"])

        assert result["passed"] is False
        assert result["compliant_services"] == 3
        assert result["total_services"] == 4
        assert "Non-Compliant Service" in result["message"]


class TestCheck4AuthAuditLogging:
    """Test Check #4: All auth mechanisms have audit logging."""

    def test_all_auth_with_audit_logging_passes(self, governance_csv_data):
        """Test that all auth mechanisms with audit logging pass validation."""
        from lambda_daily_governance_audit import check_auth_audit_logging

        result = check_auth_audit_logging(governance_csv_data["auth_map"])

        assert result["passed"] is True
        assert result["total_auth_mechanisms"] == 3
        assert result["with_audit_logging"] == 3
        assert "100% have audit logging" in result["message"]

    def test_auth_missing_audit_logging_fails(self, governance_csv_data):
        """Test that auth mechanisms without audit logging fail validation."""
        from lambda_daily_governance_audit import check_auth_audit_logging

        # Add auth mechanism without audit logging
        governance_csv_data["auth_map"].append({
            "Auth_Mechanism": "Insecure Auth",
            "Type": "Basic",
            "HIPAA_Compliance": "",  # Missing HIPAA compliance
            "Status": "Active"
        })

        result = check_auth_audit_logging(governance_csv_data["auth_map"])

        assert result["passed"] is False
        assert result["total_auth_mechanisms"] == 4
        assert result["with_audit_logging"] == 3


class TestCheck5EndpointMetrics:
    """Test Check #5: All endpoints have Prometheus metrics."""

    @patch("lambda_daily_governance_audit.requests.get")
    def test_all_endpoints_have_metrics_passes(self, mock_get, governance_csv_data):
        """Test that all endpoints with metrics pass validation."""
        from lambda_daily_governance_audit import check_endpoint_metrics

        # Mock Prometheus /metrics response
        mock_get.return_value.status_code = 200
        mock_get.return_value.text = """
        credentialmate_http_requests_total{method="POST",path="/auth/register"} 100
        credentialmate_http_requests_total{method="POST",path="/auth/login"} 200
        """

        result = check_endpoint_metrics(
            governance_csv_data["api_census"],
            prometheus_url="http://localhost:8000/metrics"
        )

        assert result["passed"] is True
        assert result["total_endpoints"] == 2
        assert result["tracked_endpoints"] == 2

    @patch("lambda_daily_governance_audit.requests.get")
    def test_missing_endpoint_metrics_fails(self, mock_get, governance_csv_data):
        """Test that endpoints without metrics fail validation."""
        from lambda_daily_governance_audit import check_endpoint_metrics

        # Mock Prometheus /metrics response with missing endpoint
        mock_get.return_value.status_code = 200
        mock_get.return_value.text = """
        credentialmate_http_requests_total{method="POST",path="/auth/register"} 100
        """

        result = check_endpoint_metrics(
            governance_csv_data["api_census"],
            prometheus_url="http://localhost:8000/metrics"
        )

        assert result["passed"] is False
        assert result["tracked_endpoints"] == 1
        assert result["total_endpoints"] == 2


class TestCheck6APIRegistrySync:
    """Test Check #6: API_CENSUS_MASTER.csv matches deployed endpoints."""

    @patch("lambda_daily_governance_audit.requests.get")
    def test_api_registry_in_sync_passes(self, mock_get, governance_csv_data):
        """Test that synced API registry passes validation."""
        from lambda_daily_governance_audit import check_api_registry_sync

        # Mock backend /openapi.json response
        mock_get.return_value.status_code = 200
        mock_get.return_value.json.return_value = {
            "paths": {
                "/auth/register": {"post": {}},
                "/auth/login": {"post": {}}
            }
        }

        result = check_api_registry_sync(
            governance_csv_data["api_census"],
            backend_url="http://localhost:8000"
        )

        assert result["passed"] is True
        assert result["drift_count"] == 0
        assert "0 drift" in result["message"]

    @patch("lambda_daily_governance_audit.requests.get")
    def test_api_registry_drift_fails(self, mock_get, governance_csv_data):
        """Test that API registry drift fails validation."""
        from lambda_daily_governance_audit import check_api_registry_sync

        # Mock backend /openapi.json response with extra endpoint
        mock_get.return_value.status_code = 200
        mock_get.return_value.json.return_value = {
            "paths": {
                "/auth/register": {"post": {}},
                "/auth/login": {"post": {}},
                "/auth/logout": {"post": {}}  # Extra endpoint not in census
            }
        }

        result = check_api_registry_sync(
            governance_csv_data["api_census"],
            backend_url="http://localhost:8000"
        )

        assert result["passed"] is False
        assert result["drift_count"] > 0


class TestCheck7HIPAAAuditRetention:
    """Test Check #7: Audit logs have 6-year retention (2190 days)."""

    @patch("lambda_daily_governance_audit.psycopg2.connect")
    def test_audit_retention_6_years_passes(self, mock_connect):
        """Test that 6-year audit retention passes validation."""
        from lambda_daily_governance_audit import check_hipaa_audit_retention

        # Mock database query
        mock_cursor = MagicMock()
        mock_cursor.fetchone.return_value = (2190,)  # 6 years
        mock_connect.return_value.cursor.return_value = mock_cursor

        result = check_hipaa_audit_retention(database_url="postgresql://test")

        assert result["passed"] is True
        assert result["retention_days"] == 2190
        assert "6 years" in result["message"]

    @patch("lambda_daily_governance_audit.psycopg2.connect")
    def test_audit_retention_below_6_years_fails(self, mock_connect):
        """Test that <6-year audit retention fails validation."""
        from lambda_daily_governance_audit import check_hipaa_audit_retention

        # Mock database query
        mock_cursor = MagicMock()
        mock_cursor.fetchone.return_value = (365,)  # Only 1 year
        mock_connect.return_value.cursor.return_value = mock_cursor

        result = check_hipaa_audit_retention(database_url="postgresql://test")

        assert result["passed"] is False
        assert result["retention_days"] == 365
        assert "HIPAA requires 6 years" in result["message"]


class TestCheck8TokenBlacklistFunctional:
    """Test Check #8: Token blacklist lookup < 5ms (P95)."""

    @patch("lambda_daily_governance_audit.psycopg2.connect")
    def test_token_blacklist_fast_lookup_passes(self, mock_connect):
        """Test that <5ms token blacklist lookup passes validation."""
        from lambda_daily_governance_audit import check_token_blacklist_functional

        # Mock database query with fast response
        mock_cursor = MagicMock()
        mock_cursor.fetchone.return_value = (3.2,)  # 3.2ms (P95)
        mock_connect.return_value.cursor.return_value = mock_cursor

        result = check_token_blacklist_functional(database_url="postgresql://test")

        assert result["passed"] is True
        assert result["p95_latency_ms"] < 5.0
        assert "<5ms" in result["message"]

    @patch("lambda_daily_governance_audit.psycopg2.connect")
    def test_token_blacklist_slow_lookup_fails(self, mock_connect):
        """Test that >5ms token blacklist lookup fails validation."""
        from lambda_daily_governance_audit import check_token_blacklist_functional

        # Mock database query with slow response
        mock_cursor = MagicMock()
        mock_cursor.fetchone.return_value = (8.7,)  # 8.7ms (P95)
        mock_connect.return_value.cursor.return_value = mock_cursor

        result = check_token_blacklist_functional(database_url="postgresql://test")

        assert result["passed"] is False
        assert result["p95_latency_ms"] > 5.0


class TestCheck9EncryptionKeysRotated:
    """Test Check #9: Encryption keys rotated within 90 days."""

    @patch("lambda_daily_governance_audit.boto3.client")
    def test_encryption_keys_rotated_within_90_days_passes(self, mock_boto3):
        """Test that encryption keys rotated within 90 days pass validation."""
        from lambda_daily_governance_audit import check_encryption_keys_rotated

        # Mock AWS Secrets Manager response
        mock_client = MagicMock()
        mock_client.describe_secret.return_value = {
            "LastRotatedDate": datetime.now() - timedelta(days=45)
        }
        mock_boto3.return_value = mock_client

        result = check_encryption_keys_rotated()

        assert result["passed"] is True
        assert result["days_since_rotation"] <= 90
        assert "within 90 days" in result["message"]

    @patch("lambda_daily_governance_audit.boto3.client")
    def test_encryption_keys_not_rotated_fails(self, mock_boto3):
        """Test that encryption keys not rotated >90 days fail validation."""
        from lambda_daily_governance_audit import check_encryption_keys_rotated

        # Mock AWS Secrets Manager response
        mock_client = MagicMock()
        mock_client.describe_secret.return_value = {
            "LastRotatedDate": datetime.now() - timedelta(days=120)
        }
        mock_boto3.return_value = mock_client

        result = check_encryption_keys_rotated()

        assert result["passed"] is False
        assert result["days_since_rotation"] > 90


class TestCheck10RateLimitingActive:
    """Test Check #10: Rate limiting enforced on auth endpoints."""

    @patch("lambda_daily_governance_audit.requests.get")
    def test_rate_limiting_active_passes(self, mock_get):
        """Test that active rate limiting passes validation."""
        from lambda_daily_governance_audit import check_rate_limiting_active

        # Mock Prometheus /metrics response with rate limit hits
        mock_get.return_value.status_code = 200
        mock_get.return_value.text = """
        credentialmate_rate_limit_hits{endpoint="/auth/login"} 42
        credentialmate_rate_limit_hits{endpoint="/auth/register"} 15
        """

        result = check_rate_limiting_active(prometheus_url="http://localhost:8000/metrics")

        assert result["passed"] is True
        assert result["rate_limit_hits"] > 0

    @patch("lambda_daily_governance_audit.requests.get")
    def test_rate_limiting_inactive_fails(self, mock_get):
        """Test that inactive rate limiting fails validation."""
        from lambda_daily_governance_audit import check_rate_limiting_active

        # Mock Prometheus /metrics response with no rate limit hits
        mock_get.return_value.status_code = 200
        mock_get.return_value.text = """
        credentialmate_http_requests_total{endpoint="/auth/login"} 100
        """

        result = check_rate_limiting_active(prometheus_url="http://localhost:8000/metrics")

        assert result["passed"] is False
        assert result["rate_limit_hits"] == 0


class TestCheck11SecurityHeadersEnforced:
    """Test Check #11: Security headers present on all responses."""

    @patch("lambda_daily_governance_audit.requests.get")
    def test_security_headers_present_passes(self, mock_get):
        """Test that all security headers present pass validation."""
        from lambda_daily_governance_audit import check_security_headers_enforced

        # Mock backend /healthz response with security headers
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.headers = {
            "Strict-Transport-Security": "max-age=31536000",
            "Content-Security-Policy": "default-src 'self'",
            "X-Frame-Options": "DENY",
            "X-Content-Type-Options": "nosniff"
        }
        mock_get.return_value = mock_response

        result = check_security_headers_enforced(backend_url="http://localhost:8000")

        assert result["passed"] is True
        assert result["missing_headers"] == []
        assert "All security headers present" in result["message"]

    @patch("lambda_daily_governance_audit.requests.get")
    def test_security_headers_missing_fails(self, mock_get):
        """Test that missing security headers fail validation."""
        from lambda_daily_governance_audit import check_security_headers_enforced

        # Mock backend /healthz response with missing headers
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.headers = {
            "Strict-Transport-Security": "max-age=31536000"
            # Missing CSP, X-Frame-Options, X-Content-Type-Options
        }
        mock_get.return_value = mock_response

        result = check_security_headers_enforced(backend_url="http://localhost:8000")

        assert result["passed"] is False
        assert len(result["missing_headers"]) > 0
        assert "Content-Security-Policy" in result["missing_headers"]


class TestCheck12CICDPassing:
    """Test Check #12: Phase 2 CI/CD workflow passing."""

    @patch("lambda_daily_governance_audit.requests.get")
    def test_cicd_workflow_passing_passes(self, mock_get):
        """Test that passing CI/CD workflow passes validation."""
        from lambda_daily_governance_audit import check_cicd_passing

        # Mock GitHub Actions API response
        mock_get.return_value.status_code = 200
        mock_get.return_value.json.return_value = {
            "workflow_runs": [
                {
                    "status": "completed",
                    "conclusion": "success",
                    "created_at": datetime.now().isoformat()
                }
            ]
        }

        result = check_cicd_passing(github_token="test-token")

        assert result["passed"] is True
        assert result["last_run_status"] == "success"

    @patch("lambda_daily_governance_audit.requests.get")
    def test_cicd_workflow_failing_fails(self, mock_get):
        """Test that failing CI/CD workflow fails validation."""
        from lambda_daily_governance_audit import check_cicd_passing

        # Mock GitHub Actions API response
        mock_get.return_value.status_code = 200
        mock_get.return_value.json.return_value = {
            "workflow_runs": [
                {
                    "status": "completed",
                    "conclusion": "failure",
                    "created_at": datetime.now().isoformat()
                }
            ]
        }

        result = check_cicd_passing(github_token="test-token")

        assert result["passed"] is False
        assert result["last_run_status"] == "failure"


class TestCheck13PrometheusScraping:
    """Test Check #13: Prometheus scraping backend metrics."""

    @patch("lambda_daily_governance_audit.requests.get")
    def test_prometheus_scraping_active_passes(self, mock_get):
        """Test that active Prometheus scraping passes validation."""
        from lambda_daily_governance_audit import check_prometheus_scraping

        # Mock Prometheus /api/v1/targets response
        mock_get.return_value.status_code = 200
        mock_get.return_value.json.return_value = {
            "data": {
                "activeTargets": [
                    {
                        "labels": {"job": "credentialmate-backend"},
                        "health": "up"
                    }
                ]
            }
        }

        result = check_prometheus_scraping(prometheus_url="http://localhost:9090")

        assert result["passed"] is True
        assert result["target_status"] == "up"

    @patch("lambda_daily_governance_audit.requests.get")
    def test_prometheus_scraping_down_fails(self, mock_get):
        """Test that down Prometheus target fails validation."""
        from lambda_daily_governance_audit import check_prometheus_scraping

        # Mock Prometheus /api/v1/targets response
        mock_get.return_value.status_code = 200
        mock_get.return_value.json.return_value = {
            "data": {
                "activeTargets": [
                    {
                        "labels": {"job": "credentialmate-backend"},
                        "health": "down"
                    }
                ]
            }
        }

        result = check_prometheus_scraping(prometheus_url="http://localhost:9090")

        assert result["passed"] is False
        assert result["target_status"] == "down"


class TestCheck14GrafanaDashboardsAccessible:
    """Test Check #14: Grafana dashboards loading."""

    @patch("lambda_daily_governance_audit.requests.get")
    def test_grafana_dashboards_accessible_passes(self, mock_get):
        """Test that accessible Grafana dashboards pass validation."""
        from lambda_daily_governance_audit import check_grafana_dashboards_accessible

        # Mock Grafana API response
        mock_get.return_value.status_code = 200
        mock_get.return_value.json.return_value = {
            "dashboard": {
                "title": "API Governance",
                "uid": "governance"
            }
        }

        result = check_grafana_dashboards_accessible(
            grafana_url="http://localhost:3000",
            api_key="test-key"
        )

        assert result["passed"] is True
        assert result["dashboard_accessible"] is True

    @patch("lambda_daily_governance_audit.requests.get")
    def test_grafana_dashboards_not_accessible_fails(self, mock_get):
        """Test that inaccessible Grafana dashboards fail validation."""
        from lambda_daily_governance_audit import check_grafana_dashboards_accessible

        # Mock Grafana API response (404)
        mock_get.return_value.status_code = 404

        result = check_grafana_dashboards_accessible(
            grafana_url="http://localhost:3000",
            api_key="test-key"
        )

        assert result["passed"] is False
        assert result["dashboard_accessible"] is False


class TestCheck15DependencyVulnerabilities:
    """Test Check #15: No critical vulnerabilities in dependencies."""

    @patch("lambda_daily_governance_audit.subprocess.run")
    def test_no_critical_vulnerabilities_passes(self, mock_run):
        """Test that no critical vulnerabilities pass validation."""
        from lambda_daily_governance_audit import check_dependency_vulnerabilities

        # Mock Trivy scan output (no critical findings)
        mock_run.return_value.returncode = 0
        mock_run.return_value.stdout = json.dumps({
            "Results": [
                {
                    "Vulnerabilities": [
                        {"Severity": "MEDIUM"},
                        {"Severity": "LOW"}
                    ]
                }
            ]
        })

        result = check_dependency_vulnerabilities()

        assert result["passed"] is True
        assert result["critical_count"] == 0

    @patch("lambda_daily_governance_audit.subprocess.run")
    def test_critical_vulnerabilities_fails(self, mock_run):
        """Test that critical vulnerabilities fail validation."""
        from lambda_daily_governance_audit import check_dependency_vulnerabilities

        # Mock Trivy scan output (with critical findings)
        mock_run.return_value.returncode = 0
        mock_run.return_value.stdout = json.dumps({
            "Results": [
                {
                    "Vulnerabilities": [
                        {"Severity": "CRITICAL", "VulnerabilityID": "CVE-2024-12345"},
                        {"Severity": "HIGH"}
                    ]
                }
            ]
        })

        result = check_dependency_vulnerabilities()

        assert result["passed"] is False
        assert result["critical_count"] > 0


class TestLambdaHandler:
    """Test the main Lambda handler function."""

    @patch("lambda_daily_governance_audit.run_all_checks")
    @patch("lambda_daily_governance_audit.push_metrics_to_prometheus")
    @patch("lambda_daily_governance_audit.log_to_audit_trail")
    @patch("lambda_daily_governance_audit.send_ses_alert")
    def test_lambda_handler_all_checks_pass(
        self, mock_ses, mock_audit, mock_metrics, mock_checks, lambda_context
    ):
        """Test Lambda handler when all checks pass."""
        from lambda_daily_governance_audit import lambda_handler

        # Mock all checks passing
        mock_checks.return_value = {
            "checks_run": 15,
            "checks_passed": 15,
            "checks_failed": 0,
            "failures": [],
            "timestamp": datetime.now().isoformat()
        }

        response = lambda_handler({}, lambda_context)

        assert response["statusCode"] == 200
        assert "checks_passed" in json.loads(response["body"])
        assert json.loads(response["body"])["checks_passed"] == 15

        # Metrics should be pushed
        mock_metrics.assert_called_once()

        # Audit log should be created
        mock_audit.assert_called_once()

        # No SES alert should be sent (all passed)
        mock_ses.assert_not_called()

    @patch("lambda_daily_governance_audit.run_all_checks")
    @patch("lambda_daily_governance_audit.push_metrics_to_prometheus")
    @patch("lambda_daily_governance_audit.log_to_audit_trail")
    @patch("lambda_daily_governance_audit.send_ses_alert")
    def test_lambda_handler_with_failures(
        self, mock_ses, mock_audit, mock_metrics, mock_checks, lambda_context
    ):
        """Test Lambda handler when checks fail."""
        from lambda_daily_governance_audit import lambda_handler

        # Mock some checks failing
        mock_checks.return_value = {
            "checks_run": 15,
            "checks_passed": 12,
            "checks_failed": 3,
            "failures": [
                {
                    "check_name": "contract_coverage",
                    "severity": "high",
                    "message": "Contract coverage below 100%"
                }
            ],
            "timestamp": datetime.now().isoformat()
        }

        response = lambda_handler({}, lambda_context)

        assert response["statusCode"] == 200
        assert json.loads(response["body"])["checks_failed"] == 3

        # SES alert should be sent
        mock_ses.assert_called_once()

        # Metrics should still be pushed
        mock_metrics.assert_called_once()

        # Audit log should be created
        mock_audit.assert_called_once()


class TestPrometheusMetrics:
    """Test Prometheus metrics emission."""

    @patch("lambda_daily_governance_audit.CollectorRegistry")
    @patch("lambda_daily_governance_audit.push_to_gateway")
    def test_push_metrics_to_prometheus(self, mock_push, mock_registry):
        """Test Prometheus metrics push."""
        from lambda_daily_governance_audit import push_metrics_to_prometheus

        results = {
            "checks_run": 15,
            "checks_passed": 15,
            "checks_failed": 0,
            "coverage_percent": 100.0,
            "execution_time_ms": 1234
        }

        push_metrics_to_prometheus(results, pushgateway_url="http://localhost:9091")

        # Verify push was called
        mock_push.assert_called_once()


class TestSESAlertEmail:
    """Test SES email alert functionality."""

    @patch("lambda_daily_governance_audit.boto3.client")
    def test_send_ses_alert_with_failures(self, mock_boto3):
        """Test SES alert email when failures detected."""
        from lambda_daily_governance_audit import send_ses_alert

        mock_client = MagicMock()
        mock_boto3.return_value = mock_client

        results = {
            "checks_failed": 3,
            "total_checks": 15,
            "failures": [
                {
                    "check_name": "contract_coverage",
                    "severity": "high",
                    "description": "Contract coverage below 100%",
                    "compliance_impact": "HIPAA SOC2",
                    "remediation": "Add missing OpenAPI contracts"
                }
            ],
            "timestamp": datetime.now().isoformat()
        }

        send_ses_alert(
            results,
            from_email="governance@credentialmate.com",
            to_email="compliance-team@credentialmate.com"
        )

        # Verify SES send_email was called
        mock_client.send_email.assert_called_once()

        # Verify email contains failure details
        call_args = mock_client.send_email.call_args
        email_body = call_args[1]["Message"]["Body"]["Html"]["Data"]
        assert "contract_coverage" in email_body
        assert "CRITICAL" in call_args[1]["Message"]["Subject"]["Data"]
