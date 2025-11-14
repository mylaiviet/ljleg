# Deployment Validation & Smoke Test Plan

**Session ID**: 20251112-234525
**Date**: 2025-11-12
**Status**: Ready for Execution
**Scope**: Validate 3 parallel agent merges in staging/production

---

## Executive Summary

This document provides a comprehensive validation plan for deploying the merged work from 3 parallel agent sessions (NOTIF-001 Phase 3, DRIFT-001, TRK-12214426) to staging and production environments.

**Key Deliverables to Validate:**
1. ✅ Notification System (Phase 3) - Email, APScheduler, SNS webhooks, Admin APIs, Prometheus
2. ✅ Contract Drift Resolution - 100% API coverage, zero drift
3. ✅ Database Backup/Restore/Seeding - Full test suite (20/20 passing)

---

## Phase 1: Pre-Deployment Environment Check

### 1.1 Staging Environment Readiness

**Checklist:**
```
[ ] Staging database is healthy and accessible
[ ] Docker containers can be pulled from registry
[ ] Environment variables are configured
[ ] SSL certificates are valid
[ ] Load balancer is configured
[ ] Monitoring and alerting are active
[ ] Log aggregation is working
[ ] Backup system is operational
```

**Validation Commands:**
```bash
# Check database connectivity
docker exec credentialmate-postgres pg_isready -U credentialmate -d credentialmate_staging

# Verify Docker images exist
docker images | grep credentialmate

# Check environment variables
cat .env.staging | grep -E "DATABASE_URL|SECRET_KEY|SES_REGION"

# Verify SSL certificates
openssl s_client -connect staging.credentialmate.com:443

# Check monitoring setup
curl http://staging.credentialmate.com:9090/api/v1/health  # Prometheus
```

### 1.2 Production Environment Status

**Current State Documentation:**
- Production EC2 instance: i-0c0ab2d5900615cd6
- Current API endpoint: https://www.credentialmate.com/api
- Current database: PostgreSQL (URL-encoded CONNECTION_STRING)
- Current deployment: Latest from commit ef18a83

**Production Health Check:**
```bash
# Check application health
curl https://www.credentialmate.com/api/healthz

# Verify database connection
curl -H "Authorization: Bearer $JWT_TOKEN" \
  https://www.credentialmate.com/api/admin/health

# Check current API version
curl https://www.credentialmate.com/api/system/version
```

---

## Phase 2: Notification System Validation

### 2.1 Email Service Smoke Tests

**Test Objectives:**
- ✅ EmailService is operational
- ✅ AWS SES is configured and sending
- ✅ Email templates are accessible
- ✅ No blocking issues in production

**Smoke Tests:**
```
TEST 1: Email Service Import
[ ] Service imports without errors
[ ] AWS SES credentials configured
[ ] SMTP connection successful
[ ] Test email sends successfully

TEST 2: Email Template Rendering
[ ] PASSWORD_RESET template renders
[ ] ACCOUNT_SECURITY template renders
[ ] SYSTEM_ALERT template renders
[ ] WEEKLY_SUMMARY template renders
[ ] All templates have required variables

TEST 3: Email Headers & Security
[ ] DKIM signature present
[ ] SPF record validates
[ ] DMARC policy enforced
[ ] From: address is authorized
[ ] Reply-To: is configured
```

**Validation Endpoint:**
```bash
# Test email sending (requires valid JWT)
curl -X POST https://www.credentialmate.com/api/notifications/test-email \
  -H "Authorization: Bearer $ADMIN_JWT" \
  -H "Content-Type: application/json" \
  -d '{
    "recipient": "admin@test.com",
    "template": "PASSWORD_RESET",
    "variables": {"reset_url": "https://example.com/reset"}
  }'
```

### 2.2 APScheduler Batch Processing Validation

**Test Objectives:**
- ✅ Scheduler starts on app initialization
- ✅ Batch processing runs at expected intervals (60s)
- ✅ Notification queue is processed without errors
- ✅ Failed notifications are retried

**Smoke Tests:**
```
TEST 1: Scheduler Initialization
[ ] Scheduler starts without errors
[ ] No database connectivity issues
[ ] Interval trigger is configured (60 seconds)
[ ] Statistics tracking is initialized

TEST 2: Batch Processing
[ ] Queue processor runs successfully
[ ] Processes notifications in batches
[ ] Email rendering works correctly
[ ] Failed emails logged appropriately
[ ] Retry logic working (exponential backoff)

TEST 3: Prometheus Metrics
[ ] notifications_queue_depth is populated
[ ] notifications_sent_total is incrementing
[ ] notifications_failed_total is tracking failures
[ ] notifications_processing_duration_seconds is recorded
```

