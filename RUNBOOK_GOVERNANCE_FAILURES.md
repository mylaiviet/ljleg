# CredentialMate Governance Failure Runbook

**Document Version**: 1.0
**Last Updated**: 2025-11-12
**Compliance**: HIPAA 45 CFR 164.312(b), SOC 2 CC6.6
**Audience**: DevOps, SRE, Compliance Teams

---

## Overview

This runbook provides diagnostic and remediation steps for governance alerts triggered in CredentialMate. Each alert scenario includes diagnosis procedures, remediation steps, and estimated resolution times.

**Alert Dashboard**: http://grafana:3000/d/governance
**Alert Rules**: prometheus/rules.yml
**Metrics Query**: http://prometheus:9090

---

## 1. Daily Governance Audit Failed

**Alert Name**: `DailyGovernanceAuditFailed`
**Severity**: CRITICAL
**Compliance Impact**: HIPAA 45 CFR 164.308(a)(1)(ii)(D)
**SLA**: Resolve within 4 hours

### What This Alert Means

The daily Lambda governance audit function failed to execute or completed with validation errors. This means:
- One or more governance checks did not pass
- Governance metrics may not be updated
- Compliance status is unknown

### Diagnosis Steps

#### Step 1: Check Lambda Execution Logs
```bash
# View recent Lambda execution
aws logs tail /aws/lambda/credentialmate-daily-governance-audit --follow

# Or check specific execution
aws logs filter-log-events \
  --log-group /aws/lambda/credentialmate-daily-governance-audit \
  --start-time $(date -d '30 minutes ago' +%s)000 \
  --filter-pattern "ERROR"
```

#### Step 2: Check Prometheus Metrics
```bash
# Query the audit status metric
curl 'http://prometheus:9090/api/v1/query?query=credentialmate_governance_daily_audit_status'

# View recent failures
curl 'http://prometheus:9090/api/v1/query?query=rate(credentialmate_governance_daily_audit_status{status=\"failed\"}[5m])'
```

#### Step 3: Check Grafana Dashboard
1. Navigate to: http://grafana:3000/d/governance
2. Look at "Daily Governance Audit Status" panel
3. Check "Governance Violations Timeline" for error details
4. Review timestamps and failure counts

#### Step 4: Check Which Specific Check Failed
```bash
# Run the audit script directly to identify the failing check
python scripts/lambda_daily_governance_audit.py --verbose

# This will output which of the 15 checks failed
```

### Remediation Steps

The failing check will be one of these 15:

1. **contract_coverage**: Missing or incomplete API contracts
2. **service_dependencies**: Unapproved service dependencies detected
3. **auth_audit_logging**: Authentication audit logging not enabled
4. **encryption_keys**: Encryption key rotation overdue
5. **password_policy**: Password policy not HIPAA-compliant
6. **token_expiry**: JWT token expiry exceeds 30 minutes
7. **tls_version**: TLS version below 1.2 required
8. **database_encryption**: Database encryption not enabled
9. **backup_frequency**: Backup schedule doesn't meet requirements
10. **access_controls**: RBAC not properly configured
11. **mfa_enforcement**: MFA not enforced for sensitive operations
12. **audit_retention**: Audit logs not retained for 6 years
13. **phi_data_access**: PHI access controls not enforced
14. **deployment_approvals**: Deployment requires approval (not implemented)
15. **incident_response**: Incident response plan not documented

#### For contract_coverage failures:
```bash
# Identify missing contracts
python scripts/check_contract_drift.py

# For each missing route shown, add OpenAPI contract
# File: contracts/{service}/api_{service}-service.yaml

# Verify fix
python scripts/check_contract_drift.py  # Should exit 0
```

#### For service_dependencies failures:
```bash
# Identify unapproved dependencies
python scripts/check_service_dependencies.py

# For each dependency shown, add to CSV
# File: governance/SERVICE_DEPENDENCIES.csv

# Include: Service_Name, Service_Type, HIPAA_Compliant, Error_Handling

# Verify fix
python scripts/check_service_dependencies.py  # Should exit 0
```

#### For auth_audit_logging failures:
```bash
# Check if audit logging middleware is enabled
grep -r "AuditLoggingMiddleware" backend/app/main.py

# Should see: app.add_middleware(AuditLoggingMiddleware)

# If missing, add to backend/app/main.py:
# from middleware.audit_logging import AuditLoggingMiddleware
# app.add_middleware(AuditLoggingMiddleware)
```

#### For encryption_keys failures:
```bash
# Check key rotation date
aws secretsmanager describe-secret --secret-id credentialmate/encryption-key

# Check LastRotatedDate - if > 90 days, rotate
python scripts/rotate_encryption_keys.py

# Verify by checking CloudTrail for rotation event
aws cloudtrail lookup-events --lookup-attributes AttributeKey=ResourceName,AttributeValue=credentialmate/encryption-key
```

