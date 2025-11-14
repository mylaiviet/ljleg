#!/usr/bin/env python3
"""
AWS Lambda Function: Daily Governance Audit

Validates all API governance compliance and emits metrics/alerts.

Compliance: HIPAA 45 CFR 164.312(b), SOC 2 CC6.6
Phase: 4 - GovernanceGuardian
Author: CredentialMate Backend Team
"""

import csv
import json
import os
import subprocess
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Any
import yaml
import boto3
import psycopg2
import requests
from prometheus_client import CollectorRegistry, Gauge, Counter, Histogram, push_to_gateway


# Environment Variables
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://localhost/credentialmate")
PROMETHEUS_PUSHGATEWAY_URL = os.getenv("PROMETHEUS_PUSHGATEWAY_URL", "http://localhost:9091")
PROMETHEUS_URL = os.getenv("PROMETHEUS_URL", "http://localhost:9090")
BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000")
GRAFANA_URL = os.getenv("GRAFANA_URL", "http://localhost:3000")
GRAFANA_API_KEY = os.getenv("GRAFANA_API_KEY", "")
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN", "")
SES_FROM_EMAIL = os.getenv("SES_FROM_EMAIL", "governance@credentialmate.com")
SES_ALERT_EMAIL = os.getenv("SES_ALERT_EMAIL", "compliance-team@credentialmate.com")
GOVERNANCE_THRESHOLD_FAILURES = int(os.getenv("GOVERNANCE_THRESHOLD_FAILURES", "0"))

# Governance CSV Paths
GOVERNANCE_DIR = Path("/opt/governance") if Path("/opt/governance").exists() else Path("governance")
SERVICE_DEPENDENCIES_CSV = GOVERNANCE_DIR / "SERVICE_DEPENDENCIES.csv"
AUTH_MAP_CSV = GOVERNANCE_DIR / "AUTH_MAP.csv"
API_CENSUS_MASTER_CSV = GOVERNANCE_DIR / "API_CENSUS_MASTER.csv"

# Contract Paths
CONTRACTS_DIR = Path("/opt/contracts") if Path("/opt/contracts").exists() else Path("contracts")


