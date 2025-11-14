# EC2 Deployment Quick Start Guide

**Status**: READY FOR EXECUTION
**Preparation Date**: 2025-11-11
**Session**: 20251111-XXXXXX
**Estimated Time**: 30-45 minutes

---

## TL;DR

```bash
# 1. Verify pre-deployment tests
DATABASE_URL="postgresql://test:test@localhost:5432/test" \
  pytest backend/tests/test_deployment_ec2.py -v

# 2. Run deployment
bash infrastructure/deploy-ec2-production.sh

# 3. When prompted, enter EC2 IP: <your-ec2-ip>

# 4. Monitor and wait ~20-28 minutes

# 5. Run post-deployment tests
DEPLOY_TEST_BACKEND_URL="http://<EC2-IP>:8001" \
DEPLOY_TEST_FRONTEND_URL="http://<EC2-IP>:3001" \
  pytest backend/tests/test_deployment_integration.py -v

# 6. Test manually
# Navigate to http://<EC2-IP>:3000
# Login: admin@test.com / test1234
```

---

## Prerequisites

✅ **Before Running Deployment**:
- [ ] Docker images built locally (`credentialmate-backend:latest`, `credentialmate-frontend:latest`)
- [ ] SSH key available: `infrastructure/terraform/credentialmate-key-new.pem`
- [ ] EC2 instance running and accessible via SSH
- [ ] RDS database running (credentials in AWS Secrets Manager)
- [ ] Security group allows inbound SSH, HTTP, HTTPS

**Verify Docker images**:
```bash
docker images | grep credentialmate
# Should show:
# credentialmate-backend    latest    1.35GB
# credentialmate-frontend   latest    1.6GB
```

---

## 8-Phase Deployment

### Phase 1: Pre-Deployment Validation (2 min)
```
✅ Docker images exist locally
✅ SSH credentials available
✅ Environment templates present
✅ Security configuration validated
```

### Phase 2: Transfer Docker Images (5-10 min)
```
Saves images to tar files
Transfers to EC2 via SCP
Cleans up local tar files
```

### Phase 3: Load & Start Containers (3-5 min)
```
Loads images from tar files
Starts backend container on port 8001
Starts frontend container on port 3001
```

### Phase 4: Database Migrations (1-2 min)
```
Runs alembic upgrade head
Applies all pending migrations to RDS
```

### Phase 5: Seed Test Users (2-3 min)
```
Creates 14 test user accounts
Admin: admin@test.com / test1234
Provider: provider@test.com / test1234
```

### Phase 6: Health Check Verification (1 min)
```
Tests backend /healthz endpoint
Tests frontend accessibility
```

### Phase 7: Document Upload Test (2 min)
**ISSUE-029 REGRESSION TEST**
```
Tests /api/upload/parse-document endpoint
Verifies NOT returning 400 error
```

### Phase 8: Login Test (1 min)
```
Tests authentication with seeded admin user
Verifies JWT token generation
```

---

## Files Reference

### Documentation
- `docs/governance/DEPLOYMENT_GOVERNANCE.md` - Complete governance standards
- `.orchestration/DEPLOYMENT_SESSION_20251111.md` - Session details and progress
- `DEPLOYMENT_QUICK_START.md` - This file

### Automation
- `infrastructure/deploy-ec2-production.sh` - Main deployment script
- `docker-compose.prod.yml` - Production container configuration

### Tests
- `backend/tests/test_deployment_ec2.py` - 21 pre-deployment tests
- `backend/tests/test_deployment_integration.py` - 16 integration tests

### Configuration
- `backend/.env.example` - Backend environment template
- `frontend/.env.example` - Frontend environment template

### Database
- `backend/alembic/versions/*.py` - Migration files
- `scripts/seed_all.py` - Master seed script

---

## EC2 Information

**Instance ID**: i-0fcc9ea83f268fbb6
**IP Address**: 54.165.92.145 (or elastic IP: [REDACTED-PUBLIC-IP])
**SSH Key**: `infrastructure/terraform/credentialmate-key-new.pem`
**SSH User**: ec2-user
**Repository Path**: `/opt/credentialmate`

**Port Mappings**:
- Backend API: 8001 → 8000 (internal)
- Frontend: 3001 → 3000 (internal)
- Database: RDS (no direct access needed)

---

## Quick Commands

### Test EC2 Connectivity
```bash
ssh -i infrastructure/terraform/credentialmate-key-new.pem \
    ec2-user@54.165.92.145 "echo 'Connected!'"
```

### View Deployment Logs
```bash
tail -f .orchestration/deployment-*.log
```

### Check Container Status (on EC2)
```bash
ssh -i infrastructure/terraform/credentialmate-key-new.pem \
    ec2-user@54.165.92.145 "cd /opt/credentialmate && \
    docker-compose -f docker-compose.prod.yml ps"
```

### Test Backend Health
```bash
curl http://<EC2-IP>:8001/healthz
# Expected: {"status": "healthy"}
```

### Test Login
```bash
curl -X POST http://<EC2-IP>:8001/auth/login \
  -d "email=admin@test.com&password=test1234"
# Expected: {"access_token": "...", "token_type": "bearer"}
```

### View Backend Logs
```bash
ssh -i infrastructure/terraform/credentialmate-key-new.pem \
    ec2-user@54.165.92.145 "cd /opt/credentialmate && \
    docker-compose -f docker-compose.prod.yml logs -f backend"
```

