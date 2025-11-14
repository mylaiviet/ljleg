# Phase 4 - GovernanceGuardian: Implementation Plan

**Session ID**: 20251112-130256
**Agent**: Claude Code (Orchestration)
**Phase**: 4 - GovernanceGuardian (Continuous Governance & AI Enforcement)
**Status**: 📋 **PLANNING** → Ready for Implementation
**Date**: November 12, 2025

---

## Executive Summary

Phase 4 implements **continuous governance validation** and **AI-aware enforcement** to ensure:
1. ✅ Daily automated compliance validation (AWS Lambda + Prometheus)
2. ✅ AI agent enforcement (pre-commit hooks for Cursor/Claude/Copilot)
3. ✅ Automated compliance reporting (HIPAA audit log + SES email alerts)

**Dependencies**: Phase 0 ✅, Phase 1 ✅, Phase 2 ✅, Phase 3 ✅ (ALL COMPLETE)

**Estimated Effort**: 4-6 hours
- Daily Audit Script: 2 hours
- AI Enforcement: 1 hour
- Compliance Reporting: 1 hour
- Testing & Documentation: 1-2 hours

---

## Phase 4 Objectives (from api_governance_phase_prompts.md)

### Primary Goal
Ensure continuous compliance validation and AI-aware enforcement for API governance.

### Compliance Requirements
- **HIPAA 45 CFR 164.312(b)** - Audit controls and periodic validation
- **SOC 2 CC6.6** - Change management controls with automated validation

### Deliverables (3 Core Components)
1. **Daily Audit Script** - Lambda function for daily governance validation
2. **AI Enforcement** - Pre-commit hooks for AI agents (Cursor, Claude, Copilot)
3. **Compliance Reporting** - HIPAA audit log + AWS SES email alerts

---

## Component 1: Daily Audit Script (AWS Lambda)

### Overview
Create a daily Lambda function that validates all API governance compliance and emits metrics/alerts.

### Implementation Steps

#### 1.1 Create Lambda Function Script
**File**: `scripts/lambda_daily_governance_audit.py`

**Functionality**:
```python
def lambda_handler(event, context):
    """
    Daily governance audit executed via AWS Lambda.

    Validates:
    - All APIs have OpenAPI contracts
    - All contracts pass schema validation
    - All service dependencies are HIPAA-compliant
    - All auth mechanisms have audit logging
    - All endpoints have Prometheus metrics
    - Contract drift detection (backend routes vs contracts)

    Outputs:
    - Prometheus metrics (governance_status, audit_coverage)
    - Audit log entries (GOVERNANCE_CHECK event)
    - SES email alert (if violations found)
    - CloudWatch logs (detailed validation results)
    """
    # 1. Load Phase 0 CSVs (SERVICE_DEPENDENCIES, AUTH_MAP, API_CENSUS_MASTER)
    # 2. Load Phase 1 contracts (4 OpenAPI YAML files)
    # 3. Load Phase 2 CI/CD results (last GitHub Actions run)
    # 4. Load Phase 3 Prometheus metrics (current governance_status)

    # 5. Run validation checks (15 checks total)
    results = run_governance_checks()

    # 6. Emit Prometheus metrics via Pushgateway
    push_metrics_to_prometheus(results)

    # 7. Log to HIPAA audit_logs table (RDS PostgreSQL)
    log_to_audit_trail(results)

    # 8. Send SES email alert if failures detected
    if results['failures'] > 0:
        send_ses_alert(results)

    # 9. Return Lambda response
    return {
        'statusCode': 200,
        'body': json.dumps(results)
    }
```