**Validation Queries:**
```bash
# Check scheduler health endpoint
curl https://www.credentialmate.com/api/notifications/queue/status

# Verify metrics are being collected
curl https://www.credentialmate.com/metrics | grep notifications_

# Check database for queued notifications
SELECT COUNT(*) FROM notification_queue WHERE status='PENDING';
SELECT COUNT(*) FROM notification_queue WHERE status='SENT' AND updated_at > NOW() - INTERVAL '1 hour';
```

### 2.3 SNS Webhook Validation

**Test Objectives:**
- ✅ SNS webhook endpoints are accessible
- ✅ Certificate validation works
- ✅ Bounce/complaint handling is operational
- ✅ Error handling is robust

**Smoke Tests:**
```
TEST 1: Endpoint Accessibility
[ ] POST /webhooks/sns/bounce is accessible
[ ] POST /webhooks/sns/complaint is accessible
[ ] Both endpoints return 200 on valid requests
[ ] Invalid requests return appropriate errors

TEST 2: SNS Certificate Validation
[ ] Certificate validation passes for real SNS messages
[ ] Invalid certificates are rejected
[ ] Expired certificates are rejected
[ ] Signature validation works

TEST 3: Bounce/Complaint Processing
[ ] Bounce notifications are logged
[ ] Complaint notifications are logged
[ ] Email addresses are marked as undeliverable
[ ] Audit log entries are created
```

**Test SNS Message:**
```bash
# Simulate SNS bounce (signed by SNS)
curl -X POST https://www.credentialmate.com/api/webhooks/sns/bounce \
  -H "Content-Type: application/json" \
  -d '{
    "Type": "Notification",
    "MessageId": "test-123",
    "TopicArn": "arn:aws:sns:us-east-1:account:topic",
    "Message": "{\"bounce\":{\"bounceType\":\"Transient\",\"bounceSubType\":\"General\",\"bouncedRecipients\":[{\"emailAddress\":\"test@example.com\",\"status\":\"5.1.1\"}]}}"
  }'
```

### 2.4 Admin API Validation

**Test Objectives:**
- ✅ All admin endpoints are accessible
- ✅ Authentication is enforced
- ✅ Pagination works correctly
- ✅ Filtering/sorting works as expected

**Smoke Tests:**
```
TEST 1: Admin Endpoints
[ ] GET /api/notifications/queue - List pending notifications
[ ] GET /api/notifications/history - Get notification history
[ ] POST /api/notifications/retry/{id} - Retry failed notification
[ ] GET /api/notifications/stats - Get statistics

TEST 2: Authentication & Authorization
[ ] Unauthorized requests return 401
[ ] Non-admin users return 403
[ ] Admin users can access all endpoints
[ ] JWT tokens are validated

TEST 3: Pagination
[ ] limit parameter works (default 50)
[ ] offset parameter works
[ ] Total count is accurate
[ ] Next/previous URLs are valid

TEST 4: Filtering
[ ] Filter by status (PENDING, SENT, FAILED)
[ ] Filter by type (EMAIL, SMS, WEBHOOK)
[ ] Filter by date range
[ ] Filter combinations work
```

**Validation Requests:**
```bash
# Get notification queue
curl -H "Authorization: Bearer $ADMIN_JWT" \
  "https://www.credentialmate.com/api/notifications/queue?status=FAILED&limit=10"

# Get statistics
curl -H "Authorization: Bearer $ADMIN_JWT" \
  "https://www.credentialmate.com/api/notifications/stats"

# Retry failed notification
curl -X POST -H "Authorization: Bearer $ADMIN_JWT" \
  "https://www.credentialmate.com/api/notifications/retry/notification-uuid"
```

---

## Phase 3: Contract Drift & API Governance Validation

### 3.1 Contract Drift Checker

**Test Objectives:**
- ✅ Zero drift detected
- ✅ All 61 backend routes are documented
- ✅ All contracts are valid OpenAPI 3.0
- ✅ Pre-commit hooks are working

**Smoke Tests:**
```
TEST 1: Contract Drift Check
[ ] Run check_contract_drift.py
[ ] Exit code is 0 (no drift)
[ ] All 61 backend routes found
[ ] All contract routes validated
[ ] Summary shows 0 drift detected

TEST 2: Contract Validation
[ ] Each contract is valid OpenAPI 3.0
[ ] x-governance metadata present
[ ] Security definitions match implementation
[ ] Parameters match actual endpoints
[ ] Response schemas are documented

TEST 3: Pre-commit Hook Integration
[ ] Pre-commit hook runs automatically
[ ] Detects new contract drift
[ ] Blocks commits on drift
[ ] Reports issues clearly
```

