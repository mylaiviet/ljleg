# Deployment Option A: Full Deployment Checklist
**Date**: 2025-11-12
**Session**: 20251112-DEPLOY-A
**Strategy**: Full deployment with all features enabled
**Governance**: TDD + CSV-first at every step

---

## Pre-Deployment Prerequisites ✅

### AWS Access Verification
- [x] AWS CLI configured: Account 051826703172
- [x] Current IAM user: `credentialmate-bedrock`
- [ ] **BLOCKER**: IAM user needs SES permissions
- [ ] Secrets Manager access verified
- [ ] EC2 SSH access verified

### Critical Blockers to Resolve First

#### 1. AWS SES Setup (CRITICAL - 24-48 hours lead time)
**Current Status**: ❌ Not configured
**Required Actions**:
- [ ] Create/use IAM user with SES permissions
- [ ] Verify domain: credentialmate.com
- [ ] Add DNS records (DKIM, SPF, DMARC)
- [ ] Request sandbox exit (24-48 hour approval)
- [ ] Sign HIPAA BAA with AWS
- [ ] Create configuration set: credentialmate-production
- [ ] Test email sending from sandbox

**Timeline**: 24-48 hours for sandbox exit approval
**Impact if skipped**: Email features completely non-functional

#### 2. AWS Secrets Manager Setup (CRITICAL)
**Current Status**: ❌ Not configured
**Required Actions**:
- [ ] Generate encryption key (Fernet)
- [ ] Create secret: credentialmate/production/secrets
- [ ] Store DATABASE_PASSWORD, SECRET_KEY, ENCRYPTION_KEY
- [ ] Update IAM role for EC2 to access secrets
- [ ] Test secret retrieval from EC2

**Timeline**: 1-2 hours
**Impact if skipped**: Encryption service fails, insecure config

#### 3. Production Database Migration Status
**Current Status**: ⚠️ Unknown
**Required Actions**:
- [ ] SSH to production EC2
- [ ] Check current Alembic version
- [ ] Compare with local: 11d8c9984bc6
- [ ] Create database backup before migration

**Timeline**: 15 minutes
**Impact if skipped**: Runtime errors, data corruption

---

## Decision Point 🚨

**RECOMMENDATION**: Cannot proceed with Option A until AWS SES sandbox exit is approved.

**Choose One:**

### Path 1: Wait for SES Approval (Option A - Full)
- Request SES sandbox exit now (24-48 hours)
- Set up Secrets Manager while waiting
- Deploy after SES approved
- **Timeline**: 2-3 days total

### Path 2: Deploy Without Email Now (Option B - Partial)
- Deploy all features except email (EMAIL_ENABLED=false)
- Set up Secrets Manager only
- Deploy in 2-3 hours
- Enable email in follow-up deployment after SES approved
- **Timeline**: 2-3 hours now, 1 hour later

### Path 3: Prepare Only (Option C)
- Resolve blockers without deploying
- Commit all local changes
- Deploy when ready (user decides timing)
- **Timeline**: 1-2 hours prep work

---

## Recommendation

**Switch to Option B (Partial Deployment)** because:

1. ✅ Can deploy immediately (2-3 hours)
2. ✅ All critical features work (HIPAA, CME, password reset)
3. ✅ Email notifications deferred until SES approved
4. ✅ Lower risk (no dependency on external approval)
5. ✅ Follow-up deployment simple (change 1 env var)

**User Decision Required**:
- Proceed with Option B (recommended)?
- Or wait 24-48 hours for SES approval (Option A)?
- Or prepare only (Option C)?

---

## If Proceeding with Option B

### Phase 1: Local Preparation (30 min)
- [ ] Log session start to SESSIONS.csv
- [ ] Commit local changes to feature branch
- [ ] Run all backend tests (pytest)
- [ ] Build Docker images locally
- [ ] Verify API URLs in images
- [ ] Save images as tar files

### Phase 2: AWS Secrets Manager Setup (1 hour)
- [ ] Generate Fernet encryption key
- [ ] Create secret in Secrets Manager
- [ ] Update IAM role permissions
- [ ] Test secret retrieval
- [ ] Document in CHANGES_LOG.csv

### Phase 3: Production Preparation (30 min)
- [ ] SSH to EC2
- [ ] Check current migration status
- [ ] Create database backup
- [ ] Update environment variables
- [ ] Document in SESSIONS.csv

### Phase 4: Deployment (30 min)
- [ ] Transfer Docker images to EC2
- [ ] Load images
- [ ] Stop containers
- [ ] Run migrations (with TDD validation)
- [ ] Start new containers
- [ ] Verify health checks

### Phase 5: Post-Deployment Testing (30 min)
- [ ] Test login flow
- [ ] Test HIPAA features (rate limiting, timeout)
- [ ] Test CME compliance
- [ ] Test password reset (email logs only)
- [ ] Monitor resource usage
- [ ] Document results in CHANGES_LOG.csv

### Phase 6: Governance Completion (15 min)
- [ ] Update SESSIONS.csv with deployment results
- [ ] Update CHANGES_LOG.csv with all changes
- [ ] Create deployment summary document
- [ ] Tag Docker images with deployment timestamp
- [ ] Commit governance files

---

## CSV-First Governance Checkpoints

Throughout deployment, update CSVs at these checkpoints:

1. **Session Start**: Log to SESSIONS.csv
2. **Pre-deployment**: Log blockers discovered
3. **Infrastructure changes**: Log AWS resource creation
4. **Code commits**: Log all git commits
5. **Build phase**: Log Docker image builds
6. **Migration**: Log database changes
7. **Deployment**: Log container updates
8. **Verification**: Log test results
9. **Session End**: Log final status

---

## Rollback Plan

If deployment fails at any point:

1. Stop new containers
2. Restore backup Docker images
3. Rollback database migration
4. Start old containers
5. Document failure in SESSIONS.csv
6. Create incident report

**Rollback tested**: ✅ Documented in investigation report

---

**Awaiting User Decision**: Option A (wait for SES) or Option B (deploy now)?
