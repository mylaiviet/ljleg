# Phase 4 Week 3: Dashboard Updates & Grafana Integration

**Plan Document**

---

## Overview

Phase 4 Week 3 builds on Phase 4 Week 2 (AI Enforcement with Pre-Commit Hooks) by adding **visual governance monitoring** through Grafana dashboards and **automated alerting** for governance violations.

**Key Objective**: Enable compliance teams to monitor governance health in real-time via Grafana dashboards fed by Prometheus metrics from the Phase 4 Week 1 daily audit Lambda.

---

## Deliverables

### 1. SERVICE_DEPENDENCIES.csv Update
**Status**: In Progress
**Priority**: High

**Current Issue**: 6 service dependencies detected in Week 2 are not documented in governance CSV:
- AWS SDK (boto3)
- SQLAlchemy (SQL ORM)
- bcrypt (Password Hashing)
- cryptography (Fernet)
- numpy (Numerical Computing)
- python-jose (JWT)

**Action**:
1. Add each dependency to `governance/SERVICE_DEPENDENCIES.csv`
2. Populate HIPAA_Compliant column (Yes/No)
3. Add Integration_Notes with error handling and config patterns
4. Run: `python scripts/check_service_dependencies.py` to verify

**Estimated Effort**: 30 minutes

---

### 2. OpenAPI Contract Gap Audit
**Status**: Pending
**Priority**: High

**Current Issue**: 30+ backend routes not documented in OpenAPI contracts
- cme_activities.py: 2 routes missing
- delegation.py: 4 routes missing
- cme_requirements.py: 2 routes missing
- governance.py: 3 routes missing
- compliance.py: 1 route missing
- admin.py: 4 routes missing
- Plus additional routes in other routers

**Action**:
1. Audit each router file for undocumented routes
2. For each route, create OpenAPI contract definition in `contracts/{service}/api_*.yaml`
3. Include: path, method, operationId, parameters, request/response schemas
4. Run: `python scripts/check_contract_drift.py` to verify all routes documented
5. Update: `governance/API_CENSUS_MASTER.csv` with new endpoint metadata

**Estimated Effort**: 2-3 hours (depending on route complexity)

**Acceptance Criteria**:
- All routes documented in OpenAPI contracts
- `python scripts/check_contract_drift.py` returns 0 (no drift)
- All 30+ routes have operation IDs and response schemas

---

### 3. Grafana Dashboard Enhancement
**Status**: Pending
**Priority**: Medium

**Current State**: `grafana/dashboards/governance.json` exists with basic panels:
- API Governance Status (timeseries)
- Governance Check Status (stat)

**New Panels to Add**:

#### 3.1 Phase 0: Service Dependencies Panel
**Metric**: `credentialmate_service_dependency_status{service_name, service_type, hipaa_compliant, current_status}`

**Visualization**: Table with columns:
- Service Name
- Service Type (AWS, Library, Database)
- HIPAA Compliant (Yes/No)
- Current Status (UP/DOWN)
- Last Checked

**Position**: Top-right (12W x 8H)

---

#### 3.2 Phase 0: Auth Mechanisms Panel
**Metric**: `credentialmate_auth_mechanism_status{mechanism, type, hipaa_standard, status}`

**Visualization**: Table with columns:
- Auth Mechanism (JWT, OAuth2, Cookies)
- Type (Token, Session, MFA)
- HIPAA Standard Enforced
- Status (PASSING/FAILING)

**Position**: Middle-left (12W x 6H)

---

#### 3.3 Phase 0: API Contract Coverage Panel
**Metric**: `credentialmate_api_contract_coverage_percent`

**Visualization**: Gauge with thresholds:
- Red: < 80% (unacceptable)
- Yellow: 80-95% (warning)
- Green: >= 95% (passing)

**Target**: 100% coverage

**Position**: Middle-center (6W x 6H)

---

#### 3.4 Phase 0: API Endpoints Status Panel
**Metric**: `credentialmate_api_endpoints_total{service, status}`

**Visualization**: Bar chart showing:
- Number of endpoints per service
- Status (healthy/unhealthy)

**Position**: Middle-right (6W x 6H)

---

#### 3.5 Phase 4: Daily Governance Audit Status Panel
**Metric**: `credentialmate_governance_daily_audit_status{status}`

**Visualization**: Stat card showing:
- Last audit time
- Pass/Fail status
- Number of checks passed/failed

