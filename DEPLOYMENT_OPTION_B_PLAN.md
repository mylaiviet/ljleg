# Deployment Option B: Deploy Without Email (SES Later)
**Session**: 20251112-DEPLOY-A
**Date**: 2025-11-12
**Decision**: Deploy with EMAIL_ENABLED=false, add SES in follow-up
**Governance**: TDD + CSV-first ✅

---

## Deployment Strategy

**Why Option B?**
- AWS SES sandbox exit requires 24-48 hour approval
- All other features ready to deploy NOW
- Email service gracefully handles disabled state (logs instead of sending)
- Can enable SES in 1-hour follow-up deployment later

---

## Phase 1: AWS Secrets Manager ✅ COMPLETE

- [x] Generated Fernet encryption key
- [x] Created production secret with 5 keys
- [x] Configured EC2 IAM role
- [x] Updated CHANGES_LOG.csv (CHG-DEPLOY-001 to CHG-DEPLOY-003)
- [x] Updated SESSIONS.csv with checkpoint

**Time**: 30 minutes
**Status**: ✅ COMPLETE

---

## Phase 2: AWS SES ⏭️ SKIPPED

- [ ] Domain verification (credentialmate.com)
- [ ] DNS records (DKIM, SPF, DMARC)
- [ ] Sandbox exit request
- [ ] Configuration set creation

**Status**: DEFERRED to follow-up deployment
**Workaround**: Deploy with `EMAIL_ENABLED=false`

---

## Phase 3: Build & Test (IN PROGRESS)

### 3.1 Backend Tests (TDD Validation)
**Status**: ⏳ RUNNING
**Command**: `pytest tests/test_*.py`

Expected: All tests PASS (or document failures)

### 3.2 Build Docker Images
**Backend**:
```bash
docker build -f backend/Dockerfile.prod \
  -t credentialmate-backend:20251112 \
  -t credentialmate-backend:latest \
  backend/
```

**Frontend**:
```bash
docker build -f frontend/Dockerfile.prod \
  --build-arg NEXT_PUBLIC_API_URL=https://www.credentialmate.com/api \
  -t credentialmate-frontend:20251112 \
  -t credentialmate-frontend:latest \
  frontend/
```

### 3.3 Verify Docker Images (TDD VERIFY)
```bash
# Verify frontend API URL
docker run --rm credentialmate-frontend:latest \
  sh -c 'echo $NEXT_PUBLIC_API_URL'
# Expected: https://www.credentialmate.com/api

# Verify no localhost references
docker run --rm credentialmate-frontend:latest \
  sh -c 'grep -r "localhost:8000" /app/.next || echo "✅ OK"'
# Expected: ✅ OK
```

### 3.4 Save Images for Transfer
```bash
docker save credentialmate-backend:latest | gzip > credentialmate-backend-20251112.tar.gz
docker save credentialmate-frontend:latest | gzip > credentialmate-frontend-20251112.tar.gz
```

---

## Phase 4: Production Deployment

### 4.1 Check Database Migration Status
**SSH to EC2**: `ssh -i ~/.ssh/credentialmate-key.pem ubuntu@13.217.16.65`

```bash
cd /opt/credentialmate
docker exec credentialmate-backend-prod alembic current
# Compare with local: 11d8c9984bc6
```

### 4.2 Create Database Backup
```bash
# Create RDS snapshot
aws rds create-db-snapshot \
  --db-instance-identifier credentialmate-db \
  --db-snapshot-identifier pre-deploy-20251112
```

### 4.3 Transfer Docker Images
```bash
# On local machine
scp -i ~/.ssh/credentialmate-key.pem \
  credentialmate-backend-20251112.tar.gz \
  ubuntu@13.217.16.65:/tmp/

scp -i ~/.ssh/credentialmate-key.pem \
  credentialmate-frontend-20251112.tar.gz \
  ubuntu@13.217.16.65:/tmp/
```

### 4.4 Update Production Environment Variables
**On EC2**:
```bash
cd /opt/credentialmate

# Backup current .env
cp backend/.env backend/.env.backup-20251112

# Add new variables
cat >> backend/.env <<'EOF'

# AWS Secrets Manager (Phase 1 complete)
AWS_SECRETS_MANAGER_ENABLED=false  # TODO: Enable after backend code update
SECRET_NAME=credentialmate/production/secrets
AWS_REGION=us-east-1

# Email Service (Phase 2 - DISABLED)
EMAIL_ENABLED=false
EMAIL_PROVIDER=aws_ses
AWS_SES_REGION=us-east-1
AWS_SES_FROM_EMAIL=noreply@credentialmate.com
AWS_SES_FROM_NAME=CredentialMate
AWS_SES_REPLY_TO=support@credentialmate.com
AWS_SES_RATE_LIMIT=14
EMAIL_RETRY_ATTEMPTS=3
EMAIL_RETRY_DELAY_SECONDS=60
EMAIL_MAX_SIZE_MB=10

# Rate Limiting (HIPAA-002)
RATE_LIMIT_ENABLED=true
RATE_LIMIT_LOGIN_ATTEMPTS=5
RATE_LIMIT_LOGIN_WINDOW=900

# Encryption (use from Secrets Manager later)
# ENCRYPTION_KEY will be loaded from Secrets Manager when AWS_SECRETS_MANAGER_ENABLED=true
EOF
```

