# Production Deployment Procedure - Zero Downtime

**Document Version**: 1.0
**Effective Date**: 2025-11-12
**Last Updated**: 2025-11-12 23:55:00

---

## Overview

This document provides step-by-step procedures for deploying to production with **zero downtime** using blue-green deployment strategy.

### Deployment Scope
- **What's Deploying**: NOTIF-001 Phase 3 + DRIFT-001 + TRK-12214426 (merged)
- **Downtime Target**: 0 minutes (zero downtime)
- **Rollback Time**: <5 minutes
- **Estimated Execution**: 1-1.5 hours total
- **Success Criteria**: All 7 validation phases passing, no critical errors in first 24 hours

---

## Pre-Deployment Phase (15 minutes before window)

### 1. Verify All Prerequisites

```bash
# 1. Confirm code is merged and tested
cd /c/credentialmate
git log -1 --oneline  # Should show latest commit on master
git status  # Should be clean

# 2. Verify database connection
docker exec credentialmate-postgres pg_isready -U credentialmate -d credentialmate_dev

# 3. Check Docker images available
docker images | grep -E "credentialmate-postgres|CM-"

# 4. Verify backups exist
ls -lh backups/CM-*pre-deployment*.dump | tail -3
```

**Expected Output:**
```
✓ Latest commit visible on master
✓ Git status: clean (no uncommitted changes)
✓ Database: accepting connections
✓ Docker images: available with CM naming
✓ Backups: present with today's date
```

### 2. Create Pre-Deployment Production Backup

```bash
# Create timestamped backup following CM convention
cd /c/credentialmate
TIMESTAMP=$(date +%Y%m%d-%H%M)

# Create backup (adjust database name for production)
docker exec credentialmate-postgres pg_dump \
  -U credentialmate \
  -Fc \
  credentialmate_prod > "backups/CM-$TIMESTAMP-pre-deployment.dump"

# Verify backup
ls -lh "backups/CM-$TIMESTAMP-pre-deployment.dump"

# Expected output: File size > 100MB
```

### 3. Tag Current Production Image as Rollback Point

```bash
# Ensure CM-CURRENT-PROD exists
docker tag credentialmate-postgres:latest credentialmate-postgres:CM-CURRENT-PROD

# Create CM-ROLLBACK-SAFE tag pointing to current production
docker tag credentialmate-postgres:CM-CURRENT-PROD \
  credentialmate-postgres:CM-ROLLBACK-SAFE

# Verify tags
docker images | grep -E "CM-CURRENT-PROD|CM-ROLLBACK-SAFE"
```

### 4. Notify Stakeholders

```
MESSAGE TO SEND:
"Production deployment scheduled:
- Window: [TIME RANGE]
- Duration: 1-1.5 hours (zero downtime)
- Changes: Notification system Phase 3 + API governance
- Monitoring: 24-hour post-deployment verification
- Rollback: Automatic if critical issues detected"
```

---

## Blue-Green Deployment Phase (Main Deployment)

### Current State (BLUE)
```
┌─────────────────────────┐
│   PRODUCTION (BLUE)     │
├─────────────────────────┤
│ Current deployment      │
│ Handling live traffic   │
│ Must remain stable      │
└─────────────────────────┘
```

### Deployment Strategy

#### Step 1: Deploy to Staging Environment (GREEN)

```bash
# This happens in parallel - production continues running

# 1. Update code to latest master
cd /c/credentialmate
git pull origin master

# 2. Run database migrations on staging
export DATABASE_URL="postgresql://credentialmate:credentialmate@localhost:5432/credentialmate_staging"
cd backend
alembic upgrade head

# 3. Build new container image
docker build -t credentialmate-backend:CM-$(date +%Y%m%d-%H%M) .

# 4. Tag as new production candidate
docker tag credentialmate-backend:CM-$(date +%Y%m%d-%H%M) \
  credentialmate-backend:CM-READY-FOR-PROD
```

#### Step 2: Run Smoke Tests on GREEN (Staging)

```bash
# Start staging environment with new code
export DATABASE_URL="postgresql://credentialmate:credentialmate@localhost:5432/credentialmate_staging"

# Run all validation tests (from DEPLOYMENT_VALIDATION_PLAN.md)
cd /c/credentialmate

# Test 1: Contract drift check
python scripts/check_contract_drift.py
# Expected: "Contract Drift Check PASSED"

# Test 2: Notification system
python -m pytest backend/tests/test_notification_admin_api.py -v
# Expected: All tests pass

# Test 3: Email service
python -m pytest backend/tests/ -k "email" -v
# Expected: All tests pass

# Test 4: APScheduler integration
python -m pytest backend/tests/ -k "scheduler" -v
# Expected: All tests pass

# Test 5: SNS webhooks
python -m pytest backend/tests/ -k "webhook" -v
# Expected: All tests pass

# Test 6: Database operations
python -m pytest backend/tests/ -k "database" -v
# Expected: All tests pass

# Test 7: Compliance checks
python scripts/check_contract_drift.py
python scripts/check_service_dependencies.py
# Expected: All pass
```