**Color**:
- Green if all checks passed
- Red if any checks failed

**Position**: Bottom-left (12W x 4H)

---

#### 3.6 Phase 4: Governance Violations Timeline
**Metric**: `credentialmate_governance_violations_total{check_name, severity}`

**Visualization**: Time series graph showing:
- Critical violations (red)
- High violations (orange)
- Medium violations (yellow)

**Position**: Bottom-right (12W x 4H)

---

### 4. Prometheus Alerting Rules
**Status**: Pending
**Priority**: High

**Current Alerts** (from Phase 3):
- GovernanceCheckFailing
- HighGovernanceCheckLatency
- ComplianceCheckNotPassing
- HighPHIAccessRate
- AuditEventFailureRate
- AuditDatabaseDown

**New Alerts to Add** (Phase 4):

#### 4.1 Daily Governance Audit Failed
```yaml
- alert: DailyGovernanceAuditFailed
  expr: credentialmate_governance_daily_audit_status{status="failed"} == 1
  for: 15m
  labels:
    severity: critical
    compliance: HIPAA
  annotations:
    summary: "Daily governance audit failed"
    description: "{{ $value }} governance checks failed at {{ $labels.timestamp }}"
    runbook: "Run: python scripts/lambda_daily_governance_audit.py"
```

#### 4.2 Contract Coverage Below Threshold
```yaml
- alert: ContractCoverageBelowThreshold
  expr: credentialmate_api_contract_coverage_percent < 95
  for: 30m
  labels:
    severity: high
    compliance: SOC2
  annotations:
    summary: "API contract coverage below 95%"
    description: "Current coverage: {{ $value }}%"
    remediation: "Run: python scripts/check_contract_drift.py"
```

#### 4.3 Service Dependency Down
```yaml
- alert: ServiceDependencyDown
  expr: credentialmate_service_dependency_status{current_status="DOWN"} == 1
  for: 5m
  labels:
    severity: critical
  annotations:
    summary: "Service dependency {{ $labels.service_name }} is down"
    description: "Service {{ $labels.service_name }} is not responding"
```

#### 4.4 Auth Mechanism Failure
```yaml
- alert: AuthMechanismFailure
  expr: credentialmate_auth_mechanism_status{status="FAILING"} == 1
  for: 10m
  labels:
    severity: critical
    compliance: HIPAA
  annotations:
    summary: "Auth mechanism {{ $labels.mechanism }} is failing"
    description: "{{ $labels.hipaa_standard }} requirement may be violated"
```

#### 4.5 API Registry Drift Detected
```yaml
- alert: APIRegistryDrift
  expr: credentialmate_api_registry_drift_count > 0
  for: 15m
  labels:
    severity: high
    compliance: SOC2
  annotations:
    summary: "{{ $value }} API endpoints drifted from registry"
    description: "Backend routes don't match OpenAPI contracts"
```

**File to Update**: `prometheus/rules.yml`

**Estimated Effort**: 1 hour

---

### 5. Governance Failure Runbook
**Status**: Pending
**Priority**: Medium

**File**: `RUNBOOK_GOVERNANCE_FAILURES.md`

**Contents**:

#### 5.1 Daily Governance Audit Failed
**Alert**: DailyGovernanceAuditFailed
**Severity**: CRITICAL

**Diagnosis**:
```bash
# Check Lambda execution
aws logs tail /aws/lambda/credentialmate-daily-governance-audit --follow

# Check Prometheus metrics
curl http://prometheus:9090/api/v1/query?query=credentialmate_governance_check

# Check Grafana dashboard
# Navigate to: http://grafana:3000/d/governance
```

**Remediation Steps**:
1. Identify which check is failing (see dashboard)
2. Review CloudWatch logs for error details
3. Follow specific remediation for that check:
   - contract_coverage → Update API_CENSUS_MASTER.csv
   - service_compliance → Check BAA status in SERVICE_DEPENDENCIES.csv
   - auth_audit_logging → Enable audit logging in auth middleware
   - encryption_keys → Rotate encryption keys via AWS Secrets Manager
4. Verify fix: `python scripts/lambda_daily_governance_audit.py`
5. Update ticket with resolution

---

#### 5.2 Contract Coverage Below Threshold
**Alert**: ContractCoverageBelowThreshold
**Severity**: HIGH

**Diagnosis**:
```bash
python scripts/check_contract_drift.py
```