### Stop Containers (emergency)
```bash
ssh -i infrastructure/terraform/credentialmate-key-new.pem \
    ec2-user@54.165.92.145 "cd /opt/credentialmate && \
    docker-compose -f docker-compose.prod.yml down"
```

---

## Troubleshooting

### EC2 Connection Timeout
```
Problem: Cannot SSH to EC2
Solution:
1. Check instance is running: AWS Console → EC2 → Instances
2. Check security group: Port 22 must be open inbound
3. Verify key has 600 permissions: chmod 600 credentialmate-key-new.pem
4. Try elastic IP: [REDACTED-PUBLIC-IP]
5. Restart instance if needed: aws ec2 start-instances --instance-ids i-0fcc9ea83f268fbb6
```

### Image Transfer Fails
```
Problem: SCP fails to transfer images
Solution:
1. Verify SSH connection works first
2. Check EC2 has disk space: ssh ... "df -h"
3. Images are large (1.6GB+), may take time
4. If timeout, increase: --compress flag
5. Transfer one image at a time
```

### Container Fails to Start
```
Problem: docker-compose up -d fails
Solution:
1. Check logs: docker-compose logs
2. Verify images loaded: docker images
3. Check ports available: docker ps -a
4. Inspect error: docker-compose up (without -d)
5. Check RDS connection: psql -h <RDS-HOST> -U credentialmate
```

### Database Migration Fails
```
Problem: alembic upgrade head fails
Solution:
1. Check RDS connectivity
2. View migration status: alembic current
3. Check specific migration error logs
4. Verify database user permissions
5. Manual rollback if needed: alembic downgrade -1
```

### Document Upload 400 Error (ISSUE-029)
```
Problem: POST /api/upload/parse-document returns 400
Solution:
1. Check authentication token is valid
2. Verify PDF file is valid
3. Check backend logs for validation errors
4. Ensure mock mode enabled: USE_MOCK_DOCUMENT_PARSER=true
5. Verify frontend API URL: NEXT_PUBLIC_API_URL
6. Check CORS is configured correctly
```

---

## Post-Deployment Verification

### Automated Tests (Recommended)
```bash
DEPLOY_TEST_BACKEND_URL="http://<EC2-IP>:8001" \
DEPLOY_TEST_FRONTEND_URL="http://<EC2-IP>:3001" \
  pytest backend/tests/test_deployment_integration.py -v

# Expected: 16/16 PASSED
```

### Manual Testing
```
1. Open browser: http://<EC2-IP>:3001/login
2. Login:
   - Email: admin@test.com
   - Password: test1234
3. Verify:
   - Login succeeds
   - Redirected to dashboard
   - Profile loads correctly
4. Test Document Upload:
   - Go to Documents section
   - Upload a PDF
   - Verify it processes without 400 error
5. Check Backend Health:
   - curl http://<EC2-IP>:8001/healthz
   - Should return 200 OK
```

---

## Success Criteria

✅ **Deployment is SUCCESSFUL when**:
1. All 8 phases complete without errors
2. Docker containers running: `docker ps` shows 2 containers
3. Backend health: `curl /healthz` returns 200
4. Frontend accessible: Browser shows login page
5. Login works: admin@test.com / test1234
6. Document upload not 400: Upload test passes
7. All 16 integration tests pass
8. Manual testing in browser works

---

## Rollback Procedure

If something goes wrong:

```bash
# SSH to EC2
ssh -i infrastructure/terraform/credentialmate-key-new.pem \
    ec2-user@54.165.92.145

# Stop containers
cd /opt/credentialmate
docker-compose -f docker-compose.prod.yml down

# Optional: Remove images
docker rmi credentialmate-backend:latest credentialmate-frontend:latest

# Restore from backup (if available)
# Contact DevOps for RDS restore procedures
```

---

## Support & Escalation

### Issues During Deployment
1. Check logs: `.orchestration/deployment-*.log`
2. Review error message in console
3. Check documentation: `docs/governance/DEPLOYMENT_GOVERNANCE.md`
4. Consult troubleshooting section above

### Issues After Deployment
1. Run integration tests: `pytest backend/tests/test_deployment_integration.py`
2. Check container logs: `docker-compose logs`
3. Verify database connectivity
4. Review ISSUE-029 investigation guide if upload fails

---

## Important Notes

⚠️ **Important**:
- Docker images must be built BEFORE deployment
- EC2 must be running with sufficient disk space (10GB+)
- RDS database must be running and accessible
- All environment variables must be configured
- SSH key permissions: `chmod 600 credentialmate-key-new.pem`
- Never commit credentials or SSH keys to git
- Always verify tests before going to production

---

## Timeline

- **Preparation**: ✅ 90 minutes (complete)
- **Execution**: ⏳ 20-28 minutes (pending EC2 access)
- **Verification**: 10-15 minutes
- **Total**: ~45 minutes (from start to completion)

---

## Next Steps

1. ✅ Verify EC2 connectivity
2. ✅ Run pre-deployment tests (21/21 passing)
3. ⏳ Execute `bash infrastructure/deploy-ec2-production.sh`
4. ⏳ Monitor deployment progress (20-28 minutes)
5. ⏳ Run post-deployment tests (16/16 expected to pass)
6. ⏳ Manual browser testing
7. ⏳ ISSUE-029 verification

---

**Ready to Deploy!**
Session: 20251111-XXXXXX
Status: COMPLETE & READY FOR EXECUTION
