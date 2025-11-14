# Docker Rebuild Checklist

**Purpose**: Ensure consistent, error-free Docker image builds for all environments (development, staging, production).

**When to Use**: Every time you rebuild Docker images for any environment.

**Last Updated**: 2025-11-10

---

## Quick Reference

| Phase | Time Estimate | Critical? | Can Skip if... |
|-------|--------------|-----------|----------------|
| Pre-Build Validation | 2-5 min | ✅ Yes | Never - always run |
| Build Phase | 10-20 min | ✅ Yes | Never - always run |
| Image Testing | 5-10 min | ✅ Yes | Development only |
| Registry Phase | 3-5 min | ⚠️ Prod/Staging | Local development |
| Deployment | 10-15 min | ✅ Yes | Just building locally |
| Post-Deployment | 5-10 min | ✅ Yes | Just building locally |

**Total Time**: 35-65 minutes for full production deployment

---

## Phase 1: Pre-Build Validation

### 1.1 Environment Verification

- [ ] **Docker version check**
  ```bash
  docker --version  # Should be >= 20.10
  docker-compose --version  # Should be >= 2.0
  ```
  - ❌ **Common Error**: Old Docker version - update from https://docs.docker.com/engine/install/

- [ ] **Disk space check**
  ```bash
  # Linux/Mac
  df -h | grep -E '(/$|/var)'  # Should have > 10GB free
  # Windows
  Get-PSDrive C  # Should have > 10GB free
  ```
  - ❌ **Common Error**: "No space left on device"
  - 🔧 **Fix**: `docker system prune -af --volumes`

- [ ] **AWS credentials configured** (for production)
  ```bash
  aws sts get-caller-identity
  ```
  - ❌ **Common Error**: InvalidClientTokenId
  - 🔧 **Fix**: Run `aws configure` or set environment variables

### 1.2 Code Readiness

- [ ] **All changes committed**
  ```bash
  git status  # Should show "working tree clean"
  ```
  - ⚠️ **Warning**: Uncommitted changes won't be in the image
  - 🔧 **Fix**: `git add . && git commit -m "Your message"`

- [ ] **On correct branch**
  - Development: Any branch OK
  - Staging: `develop` branch
  - Production: `master` branch
  ```bash
  git branch --show-current
  ```

- [ ] **Latest code pulled**
  ```bash
  git pull origin $(git branch --show-current)
  ```

- [ ] **All tests passing**
  ```bash
  # Backend tests
  cd backend && pytest
  # Frontend tests
  cd frontend && npm test
  ```
  - ❌ **Critical**: Do NOT build if tests fail

### 1.3 Environment Configuration

- [ ] **Environment files exist**
  ```bash
  # Check files exist
  ls backend/.env frontend/.env.local
  ```

- [ ] **API URL configured correctly**
  ```bash
  # For LOCAL development
  grep NEXT_PUBLIC_API_URL frontend/.env.local
  # Should be: http://localhost:8000

  # For PRODUCTION - verify build arg will be used
  # Should use: https://credentialmate.com (from Dockerfile ARG, /api is added by frontend code)
  ```
  - ❌ **Critical Error**: localhost in production builds
  - 🔧 **Fix**: Use build args, not .env.local for production

- [ ] **No sensitive data in .env files to be copied**
  ```bash
  # Check .dockerignore includes .env files
  cat backend/.dockerignore | grep ".env"
  cat frontend/.dockerignore | grep ".env"
  ```

- [ ] **Database migrations up to date**
  ```bash
  cd backend && alembic current
  # Should match latest migration in alembic/versions/
  ```

### 1.4 Dependencies

- [ ] **Backend dependencies up to date**
  ```bash
  cd backend
  pip list --outdated
  ```

- [ ] **Frontend dependencies up to date**
  ```bash
  cd frontend
  npm outdated
  ```
  - ⚠️ **Warning**: Review before updating (check for breaking changes)

- [ ] **Security vulnerabilities checked**
  ```bash
  # Backend
  pip-audit
  # Frontend
  npm audit
  ```

---

## Phase 2: Build Phase

### 2.1 Version Tagging

- [ ] **Determine version number**
  - **Semantic versioning**: `MAJOR.MINOR.PATCH`
  - Example: `1.2.3`
  - Increment:
    - MAJOR: Breaking changes
    - MINOR: New features (backward compatible)
    - PATCH: Bug fixes