**Remediation**:
1. Script output shows routes not in contracts
2. For each route:
   - Add to OpenAPI contract file
   - Include operationId, parameters, responses
   - Run: `python scripts/update_api_registry.py`
3. Verify: `python scripts/check_contract_drift.py` should pass

---

#### 5.3 Service Dependency Down
**Alert**: ServiceDependencyDown
**Severity**: CRITICAL

**Diagnosis**:
```bash
# Check service status
python scripts/check_service_dependencies.py

# Check Grafana panel: Service Dependencies
```

**Remediation**:
1. Identify which service is down (see alert label)
2. Check service status:
   - AWS services: https://status.aws.amazon.com
   - Database: `psql -c "SELECT version()"`
   - External APIs: Check status page
3. Implement fallback mechanism if available
4. Create incident ticket for investigation

---

#### 5.4 Auth Mechanism Failure
**Alert**: AuthMechanismFailure
**Severity**: CRITICAL

**Diagnosis**:
```bash
python scripts/check_auth_changes.py
```

**Remediation**:
1. Check which auth mechanism is failing
2. Verify token expiry <= 30 minutes (HIPAA-005)
3. Verify cookies are httpOnly + secure (HIPAA-008)
4. Verify passwords are bcrypt-hashed (HIPAA-007)
5. Verify audit logging is enabled (HIPAA-001)
6. Fix code and re-test

---

#### 5.5 API Registry Drift Detected
**Alert**: APIRegistryDrift
**Severity**: HIGH

**Diagnosis**:
```bash
python scripts/check_contract_drift.py
```

**Remediation**:
1. Script shows which routes are missing contracts
2. Add contracts for all routes (see Contract Coverage section)
3. Verify: `python scripts/check_contract_drift.py`

---

### 6. End-to-End Testing
**Status**: Pending
**Priority**: High

**Test Scenario 1: Happy Path**
```
Scenario: Daily audit runs successfully
  1. Lambda executes at 6 AM UTC
  2. All 15 checks pass
  3. Prometheus metrics updated
  4. Grafana dashboard shows "PASSED"
  5. No alerts triggered
```

**Test Scenario 2: Contract Drift**
```
Scenario: New backend route without contract
  1. Developer adds GET /api/new-endpoint
  2. Runs: git commit
  3. Pre-commit hook: check_contract_drift.py
  4. ✓ BLOCKED (contract required)
  5. Developer adds OpenAPI contract
  6. Runs: git commit
  7. ✓ PASSED
```

**Test Scenario 3: Unapproved Dependency**
```
Scenario: New import not in SERVICE_DEPENDENCIES.csv
  1. Developer adds: import stripe
  2. Runs: git commit
  3. Pre-commit hook: check_service_dependencies.py
  4. ✓ BLOCKED (not approved)
  5. Developer adds to governance CSV
  6. Runs: git commit
  7. ✓ PASSED
```

**Test Scenario 4: Auth Violation**
```
Scenario: Token expiry exceeds 30 minutes
  1. Developer changes: ACCESS_TOKEN_EXPIRE_MINUTES = 60
  2. Runs: git commit
  3. Pre-commit hook: check_auth_changes.py
  4. ✓ BLOCKED (exceeds 30min limit)
  5. Developer fixes: ACCESS_TOKEN_EXPIRE_MINUTES = 30
  6. Runs: git commit
  7. ✓ PASSED
```

**Test Scenario 5: Alert Notification**
```
Scenario: Daily audit fails, alert triggered
  1. Lambda execution fails (intentional)
  2. Prometheus metric: credentialmate_governance_daily_audit_status = 0
  3. Prometheus rule triggers: DailyGovernanceAuditFailed
  4. Alert fires in Grafana
  5. SES email sent to compliance-team@credentialmate.com
  6. CloudWatch log shows error details
  7. Dashboard displays red status
```

**Estimated Effort**: 2-3 hours (depends on test infrastructure)

---

## Implementation Timeline

| Week | Task | Hours | Status |
|------|------|-------|--------|
| **Week 3 Day 1** | Update SERVICE_DEPENDENCIES.csv | 0.5 | Planned |
| **Week 3 Day 1-2** | OpenAPI contract audit & gap documentation | 2-3 | Planned |
| **Week 3 Day 2** | Create Grafana dashboard panels | 1.5 | Planned |
| **Week 3 Day 3** | Update Prometheus alerting rules | 1 | Planned |
| **Week 3 Day 3** | Create governance failure runbook | 1 | Planned |
| **Week 3 Day 4** | End-to-end testing | 2-3 | Planned |
| **Week 3 Day 5** | Completion report & documentation | 1 | Planned |
| **Total** | | 9-11 hours | |