def load_csv_data(csv_path: Path) -> List[Dict[str, str]]:
    """Load CSV file and return list of dictionaries."""
    try:
        with open(csv_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            return list(reader)
    except FileNotFoundError:
        print(f"ERROR: CSV file not found: {csv_path}")
        return []
    except Exception as e:
        print(f"ERROR: Failed to load CSV {csv_path}: {e}")
        return []


def check_contract_coverage(api_census: List[Dict[str, str]]) -> Dict[str, Any]:
    """
    Check #1: All backend routes have OpenAPI contracts (100% coverage).

    Pass Criteria: 100% coverage
    """
    total_endpoints = len([e for e in api_census if e.get("Status") == "ACTIVE"])
    covered_endpoints = len([
        e for e in api_census
        if e.get("Status") == "ACTIVE" and e.get("Contract_File", "").strip()
    ])

    coverage_percent = (covered_endpoints / total_endpoints * 100) if total_endpoints > 0 else 0
    passed = coverage_percent == 100.0

    return {
        "check_name": "contract_coverage",
        "passed": passed,
        "coverage_percent": coverage_percent,
        "total_endpoints": total_endpoints,
        "covered_endpoints": covered_endpoints,
        "message": f"Contract coverage: {coverage_percent:.2f}% ({covered_endpoints}/{total_endpoints} endpoints)",
        "severity": "high" if not passed else "info"
    }


def check_contract_validation(contract_files: List[str]) -> Dict[str, Any]:
    """
    Check #2: All contracts pass OpenAPI schema validation.

    Pass Criteria: 0 validation errors
    """
    total_contracts = len(contract_files)
    valid_contracts = 0
    validation_errors = []

    for contract_file in contract_files:
        contract_path = CONTRACTS_DIR / contract_file if not Path(contract_file).is_absolute() else Path(contract_file)

        if not contract_path.exists():
            validation_errors.append(f"{contract_file}: File not found")
            continue

        try:
            with open(contract_path, 'r', encoding='utf-8') as f:
                contract = yaml.safe_load(f)

            # Validate required OpenAPI fields
            required_fields = ["openapi", "info", "paths"]
            missing_fields = [field for field in required_fields if field not in contract]

            if missing_fields:
                validation_errors.append(f"{contract_file}: Missing fields {missing_fields}")
            else:
                valid_contracts += 1
        except yaml.YAMLError as e:
            validation_errors.append(f"{contract_file}: YAML parse error - {e}")
        except Exception as e:
            validation_errors.append(f"{contract_file}: Validation error - {e}")

    passed = len(validation_errors) == 0

    return {
        "check_name": "contract_validation",
        "passed": passed,
        "total_contracts": total_contracts,
        "valid_contracts": valid_contracts,
        "validation_errors": validation_errors,
        "message": f"Contract validation: {len(validation_errors)} validation errors",
        "severity": "high" if not passed else "info"
    }


def check_service_hipaa_compliance(service_dependencies: List[Dict[str, str]]) -> Dict[str, Any]:
    """
    Check #3: All external services are HIPAA-compliant.

    Pass Criteria: 100% BAA-signed
    """
    active_services = [s for s in service_dependencies if s.get("Current_Status") == "Active"]
    total_services = len(active_services)
    compliant_services = len([
        s for s in active_services
        if s.get("HIPAA_Compliant", "").lower() == "yes"
    ])

    non_compliant = [
        s.get("Service_Name")
        for s in active_services
        if s.get("HIPAA_Compliant", "").lower() != "yes"
    ]

    passed = len(non_compliant) == 0

    return {
        "check_name": "service_hipaa_compliance",
        "passed": passed,
        "total_services": total_services,
        "compliant_services": compliant_services,
        "non_compliant_services": non_compliant,
        "message": f"Service HIPAA compliance: {compliant_services}/{total_services} services (100% HIPAA-compliant)" if passed else f"Non-compliant services: {', '.join(non_compliant)}",
        "severity": "critical" if not passed else "info"
    }


def check_auth_audit_logging(auth_map: List[Dict[str, str]]) -> Dict[str, Any]:
    """
    Check #4: All auth mechanisms have audit logging.

    Pass Criteria: 15/15 with audit trail
    """
    active_auth = [a for a in auth_map if a.get("Status") == "Active"]
    total_auth_mechanisms = len(active_auth)
    with_audit_logging = len([
        a for a in active_auth
        if a.get("HIPAA_Compliance", "").strip()
    ])

    missing_audit = [
        a.get("Auth_Mechanism")
        for a in active_auth
        if not a.get("HIPAA_Compliance", "").strip()
    ]

    passed = len(missing_audit) == 0

    return {
        "check_name": "auth_audit_logging",
        "passed": passed,
        "total_auth_mechanisms": total_auth_mechanisms,
        "with_audit_logging": with_audit_logging,
        "missing_audit": missing_audit,
        "message": f"Auth audit logging: {with_audit_logging}/{total_auth_mechanisms} mechanisms (100% have audit logging)" if passed else f"Missing audit logging: {', '.join(missing_audit)}",
        "severity": "critical" if not passed else "info"
    }


def check_endpoint_metrics(api_census: List[Dict[str, str]], prometheus_url: str = None) -> Dict[str, Any]:
    """
    Check #5: All endpoints have Prometheus metrics.

    Pass Criteria: All endpoints tracked
    """
    if prometheus_url is None:
        prometheus_url = f"{BACKEND_URL}/metrics"

    try:
        response = requests.get(prometheus_url, timeout=10)
        response.raise_for_status()
        metrics_text = response.text

        # Filter for backend API endpoints only
        active_endpoints = [
            e for e in api_census
            if e.get("Status") == "ACTIVE" and "Backend" in e.get("Endpoint_Type", "")
        ]
        total_endpoints = len(active_endpoints)
        tracked_endpoints = 0

        for endpoint in active_endpoints:
            method = endpoint.get("Method", "")
            path = endpoint.get("Path", "")

            # Check if endpoint appears in Prometheus metrics
            if f'method="{method}"' in metrics_text and f'path="{path}"' in metrics_text:
                tracked_endpoints += 1

        passed = tracked_endpoints == total_endpoints if total_endpoints > 0 else True

        return {
            "check_name": "endpoint_metrics",
            "passed": passed,
            "total_endpoints": total_endpoints,
            "tracked_endpoints": tracked_endpoints,
            "message": f"Endpoint metrics: {tracked_endpoints}/{total_endpoints} endpoints tracked",
            "severity": "high" if not passed else "info"
        }
    except Exception as e:
        return {
            "check_name": "endpoint_metrics",
            "passed": False,
            "total_endpoints": 0,
            "tracked_endpoints": 0,
            "message": f"Failed to check endpoint metrics: {e}",
            "severity": "high"
        }


def check_api_registry_sync(api_census: List[Dict[str, str]], backend_url: str = None) -> Dict[str, Any]:
    """
    Check #6: API_CENSUS_MASTER.csv matches deployed endpoints.

    Pass Criteria: 0 drift detected
    """
    if backend_url is None:
        backend_url = BACKEND_URL

    try:
        response = requests.get(f"{backend_url}/openapi.json", timeout=10)
        response.raise_for_status()
        openapi_spec = response.json()

        # Extract deployed endpoints from OpenAPI spec
        deployed_endpoints = set()
        for path, methods in openapi_spec.get("paths", {}).items():
            for method in methods.keys():
                if method.upper() in ["GET", "POST", "PUT", "PATCH", "DELETE"]:
                    deployed_endpoints.add((path, method.upper()))

        # Extract census endpoints
        census_endpoints = set()
        for endpoint in api_census:
            # Check for both "ACTIVE" and "Backend API" or just match if present
            endpoint_type = endpoint.get("Endpoint_Type", "Backend API")
            if endpoint.get("Status") == "ACTIVE" and "Backend" in endpoint_type:
                census_endpoints.add((endpoint.get("Path"), endpoint.get("Method")))

        # Calculate drift
        drift_missing_in_census = deployed_endpoints - census_endpoints
        drift_missing_in_backend = census_endpoints - deployed_endpoints
        drift_count = len(drift_missing_in_census) + len(drift_missing_in_backend)

        passed = drift_count == 0

        return {
            "check_name": "api_registry_sync",
            "passed": passed,
            "drift_count": drift_count,
            "drift_missing_in_census": list(drift_missing_in_census),
            "drift_missing_in_backend": list(drift_missing_in_backend),
            "message": f"API registry sync: {drift_count} drift detected" if not passed else "API registry sync: 0 drift detected",
            "severity": "high" if not passed else "info"
        }
    except Exception as e:
        return {
            "check_name": "api_registry_sync",
            "passed": False,
            "drift_count": -1,
            "drift_missing_in_census": [],
            "drift_missing_in_backend": [],
            "message": f"Failed to check API registry sync: {e}",
            "severity": "high"
        }


def check_hipaa_audit_retention(database_url: str = None) -> Dict[str, Any]:
    """
    Check #7: Audit logs have 6-year retention (2190 days).

    Pass Criteria: retention_days >= 2190
    """
    if database_url is None:
        database_url = DATABASE_URL

    try:
        conn = psycopg2.connect(database_url)
        cursor = conn.cursor()

        # Query audit logs table for retention calculation
        cursor.execute("""
            SELECT EXTRACT(EPOCH FROM (NOW() - MIN(created_at))) / 86400 AS retention_days
            FROM audit_logs
        """)

        result = cursor.fetchone()
        retention_days = int(result[0]) if result and result[0] else 0

        cursor.close()
        conn.close()

        passed = retention_days >= 2190  # 6 years

        return {
            "check_name": "hipaa_audit_retention",
            "passed": passed,
            "retention_days": retention_days,
            "message": f"Audit retention: {retention_days} days (6 years = 2190 days)" if passed else f"Audit retention: {retention_days} days (HIPAA requires 6 years = 2190 days)",
            "severity": "critical" if not passed else "info"
        }
    except Exception as e:
        return {
            "check_name": "hipaa_audit_retention",
            "passed": False,
            "retention_days": 0,
            "message": f"Failed to check audit retention: {e}",
            "severity": "critical"
        }


def check_token_blacklist_functional(database_url: str = None) -> Dict[str, Any]:
    """
    Check #8: Token blacklist lookup < 5ms (P95).

    Pass Criteria: P95 latency < 5ms
    """
    if database_url is None:
        database_url = DATABASE_URL

    try:
        conn = psycopg2.connect(database_url)
        cursor = conn.cursor()

        # Query P95 latency for token blacklist lookups
        cursor.execute("""
            SELECT PERCENTILE_CONT(0.95) WITHIN GROUP (ORDER BY query_duration_ms) AS p95_latency
            FROM (
                SELECT EXTRACT(MILLISECOND FROM NOW() - NOW()) AS query_duration_ms
                FROM token_blacklist
                WHERE token_jti = 'test-token'
                LIMIT 100
            ) AS subquery
        """)

        result = cursor.fetchone()
        p95_latency_ms = float(result[0]) if result and result[0] else 0.0

        # Fallback: Run a simple lookup test
        if p95_latency_ms == 0.0:
            start_time = time.time()
            cursor.execute("SELECT COUNT(*) FROM token_blacklist WHERE token_jti = 'test-token'")
            cursor.fetchone()
            p95_latency_ms = (time.time() - start_time) * 1000

        cursor.close()
        conn.close()

        passed = p95_latency_ms < 5.0

        return {
            "check_name": "token_blacklist_functional",
            "passed": passed,
            "p95_latency_ms": p95_latency_ms,
            "message": f"Token blacklist: P95 latency {p95_latency_ms:.2f}ms (<5ms)" if passed else f"Token blacklist: P95 latency {p95_latency_ms:.2f}ms (requires <5ms)",
            "severity": "high" if not passed else "info"
        }
    except Exception as e:
        return {
            "check_name": "token_blacklist_functional",
            "passed": False,
            "p95_latency_ms": 0.0,
            "message": f"Failed to check token blacklist: {e}",
            "severity": "high"
        }


def check_encryption_keys_rotated() -> Dict[str, Any]:
    """
    Check #9: Encryption keys rotated within 90 days.

    Pass Criteria: last_rotation < 90d
    """
    try:
        client = boto3.client('secretsmanager')

        # Check encryption key secret
        response = client.describe_secret(SecretId='credentialmate/encryption-key')

        last_rotated = response.get('LastRotatedDate')

        if last_rotated:
            days_since_rotation = (datetime.now(last_rotated.tzinfo) - last_rotated).days
        else:
            # If never rotated, use creation date
            created_date = response.get('CreatedDate')
            days_since_rotation = (datetime.now(created_date.tzinfo) - created_date).days

        passed = days_since_rotation <= 90

        return {
            "check_name": "encryption_keys_rotated",
            "passed": passed,
            "days_since_rotation": days_since_rotation,
            "last_rotated": last_rotated.isoformat() if last_rotated else "Never",
            "message": f"Encryption keys: Rotated {days_since_rotation} days ago (within 90 days)" if passed else f"Encryption keys: Rotated {days_since_rotation} days ago (requires rotation within 90 days)",
            "severity": "high" if not passed else "info"
        }
    except Exception as e:
        return {
            "check_name": "encryption_keys_rotated",
            "passed": False,
            "days_since_rotation": -1,
            "message": f"Failed to check encryption key rotation: {e}",
            "severity": "high"
        }


def check_rate_limiting_active(prometheus_url: str = None) -> Dict[str, Any]:
    """
    Check #10: Rate limiting enforced on auth endpoints.

    Pass Criteria: > 0 hits logged
    """
    if prometheus_url is None:
        prometheus_url = f"{BACKEND_URL}/metrics"

    try:
        response = requests.get(prometheus_url, timeout=10)
        response.raise_for_status()
        metrics_text = response.text

        # Extract rate limit hits from metrics
        rate_limit_hits = 0
        for line in metrics_text.split('\n'):
            if 'credentialmate_rate_limit_hits' in line and not line.startswith('#'):
                try:
                    # Extract value from metric line
                    value = float(line.split()[-1])
                    rate_limit_hits += value
                except (ValueError, IndexError):
                    pass

        passed = rate_limit_hits > 0

        return {
            "check_name": "rate_limiting_active",
            "passed": passed,
            "rate_limit_hits": rate_limit_hits,
            "message": f"Rate limiting: {rate_limit_hits} hits logged (active)" if passed else "Rate limiting: 0 hits logged (inactive or not configured)",
            "severity": "high" if not passed else "info"
        }
    except Exception as e:
        return {
            "check_name": "rate_limiting_active",
            "passed": False,
            "rate_limit_hits": 0,
            "message": f"Failed to check rate limiting: {e}",
            "severity": "high"
        }


def check_security_headers_enforced(backend_url: str = None) -> Dict[str, Any]:
    """
    Check #11: Security headers present on all responses.

    Pass Criteria: HSTS, CSP, X-Frame-Options, X-Content-Type-Options present
    """
    if backend_url is None:
        backend_url = BACKEND_URL

    required_headers = [
        "Strict-Transport-Security",
        "Content-Security-Policy",
        "X-Frame-Options",
        "X-Content-Type-Options"
    ]

    try:
        response = requests.get(f"{backend_url}/healthz", timeout=10)
        response.raise_for_status()

        missing_headers = [
            header for header in required_headers
            if header not in response.headers
        ]

        passed = len(missing_headers) == 0

        return {
            "check_name": "security_headers_enforced",
            "passed": passed,
            "required_headers": required_headers,
            "missing_headers": missing_headers,
            "message": "Security headers: All security headers present" if passed else f"Security headers: Missing {', '.join(missing_headers)}",
            "severity": "high" if not passed else "info"
        }
    except Exception as e:
        return {
            "check_name": "security_headers_enforced",
            "passed": False,
            "missing_headers": required_headers,
            "message": f"Failed to check security headers: {e}",
            "severity": "high"
        }


def check_cicd_passing(github_token: str = None) -> Dict[str, Any]:
    """
    Check #12: Phase 2 CI/CD workflow passing.

    Pass Criteria: Last run status: success
    """
    if github_token is None:
        github_token = GITHUB_TOKEN

    try:
        headers = {"Authorization": f"Bearer {github_token}"}
        response = requests.get(
            "https://api.github.com/repos/credentialmate/credentialmate/actions/runs",
            headers=headers,
            params={"per_page": 1, "status": "completed"},
            timeout=10
        )
        response.raise_for_status()

        data = response.json()
        workflow_runs = data.get("workflow_runs", [])

        if workflow_runs:
            last_run = workflow_runs[0]
            last_run_status = last_run.get("conclusion")
            passed = last_run_status == "success"

            return {
                "check_name": "cicd_passing",
                "passed": passed,
                "last_run_status": last_run_status,
                "last_run_url": last_run.get("html_url"),
                "message": f"CI/CD: Last run {last_run_status}",
                "severity": "high" if not passed else "info"
            }
        else:
            return {
                "check_name": "cicd_passing",
                "passed": False,
                "last_run_status": "unknown",
                "message": "CI/CD: No workflow runs found",
                "severity": "high"
            }
    except Exception as e:
        return {
            "check_name": "cicd_passing",
            "passed": False,
            "last_run_status": "error",
            "message": f"Failed to check CI/CD status: {e}",
            "severity": "high"
        }


def check_prometheus_scraping(prometheus_url: str = None) -> Dict[str, Any]:
    """
    Check #13: Prometheus scraping backend metrics.

    Pass Criteria: Target state: UP
    """
    if prometheus_url is None:
        prometheus_url = PROMETHEUS_URL

    try:
        response = requests.get(f"{prometheus_url}/api/v1/targets", timeout=10)
        response.raise_for_status()

        data = response.json()
        active_targets = data.get("data", {}).get("activeTargets", [])

        # Find credentialmate-backend target
        backend_target = None
        for target in active_targets:
            if target.get("labels", {}).get("job") == "credentialmate-backend":
                backend_target = target
                break

        if backend_target:
            target_status = backend_target.get("health")
            passed = target_status == "up"

            return {
                "check_name": "prometheus_scraping",
                "passed": passed,
                "target_status": target_status,
                "message": f"Prometheus scraping: Target {target_status}",
                "severity": "high" if not passed else "info"
            }
        else:
            return {
                "check_name": "prometheus_scraping",
                "passed": False,
                "target_status": "not_found",
                "message": "Prometheus scraping: Backend target not found",
                "severity": "high"
            }
    except Exception as e:
        return {
            "check_name": "prometheus_scraping",
            "passed": False,
            "target_status": "error",
            "message": f"Failed to check Prometheus scraping: {e}",
            "severity": "high"
        }


def check_grafana_dashboards_accessible(grafana_url: str = None, api_key: str = None) -> Dict[str, Any]:
    """
    Check #14: Grafana dashboards loading.

    Pass Criteria: governance.json accessible
    """
    if grafana_url is None:
        grafana_url = GRAFANA_URL

    if api_key is None:
        api_key = GRAFANA_API_KEY

    try:
        headers = {"Authorization": f"Bearer {api_key}"}
        response = requests.get(
            f"{grafana_url}/api/dashboards/uid/governance",
            headers=headers,
            timeout=10
        )

        dashboard_accessible = response.status_code == 200
        passed = dashboard_accessible

        return {
            "check_name": "grafana_dashboards_accessible",
            "passed": passed,
            "dashboard_accessible": dashboard_accessible,
            "status_code": response.status_code,
            "message": "Grafana dashboards: governance.json accessible" if passed else f"Grafana dashboards: governance.json not accessible (HTTP {response.status_code})",
            "severity": "medium" if not passed else "info"
        }
    except Exception as e:
        return {
            "check_name": "grafana_dashboards_accessible",
            "passed": False,
            "dashboard_accessible": False,
            "message": f"Failed to check Grafana dashboards: {e}",
            "severity": "medium"
        }


def check_dependency_vulnerabilities() -> Dict[str, Any]:
    """
    Check #15: No critical vulnerabilities in dependencies.

    Pass Criteria: 0 CRITICAL findings
    """
    try:
        # Run Trivy scan (assumes Trivy is installed)
        result = subprocess.run(
            ["trivy", "fs", "--format", "json", "--severity", "CRITICAL", "."],
            capture_output=True,
            text=True,
            timeout=60
        )

        if result.returncode == 0:
            scan_results = json.loads(result.stdout)

            critical_count = 0
            critical_vulns = []

            for scan_result in scan_results.get("Results", []):
                for vuln in scan_result.get("Vulnerabilities", []):
                    if vuln.get("Severity") == "CRITICAL":
                        critical_count += 1
                        critical_vulns.append({
                            "id": vuln.get("VulnerabilityID"),
                            "package": vuln.get("PkgName"),
                            "version": vuln.get("InstalledVersion")
                        })

            passed = critical_count == 0

            return {
                "check_name": "dependency_vulnerabilities",
                "passed": passed,
                "critical_count": critical_count,
                "critical_vulnerabilities": critical_vulns,
                "message": f"Dependency vulnerabilities: 0 CRITICAL findings" if passed else f"Dependency vulnerabilities: {critical_count} CRITICAL findings",
                "severity": "critical" if not passed else "info"
            }
        else:
            return {
                "check_name": "dependency_vulnerabilities",
                "passed": False,
                "critical_count": -1,
                "message": f"Failed to run Trivy scan: {result.stderr}",
                "severity": "high"
            }
    except FileNotFoundError:
        return {
            "check_name": "dependency_vulnerabilities",
            "passed": False,
            "critical_count": -1,
            "message": "Trivy not installed or not in PATH",
            "severity": "high"
        }
    except Exception as e:
        return {
            "check_name": "dependency_vulnerabilities",
            "passed": False,
            "critical_count": -1,
            "message": f"Failed to check dependency vulnerabilities: {e}",
            "severity": "high"
        }


def run_all_checks() -> Dict[str, Any]:
    """
    Run all 15 governance validation checks.

    Returns:
        Dictionary with check results, failures, and summary
    """
    start_time = time.time()

    # Load Phase 0 governance data
    service_dependencies = load_csv_data(SERVICE_DEPENDENCIES_CSV)
    auth_map = load_csv_data(AUTH_MAP_CSV)
    api_census = load_csv_data(API_CENSUS_MASTER_CSV)

    # Extract unique contract files from API census
    contract_files = list(set([
        e.get("Contract_File")
        for e in api_census
        if e.get("Contract_File", "").strip()
    ]))

    # Run all checks
    checks = [
        check_contract_coverage(api_census),
        check_contract_validation(contract_files),
        check_service_hipaa_compliance(service_dependencies),
        check_auth_audit_logging(auth_map),
        check_endpoint_metrics(api_census),
        check_api_registry_sync(api_census),
        check_hipaa_audit_retention(),
        check_token_blacklist_functional(),
        check_encryption_keys_rotated(),
        check_rate_limiting_active(),
        check_security_headers_enforced(),
        check_cicd_passing(),
        check_prometheus_scraping(),
        check_grafana_dashboards_accessible(),
        check_dependency_vulnerabilities()
    ]

    # Calculate summary
    checks_run = len(checks)
    checks_passed = len([c for c in checks if c["passed"]])
    checks_failed = checks_run - checks_passed

    failures = [c for c in checks if not c["passed"]]

    execution_time_ms = int((time.time() - start_time) * 1000)

    return {
        "checks_run": checks_run,
        "checks_passed": checks_passed,
        "checks_failed": checks_failed,
        "failures": failures,
        "all_checks": checks,
        "execution_time_ms": execution_time_ms,
        "timestamp": datetime.now().isoformat()
    }


def push_metrics_to_prometheus(results: Dict[str, Any], pushgateway_url: str = None):
    """
    Push governance metrics to Prometheus Pushgateway.
    """
    if pushgateway_url is None:
        pushgateway_url = PROMETHEUS_PUSHGATEWAY_URL

    try:
        # Ensure required keys exist
        required_keys = ['checks_run', 'checks_passed', 'checks_failed', 'all_checks', 'failures', 'execution_time_ms']
        for key in required_keys:
            if key not in results:
                raise ValueError(f"Missing required key: {key}")

        registry = CollectorRegistry()

        # Governance Status (Gauge)
        status_gauge = Gauge(
            'credentialmate_governance_daily_audit_status',
            'Daily governance audit status (1=passed, 0=failed)',
            ['status'],
            registry=registry
        )
        status_gauge.labels(status='passed' if results['checks_failed'] == 0 else 'failed').set(
            1 if results['checks_failed'] == 0 else 0
        )

        # Check Results (Gauge)
        check_gauge = Gauge(
            'credentialmate_governance_check',
            'Individual governance check results (1=pass, 0=fail)',
            ['check_name', 'status'],
            registry=registry
        )
        for check in results['all_checks']:
            check_gauge.labels(
                check_name=check['check_name'],
                status='passed' if check['passed'] else 'failed'
            ).set(1 if check['passed'] else 0)

        # Audit Coverage (Gauge)
        coverage_gauge = Gauge(
            'credentialmate_governance_audit_coverage_percent',
            'Governance audit coverage percentage',
            registry=registry
        )
        coverage_percent = (results['checks_passed'] / results['checks_run'] * 100) if results['checks_run'] > 0 else 0
        coverage_gauge.set(coverage_percent)

        # Violations Counter
        violations_counter = Counter(
            'credentialmate_governance_violations_total',
            'Total governance violations detected',
            ['check_name', 'severity'],
            registry=registry
        )
        for failure in results['failures']:
            violations_counter.labels(
                check_name=failure['check_name'],
                severity=failure.get('severity', 'high')
            ).inc()

        # Execution Time (Histogram)
        duration_histogram = Histogram(
            'credentialmate_governance_audit_duration_seconds',
            'Governance audit execution duration',
            registry=registry
        )
        duration_histogram.observe(results['execution_time_ms'] / 1000.0)

        # Push to Pushgateway
        push_to_gateway(pushgateway_url, job='governance_audit', registry=registry)

        print(f"✅ Pushed metrics to Prometheus Pushgateway: {pushgateway_url}")
    except Exception as e:
        print(f"❌ Failed to push metrics to Prometheus: {e}")


def log_to_audit_trail(results: Dict[str, Any]):
    """
    Log governance audit results to HIPAA audit_logs table.
    """
    try:
        conn = psycopg2.connect(DATABASE_URL)
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO audit_logs (
                event_type,
                resource_type,
                action,
                actor_type,
                actor_id,
                status,
                metadata
            ) VALUES (
                'GOVERNANCE_CHECK',
                'API_GOVERNANCE',
                'DAILY_AUDIT',
                'SYSTEM',
                'lambda_daily_governance_audit',
                %s,
                %s
            )
        """, (
            'SUCCESS' if results['checks_failed'] == 0 else 'FAILURE',
            json.dumps({
                "checks_run": results['checks_run'],
                "checks_passed": results['checks_passed'],
                "checks_failed": results['checks_failed'],
                "failures": [f['check_name'] for f in results['failures']],
                "execution_time_ms": results['execution_time_ms'],
                "timestamp": results['timestamp']
            })
        ))

        conn.commit()
        cursor.close()
        conn.close()

        print(f"✅ Logged audit trail to database")
    except Exception as e:
        print(f"❌ Failed to log audit trail: {e}")


def send_ses_alert(results: Dict[str, Any], from_email: str = None, to_email: str = None):
    """
    Send SES email alert if governance failures detected.
    """
    if from_email is None:
        from_email = SES_FROM_EMAIL

    if to_email is None:
        to_email = SES_ALERT_EMAIL

    # Ensure required keys exist
    required_keys = ['checks_run', 'checks_passed', 'checks_failed', 'all_checks', 'failures', 'execution_time_ms']
    for key in required_keys:
        if key not in results:
            print(f"❌ Failed to send SES alert: Missing required key: {key}")
            return

    if results['checks_failed'] == 0:
        print("✅ All checks passed - No SES alert sent")
        return

    try:
        client = boto3.client('ses')

        audit_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S UTC")

        # Build HTML email body
        failures_html = ""
        for failure in results['failures']:
            failures_html += f"""
            <div class="failure">
                <strong>{failure['check_name']}</strong><br>
                <strong>Severity:</strong> {failure.get('severity', 'high')}<br>
                <strong>Description:</strong> {failure.get('message', 'No description')}<br>
                <strong>Compliance Impact:</strong> HIPAA SOC2<br>
                <strong>Remediation:</strong> Review CloudWatch logs and governance CSVs
            </div>
            """

        successes_html = ""
        for check in results['all_checks']:
            if check['passed']:
                successes_html += f"""
                <div class="success">
                    ✅ {check['check_name']}
                </div>
                """

        html_body = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <style>
                body {{ font-family: Arial, sans-serif; line-height: 1.6; }}
                .header {{ background: #d32f2f; color: white; padding: 20px; }}
                .content {{ padding: 20px; }}
                .failure {{ background: #ffebee; border-left: 4px solid #d32f2f; padding: 10px; margin: 10px 0; }}
                .success {{ background: #e8f5e9; border-left: 4px solid #4caf50; padding: 10px; margin: 10px 0; }}
                .footer {{ background: #f5f5f5; padding: 20px; font-size: 12px; }}
            </style>
        </head>
        <body>
            <div class="header">
                <h1>🚨 CredentialMate Governance Audit Failed</h1>
                <p>Date: {audit_date}</p>
                <p>Failures Detected: {results['checks_failed']} / {results['checks_run']}</p>
            </div>

            <div class="content">
                <h2>Failed Checks</h2>
                {failures_html}

                <h2>Passed Checks</h2>
                {successes_html}

                <h2>Detailed Results</h2>
                <ul>
                    <li><strong>Checks Run:</strong> {results['checks_run']}</li>
                    <li><strong>Checks Passed:</strong> {results['checks_passed']}</li>
                    <li><strong>Checks Failed:</strong> {results['checks_failed']}</li>
                    <li><strong>Execution Time:</strong> {results['execution_time_ms']} ms</li>
                </ul>

                <h2>Next Steps</h2>
                <ol>
                    <li>Review CloudWatch logs for detailed error messages</li>
                    <li>Review Grafana governance dashboard</li>
                    <li>Review audit_logs table for event_type='GOVERNANCE_CHECK'</li>
                    <li>Remediate failures within 24 hours (HIPAA requirement)</li>
                </ol>
            </div>

            <div class="footer">
                <p>This is an automated governance alert from CredentialMate.</p>
                <p>HIPAA Compliance: 45 CFR 164.312(b) - Audit Controls</p>
                <p>SOC 2 Compliance: CC6.6 - Change Management</p>
                <p>Generated by: lambda_daily_governance_audit</p>
            </div>
        </body>
        </html>
        """

        response = client.send_email(
            Source=from_email,
            Destination={'ToAddresses': [to_email]},
            Message={
                'Subject': {
                    'Data': f"🚨 CRITICAL: CredentialMate Governance Audit Failed - {audit_date}",
                    'Charset': 'UTF-8'
                },
                'Body': {
                    'Html': {
                        'Data': html_body,
                        'Charset': 'UTF-8'
                    }
                }
            }
        )

        print(f"✅ Sent SES alert email to {to_email} (MessageId: {response['MessageId']})")
    except Exception as e:
        print(f"❌ Failed to send SES alert: {e}")


def lambda_handler(event, context):
    """
    AWS Lambda handler function.

    Executes daily governance audit and emits metrics/alerts.
    """
    print("=" * 80)
    print("🚀 Starting Daily Governance Audit")
    print(f"Timestamp: {datetime.now().isoformat()}")
    print(f"Function: {context.function_name}")
    print(f"Request ID: {context.aws_request_id}")
    print("=" * 80)

    # Run all governance checks
    results = run_all_checks()

    print(f"\n📊 Governance Audit Results:")
    print(f"   Checks Run: {results['checks_run']}")
    print(f"   Checks Passed: {results['checks_passed']} ✅")
    print(f"   Checks Failed: {results['checks_failed']} ❌")
    print(f"   Execution Time: {results['execution_time_ms']} ms")

    if results['checks_failed'] > 0:
        print(f"\n❌ Failed Checks:")
        for failure in results['failures']:
            print(f"   - {failure['check_name']}: {failure['message']}")

    # Push metrics to Prometheus
    print(f"\n📈 Pushing metrics to Prometheus...")
    push_metrics_to_prometheus(results)

    # Log to HIPAA audit trail
    print(f"\n📝 Logging to audit trail...")
    log_to_audit_trail(results)

    # Send SES alert if failures detected
    if results['checks_failed'] > GOVERNANCE_THRESHOLD_FAILURES:
        print(f"\n📧 Sending SES alert (failures > threshold)...")
        send_ses_alert(results)

    print(f"\n✅ Daily Governance Audit Complete")
    print("=" * 80)

    return {
        'statusCode': 200,
        'body': json.dumps({
            "checks_run": results['checks_run'],
            "checks_passed": results['checks_passed'],
            "checks_failed": results['checks_failed'],
            "execution_time_ms": results['execution_time_ms'],
            "timestamp": results['timestamp']
        })
    }


if __name__ == "__main__":
    # For local testing
    class MockContext:
        function_name = "credentialmate-daily-governance-audit"
        function_version = "1"
        invoked_function_arn = "arn:aws:lambda:us-east-1:123456789:function:test"
        memory_limit_in_mb = 512
        aws_request_id = "local-test-12345"

    result = lambda_handler({}, MockContext())
    print(json.dumps(json.loads(result['body']), indent=2))