**Validation Command:**
```bash
# Run contract drift checker
python scripts/check_contract_drift.py

# Expected output:
# ✓ Contract Drift Check PASSED
#   Backend routes: 61
#   Contract routes: 120
#   Drift: None detected
#   Status: All backend routes properly documented
```

### 3.2 API Documentation Completeness

**Test Objectives:**
- ✅ All endpoints have complete documentation
- ✅ All parameters are described
- ✅ All responses are documented
- ✅ Security schemes are correct

**Smoke Tests:**
```
TEST 1: Endpoint Documentation
[ ] Notification endpoints documented (NOTIF-001)
[ ] Compliance endpoints documented (DRIFT-001)
[ ] Admin endpoints documented
[ ] Health/system endpoints documented

TEST 2: Parameter Documentation
[ ] All query parameters described
[ ] All path parameters typed
[ ] All request bodies have schemas
[ ] All response types documented

TEST 3: Security Documentation
[ ] JWT authentication documented
[ ] CORS policy documented
[ ] Rate limiting documented
[ ] Audit logging documented
```

### 3.3 OpenAPI Specification Validation

**Test Objectives:**
- ✅ Specs are valid OpenAPI 3.0
- ✅ Specs can be loaded by tools
- ✅ Specs generate accurate client code
- ✅ Specs work with Swagger UI

**Validation:**
```bash
# Validate OpenAPI specs
for spec in contracts/**/*.yaml; do
  openapi-generator validate -i "$spec" || echo "FAILED: $spec"
done

# Generate client code (test specs are usable)
openapi-generator generate -i contracts/api_main.yaml \
  -g python -o /tmp/test-client

# Load specs in Swagger UI
curl https://www.credentialmate.com/api/docs
```

---

## Phase 4: Database Backup/Restore System Validation

### 4.1 Backup System Smoke Tests

**Test Objectives:**
- ✅ Backup creation works (CM naming convention)
- ✅ Backup integrity verified
- ✅ Backups are encrypted
- ✅ Backup schedule is working

**Smoke Tests:**
```
TEST 1: Backup Creation
[ ] Create backup with CM naming (CM-YYYYMMDD-HHMM-*)
[ ] Backup file is created successfully
[ ] Backup size is reasonable (>100MB for full DB)
[ ] Backup is compressed
[ ] Backup is encrypted

TEST 2: Backup Verification
[ ] Backup file is readable
[ ] Backup header is valid
[ ] Backup can be listed (tar -tf)
[ ] Backup checksums are valid
[ ] Backup is stored in correct location

TEST 3: Backup Metadata
[ ] Timestamp is accurate
[ ] Description is recorded
[ ] Schema version is captured
[ ] Row counts are documented
[ ] Backup owner is recorded
```

**Validation Commands:**
```bash
# Create backup
TIMESTAMP=$(date +%Y%m%d-%H%M)
docker exec credentialmate-postgres pg_dump -U credentialmate -Fc \
  credentialmate_prod > "backups/CM-$TIMESTAMP-staging-test.dump"

# Verify backup
ls -lh "backups/CM-$TIMESTAMP-staging-test.dump"
file "backups/CM-$TIMESTAMP-staging-test.dump"
```

### 4.2 Restore System Smoke Tests

**Test Objectives:**
- ✅ Restore from backup works
- ✅ Data integrity is preserved
- ✅ Schema is restored correctly
- ✅ Indexes and constraints are restored

**Smoke Tests:**
```
TEST 1: Restore Validation
[ ] Restore can be initiated
[ ] Backup is validated before restore
[ ] Temporary database created for restore test
[ ] Restore completes without errors
[ ] No data corruption detected

TEST 2: Data Integrity
[ ] Row counts match original
[ ] Checksums validate correctly
[ ] Foreign keys are intact
[ ] Indexes are restored
[ ] Sequences have correct values

TEST 3: Restore Performance
[ ] Restore time is reasonable (<10 min for 1GB)
[ ] No excessive CPU usage
[ ] No disk space issues
[ ] Network I/O is acceptable
```

**Test Restore (Non-destructive):**
```bash
# Create test database from backup
docker exec credentialmate-postgres \
  pg_restore -U credentialmate -d credentialmate_restore_test \
  "backups/CM-YYYYMMDD-HHMM-test.dump"

# Verify restored data
docker exec credentialmate-postgres psql -U credentialmate -d credentialmate_restore_test \
  -c "SELECT COUNT(*) FROM users; SELECT COUNT(*) FROM documents;"

# Clean up
docker exec credentialmate-postgres dropdb -U credentialmate credentialmate_restore_test
```