- [ ] **Get git commit hash**
  ```bash
  GIT_HASH=$(git rev-parse --short HEAD)
  echo $GIT_HASH
  ```

- [ ] **Set environment variable for version**
  ```bash
  export VERSION="1.2.3"
  export BUILD_DATE=$(date -u +"%Y-%m-%dT%H:%M:%SZ")
  ```

### 2.2 Backend Image Build

- [ ] **Build backend image**
  ```bash
  cd backend
  docker build \
    -t credentialmate-backend:latest \
    -t credentialmate-backend:${VERSION} \
    -t credentialmate-backend:${VERSION}-${GIT_HASH} \
    --label "version=${VERSION}" \
    --label "git-commit=${GIT_HASH}" \
    --label "build-date=${BUILD_DATE}" \
    .
  ```

- [ ] **Verify build succeeded**
  ```bash
  docker images | grep credentialmate-backend
  ```
  - ✅ **Success**: Should see 3 tags (latest, version, version-hash)

- [ ] **Check image size**
  ```bash
  docker images credentialmate-backend:latest --format "{{.Size}}"
  ```
  - ⚠️ **Warning**: > 1GB is large (review layers)
  - Target: < 500MB

### 2.3 Frontend Image Build

- [ ] **Build frontend image with correct API URL**
  ```bash
  cd frontend

  # For LOCAL development (if needed)
  docker build \
    -f Dockerfile.prod \
    -t credentialmate-frontend:latest-dev \
    --build-arg NEXT_PUBLIC_API_URL=http://localhost:8000 \
    .

  # For PRODUCTION
  docker build \
    -f Dockerfile.prod \
    -t credentialmate-frontend:latest \
    -t credentialmate-frontend:${VERSION} \
    -t credentialmate-frontend:${VERSION}-${GIT_HASH} \
    --build-arg NEXT_PUBLIC_API_URL=https://credentialmate.com \
    --label "version=${VERSION}" \
    --label "git-commit=${GIT_HASH}" \
    --label "build-date=${BUILD_DATE}" \
    .
  ```

- [ ] **Verify build succeeded**
  ```bash
  docker images | grep credentialmate-frontend
  ```

- [ ] **Check image size**
  ```bash
  docker images credentialmate-frontend:latest --format "{{.Size}}"
  ```
  - Target: < 300MB (multi-stage build optimized)

### 2.4 Build Logs

- [ ] **Save build logs** (for production)
  ```bash
  docker build ... 2>&1 | tee build-${VERSION}.log
  ```

- [ ] **Review warnings**
  ```bash
  grep -i "warn" build-${VERSION}.log
  ```

---

## Phase 3: Image Testing

### 3.1 Smoke Tests

- [ ] **Test backend image starts**
  ```bash
  docker run --rm -d \
    --name test-backend \
    -p 8099:8000 \
    -e DATABASE_URL="sqlite:///./test.db" \
    credentialmate-backend:latest

  # Wait 5 seconds
  sleep 5

  # Check health
  curl http://localhost:8099/health

  # Should return: {"status":"healthy",...}

  # Cleanup
  docker stop test-backend
  ```
  - ❌ **Common Error**: Container exits immediately
  - 🔧 **Fix**: Check logs with `docker logs test-backend`

- [ ] **Test frontend image starts**
  ```bash
  docker run --rm -d \
    --name test-frontend \
    -p 3099:3000 \
    credentialmate-frontend:latest

  # Wait 10 seconds (Next.js startup)
  sleep 10

  # Check if responding
  curl -I http://localhost:3099/

  # Should return: HTTP/1.1 200 OK

  # Cleanup
  docker stop test-frontend
  ```

### 3.2 Configuration Verification

- [ ] **Verify API URL in frontend image** (CRITICAL)
  ```bash
  # Start container
  docker run --rm -d --name test-frontend credentialmate-frontend:latest

  # Check environment variable
  docker exec test-frontend sh -c 'echo $NEXT_PUBLIC_API_URL'

  # For production should be: https://credentialmate.com
  # For development should be: http://localhost:8000

  # Check built files don't contain localhost (for production)
  docker exec test-frontend sh -c 'grep -r "localhost:8000" /app/.next || echo "OK - No localhost found"'

  # Cleanup
  docker stop test-frontend
  ```
  - ❌ **CRITICAL ERROR**: localhost found in production build
  - 🔧 **Fix**: Rebuild with correct --build-arg