#### For other failures:
```bash
# Use verbose mode to see detailed error messages
python scripts/lambda_daily_governance_audit.py --check {check_name} --verbose

# Review error message and fix the underlying issue
# Then re-run the full audit
```

### Verification

After making fixes:

```bash
# 1. Run the audit again
python scripts/lambda_daily_governance_audit.py

# 2. Wait for next scheduled run (or manually trigger)
aws lambda invoke \
  --function-name credentialmate-daily-governance-audit \
  /tmp/lambda-output.json

# 3. Check that metric changed to PASSED
curl 'http://prometheus:9090/api/v1/query?query=credentialmate_governance_daily_audit_status'

# 4. Verify alert resolved in Prometheus
curl 'http://prometheus:9090/api/v1/alerts?active=true'
```

### Estimated Time to Resolution

- contract_coverage: 15-30 minutes (depending on number of missing routes)
- service_dependencies: 10-20 minutes
- auth_audit_logging: 10 minutes (simple middleware addition)
- encryption_keys: 15 minutes (includes rotation time)
- Other checks: 20-45 minutes (depends on fix complexity)

---

## 2. Contract Coverage Below Threshold

**Alert Name**: `ContractCoverageBelowThreshold`
**Severity**: HIGH
**Threshold**: < 95% API contract coverage
**SLA**: Resolve within 8 hours

### What This Alert Means

The percentage of backend routes documented in OpenAPI contracts has fallen below 95%. This violates SOC 2 CC6.6 (Change Management Controls).

### Diagnosis Steps

```bash
# Check current contract coverage percentage
curl 'http://prometheus:9090/api/v1/query?query=credentialmate_api_contract_coverage_percent'

# Identify all missing contracts
python scripts/check_contract_drift.py

# This shows which routes lack OpenAPI documentation
```

### Remediation Steps

For each route shown as missing:

1. **Identify the service and route**
   ```bash
   # Example output:
   # [GET] /api/activities → backend/app/routers/cme_activities.py
   ```

2. **Add OpenAPI contract for the route**
   ```bash
   # Edit or create: contracts/{service}/api_{service}-service.yaml

   # Required for each endpoint:
   # - summary: brief description
   # - operationId: unique operation ID
   # - description: detailed description
   # - tags: operation categories
   # - parameters: query/path parameters
   # - requestBody: request schema (if POST/PUT)
   # - responses: response schemas for 200/400/401/500
   # - security: authentication requirements (if protected)
   ```

3. **Example contract for GET /activities endpoint**
   ```yaml
   /activities:
     get:
       summary: List all CME activities
       operationId: listActivities
       description: Retrieve paginated list of CME activities
       tags: [Activities]
       x-auth-required: true
       security: [bearerAuth: []]
       parameters:
         - name: skip
           in: query
           schema: {type: integer, default: 0}
         - name: limit
           in: query
           schema: {type: integer, default: 50}
       responses:
         '200':
           description: Activities list
           content:
             application/json:
               schema:
                 type: object
                 properties:
                   total: {type: integer}
                   items: {type: array, items: {type: object}}
         '401': {$ref: '#/components/responses/Unauthorized'}
         '500': {$ref: '#/components/responses/InternalServerError'}
   ```

4. **Verify all routes are now documented**
   ```bash
   python scripts/check_contract_drift.py
   # Should output: "Contract coverage: 100%"
   ```

### Verification

```bash
# Check updated metric
curl 'http://prometheus:9090/api/v1/query?query=credentialmate_api_contract_coverage_percent'

# Should show >= 95%

# Verify alert cleared
curl 'http://prometheus:9090/api/v1/alerts?alertname=ContractCoverageBelowThreshold'
```

---

## 3. Service Dependency Down

**Alert Name**: `ServiceDependencyDown`
**Severity**: CRITICAL
**Impact**: May affect functionality of dependent services
**SLA**: Investigate within 5 minutes

### What This Alert Means

An external service dependency (AWS service, database, library) is not responding or is unavailable.

### Diagnosis Steps

```bash
# Check which service is down
curl 'http://prometheus:9090/api/v1/query?query=credentialmate_service_dependency_status{current_status=\"DOWN\"}'

# Check dashboard for service status
# Navigate to: http://grafana:3000/d/governance
# Look at "Service Dependencies Status" panel
```

### Remediation Steps

#### If AWS Service Down (S3, SES, SQS, Bedrock, Secrets Manager)

```bash
# 1. Check AWS service status
curl https://status.aws.amazon.com

# 2. If AWS service is operational, check IAM permissions
aws iam get-role --role-name credentialmate-lambda-execution

# 3. Check CloudWatch logs for specific errors
aws logs tail /aws/lambda/credentialmate-daily-governance-audit --follow

# 4. If networking issue, check security groups
aws ec2 describe-security-groups --query 'SecurityGroups[?GroupName==`credentialmate-*`]'

# 5. If persistent, engage AWS Support
```