### 4.3 Seeding System Validation

**Test Objectives:**
- ✅ Seed scripts run without errors
- ✅ Test data is created correctly
- ✅ CME requirements are properly seeded
- ✅ Provider/credential data is accurate

**Smoke Tests:**
```
TEST 1: Seed Script Execution
[ ] scripts/db_seed.py runs successfully
[ ] All seed functions execute
[ ] No duplicate constraint errors
[ ] Database has expected data volume

TEST 2: Test Data Quality
[ ] Users are created with correct roles
[ ] Admin users have correct permissions
[ ] Providers are properly configured
[ ] Licenses are valid and current
[ ] CME requirements are accurate by state

TEST 3: Data Relationships
[ ] Users have associated providers
[ ] Providers have licenses
[ ] Licenses have CME requirements
[ ] CME hours are tracked correctly
[ ] Credentials are linked properly
```

**Validation:**
```bash
# Run seed script (on staging only!)
cd /c/credentialmate
python scripts/db_seed.py

# Verify seeded data
SELECT COUNT(*) FROM users;
SELECT COUNT(*) FROM providers;
SELECT COUNT(*) FROM licenses;
SELECT COUNT(*) FROM cme_requirements;
```

---

## Phase 5: Compliance Validation

### 5.1 SOC 2 CC6.6 Compliance Check

**Test Objectives:**
- ✅ All APIs are documented (CC6.6)
- ✅ Change management controls are in place
- ✅ API contracts are authoritative
- ✅ Drift detection is working

**Compliance Tests:**
```
TEST 1: API Documentation Completeness
[ ] All backend routes are documented in contracts
[ ] All contracts are current and accurate
[ ] Contract drift checker passes
[ ] No undocumented endpoints exist

TEST 2: Change Management Controls
[ ] All changes are tracked in git
[ ] Commits have proper message format
[ ] API changes trigger contract updates
[ ] Pre-commit hooks prevent drift
[ ] Change log is maintained

TEST 3: Access Controls
[ ] APIs require authentication
[ ] Authorization is enforced
[ ] Rate limiting is configured
[ ] Audit logging is active
```

**Validation:**
```bash
# Run compliance checks
python scripts/check_contract_drift.py
python scripts/check_service_dependencies.py
python scripts/check_auth_changes.py

# Verify audit logging
SELECT COUNT(*) FROM audit_logs WHERE created_at > NOW() - INTERVAL '1 hour';
```

### 5.2 HIPAA Compliance Check

**Test Objectives:**
- ✅ 45 CFR 164.312(b) - Audit logging is working
- ✅ 45 CFR 164.312(a) - Access controls are enforced
- ✅ 45 CFR 164.312(d) - Encryption is implemented
- ✅ 45 CFR 164.308(a) - Administrative safeguards

**Compliance Tests:**
```
TEST 1: Audit Logging (164.312(b))
[ ] All API access is logged
[ ] Audit logs include user, action, timestamp
[ ] PHI access is tracked
[ ] Logs are tamper-proof (immutable)
[ ] Retention is >= 6 years

TEST 2: Access Controls (164.312(a))
[ ] Authentication is required
[ ] Credentials are never logged
[ ] Sessions timeout after inactivity
[ ] Passwords are hashed and salted
[ ] MFA is supported

TEST 3: Encryption (164.312(d))
[ ] Data in transit uses HTTPS
[ ] Data at rest is encrypted
[ ] Encryption keys are managed
[ ] Key rotation is implemented
[ ] PHI fields are encrypted
```

**Validation:**
```bash
# Check audit logging
docker exec credentialmate-postgres psql -U credentialmate -d credentialmate_prod \
  -c "SELECT COUNT(*) FROM audit_logs;"

# Check user access logs
SELECT user_id, action, resource, timestamp FROM audit_logs
  WHERE created_at > NOW() - INTERVAL '24 hours'
  ORDER BY created_at DESC LIMIT 100;
```

### 5.3 Data Security Validation

**Test Objectives:**
- ✅ No secrets in codebase
- ✅ Environment variables are used for sensitive data
- ✅ Database credentials are protected
- ✅ API keys are rotated