- [ ] **Verify environment variables**
  ```bash
  docker run --rm credentialmate-backend:latest env | grep -E "(DATABASE|AWS|JWT)"
  ```
  - ⚠️ **Security**: Should NOT see actual secrets (only defaults)

### 3.3 Security Scanning

- [ ] **Scan images for vulnerabilities**
  ```bash
  # Install trivy if needed
  # brew install trivy  # Mac
  # apt install trivy   # Linux

  trivy image credentialmate-backend:latest
  trivy image credentialmate-frontend:latest
  ```

- [ ] **Review scan results**
  - **Critical**: 0 allowed
  - **High**: Review and document
  - **Medium/Low**: Acceptable for now

- [ ] **Check for exposed secrets**
  ```bash
  trivy image --scanners secret credentialmate-backend:latest
  trivy image --scanners secret credentialmate-frontend:latest
  ```
  - ❌ **CRITICAL**: If any secrets found, STOP and rebuild

---

## Phase 4: Registry Phase (Staging/Production Only)

### 4.1 Registry Login

- [ ] **Login to Docker registry**
  ```bash
  # AWS ECR
  aws ecr get-login-password --region us-east-1 | \
    docker login --username AWS --password-stdin \
    <account-id>.dkr.ecr.us-east-1.amazonaws.com

  # Docker Hub
  docker login -u <username>
  ```

### 4.2 Tag for Registry

- [ ] **Tag images for registry**
  ```bash
  # Assuming ECR
  export REGISTRY="<account-id>.dkr.ecr.us-east-1.amazonaws.com"

  docker tag credentialmate-backend:latest ${REGISTRY}/credentialmate-backend:latest
  docker tag credentialmate-backend:${VERSION} ${REGISTRY}/credentialmate-backend:${VERSION}

  docker tag credentialmate-frontend:latest ${REGISTRY}/credentialmate-frontend:latest
  docker tag credentialmate-frontend:${VERSION} ${REGISTRY}/credentialmate-frontend:${VERSION}
  ```

### 4.3 Push Images

- [ ] **Push backend image**
  ```bash
  docker push ${REGISTRY}/credentialmate-backend:latest
  docker push ${REGISTRY}/credentialmate-backend:${VERSION}
  ```

- [ ] **Push frontend image**
  ```bash
  docker push ${REGISTRY}/credentialmate-frontend:latest
  docker push ${REGISTRY}/credentialmate-frontend:${VERSION}
  ```

- [ ] **Verify images in registry**
  ```bash
  # ECR
  aws ecr describe-images --repository-name credentialmate-backend
  aws ecr describe-images --repository-name credentialmate-frontend
  ```

### 4.4 Save Images Locally (Alternative for EC2 direct deployment)

- [ ] **Save images as tar files**
  ```bash
  docker save credentialmate-backend:latest -o credentialmate-backend-${VERSION}.tar
  docker save credentialmate-frontend:latest -o credentialmate-frontend-${VERSION}.tar
  ```

- [ ] **Verify tar files created**
  ```bash
  ls -lh *.tar
  ```

---

## Phase 5: Deployment Phase

### 5.1 Pre-Deployment

- [ ] **Backup current deployment**
  ```bash
  # On EC2
  ssh ec2-user@<ip> 'cd /opt/credentialmate && \
    docker-compose ps > backup-$(date +%Y%m%d-%H%M%S).txt && \
    docker images | grep credentialmate >> backup-$(date +%Y%m%d-%H%M%S).txt'
  ```

- [ ] **Database backup**
  ```bash
  # Trigger RDS snapshot via AWS Console or CLI
  aws rds create-db-snapshot \
    --db-instance-identifier credentialmate-db \
    --db-snapshot-identifier credentialmate-backup-$(date +%Y%m%d-%H%M%S)
  ```

- [ ] **Notify team** (for production)
  - Slack/Teams: "Deploying version X.Y.Z to production in 5 minutes"

### 5.2 Staging Deployment (if applicable)

- [ ] **Deploy to staging**
  ```bash
  # Upload images to staging server
  scp *.tar ec2-user@staging-ip:/tmp/

  # Load and start
  ssh ec2-user@staging-ip 'cd /opt/credentialmate && \
    docker load -i /tmp/credentialmate-backend-*.tar && \
    docker load -i /tmp/credentialmate-frontend-*.tar && \
    docker-compose -f docker-compose.prod.yml up -d --force-recreate'
  ```