---

## Success Criteria

✅ Phase 4 Week 3 is **COMPLETE** when:

1. **SERVICE_DEPENDENCIES.csv Updated**
   - All 6 detected dependencies documented
   - HIPAA compliance status for each
   - Integration notes with error handling patterns

2. **OpenAPI Contract Gaps Audited**
   - All 30+ missing routes identified
   - Contracts created for all routes
   - API_CENSUS_MASTER.csv updated
   - `python scripts/check_contract_drift.py` returns 0 (no drift)

3. **Grafana Dashboard Enhanced**
   - 6 new panels added (Service Dependencies, Auth, Coverage, Endpoints, Audit Status, Violations)
   - All panels query correct Prometheus metrics
   - Dashboard loads without errors
   - Compliance team can monitor governance health

4. **Prometheus Alerting Configured**
   - 5 new alert rules added
   - All rules have runbooks and remediation steps
   - Alerts fire correctly on test violations

5. **Governance Runbook Complete**
   - Documented all 5 alert scenarios
   - Diagnosis and remediation steps for each
   - Links to scripts and dashboards
   - Estimated fix times

6. **End-to-End Testing Passed**
   - All 5 test scenarios execute successfully
   - Pre-commit hooks block/allow correctly
   - Grafana dashboard updates with new metrics
   - Alerts trigger and SES emails send
   - CloudWatch logs capture all events

7. **Documentation Complete**
   - PHASE_4_WEEK_3_COMPLETION_REPORT.md
   - All files updated with inline comments
   - README updated with dashboard access instructions

---

## Dependencies & Prerequisites

### From Phase 4 Week 2:
- ✅ Pre-commit hook scripts (contract drift, dependencies, auth)
- ✅ .pre-commit-config.yaml with 4 new hooks
- ✅ AI governance instructions

### From Phase 4 Week 1:
- ✅ Lambda daily governance audit function
- ✅ 15 validation checks implemented
- ✅ Prometheus metrics emission
- ✅ SES email alerting

### From Phase 3:
- ✅ Prometheus scraping backend metrics
- ✅ Grafana instance running
- ✅ PostgreSQL audit_logs table with 6-year retention

### From Phase 0:
- ✅ SERVICE_DEPENDENCIES.csv template
- ✅ AUTH_MAP.csv template
- ✅ API_CENSUS_MASTER.csv template

---

## Risk Assessment

| Risk | Mitigation |
|------|-----------|
| Contract gap audit is time-consuming | Use pre-commit output to identify routes, batch by router |
| Prometheus metric naming mismatch | Reference metrics.py from Phase 4 Week 1 |
| Grafana panel query errors | Test queries in Prometheus UI first |
| Alert fatigue from too many rules | Start with critical only, scale up gradually |
| SES email failures | Verify AWS SES is configured and sender is verified |

---

## Rollout Strategy

### Phase 3.1: Data Update (Non-Breaking)
1. Update governance CSVs with discovered dependencies and contracts
2. Deploy via Git (no code changes)
3. Pre-commit hooks still enforcing existing governance
4. No service restart required

### Phase 3.2: Monitoring Enablement
1. Deploy Grafana dashboard panels
2. Enable new Prometheus alerting rules
3. Configure SES email recipients
4. Soft launch with compliance team only

### Phase 3.3: Production Rollout
1. Enable alerts for all operations team
2. Configure PagerDuty/Slack integration (if available)
3. Announce new governance dashboards to team
4. Schedule training session on interpretation

---

## Compliance Impact

| Standard | Impact | Status |
|----------|--------|--------|
| HIPAA 45 CFR 164.312(b) | Improved audit trail visibility | ✅ |
| SOC 2 CC6.6 | Real-time change management monitoring | ✅ |
| SOC 2 CC7.2 | Enhanced system monitoring | ✅ |

---

## Notes

- All work is non-blocking and doesn't affect production
- Pre-commit hooks continue to enforce governance
- Existing Lambda audit continues to run nightly
- Phase 4 Week 4 (testing & ops) depends on Week 3 completion

---

**Status**: Planning → Implementation Ready

**Next**: Start with SERVICE_DEPENDENCIES.csv update (Item 1)

---

Generated: November 12, 2025
Session: 20251112-164108