**Validation Checks (15 total)**:
| # | Check Name | Description | Data Source | Pass Criteria |
|---|-----------|-------------|-------------|---------------|
| 1 | contract_coverage | All backend routes have OpenAPI contracts | API_CENSUS_MASTER.csv | 100% coverage |
| 2 | contract_validation | All contracts pass OpenAPI schema validation | Phase 1 contracts/*.yaml | 0 validation errors |
| 3 | service_hipaa_compliance | All external services are HIPAA-compliant | SERVICE_DEPENDENCIES.csv | 100% BAA-signed |
| 4 | auth_audit_logging | All auth mechanisms have audit logging | AUTH_MAP.csv | 15/15 with audit trail |
| 5 | endpoint_metrics | All endpoints have Prometheus metrics | Prometheus /metrics endpoint | All endpoints tracked |
| 6 | api_registry_sync | API_REGISTRY.csv matches deployed endpoints | Backend /openapi.json | 0 drift detected |
| 7 | hipaa_audit_retention | Audit logs have 6-year retention | PostgreSQL audit_logs table | retention_days >= 2190 |
| 8 | token_blacklist_functional | Token blacklist lookup < 5ms | PostgreSQL token_blacklist table | P95 latency < 5ms |
| 9 | encryption_keys_rotated | Encryption keys rotated within 90 days | AWS Secrets Manager metadata | last_rotation < 90d |
| 10 | rate_limiting_active | Rate limiting enforced on auth endpoints | Prometheus rate_limit_hits metric | > 0 hits logged |
| 11 | security_headers_enforced | Security headers present on all responses | Backend /healthz response | HSTS, CSP, X-Frame-Options present |
| 12 | ci_cd_passing | Phase 2 CI/CD workflow passing | GitHub Actions API | Last run status: success |
| 13 | prometheus_scraping | Prometheus scraping backend metrics | Prometheus targets endpoint | Target state: UP |
| 14 | grafana_dashboards_accessible | Grafana dashboards loading | Grafana API | governance.json accessible |
| 15 | dependency_vulnerabilities | No critical vulnerabilities in dependencies | Trivy scan results | 0 CRITICAL findings |

---

#### 1.2 Lambda Deployment Configuration
**File**: `infrastructure/lambda_governance_audit_config.yaml`

```yaml
FunctionName: credentialmate-daily-governance-audit
Runtime: python3.11
Handler: lambda_daily_governance_audit.lambda_handler
Timeout: 300  # 5 minutes
MemorySize: 512  # MB
Role: arn:aws:iam::ACCOUNT_ID:role/LambdaGovernanceAuditRole

Environment:
  Variables:
    DATABASE_URL: !Ref SecretDatabaseURL
    PROMETHEUS_PUSHGATEWAY_URL: http://prometheus-pushgateway:9091
    SES_FROM_EMAIL: governance@credentialmate.com
    SES_ALERT_EMAIL: compliance-team@credentialmate.com
    GOVERNANCE_THRESHOLD_FAILURES: 0  # Alert on ANY failure

VpcConfig:
  SecurityGroupIds:
    - !Ref GovernanceAuditSecurityGroup
  SubnetIds:
    - !Ref PrivateSubnetA
    - !Ref PrivateSubnetB

Events:
  DailySchedule:
    Type: Schedule
    Properties:
      Schedule: cron(0 6 * * ? *)  # 6 AM UTC daily
      Description: Daily governance audit at 6 AM UTC
      Enabled: true

Layers:
  - arn:aws:lambda:us-east-1:ACCOUNT_ID:layer:python-requests:1
  - arn:aws:lambda:us-east-1:ACCOUNT_ID:layer:psycopg2:1
  - arn:aws:lambda:us-east-1:ACCOUNT_ID:layer:pyyaml:1
```

**IAM Role Permissions**:
```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "secretsmanager:GetSecretValue"
      ],
      "Resource": "arn:aws:secretsmanager:us-east-1:ACCOUNT_ID:secret:credentialmate/*"
    },
    {
      "Effect": "Allow",
      "Action": [
        "ses:SendEmail",
        "ses:SendRawEmail"
      ],
      "Resource": "*"
    },
    {
      "Effect": "Allow",
      "Action": [
        "logs:CreateLogGroup",
        "logs:CreateLogStream",
        "logs:PutLogEvents"
      ],
      "Resource": "arn:aws:logs:us-east-1:ACCOUNT_ID:log-group:/aws/lambda/credentialmate-daily-governance-audit:*"
    },
    {
      "Effect": "Allow",
      "Action": [
        "ec2:CreateNetworkInterface",
        "ec2:DescribeNetworkInterfaces",
        "ec2:DeleteNetworkInterface"
      ],
      "Resource": "*"
    }
  ]
}
```

---

#### 1.3 Prometheus Metrics Emitted
**Metrics Pushed to Pushgateway**:

```prometheus
# Governance Status (Gauge)
credentialmate_governance_daily_audit_status{status="passed|failed"}

# Check Results (Gauge - 1=pass, 0=fail)
credentialmate_governance_check{check_name="contract_coverage|contract_validation|...", status="passed|failed"}

# Audit Coverage (Gauge - Percentage 0-100)
credentialmate_governance_audit_coverage_percent

# Violations Detected (Counter)
credentialmate_governance_violations_total{check_name, severity="critical|high|medium|low"}

# Lambda Execution Metrics (Histogram)
credentialmate_governance_audit_duration_seconds
credentialmate_governance_audit_checks_total
```

**Alerting Rules** (append to `prometheus/rules.yml`):
```yaml
groups:
  - name: credentialmate_governance_daily
    interval: 1h
    rules:
      - alert: DailyGovernanceAuditFailed
        expr: credentialmate_governance_daily_audit_status{status="failed"} == 1
        for: 15m
        labels:
          severity: critical
          compliance: HIPAA SOC2
        annotations:
          summary: "Daily governance audit failed"
          description: "{{ $value }} governance checks failed. Review CloudWatch logs."

      - alert: GovernanceCheckFailed
        expr: credentialmate_governance_check{status="failed"} == 1
        for: 15m
        labels:
          severity: high
          compliance: HIPAA SOC2
        annotations:
          summary: "Governance check {{ $labels.check_name }} failed"
          description: "Check {{ $labels.check_name }} is failing. Review audit logs."

      - alert: AuditCoverageBelowThreshold
        expr: credentialmate_governance_audit_coverage_percent < 95
        for: 30m
        labels:
          severity: high
          compliance: HIPAA
        annotations:
          summary: "Audit coverage below 95%"
          description: "Current coverage: {{ $value }}%. HIPAA requires comprehensive audit logging."

      - alert: CriticalGovernanceViolations
        expr: rate(credentialmate_governance_violations_total{severity="critical"}[1h]) > 0
        for: 5m
        labels:
          severity: critical
          compliance: HIPAA SOC2
        annotations:
          summary: "Critical governance violations detected"
          description: "{{ $value }} critical violations detected in the last hour."
```

---

#### 1.4 HIPAA Audit Logging
**Database Schema** (already exists from Phase 3):
```sql
-- audit_logs table (existing)
INSERT INTO audit_logs (
    event_type,        -- 'GOVERNANCE_CHECK'
    resource_type,     -- 'API_GOVERNANCE'
    action,            -- 'DAILY_AUDIT'
    actor_type,        -- 'SYSTEM'
    actor_id,          -- 'lambda_daily_governance_audit'
    status,            -- 'SUCCESS' or 'FAILURE'
    metadata           -- JSONB with check results
)
VALUES (
    'GOVERNANCE_CHECK',
    'API_GOVERNANCE',
    'DAILY_AUDIT',
    'SYSTEM',
    'lambda_daily_governance_audit',
    'SUCCESS',
    '{
        "checks_run": 15,
        "checks_passed": 15,
        "checks_failed": 0,
        "contract_coverage": "100%",
        "service_compliance": "100%",
        "audit_retention": "6 years",
        "execution_time_ms": 1234,
        "timestamp": "2025-11-12T06:00:00Z"
    }'
);
```

**Retention Policy**: 6 years (HIPAA requirement)
**Immutability**: PostgreSQL trigger prevents UPDATE/DELETE (Phase 3)

---

#### 1.5 SES Email Alert Template
**Subject**: `🚨 CRITICAL: CredentialMate Governance Audit Failed - {{ date }}`

**Body** (HTML):
```html
<!DOCTYPE html>
<html>
<head>
    <style>
        body { font-family: Arial, sans-serif; line-height: 1.6; }
        .header { background: #d32f2f; color: white; padding: 20px; }
        .content { padding: 20px; }
        .failure { background: #ffebee; border-left: 4px solid #d32f2f; padding: 10px; margin: 10px 0; }
        .success { background: #e8f5e9; border-left: 4px solid #4caf50; padding: 10px; margin: 10px 0; }
        .footer { background: #f5f5f5; padding: 20px; font-size: 12px; }
    </style>
</head>
<body>
    <div class="header">
        <h1>🚨 CredentialMate Governance Audit Failed</h1>
        <p>Date: {{ audit_date }}</p>
        <p>Failures Detected: {{ failures_count }} / {{ total_checks }}</p>
    </div>

    <div class="content">
        <h2>Failed Checks</h2>
        {% for failure in failures %}
        <div class="failure">
            <strong>{{ failure.check_name }}</strong><br>
            <strong>Severity:</strong> {{ failure.severity }}<br>
            <strong>Description:</strong> {{ failure.description }}<br>
            <strong>Compliance Impact:</strong> {{ failure.compliance_impact }}<br>
            <strong>Remediation:</strong> {{ failure.remediation }}
        </div>
        {% endfor %}

        <h2>Passed Checks</h2>
        {% for success in successes %}
        <div class="success">
            ✅ {{ success.check_name }}
        </div>
        {% endfor %}

        <h2>Detailed Results</h2>
        <ul>
            <li><strong>Contract Coverage:</strong> {{ results.contract_coverage }}</li>
            <li><strong>Service Compliance:</strong> {{ results.service_compliance }}</li>
            <li><strong>Audit Coverage:</strong> {{ results.audit_coverage }}</li>
            <li><strong>Execution Time:</strong> {{ results.execution_time_ms }} ms</li>
        </ul>

        <h2>Next Steps</h2>
        <ol>
            <li>Review CloudWatch logs: <a href="{{ cloudwatch_url }}">View Logs</a></li>
            <li>Review Grafana dashboard: <a href="{{ grafana_url }}">View Dashboard</a></li>
            <li>Review audit trail: Query <code>audit_logs</code> table for event_type='GOVERNANCE_CHECK'</li>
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
```

---

## Component 2: AI Enforcement (Pre-Commit Hooks)

### Overview
Ensure AI agents (Cursor, Claude, Copilot) validate API governance before committing code.

### Implementation Steps

#### 2.1 Update Pre-Commit Configuration
**File**: `.pre-commit-config.yaml` (append to existing config)

```yaml
# Existing hooks (from Phase 2)
# - black, ruff, mypy, pytest, eslint, prettier

# NEW: API Governance Hooks (Phase 4)
  - id: api-governance-checklist
    name: API Governance Checklist
    entry: bash scripts/api_governance_checklist.sh
    language: system
    pass_filenames: false
    stages: [commit]
    verbose: true
    description: "Validate API governance compliance before commit"

  - id: api-contract-sync
    name: API Contract Sync Check
    entry: python scripts/check_contract_drift.py
    language: python
    pass_filenames: false
    files: 'backend/app/routers/.*\.py$'
    stages: [commit]
    verbose: true
    description: "Detect drift between backend routes and OpenAPI contracts"

  - id: service-dependency-check
    name: Service Dependency Validation
    entry: python scripts/check_service_dependencies.py
    language: python
    pass_filenames: true
    files: 'backend/app/services/.*\.py$'
    stages: [commit]
    verbose: true
    description: "Validate new service dependencies against SERVICE_DEPENDENCIES.csv"

  - id: auth-mechanism-check
    name: Auth Mechanism Validation
    entry: python scripts/check_auth_changes.py
    language: python
    pass_filenames: true
    files: 'backend/app/(core/security|routers/auth|middleware/auth).*\.py$'
    stages: [commit]
    verbose: true
    description: "Validate auth changes against AUTH_MAP.csv compliance requirements"
```

---

#### 2.2 Create Contract Drift Detection Script
**File**: `scripts/check_contract_drift.py`

```python
#!/usr/bin/env python3
"""
Pre-commit hook: Detect drift between backend routes and OpenAPI contracts.

Usage: python scripts/check_contract_drift.py

Returns:
    0 - No drift detected
    1 - Drift detected (fails pre-commit)
"""

import sys
import yaml
from pathlib import Path
from backend.app.main import app  # FastAPI app

def extract_backend_routes(app):
    """Extract all routes from FastAPI app."""
    routes = []
    for route in app.routes:
        if hasattr(route, 'methods') and hasattr(route, 'path'):
            for method in route.methods:
                if method != 'HEAD':  # Skip HEAD
                    routes.append({
                        'path': route.path,
                        'method': method,
                        'name': route.name or 'unnamed'
                    })
    return routes

def extract_contract_routes(contract_files):
    """Extract all routes from OpenAPI contracts."""
    routes = []
    for contract_file in contract_files:
        with open(contract_file) as f:
            contract = yaml.safe_load(f)

        for path, methods in contract.get('paths', {}).items():
            for method, spec in methods.items():
                if method.upper() in ['GET', 'POST', 'PUT', 'PATCH', 'DELETE']:
                    routes.append({
                        'path': path,
                        'method': method.upper(),
                        'operation_id': spec.get('operationId', 'unnamed')
                    })
    return routes

def detect_drift(backend_routes, contract_routes):
    """Detect drift between backend and contracts."""
    backend_set = {(r['path'], r['method']) for r in backend_routes}
    contract_set = {(r['path'], r['method']) for r in contract_routes}

    # Routes in backend but not in contracts (DRIFT)
    missing_in_contracts = backend_set - contract_set

    # Routes in contracts but not in backend (IMPLEMENTATION GAP)
    missing_in_backend = contract_set - backend_set

    return missing_in_contracts, missing_in_backend

def main():
    """Main pre-commit hook execution."""
    contract_files = [
        'contracts/auth/api_auth-service.yaml',
        'contracts/compliance/api_compliance-service.yaml',
        'contracts/documents/api_document-service.yaml',
        'contracts/licenses/api_license-service.yaml'
    ]

    backend_routes = extract_backend_routes(app)
    contract_routes = extract_contract_routes(contract_files)

    missing_in_contracts, missing_in_backend = detect_drift(backend_routes, contract_routes)

    if missing_in_contracts:
        print("❌ CONTRACT DRIFT DETECTED:")
        print("\nBackend routes NOT in OpenAPI contracts:")
        for path, method in missing_in_contracts:
            print(f"  - {method} {path}")
        print("\n⚠️  Action Required: Update OpenAPI contracts before committing.")
        return 1

    if missing_in_backend:
        print("⚠️  IMPLEMENTATION GAP DETECTED:")
        print("\nContract routes NOT implemented in backend:")
        for path, method in missing_in_backend:
            print(f"  - {method} {path}")
        print("\n⚠️  Warning: Contracts define endpoints not yet implemented.")
        # Allow commit but warn (implementation gap is acceptable during development)

    if not missing_in_contracts and not missing_in_backend:
        print("✅ No contract drift detected. Backend and contracts in sync.")

    return 0

if __name__ == '__main__':
    sys.exit(main())
```

---

#### 2.3 Create Service Dependency Validator
**File**: `scripts/check_service_dependencies.py`

```python
#!/usr/bin/env python3
"""
Pre-commit hook: Validate new service dependencies against SERVICE_DEPENDENCIES.csv.

Usage: python scripts/check_service_dependencies.py <modified_files>

Returns:
    0 - No new dependencies or all approved
    1 - New unapproved dependencies detected
"""

import sys
import csv
import re
from pathlib import Path

APPROVED_DEPENDENCIES_CSV = 'governance/SERVICE_DEPENDENCIES.csv'

def load_approved_dependencies():
    """Load approved service dependencies from CSV."""
    approved = set()
    with open(APPROVED_DEPENDENCIES_CSV) as f:
        reader = csv.DictReader(f)
        for row in reader:
            approved.add(row['Service_Name'])
    return approved

def extract_dependencies_from_code(file_paths):
    """Extract service dependencies from Python files."""
    dependencies = set()
    patterns = {
        r'import boto3': 'AWS SDK (boto3)',
        r'from boto3': 'AWS SDK (boto3)',
        r's3_client = boto3\.client': 'AWS S3',
        r'bedrock_client = boto3\.client': 'AWS Bedrock',
        r'ses_client = boto3\.client': 'AWS SES',
        r'secretsmanager\.get_secret': 'AWS Secrets Manager',
        r'sqs_client = boto3\.client': 'AWS SQS',
        r'import stripe': 'Stripe',
        r'import requests': 'requests (HTTP Client)',
        r'from cryptography': 'Cryptography (Fernet)',
        r'import psycopg2': 'psycopg2 (PostgreSQL)',
    }

    for file_path in file_paths:
        if file_path.endswith('.py'):
            with open(file_path) as f:
                content = f.read()
                for pattern, service_name in patterns.items():
                    if re.search(pattern, content):
                        dependencies.add(service_name)

    return dependencies

def main():
    """Main pre-commit hook execution."""
    if len(sys.argv) < 2:
        # No files provided, skip check
        return 0

    modified_files = sys.argv[1:]
    approved_deps = load_approved_dependencies()
    found_deps = extract_dependencies_from_code(modified_files)

    # Check for new unapproved dependencies
    new_deps = found_deps - approved_deps

    if new_deps:
        print("❌ NEW UNAPPROVED SERVICE DEPENDENCIES DETECTED:")
        for dep in new_deps:
            print(f"  - {dep}")
        print("\n⚠️  Action Required:")
        print("1. Add dependency to governance/SERVICE_DEPENDENCIES.csv")
        print("2. Verify HIPAA compliance (BAA required for AWS services)")
        print("3. Document error handling, fallback, and configuration")
        return 1

    if found_deps:
        print(f"✅ All service dependencies approved ({len(found_deps)} found)")

    return 0

if __name__ == '__main__':
    sys.exit(main())
```

---

#### 2.4 Create Auth Mechanism Validator
**File**: `scripts/check_auth_changes.py`

```python
#!/usr/bin/env python3
"""
Pre-commit hook: Validate auth changes against AUTH_MAP.csv compliance requirements.

Usage: python scripts/check_auth_changes.py <modified_files>

Returns:
    0 - Auth changes comply with HIPAA requirements
    1 - Auth changes violate HIPAA requirements
"""

import sys
import re
from pathlib import Path

HIPAA_REQUIREMENTS = {
    'token_expiry': {
        'pattern': r'ACCESS_TOKEN_EXPIRE_MINUTES\s*=\s*(\d+)',
        'max_value': 30,
        'message': 'HIPAA-005: Access token expiry must be ≤ 30 minutes'
    },
    'httponly_cookies': {
        'pattern': r'set_cookie\([^)]*httpOnly\s*=\s*(True|False)',
        'required_value': 'True',
        'message': 'HIPAA-008: httpOnly must be True for XSS protection'
    },
    'secure_cookies': {
        'pattern': r'set_cookie\([^)]*secure\s*=\s*(True|False)',
        'required_value': 'True',
        'message': 'HIPAA-008: secure must be True for HTTPS-only cookies'
    },
    'password_hashing': {
        'pattern': r'bcrypt\.hashpw|passlib\.hash\.bcrypt',
        'required': True,
        'message': 'HIPAA-007: Passwords must be hashed with bcrypt'
    },
}

def validate_auth_changes(file_paths):
    """Validate auth changes against HIPAA requirements."""
    violations = []

    for file_path in file_paths:
        if not file_path.endswith('.py'):
            continue

        with open(file_path) as f:
            content = f.read()

        # Check token expiry
        expiry_match = re.search(HIPAA_REQUIREMENTS['token_expiry']['pattern'], content)
        if expiry_match:
            expiry_minutes = int(expiry_match.group(1))
            if expiry_minutes > HIPAA_REQUIREMENTS['token_expiry']['max_value']:
                violations.append({
                    'file': file_path,
                    'requirement': 'token_expiry',
                    'message': HIPAA_REQUIREMENTS['token_expiry']['message'],
                    'current_value': expiry_minutes,
                    'max_value': HIPAA_REQUIREMENTS['token_expiry']['max_value']
                })

        # Check httpOnly cookies
        httponly_match = re.search(HIPAA_REQUIREMENTS['httponly_cookies']['pattern'], content)
        if httponly_match and httponly_match.group(1) != HIPAA_REQUIREMENTS['httponly_cookies']['required_value']:
            violations.append({
                'file': file_path,
                'requirement': 'httponly_cookies',
                'message': HIPAA_REQUIREMENTS['httponly_cookies']['message']
            })

        # Check secure cookies
        secure_match = re.search(HIPAA_REQUIREMENTS['secure_cookies']['pattern'], content)
        if secure_match and secure_match.group(1) != HIPAA_REQUIREMENTS['secure_cookies']['required_value']:
            violations.append({
                'file': file_path,
                'requirement': 'secure_cookies',
                'message': HIPAA_REQUIREMENTS['secure_cookies']['message']
            })

        # Check password hashing (if password handling code present)
        if 'password' in content.lower() and not re.search(HIPAA_REQUIREMENTS['password_hashing']['pattern'], content):
            violations.append({
                'file': file_path,
                'requirement': 'password_hashing',
                'message': HIPAA_REQUIREMENTS['password_hashing']['message']
            })

    return violations

def main():
    """Main pre-commit hook execution."""
    if len(sys.argv) < 2:
        return 0

    modified_files = sys.argv[1:]
    violations = validate_auth_changes(modified_files)

    if violations:
        print("❌ HIPAA AUTH COMPLIANCE VIOLATIONS DETECTED:")
        for v in violations:
            print(f"\nFile: {v['file']}")
            print(f"Requirement: {v['requirement']}")
            print(f"Message: {v['message']}")
            if 'current_value' in v:
                print(f"Current: {v['current_value']}, Max: {v['max_value']}")
        print("\n⚠️  Action Required: Fix auth compliance violations before committing.")
        print("Refer to governance/AUTH_MAP.csv for HIPAA requirements.")
        return 1

    print("✅ All auth changes comply with HIPAA requirements")
    return 0

if __name__ == '__main__':
    sys.exit(main())
```

---

#### 2.5 AI Agent Integration Instructions
**File**: `.claude/AI_GOVERNANCE_INSTRUCTIONS.md`

```markdown
# AI Agent Governance Instructions

## For Claude Code / Cursor / GitHub Copilot

When working on CredentialMate codebase, **always** follow these governance rules:

### Before Committing Code

1. **Run API Governance Checklist**:
   ```bash
   bash scripts/api_governance_checklist.sh
   ```
   Must pass all 5 checks before committing.

2. **Check Contract Drift** (if modifying backend/app/routers/):
   ```bash
   python scripts/check_contract_drift.py
   ```
   If drift detected, update OpenAPI contracts in `contracts/` directory.

3. **Validate Service Dependencies** (if adding new imports):
   ```bash
   python scripts/check_service_dependencies.py backend/app/services/*.py
   ```
   If new dependency, add to `governance/SERVICE_DEPENDENCIES.csv`.

4. **Validate Auth Changes** (if modifying auth code):
   ```bash
   python scripts/check_auth_changes.py backend/app/core/security.py
   ```
   Must comply with HIPAA requirements (see `governance/AUTH_MAP.csv`).

### Pre-Commit Hooks

All hooks run automatically via `.pre-commit-config.yaml`:
- ✅ Black (code formatting)
- ✅ Ruff (linting)
- ✅ MyPy (type checking)
- ✅ Pytest (unit tests)
- ✅ **API Governance Checklist** (Phase 4)
- ✅ **Contract Drift Detection** (Phase 4)
- ✅ **Service Dependency Validation** (Phase 4)
- ✅ **Auth Mechanism Validation** (Phase 4)

### HIPAA Compliance Reminders

- **Token Expiry**: Access tokens ≤ 30 minutes (HIPAA-005)
- **httpOnly Cookies**: Always True (HIPAA-008)
- **Secure Cookies**: Always True (HIPAA-008)
- **Password Hashing**: Always use bcrypt (HIPAA-007)
- **Audit Logging**: All PHI access logged (HIPAA-001)
- **Encryption**: NPI/SSN encrypted at rest (HIPAA-007)

### Contract-First Development

When adding new API endpoints:

1. **Create OpenAPI contract first** in `contracts/{service}/`
2. **Update API_REGISTRY.csv** via `python scripts/api_update_registry.py`
3. **Implement backend endpoint** in `backend/app/routers/`
4. **Write TDD tests** in `tests/`
5. **Verify no drift** via pre-commit hook

### Governance CSVs

Reference these before making changes:

- **SERVICE_DEPENDENCIES.csv**: All external services (AWS, libraries)
- **AUTH_MAP.csv**: All auth mechanisms (JWT, cookies, rate limiting)
- **API_CENSUS_MASTER.csv**: All API endpoints (backend, frontend, external)

### Questions?

- Check `PHASE_0_HYBRID_COMPLETION_REPORT.md` for governance architecture
- Check `PHASE_4_IMPLEMENTATION_PLAN.md` for enforcement details
- Check `api_governance_phase_prompts.md` for original requirements
```

---

## Component 3: Compliance Reporting

### Overview
Automated compliance reporting with HIPAA audit logging and SES email notifications.

### Implementation Steps

#### 3.1 Compliance Report Generator
**File**: `scripts/generate_compliance_report.py`

```python
#!/usr/bin/env python3
"""
Generate weekly compliance report for HIPAA and SOC 2.

Aggregates:
- Phase 0 CSVs (SERVICE_DEPENDENCIES, AUTH_MAP, API_CENSUS_MASTER)
- Phase 1 contract validation results
- Phase 2 CI/CD test results
- Phase 3 Prometheus metrics
- Phase 4 daily audit results

Outputs:
- PDF compliance report
- Email via AWS SES
- Audit log entry
"""

import csv
import json
from datetime import datetime, timedelta
from typing import Dict, List
import boto3
from jinja2 import Template

def load_phase0_csvs() -> Dict[str, List[Dict]]:
    """Load all Phase 0 governance CSVs."""
    csvs = {}
    csv_files = {
        'service_dependencies': 'governance/SERVICE_DEPENDENCIES.csv',
        'auth_map': 'governance/AUTH_MAP.csv',
        'api_census': 'governance/API_CENSUS_MASTER.csv'
    }

    for name, path in csv_files.items():
        with open(path) as f:
            csvs[name] = list(csv.DictReader(f))

    return csvs

def query_audit_logs(start_date: datetime, end_date: datetime) -> List[Dict]:
    """Query audit_logs table for governance events."""
    # PostgreSQL query (pseudo-code)
    query = """
        SELECT
            event_type,
            COUNT(*) as count,
            status
        FROM audit_logs
        WHERE
            event_type IN ('GOVERNANCE_CHECK', 'PHI_ACCESS', 'LOGIN', 'LOGOUT')
            AND created_at BETWEEN %s AND %s
        GROUP BY event_type, status
    """
    # Execute query and return results
    pass

def generate_report(data: Dict) -> str:
    """Generate HTML compliance report."""
    template = Template("""
    <!DOCTYPE html>
    <html>
    <head>
        <title>CredentialMate Compliance Report - {{ report_date }}</title>
        <style>
            body { font-family: Arial, sans-serif; }
            h1 { color: #1976d2; }
            table { border-collapse: collapse; width: 100%; margin: 20px 0; }
            th, td { border: 1px solid #ddd; padding: 8px; text-align: left; }
            th { background-color: #1976d2; color: white; }
            .pass { color: #4caf50; }
            .fail { color: #d32f2f; }
        </style>
    </head>
    <body>
        <h1>CredentialMate Compliance Report</h1>
        <p><strong>Report Date:</strong> {{ report_date }}</p>
        <p><strong>Period:</strong> {{ start_date }} to {{ end_date }}</p>

        <h2>HIPAA 45 CFR 164.312(b) Compliance Summary</h2>
        <table>
            <tr>
                <th>Requirement</th>
                <th>Status</th>
                <th>Evidence</th>
            </tr>
            <tr>
                <td>Audit Controls</td>
                <td class="{{ 'pass' if hipaa.audit_controls else 'fail' }}">
                    {{ 'PASS' if hipaa.audit_controls else 'FAIL' }}
                </td>
                <td>{{ hipaa.audit_evidence }}</td>
            </tr>
            <!-- More HIPAA rows -->
        </table>

        <h2>SOC 2 CC6.6 Compliance Summary</h2>
        <table>
            <tr>
                <th>Control</th>
                <th>Status</th>
                <th>Evidence</th>
            </tr>
            <tr>
                <td>Change Management</td>
                <td class="{{ 'pass' if soc2.change_mgmt else 'fail' }}">
                    {{ 'PASS' if soc2.change_mgmt else 'FAIL' }}
                </td>
                <td>{{ soc2.change_evidence }}</td>
            </tr>
            <!-- More SOC2 rows -->
        </table>

        <h2>Governance Metrics</h2>
        <ul>
            <li>Service Dependencies: {{ metrics.service_deps_total }} ({{ metrics.service_deps_hipaa_compliant }}% HIPAA)</li>
            <li>Auth Mechanisms: {{ metrics.auth_mechanisms_total }} ({{ metrics.auth_mechanisms_compliant }}% compliant)</li>
            <li>API Endpoints: {{ metrics.api_endpoints_total }} ({{ metrics.api_contract_coverage }}% contract coverage)</li>
            <li>Daily Audits: {{ metrics.daily_audits_passed }} / {{ metrics.daily_audits_total }} passed</li>
        </ul>

        <h2>Audit Log Summary</h2>
        <table>
            <tr>
                <th>Event Type</th>
                <th>Count</th>
                <th>Success Rate</th>
            </tr>
            {% for event in audit_summary %}
            <tr>
                <td>{{ event.event_type }}</td>
                <td>{{ event.count }}</td>
                <td>{{ event.success_rate }}%</td>
            </tr>
            {% endfor %}
        </table>

        <footer>
            <p>Generated: {{ generated_at }}</p>
            <p>Report ID: {{ report_id }}</p>
        </footer>
    </body>
    </html>
    """)

    return template.render(**data)

def send_via_ses(html_report: str, recipients: List[str]):
    """Send compliance report via AWS SES."""
    ses = boto3.client('ses', region_name='us-east-1')

    response = ses.send_email(
        Source='governance@credentialmate.com',
        Destination={'ToAddresses': recipients},
        Message={
            'Subject': {'Data': f'CredentialMate Weekly Compliance Report - {datetime.now().strftime("%Y-%m-%d")}'},
            'Body': {'Html': {'Data': html_report}}
        }
    )

    return response

def main():
    """Generate and send weekly compliance report."""
    # 1. Load Phase 0 CSVs
    csvs = load_phase0_csvs()

    # 2. Query audit logs (last 7 days)
    end_date = datetime.now()
    start_date = end_date - timedelta(days=7)
    audit_summary = query_audit_logs(start_date, end_date)

    # 3. Aggregate data
    data = {
        'report_date': datetime.now().strftime('%Y-%m-%d'),
        'start_date': start_date.strftime('%Y-%m-%d'),
        'end_date': end_date.strftime('%Y-%m-%d'),
        'hipaa': { ... },  # HIPAA compliance data
        'soc2': { ... },   # SOC2 compliance data
        'metrics': { ... },  # Governance metrics
        'audit_summary': audit_summary,
        'generated_at': datetime.now().isoformat(),
        'report_id': f'COMP-{datetime.now().strftime("%Y%m%d-%H%M%S")}'
    }

    # 4. Generate HTML report
    html_report = generate_report(data)

    # 5. Send via SES
    recipients = ['compliance-team@credentialmate.com', 'security@credentialmate.com']
    send_via_ses(html_report, recipients)

    # 6. Log to audit_logs
    # INSERT INTO audit_logs (event_type='COMPLIANCE_REPORT', ...)

    print(f"✅ Compliance report generated and sent to {len(recipients)} recipients")

if __name__ == '__main__':
    main()
```

---

## Implementation Timeline

### Week 1: Daily Audit Script
- **Day 1-2**: Create `lambda_daily_governance_audit.py` with 15 validation checks
- **Day 3**: Create Lambda deployment configuration (IAM role, VPC, schedule)
- **Day 4**: Deploy Lambda to AWS and test execution
- **Day 5**: Configure Prometheus metrics + alerting rules

### Week 2: AI Enforcement
- **Day 6-7**: Create contract drift detection script (`check_contract_drift.py`)
- **Day 8**: Create service dependency validator (`check_service_dependencies.py`)
- **Day 9**: Create auth mechanism validator (`check_auth_changes.py`)
- **Day 10**: Update `.pre-commit-config.yaml` and test hooks

### Week 3: Compliance Reporting
- **Day 11-12**: Create compliance report generator (`generate_compliance_report.py`)
- **Day 13**: Configure AWS SES for compliance emails
- **Day 14**: Test end-to-end compliance reporting
- **Day 15**: Documentation and handoff

---

## Success Criteria

Phase 4 is **COMPLETE** when:

1. ✅ Daily audit Lambda runs successfully at 6 AM UTC
2. ✅ All 15 governance checks passing
3. ✅ Prometheus metrics updating daily
4. ✅ SES email alerts working (test with intentional failure)
5. ✅ Pre-commit hooks blocking invalid commits
6. ✅ Contract drift detection preventing out-of-sync routes
7. ✅ Service dependency validation preventing unapproved services
8. ✅ Auth mechanism validation enforcing HIPAA requirements
9. ✅ Weekly compliance reports generating and sending
10. ✅ Audit logs recording all governance events

---

## Testing Plan

### Unit Tests
- `tests/test_lambda_governance_audit.py` (15 check functions)
- `tests/test_contract_drift.py` (drift detection logic)
- `tests/test_service_dependency_validator.py` (CSV validation)
- `tests/test_auth_validator.py` (HIPAA requirement checks)

### Integration Tests
- Lambda execution in AWS (dry-run mode)
- Pre-commit hooks with sample commits
- SES email sending (test recipients)
- Prometheus metrics push (Pushgateway)

### End-to-End Tests
- Intentional contract drift → pre-commit blocks
- Intentional HIPAA violation → pre-commit blocks
- New unapproved dependency → pre-commit blocks
- Daily audit failure → SES alert sent

---

## Rollout Strategy

### Phase 4.1: Lambda Deployment (Non-Blocking)
- Deploy Lambda with `GOVERNANCE_THRESHOLD_FAILURES: 999` (warn-only mode)
- Monitor CloudWatch logs for false positives
- Tune validation checks based on real data
- After 7 days: Set `GOVERNANCE_THRESHOLD_FAILURES: 0` (enforce mode)

### Phase 4.2: Pre-Commit Hooks (Gradual)
- Enable hooks on **opt-in basis** for early adopters
- Collect feedback on false positives
- Tune validation logic
- After 14 days: Mandatory for all developers

### Phase 4.3: Compliance Reporting (Immediate)
- Send first weekly report to compliance team
- Gather feedback on report format/content
- Iterate on report template
- Schedule monthly compliance review meeting

---

## Documentation Deliverables

1. **PHASE_4_IMPLEMENTATION_PLAN.md** (this file)
2. **PHASE_4_COMPLETION_REPORT.md** (after implementation)
3. **PHASE_4_TESTING_RESULTS.md** (test execution results)
4. **.claude/AI_GOVERNANCE_INSTRUCTIONS.md** (AI agent instructions)
5. **RUNBOOK_DAILY_GOVERNANCE_AUDIT.md** (operational runbook)

---

## Next Steps

1. ✅ Review this implementation plan with stakeholders
2. ⏳ Create tracker for Phase 4 implementation (TRK-12134XXX)
3. ⏳ Start Week 1: Implement daily audit script
4. ⏳ Deploy Lambda to AWS development environment
5. ⏳ Test end-to-end governance validation

---

## Conclusion

Phase 4 provides **continuous, automated governance enforcement** that ensures:
- ✅ Daily validation of all API governance compliance
- ✅ AI agents cannot commit non-compliant code
- ✅ Automated compliance evidence generation for auditors
- ✅ Immediate detection and alerting of violations
- ✅ HIPAA 45 CFR 164.312(b) continuous audit controls
- ✅ SOC 2 CC6.6 automated change management

**Estimated ROI**:
- **Manual Governance Time Saved**: ~20 hours/month → $4,000/month
- **Compliance Audit Prep Time Saved**: ~40 hours/audit → $8,000/audit
- **Risk Reduction**: Prevent HIPAA violations ($100k+ fines per incident)

**Status**: Phase 4 is **READY FOR IMPLEMENTATION** 🚀

---

🤖 Generated with [Claude Code](https://claude.com/claude-code)

Co-Authored-By: Claude <noreply@anthropic.com>