- [ ] **Verify staging deployment**
  ```bash
  curl https://staging.credentialmate.com/api/health
  curl -I https://staging.credentialmate.com/
  ```

- [ ] **Run smoke tests on staging**
  - [ ] Login works
  - [ ] API endpoints accessible
  - [ ] Database connectivity OK
  - [ ] S3 upload/download works

- [ ] **Manual QA on staging**
  - [ ] Test critical user flows
  - [ ] Verify no console errors
  - [ ] Check mobile responsiveness

### 5.3 Production Deployment

- [ ] **Deploy to production**
  ```bash
  # Upload images to production server
  scp *.tar ec2-user@[REDACTED-PUBLIC-IP]:/tmp/

  # Load and start
  ssh -i <key> ec2-user@[REDACTED-PUBLIC-IP] 'cd /opt/credentialmate && \
    docker load -i /tmp/credentialmate-backend-*.tar && \
    docker load -i /tmp/credentialmate-frontend-*.tar && \
    docker-compose -f docker-compose.prod.yml up -d --force-recreate'
  ```

- [ ] **Wait for containers to start**
  ```bash
  ssh -i <key> ec2-user@[REDACTED-PUBLIC-IP] \
    'docker-compose -f /opt/credentialmate/docker-compose.prod.yml ps'
  ```
  - ✅ **Success**: Both containers "Up" and healthy

### 5.4 Immediate Post-Deployment Checks

- [ ] **Health endpoints responding**
  ```bash
  curl https://credentialmate.com/api/health
  # Should return: {"status":"healthy","version":"X.Y.Z"}
  ```

- [ ] **Frontend loading**
  ```bash
  curl -I https://credentialmate.com/
  # Should return: HTTP/1.1 200 OK
  ```

- [ ] **Check container logs for errors**
  ```bash
  ssh -i <key> ec2-user@[REDACTED-PUBLIC-IP] \
    'docker logs credentialmate-backend-prod --tail 50' | grep -i error

  ssh -i <key> ec2-user@[REDACTED-PUBLIC-IP] \
    'docker logs credentialmate-frontend-prod --tail 50' | grep -i error
  ```

---

## Phase 6: Post-Deployment Validation

### 6.1 Functional Testing

- [ ] **Test authentication**
  - [ ] Login with test account works
  - [ ] JWT token issued correctly
  - [ ] Protected routes require authentication

- [ ] **Test core API endpoints**
  ```bash
  # Login to get token
  TOKEN=$(curl -X POST https://credentialmate.com/api/auth/login \
    -H "Content-Type: application/json" \
    -d '{"email":"admin@test.com","password":"test123"}' | \
    jq -r '.access_token')

  # Test authenticated endpoint
  curl https://credentialmate.com/api/licenses \
    -H "Authorization: Bearer $TOKEN"
  ```

- [ ] **Test database connectivity**
  ```bash
  # Create a test record via API
  # Verify it appears in database
  ```

- [ ] **Test file upload/download**
  - [ ] Upload document to S3
  - [ ] Download document from S3
  - [ ] Verify correct permissions

### 6.2 Monitoring

- [ ] **Check CloudWatch logs** (if configured)
  ```bash
  aws logs tail /aws/ec2/credentialmate --follow
  ```

- [ ] **Verify metrics collecting** (if Prometheus configured)
  - [ ] Open Grafana dashboard
  - [ ] Verify request rates updating
  - [ ] Check error rates (should be near 0)

- [ ] **Set up alerts** (if not already configured)
  - [ ] High error rate alert
  - [ ] Container restart alert
  - [ ] Disk space alert

### 6.3 Documentation

- [ ] **Update deployment log**
  ```bash
  # Add entry to CHANGES_LOG.md
  echo "## Version ${VERSION} - ${BUILD_DATE}" >> CHANGES_LOG.md
  echo "- Deployed to production" >> CHANGES_LOG.md
  echo "- Git commit: ${GIT_HASH}" >> CHANGES_LOG.md
  ```

- [ ] **Tag git commit**
  ```bash
  git tag -a v${VERSION} -m "Production release ${VERSION}"
  git push origin v${VERSION}
  ```

- [ ] **Update GitHub release**
  - [ ] Create release from tag
  - [ ] Add release notes
  - [ ] Upload build artifacts (optional)

- [ ] **Notify team**
  - Slack/Teams: "Version X.Y.Z deployed to production successfully"