#### If PostgreSQL Database Down

```bash
# 1. Check database connectivity
psql postgresql://${DB_HOST}:${DB_PORT}/${DB_NAME} -c "SELECT version()"

# 2. Check database server status
aws rds describe-db-instances --query 'DBInstances[?DBInstanceIdentifier==`credentialmate`]'

# 3. Check RDS CloudWatch metrics
aws cloudwatch get-metric-statistics \
  --namespace AWS/RDS \
  --metric-name DatabaseConnections \
  --dimensions Name=DBInstanceIdentifier,Value=credentialmate \
  --start-time $(date -u -d '30 minutes ago' +%Y-%m-%dT%H:%M:%S) \
  --end-time $(date -u +%Y-%m-%dT%H:%M:%S) \
  --period 300 \
  --statistics Average

# 4. If down, failover to read replica (if configured)
aws rds failover-db-cluster --db-cluster-identifier credentialmate

# 5. Check backup status and restore if needed
aws rds describe-db-snapshots --db-instance-identifier credentialmate
```

#### If Python Library Dependency Missing

```bash
# Check which library is failing
# (shown in CloudWatch logs from Lambda execution)

# 1. Verify library in requirements.txt
grep {library_name} requirements.txt

# 2. If missing, add and redeploy
echo "{library_name}=={version}" >> requirements.txt
git add requirements.txt && git commit -m "Add missing dependency"

# 3. Redeploy Lambda
aws lambda update-function-code \
  --function-name credentialmate-daily-governance-audit \
  --zip-file fileb://lambda_function.zip
```

### Estimated Time to Resolution

- AWS service issue: 5-30 minutes (depends on scope of AWS outage)
- Database connectivity: 15-45 minutes
- Database down: 30-120 minutes (depends on backup restore)
- Missing dependency: 10 minutes

---

## 4. Auth Mechanism Failure

**Alert Name**: `AuthMechanismFailure`
**Severity**: CRITICAL
**Compliance Impact**: HIPAA 45 CFR 164.308(a)(5)(ii)(D)
**SLA**: Resolve within 2 hours

### What This Alert Means

An authentication mechanism (JWT, OAuth2, password hashing, MFA) is not functioning correctly. This blocks user access and violates compliance requirements.

### Diagnosis Steps

```bash
# Check which auth mechanism is failing
curl 'http://prometheus:9090/api/v1/query?query=credentialmate_auth_mechanism_status{status=\"FAILING\"}'

# Check auth service logs
aws logs tail /aws/lambda/credentialmate-auth --follow

# Try manual auth test
curl -X POST http://localhost:8000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"test@example.com","password":"test123"}'
```

### Remediation Steps by Mechanism

#### JWT Token Issues

```bash
# Check token configuration
grep -E "JWT_|ACCESS_TOKEN" backend/app/core/config.py

# HIPAA-005: Token expiry must be <= 30 minutes
# Current: {check in config.py}
# If > 30 minutes, fix:
sed -i 's/ACCESS_TOKEN_EXPIRE_MINUTES = .*/ACCESS_TOKEN_EXPIRE_MINUTES = 30/' backend/app/core/config.py

# Check token secret is in Secrets Manager
aws secretsmanager get-secret-value --secret-id credentialmate/jwt-secret

# Verify token validation code
grep -A 10 "def verify_token" backend/app/core/security.py

# Redeploy if changes made
git add . && git commit -m "Fix JWT token expiry (HIPAA-005)"
```

#### Password Hashing Issues (bcrypt)

```bash
# HIPAA-007: Passwords must be bcrypt-hashed with 12+ rounds
grep -E "bcrypt|BCRYPT_ROUNDS" backend/app/core/config.py

# Check rounds setting (should be >= 12)
# If not configured correctly, update:
sed -i 's/BCRYPT_ROUNDS = .*/BCRYPT_ROUNDS = 12/' backend/app/core/config.py

# Test hashing function
python << 'EOF'
import bcrypt
password = b"test_password"
hashed = bcrypt.hashpw(password, bcrypt.gensalt(rounds=12))
if bcrypt.checkpw(password, hashed):
    print("Bcrypt working correctly")
else:
    print("Bcrypt FAILED")
EOF

# Redeploy
git add . && git commit -m "Fix bcrypt rounds (HIPAA-007)"
```

#### Cookie Security Issues

```bash
# HIPAA-008: Cookies must be httpOnly and Secure
grep -A 5 "Set-Cookie" backend/app/routers/auth.py

# Should see: httpOnly; Secure; SameSite=Strict
# If not, fix in auth.py:
# response.set_cookie(
#   "access_token",
#   access_token,
#   httponly=True,
#   secure=True,
#   samesite="strict",
#   max_age=1800
# )

# Redeploy
git add . && git commit -m "Fix cookie security (HIPAA-008)"
```