### 4.5 Load Docker Images
```bash
docker load < /tmp/credentialmate-backend-20251112.tar.gz
docker load < /tmp/credentialmate-frontend-20251112.tar.gz

# Verify images
docker images | grep credentialmate
```

### 4.6 Run Database Migrations
```bash
# Stop containers
docker-compose -f docker-compose.prod.yml down

# Run migrations
docker run --rm \
  --env-file backend/.env \
  credentialmate-backend:latest \
  alembic upgrade head

# Verify migration
docker run --rm \
  --env-file backend/.env \
  credentialmate-backend:latest \
  alembic current
# Expected: 11d8c9984bc6 (head)
```

### 4.7 Seed CME Reference Data
```bash
docker run --rm \
  --env-file backend/.env \
  credentialmate-backend:latest \
  python -m app.scripts.populate_cme_data
```

### 4.8 Deploy New Containers
```bash
# Tag images as latest
docker tag credentialmate-backend:20251112 credentialmate-backend:latest
docker tag credentialmate-frontend:20251112 credentialmate-frontend:latest

# Start containers
docker-compose -f docker-compose.prod.yml up -d

# Watch logs
docker-compose -f docker-compose.prod.yml logs -f
```

---

## Phase 5: Post-Deployment Verification (TDD)

### 5.1 Health Checks
```bash
# Backend
curl -f https://www.credentialmate.com/api/health
# Expected: {"status":"healthy"}

# Frontend
curl -f https://www.credentialmate.com/
# Expected: 200 OK
```

### 5.2 Feature Testing

#### Login Flow
1. Navigate to https://www.credentialmate.com
2. Log in with test account
3. Verify dashboard loads

#### HIPAA Features
1. Test rate limiting (6 failed logins)
2. Test inactivity timeout (15 minutes)
3. Verify security headers in browser DevTools

#### CME Compliance
1. Navigate to Compliance Dashboard
2. Verify state requirements load
3. Check compliance calculations

#### Password Reset
1. Click "Forgot Password"
2. Enter email
3. **Expected**: Token generated, logged (email NOT sent - EMAIL_ENABLED=false)
4. Check backend logs for password reset token

#### Document Upload
1. Upload test document
2. Verify classification works
3. Check S3 bucket for file

### 5.3 Verify Email Service Disabled
```bash
# Check backend logs
docker logs credentialmate-backend-prod | grep "EMAIL_ENABLED"
# Expected: EMAIL_ENABLED=false or similar log

# Try password reset
# Expected: Token generated, logged, NO email sent
```

---

## Features Available After Deployment

### ✅ Working Features:
1. Authentication & Authorization
2. HIPAA Compliance (security headers, encryption, audit logging)
3. Rate Limiting (5 attempts / 15 min)
4. Session Management (15-min timeout)
5. CME Compliance Tracking
6. License Management
7. Document Upload & Classification
8. Compliance Dashboard
9. Password Reset Token Generation (email NOT sent)

### ⏳ Deferred Features:
1. Email Notifications (requires SES sandbox exit)
2. Password Reset Emails
3. License Expiration Emails
4. CME Deadline Emails
5. Compliance Alert Emails

---

## Follow-Up Deployment (After SES Approved)

**Estimated Time**: 1 hour

### Steps:
1. Complete AWS SES setup (domain verification, sandbox exit)
2. Update backend/.env: `EMAIL_ENABLED=true`
3. Restart backend container: `docker-compose -f docker-compose.prod.yml restart backend`
4. Test email sending
5. Update CHANGES_LOG.csv
6. Update SESSIONS.csv

---

## Rollback Plan

If deployment fails:

```bash
# Stop new containers
docker-compose -f docker-compose.prod.yml down

# Restore backup images (from previous deployment)
BACKUP_TAG="backup-$(date +%Y%m%d)"
docker tag credentialmate-backend:$BACKUP_TAG credentialmate-backend:latest
docker tag credentialmate-frontend:$BACKUP_TAG credentialmate-frontend:latest

# Rollback database migration
docker run --rm \
  --env-file backend/.env.backup-20251112 \
  credentialmate-backend:latest \
  alembic downgrade -1

# Start old containers
docker-compose -f docker-compose.prod.yml up -d

# Verify
curl -f https://www.credentialmate.com/api/health
```

---

## Governance Updates Required

### CHANGES_LOG.csv:
- CHG-DEPLOY-004: Docker image builds
- CHG-DEPLOY-005: Database migrations
- CHG-DEPLOY-006: Production deployment
- CHG-DEPLOY-007: Email service disabled (deferred)

### SESSIONS.csv:
- Update with Phase 3-5 completion
- Log deployment timestamp
- Note EMAIL_ENABLED=false decision

### KNOWLEDGE_BASE.csv:
- KB-066: Option B deployment strategy
- KB-067: Email service graceful degradation

---

## Current Status

**Phase 1**: ✅ COMPLETE (AWS Secrets Manager)
**Phase 2**: ⏭️ SKIPPED (AWS SES - deferred)
**Phase 3**: ⏳ IN PROGRESS (Tests running, Docker builds next)
**Phase 4**: ⏳ PENDING (Deployment to EC2)
**Phase 5**: ⏳ PENDING (Post-deployment verification)

**Governance**: ✅ TDD + CSV-first maintained
**Blockers**: None
**Ready to Deploy**: Pending test results

---

**Document Version**: 1.0
**Last Updated**: 2025-11-12 10:45:00
**Session**: 20251112-DEPLOY-A