### 6.4 Rollback Plan

- [ ] **Document rollback procedure** (just in case)
  ```bash
  # If issues found, rollback:
  ssh -i <key> ec2-user@[REDACTED-PUBLIC-IP] 'cd /opt/credentialmate && \
    docker-compose -f docker-compose.prod.yml down && \
    docker load -i /opt/credentialmate/backup/backend-previous.tar && \
    docker load -i /opt/credentialmate/backup/frontend-previous.tar && \
    docker-compose -f docker-compose.prod.yml up -d'
  ```

- [ ] **Keep previous images for 7 days**
  ```bash
  # On EC2, copy current images to backup before deploying
  docker save credentialmate-backend:latest -o /opt/credentialmate/backup/backend-previous.tar
  docker save credentialmate-frontend:latest -o /opt/credentialmate/backup/frontend-previous.tar
  ```

---

## Common Issues & Solutions

### Issue: "API URL still pointing to localhost"

**Symptoms**:
- CORS errors in browser console
- Frontend can't connect to backend
- Network tab shows requests to localhost:8000

**Root Cause**:
- Frontend built without correct `--build-arg NEXT_PUBLIC_API_URL`
- `.env.local` copied into image (should be ignored)

**Solution**:
1. Verify `.dockerignore` includes `.env*`
2. Rebuild frontend with correct build arg:
   ```bash
   docker build -f frontend/Dockerfile.prod \
     --build-arg NEXT_PUBLIC_API_URL=https://credentialmate.com \
     -t credentialmate-frontend:latest frontend/
   ```
3. Verify API URL in built image:
   ```bash
   docker run --rm credentialmate-frontend:latest sh -c \
     'grep -r "localhost:8000" /app/.next || echo "OK"'
   ```

### Issue: "Docker build fails with disk space error"

**Symptoms**:
- `write /app/...: no space left on device`
- Build freezes during package installation

**Solution**:
```bash
# Clean up Docker resources
docker system prune -af --volumes

# Check disk space
df -h

# If still low, remove old images/containers
docker images -q | xargs docker rmi -f
```

### Issue: "Container exits immediately after start"

**Symptoms**:
- `docker ps` shows container not running
- Container appears then disappears

**Solution**:
```bash
# Check logs for error
docker logs <container-name>

# Common causes:
# 1. Missing environment variables
# 2. Database connection failed
# 3. Port already in use

# Test locally first
docker run --rm -it credentialmate-backend:latest /bin/bash
```

### Issue: "Health check failing"

**Symptoms**:
- Container status shows "unhealthy"
- Load balancer removes instance from pool

**Solution**:
```bash
# Check health endpoint manually
docker exec <container-name> curl -f http://localhost:8000/health

# Common causes:
# 1. Wrong health check path
# 2. Application not fully started
# 3. Database connection issues

# Adjust health check timing in docker-compose.yml:
healthcheck:
  start_period: 60s  # Give more time to start
  interval: 30s
  timeout: 10s
```

---

## Automation Recommendations

### Immediate Wins (Manual Scripts)

1. **Pre-build validation script**: `scripts/validate-docker-build.sh`
   - Run before every build
   - Catches 80% of common errors

2. **Build script with versioning**: `scripts/build-production-images.sh`
   - Consistent build process
   - Automatic tagging

3. **Post-build verification**: `scripts/verify-docker-image.sh`
   - Tests image before deployment
   - Prevents bad deployments

### Medium Term (CI/CD Integration)

1. **GitHub Actions workflow**
   - Automatic builds on merge to master
   - Automated testing
   - Push to ECR

2. **Staging auto-deployment**
   - Deploy to staging on merge to develop
   - Run E2E tests
   - Notify team of results

### Long Term (Full Automation)

1. **Blue/Green deployments**
2. **Canary releases**
3. **Automatic rollback on errors**
4. **Comprehensive monitoring**

---

## Checklist Version History

| Version | Date | Changes |
|---------|------|---------|
| 1.0 | 2025-11-10 | Initial checklist created |
| | | Based on localhost API URL incident |

---

## Related Documentation

- [Production Deployment Runbook](../runbooks/PRODUCTION_DEPLOYMENT.md)
- [Rollback Procedures](../runbooks/ROLLBACK_PROCEDURES.md)
- [Docker Build Scripts](../../scripts/README.md)
- [Environment Configuration Guide](../guides/ENVIRONMENT_CONFIGURATION.md)