**Success Criteria:**
- All tests pass ✅
- No critical errors ✅
- Response times acceptable ✅
- Database migrations successful ✅

#### Step 3: Switch Traffic from BLUE to GREEN (0 Downtime)

```bash
# This is the critical moment - happens in seconds
# Production traffic switches without any downtime

# 1. Verify GREEN is fully ready
curl http://localhost:8001/api/healthz  # GREEN staging instance
# Expected: 200 OK with health status

# 2. Update load balancer / DNS (depending on setup)
# If using AWS ELB:
aws elb set-instance-health \
  --load-balancer-name credentialmate-prod \
  --instances i-0c0ab2d5900615cd6 \
  --state InService

# If using reverse proxy (nginx/HAProxy):
# Update upstream to point to new container
# Reload proxy configuration without restart

# If using Docker Swarm / Kubernetes:
# Update service definition to new image
# Gradual rollout with health checks

# 3. Verify traffic is flowing to new version
curl https://www.credentialmate.com/api/system/version
# Expected: New version number visible
```

#### Step 4: Keep BLUE Running as Instant Rollback

```bash
# CRITICAL: Do NOT stop BLUE immediately
# Keep it running for minimum 30 minutes

# Monitor GREEN in production
# If critical issues: switch back to BLUE instantly
docker-compose up -d backend  # Start with CM-ROLLBACK-SAFE image
# Takes < 30 seconds to restore
```

---

## Post-Deployment Phase (Immediate)

### Phase 1: Health Checks (First 5 minutes)

```bash
# Health endpoint check
curl https://www.credentialmate.com/api/healthz
# Expected: 200 OK

# Database connectivity check
curl -H "Authorization: Bearer $ADMIN_JWT" \
  https://www.credentialmate.com/api/admin/health
# Expected: 200 OK with database status

# API version check
curl https://www.credentialmate.com/api/system/version
# Expected: 200 OK with updated version

# Check logs for critical errors
docker logs credentialmate-backend 2>&1 | grep -i "error\|fatal\|critical"
# Expected: No critical errors
```

### Phase 2: Transaction Tests (5-15 minutes)

```bash
# Authentication test
curl -X POST https://www.credentialmate.com/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email": "test@example.com", "password": "password"}'
# Expected: 200 or 401 (authentication working)

# Notification queue status
curl -H "Authorization: Bearer $ADMIN_JWT" \
  https://www.credentialmate.com/api/notifications/queue
# Expected: 200 OK with queue data

# Send test email
curl -X POST https://www.credentialmate.com/api/notifications/test-email \
  -H "Authorization: Bearer $ADMIN_JWT" \
  -H "Content-Type: application/json" \
  -d '{
    "recipient": "admin@test.com",
    "template": "PASSWORD_RESET",
    "variables": {"reset_url": "https://example.com/reset"}
  }'
# Expected: 200 OK or 202 Accepted

# Check audit logging
docker exec credentialmate-postgres psql -U credentialmate -d credentialmate_prod \
  -c "SELECT COUNT(*) FROM audit_logs WHERE created_at > NOW() - INTERVAL '5 minutes';"
# Expected: > 0 (recent audit entries)
```

### Phase 3: Monitor Key Metrics (15-30 minutes)

```bash
# Check Prometheus metrics
curl http://localhost:9090/api/v1/query?query=http_requests_total
# Expected: Request counts updating

# Check notification metrics
curl http://localhost:9090/api/v1/query?query=notifications_queue_depth
# Expected: Metrics available

# Check database performance
docker exec credentialmate-postgres psql -U credentialmate -d credentialmate_prod \
  -c "SELECT avg(extract(epoch FROM now() - pg_stat_statements.query_start)) \
      FROM pg_stat_statements LIMIT 10;"
# Expected: < 100ms average query time
```

### Phase 4: Error Rate Check

```bash
# Check error logs
docker logs credentialmate-backend 2>&1 | tail -100 | grep -c "ERROR"
# Expected: < 5 errors in last 100 log entries

# Check database errors
docker exec credentialmate-postgres psql -U credentialmate -d credentialmate_prod \
  -c "SELECT COUNT(*) FROM audit_logs WHERE status = 'FAILED' \
      AND created_at > NOW() - INTERVAL '10 minutes';"
# Expected: < 5 failed operations
```