**Security Tests:**
```
TEST 1: Secrets Management
[ ] No AWS keys in code
[ ] No database passwords in commits
[ ] No JWT secrets in repository
[ ] All sensitive data uses environment variables
[ ] Secrets Manager is configured

TEST 2: Credential Protection
[ ] Database passwords are hashed
[ ] API keys are stored securely
[ ] JWT tokens are signed
[ ] Token expiration is enforced
[ ] Refresh tokens are rotated

TEST 3: Network Security
[ ] HTTPS is enforced (no HTTP)
[ ] SSL/TLS version is current
[ ] SSL certificate is valid
[ ] CORS is properly configured
[ ] CSP headers are set
```

---

## Phase 6: Smoke Test Execution Plan

### 6.1 Test Sequence

```
STAGING ENVIRONMENT:
1. Pre-deployment checks (30 min)
2. Notification system tests (45 min)
3. Contract drift validation (15 min)
4. Database backup/restore tests (30 min)
5. Compliance checks (20 min)
   → Total: ~2 hours

PRODUCTION ENVIRONMENT:
1. Health checks (15 min)
2. Key transaction tests (30 min)
3. Monitoring validation (15 min)
4. Rollback procedure verification (15 min)
   → Total: ~1.5 hours
```

### 6.2 Success Criteria

**All Phase must pass:**
- ✅ Contract drift: 0 issues
- ✅ All tests: 100% passing
- ✅ Compliance: Full compliance
- ✅ Performance: No regressions
- ✅ Monitoring: All alerts working
- ✅ Logging: Complete audit trail

### 6.3 Rollback Plan

**If any validation fails:**
1. Stop the deployment
2. Revert to previous commit
3. Investigate root cause
4. Log issue in ISSUES_LOG.csv
5. Fix and retry deployment

---

## Phase 7: Post-Deployment Monitoring

### 7.1 24-Hour Monitoring Plan

**What to Monitor:**
```
ERROR RATES:
- 5xx errors should be <0.1%
- 4xx errors should be <1%
- Notification failures should be <5%

PERFORMANCE:
- API latency should be <500ms (p95)
- Database queries should be <100ms (p95)
- Email delivery should be <5 minutes
- Notification processing should be <1 second

RELIABILITY:
- No critical alerts triggered
- All health checks passing
- Backup/restore working
- Audit logging capturing events
```

**Monitoring Tools:**
```bash
# Prometheus dashboard
curl http://localhost:9090

# Grafana dashboards
http://localhost:3000

# Application logs
docker logs credentialmate-backend

# Database logs
docker exec credentialmate-postgres tail /var/log/postgresql/*.log
```

### 7.2 Escalation Procedure

**Critical Issues:**
- Page on-call engineer immediately
- Create CRITICAL issue in ISSUES_LOG.csv
- Execute rollback if needed
- Document incident thoroughly

**High Priority Issues:**
- Create HIGH issue in ISSUES_LOG.csv
- Schedule fix for next deployment
- Monitor for workarounds
- Update stakeholders

---

## Validation Checklist

### Pre-Deployment
- [ ] All code is merged to master
- [ ] All tests passing locally
- [ ] No merge conflicts remaining
- [ ] Contract drift check passes
- [ ] No secrets in commits
- [ ] Documentation is updated

### Staging Deployment
- [ ] Staging environment is prepared
- [ ] Backup of current staging taken
- [ ] New code deployed
- [ ] Database migrations applied
- [ ] Email templates configured
- [ ] APScheduler initialized

### Staging Validation
- [ ] All phase 1-7 tests passing
- [ ] Performance metrics acceptable
- [ ] No regressions detected
- [ ] Compliance checks passing
- [ ] Monitoring is active

### Production Deployment
- [ ] Production backup taken (CM-YYYYMMDD-HHMM-pre-deployment.dump)
- [ ] Maintenance window announced
- [ ] Load balancer reconfigured
- [ ] New code deployed
- [ ] Database migrations applied
- [ ] Health checks passing

### Production Validation
- [ ] Health endpoints responding
- [ ] Key transactions working
- [ ] Notifications delivering
- [ ] Audit logging active
- [ ] Monitoring alerting correctly
- [ ] No errors in logs

### Post-Deployment
- [ ] 24-hour monitoring complete
- [ ] No critical issues found
- [ ] Performance stable
- [ ] Users reporting no problems
- [ ] Backup verified
- [ ] Session closed with success

---

## Session Information

**Session ID**: 20251112-234525
**Started**: 2025-11-12 23:45:25
**Duration**: Estimated 4-5 hours total
**Tracking**: All actions logged to SESSIONS.csv
**Status**: Ready for execution

---

**Created**: 2025-11-12
**Prepared by**: Claude Code (DevOps)
**Last Updated**: 2025-11-12 23:50:00