#### MFA Issues

```bash
# Check if MFA is enforced for sensitive operations
grep -r "mfa_required\|require_mfa\|verify_mfa" backend/app/routers/admin.py

# If admin routes don't enforce MFA, add:
# @auth.require_mfa()  # decorator before admin endpoints

# Test MFA flow
python scripts/test_mfa_flow.py

# Redeploy
git add . && git commit -m "Enforce MFA for sensitive operations (HIPAA)"
```

### Verification

```bash
# 1. Test auth endpoint
curl -X POST http://localhost:8000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"test@example.com","password":"TestPassword123"}'

# Should return JWT token without errors

# 2. Check auth metric
curl 'http://prometheus:9090/api/v1/query?query=credentialmate_auth_mechanism_status'

# Should show status="PASSING"

# 3. Verify alert cleared
curl 'http://prometheus:9090/api/v1/alerts?alertname=AuthMechanismFailure'
```

---

## 5. API Registry Drift Detected

**Alert Name**: `APIRegistryDrift`
**Severity**: HIGH
**Compliance Impact**: SOC 2 CC6.6
**SLA**: Resolve within 8 hours

### What This Alert Means

Backend API endpoints don't match the API_CENSUS_MASTER.csv registry. This indicates untracked API changes that violate change management controls.

### Diagnosis Steps

```bash
# Identify drifted endpoints
python scripts/check_contract_drift.py

# Check API_CENSUS_MASTER.csv
head -20 governance/API_CENSUS_MASTER.csv

# Count current vs registered routes
python << 'EOF'
import csv
from pathlib import Path

# Load registry
with open('governance/API_CENSUS_MASTER.csv') as f:
    registry = list(csv.DictReader(f))
print(f"Registered endpoints: {len(registry)}")

# Count backend routes (requires introspection)
# This would scan routers and count @router.get, @router.post, etc.
EOF
```

### Remediation Steps

#### Option 1: Register New Routes

For each unregistered route found by check_contract_drift.py:

1. **Add to API_CENSUS_MASTER.csv**
   ```csv
   endpoint_id,service,path,method,operation_id,auth_required,rate_limit,compliance_tags
   epnt_XXXXXXXX,activities,/activities,GET,listActivities,true,50/min,HIPAA
   ```

2. **Verify format**
   ```bash
   # Use validation script
   python scripts/validate_api_registry.py
   ```

#### Option 2: Remove Unregistered Routes

If routes in the registry don't exist in code:

```bash
# Find the route in backend
grep -r "{route_path}" backend/app/routers/

# If not found, it's been removed - delete from registry
```

### Verification

```bash
# 1. Re-run drift check
python scripts/check_contract_drift.py
# Should output: "API Registry PASSED - No drift detected"

# 2. Check metric
curl 'http://prometheus:9090/api/v1/query?query=credentialmate_api_registry_drift_count'
# Should show: 0

# 3. Verify alert cleared
curl 'http://prometheus:9090/api/v1/alerts?alertname=APIRegistryDrift'
```

---

## General Troubleshooting

### Alert Not Clearing After Fix

1. **Check that Prometheus scraped the updated metrics**
   ```bash
   # Wait 30 seconds, then query again
   sleep 30
   curl 'http://prometheus:9090/api/v1/query?query={metric_name}'
   ```

2. **Check alert evaluation**
   ```bash
   # View alert rule evaluation logs
   curl 'http://prometheus:9090/api/v1/alerts' | jq '.data.alerts[] | select(.labels.alertname == "{alert_name}")'
   ```

3. **Manually reload Prometheus configuration**
   ```bash
   # Send SIGHUP to Prometheus process
   docker exec prometheus kill -HUP 1

   # Or restart container
   docker restart prometheus
   ```

### Contact for Escalation

- **On-Call SRE**: [team email]
- **Compliance Officer**: [compliance email]
- **AWS Support**: [AWS support case URL]

---

## Appendix: Alert Metric Queries

### View All Active Alerts

```bash
curl 'http://prometheus:9090/api/v1/alerts' | jq '.data.alerts[] | {name: .labels.alertname, severity: .labels.severity, state: .state}'
```

### View Alert Firing History

```bash
curl 'http://prometheus:9090/api/v1/query_range?query={metric_name}&start={start_time}&end={end_time}&step=1m' | jq
```

### Search for Alert in Logs

```bash
aws logs filter-log-events \
  --log-group /aws/credentialmate/prometheus \
  --filter-pattern "AlertName"
```

---

**Document Version History**:
- v1.0 (2025-11-12): Initial creation with 5 alert scenarios

Generated: 2025-11-12
Session: 20251112-164628