---

## Rollback Procedure (If Needed)

### Automatic Rollback (If enabled)

```bash
# If any health check fails, trigger automatic rollback
# Set up health check webhook:

# 1. Continuous monitoring
while true; do
  HEALTH=$(curl -s https://www.credentialmate.com/api/healthz)
  if [ $? -ne 0 ]; then
    echo "Health check FAILED - Triggering rollback"
    TRIGGER_ROLLBACK=true
    break
  fi
  sleep 30
done
```

### Manual Rollback (If needed)

```bash
# Step 1: Stop current production
docker-compose stop backend

# Step 2: Switch back to previous version
docker tag credentialmate-postgres:CM-ROLLBACK-SAFE \
  credentialmate-postgres:CM-CURRENT-PROD

# Step 3: Restart with previous version
docker-compose up -d backend

# Step 4: Verify rollback successful
curl https://www.credentialmate.com/api/healthz
# Expected: 200 OK

# Step 5: Update DNS/load balancer back to BLUE
# (if not automated)

# Step 6: Notify stakeholders of rollback
# Include incident number and reason
```

**Rollback Completion Time**: < 5 minutes from detection to full restoration

---

## 24-Hour Monitoring Plan

### Hour 1: Intensive Monitoring
- Check every 5 minutes: Health endpoints
- Monitor: Error rates, database performance
- Watch: Application logs for warnings

### Hours 2-6: Standard Monitoring
- Check every 15 minutes: Health endpoints
- Monitor: Transaction success rates
- Watch: Email delivery rates, notification queue depth

### Hours 7-24: Regular Monitoring
- Check every 1 hour: Health endpoints
- Monitor: Daily error counts
- Watch: User impact and complaints
- Verify: Backup/restore working

### Escalation Triggers

**Critical Issues** (Page on-call immediately):
- Health endpoints return 5xx errors
- Database connection failures
- Email delivery failures > 10%
- Notification processing failures
- Audit logging not functioning

**High Priority Issues** (Fix in next 2 hours):
- Performance degradation > 25%
- Error rate > 1%
- Data inconsistencies detected
- Authentication failures

**Standard Issues** (Fix before next deployment):
- Minor performance issues
- Warning messages in logs
- Non-critical feature issues

---

## Deployment Checklist

### Pre-Deployment (15 min before)
- [ ] All code merged to master
- [ ] Database backup created (CM naming)
- [ ] Docker images tagged
- [ ] Stakeholders notified
- [ ] Rollback procedure tested

### Deployment (During window)
- [ ] GREEN staging tests pass
- [ ] All validation phases pass
- [ ] Traffic switched to GREEN
- [ ] BLUE kept running as rollback
- [ ] Logs monitored

### Post-Deployment (Immediate)
- [ ] Health checks pass
- [ ] Transaction tests successful
- [ ] Key metrics updating
- [ ] Error rates acceptable
- [ ] Audit logging active

### 24-Hour Monitoring
- [ ] Hour 1: Intensive checks
- [ ] Hours 2-6: Standard monitoring
- [ ] Hours 7-24: Regular monitoring
- [ ] All systems stable

---

## Emergency Contacts

**For Critical Production Issues:**
- On-call Engineer: [Contact info]
- DevOps Team: [Contact info]
- Incident Commander: [Contact info]

**Escalation Path:**
1. On-call engineer notified
2. Incident created in ISSUES_LOG.csv
3. If unresolved in 15 min → page team lead
4. If unresolved in 30 min → page director

---

## Success Criteria for Deployment

✅ **All of the following must be true:**

1. **Functionality**
   - All health endpoints responding
   - Authentication working
   - Notification system processing
   - Audit logging capturing events

2. **Performance**
   - API latency < 500ms (p95)
   - Database queries < 100ms (p95)
   - Error rate < 0.5%

3. **Stability**
   - No critical errors in logs
   - No data corruption detected
   - Backup/restore working
   - No user complaints in first hour

4. **Compliance**
   - Audit logging active
   - No PII leaks detected
   - Security headers present
   - Rate limiting working

---

## Post-Deployment Sign-Off

**Deployment Approved By**: [Name]
**Timestamp**: [Date/Time]
**Notes**:

```
All validation phases PASSED
Zero downtime deployment executed
24-hour monitoring plan activated
Ready for production use ✅
```

---

**Document Owner**: DevOps Team
**Last Reviewed**: 2025-11-12
**Next Review**: 2025-11-26 (Post-2 week stability period)
