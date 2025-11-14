# Production Deployment Runbook

## Overview

This runbook provides step-by-step instructions for deploying CredentialMate to AWS production environment. It covers the entire deployment lifecycle from pre-deployment validation to post-deployment monitoring.

**Target Environment**: AWS EC2 + RDS PostgreSQL + S3
**Production URL**: https://credentialmate.com
**Last Updated**: 2025-11-10

---

## Table of Contents

1. [Pre-Deployment Checklist](#pre-deployment-checklist)
2. [Building Docker Images](#building-docker-images)
3. [Deploying to Production](#deploying-to-production)
4. [Post-Deployment Validation](#post-deployment-validation)
5. [Rollback Procedures](#rollback-procedures)
6. [Troubleshooting](#troubleshooting)
7. [Common Issues](#common-issues)

---

## Pre-Deployment Checklist

### Prerequisites

Before starting deployment, ensure you have:

- [ ] AWS CLI configured with production credentials
- [ ] SSH access to EC2 production instance
- [ ] Access to RDS database
- [ ] Git repository access
- [ ] Production environment variables documented

### Environment Information

```bash
# EC2 Instance
Instance ID: i-02ae4cfb1f840c55f
Instance Type: t3.micro
Public IP: [REDACTED-PUBLIC-IP]
Region: us-east-1

# RDS Database
Endpoint: credentialmate-db.cluster-xxxxxxxx.us-east-1.rds.amazonaws.com
Port: 5432
Database: credentialmate

# S3 Bucket
Bucket: credentialmate-uploads
Region: us-east-1

# Domain
Primary: credentialmate.com
SSL: Let's Encrypt (Auto-renewed)
```

### Pre-Deployment Validation

1. **Check Git Status**
   ```bash
   git status
   # Ensure no uncommitted changes
   # Ensure on correct branch (usually master or main)
   ```

2. **Verify Tests Pass**
   ```bash
   # Backend tests
   cd backend
   pytest

   # Frontend tests (if applicable)
   cd ../frontend
   npm test
   ```

3. **Validate Environment Configuration**
   ```bash
   # From project root
   python scripts/validate-env-files.py --env production
   ```

4. **Review CHANGELOG**
   - Document what's being deployed
   - Note any breaking changes
   - Update version numbers

---

## Building Docker Images

### Option 1: Build Locally (Recommended)

Use this method to avoid memory issues on t3.micro instances.

1. **Run Pre-Build Validation**
   ```bash
   ./scripts/validate-docker-build.sh production
   ```

2. **Build Images Using Build Script**
   ```bash
   # Build with automatic validation
   ./scripts/build-production-images.sh

   # Or skip validation if already done
   ./scripts/build-production-images.sh --skip-validation
   ```

   This will:
   - Build backend and frontend images
   - Tag with timestamp and git commit
   - Verify API URLs are correct
   - Generate build report

3. **Verify Built Images**
   ```bash
   # Check images exist
   docker images | grep credentialmate

   # Verify frontend API URL (CRITICAL!)
   docker run --rm credentialmate-frontend:latest sh -c 'echo $NEXT_PUBLIC_API_URL'
   # Should output: https://credentialmate.com/api

   # Verify no localhost references
   docker run --rm credentialmate-frontend:latest sh -c 'grep -r "localhost:8000" /app/.next || echo "✅ OK"'
   # Should output: ✅ OK
   ```

4. **Save Images for Transfer to EC2**
   ```bash
   # Save backend image
   docker save credentialmate-backend:latest | gzip > credentialmate-backend.tar.gz

   # Save frontend image
   docker save credentialmate-frontend:latest | gzip > credentialmate-frontend.tar.gz
   ```

### Option 2: Build on EC2 (Not Recommended for t3.micro)

Only use if EC2 has sufficient memory (at least 2GB RAM).

```bash
# SSH to EC2
ssh -i ~/.ssh/credentialmate-key.pem ubuntu@[REDACTED-PUBLIC-IP]

# Pull latest code
cd /opt/credentialmate
git pull origin master

# Build images
./scripts/build-production-images.sh
```

---

## Deploying to Production

### Step 1: Upload Images to EC2 (if built locally)

```bash
# Upload backend image
scp -i ~/.ssh/credentialmate-key.pem \
    credentialmate-backend.tar.gz \
    ubuntu@[REDACTED-PUBLIC-IP]:/tmp/

# Upload frontend image
scp -i ~/.ssh/credentialmate-key.pem \
    credentialmate-frontend.tar.gz \
    ubuntu@[REDACTED-PUBLIC-IP]:/tmp/
```

### Step 2: Load Images on EC2

```bash
# SSH to EC2
ssh -i ~/.ssh/credentialmate-key.pem ubuntu@[REDACTED-PUBLIC-IP]

# Load images
docker load < /tmp/credentialmate-backend.tar.gz
docker load < /tmp/credentialmate-frontend.tar.gz

# Verify images loaded
docker images | grep credentialmate

# Clean up tar files
rm /tmp/credentialmate-backend.tar.gz /tmp/credentialmate-frontend.tar.gz
```

### Step 3: Backup Current Deployment

**IMPORTANT**: Always backup before deploying!

```bash
# Tag current running images with backup timestamp
BACKUP_TAG="backup-$(date +%Y%m%d-%H%M%S)"

# Backup current images
docker tag credentialmate-backend:latest credentialmate-backend:$BACKUP_TAG
docker tag credentialmate-frontend:latest credentialmate-frontend:$BACKUP_TAG

echo "Backup created: $BACKUP_TAG"
```

### Step 4: Stop Current Containers

```bash
# Navigate to application directory
cd /opt/credentialmate

# Stop containers
docker-compose -f docker-compose.prod.yml down

# Verify containers stopped
docker ps | grep credentialmate
# Should show no running containers
```

### Step 5: Run Database Migrations (if needed)

```bash
# Check if migrations needed
docker run --rm \
    --env-file /opt/credentialmate/backend.env \
    credentialmate-backend:latest \
    alembic current

# Run migrations
docker run --rm \
    --env-file /opt/credentialmate/backend.env \
    credentialmate-backend:latest \
    alembic upgrade head
```

### Step 6: Start New Containers

```bash
# Start containers in detached mode
docker-compose -f docker-compose.prod.yml up -d

# Watch logs for startup issues
docker-compose -f docker-compose.prod.yml logs -f

# Press Ctrl+C to exit logs once stable
```

### Step 7: Verify Containers are Running

```bash
# Check container status
docker-compose -f docker-compose.prod.yml ps

# Expected output:
# credentialmate-backend-prod   running   0.0.0.0:8001->8000/tcp
# credentialmate-frontend-prod  running   0.0.0.0:3001->3000/tcp
```

---

## Post-Deployment Validation

### Automated Health Checks

```bash
# Backend health check
curl -f http://localhost:8001/api/health
# Expected: {"status":"healthy"}

# Frontend health check (via Nginx)
curl -f https://credentialmate.com/
# Expected: 200 OK with HTML content
```

### Manual Validation Steps

1. **Test Login Flow**
   - Navigate to https://credentialmate.com
   - Try logging in with test account:
     - Email: admin@test.com
     - Password: test123
   - Verify successful login

2. **Test API Endpoints**
   ```bash
   # Get auth token
   curl -X POST https://credentialmate.com/api/auth/login \
     -H "Content-Type: application/json" \
     -d '{"email":"admin@test.com","password":"test123"}'

   # Should return access_token
   ```

3. **Check Browser Console**
   - Open browser developer tools (F12)
   - Navigate to Console tab
   - Look for errors (especially CORS or API errors)
   - **CRITICAL**: Verify API calls go to `https://credentialmate.com/api`, NOT `localhost`

4. **Test File Upload (if applicable)**
   - Upload a test document
   - Verify file appears in S3 bucket
   - Verify file can be downloaded

### Monitor Application Logs

```bash
# Backend logs
docker logs credentialmate-backend-prod --tail 100 -f

# Frontend logs
docker logs credentialmate-frontend-prod --tail 100 -f

# Look for:
# ❌ ERROR messages
# ❌ Database connection failures
# ❌ S3 upload failures
# ✅ Successful API requests
```

### Check Resource Usage

```bash
# Container resource usage
docker stats --no-stream

# Disk space
df -h

# Memory usage
free -h

# Check for disk space issues (common on t3.micro)
# If < 1GB free, run cleanup:
docker system prune -af
```

---

## Rollback Procedures

### Quick Rollback (using backup tags)

If the deployment fails, rollback to previous version:

```bash
# Stop current containers
docker-compose -f docker-compose.prod.yml down

# Find backup tag
docker images | grep backup

# Example output:
# credentialmate-backend   backup-20251110-143022   ...
# credentialmate-frontend  backup-20251110-143022   ...

# Re-tag backup as latest
BACKUP_TAG="backup-20251110-143022"  # Use the actual tag
docker tag credentialmate-backend:$BACKUP_TAG credentialmate-backend:latest
docker tag credentialmate-frontend:$BACKUP_TAG credentialmate-frontend:latest

# Start containers with previous version
docker-compose -f docker-compose.prod.yml up -d

# Verify rollback successful
curl -f https://credentialmate.com/
```

### Database Rollback

If migrations were run and need to be reverted:

```bash
# Check migration history
docker run --rm \
    --env-file /opt/credentialmate/backend.env \
    credentialmate-backend:latest \
    alembic history

# Downgrade to previous revision
docker run --rm \
    --env-file /opt/credentialmate/backend.env \
    credentialmate-backend:latest \
    alembic downgrade -1

# Or downgrade to specific revision
docker run --rm \
    --env-file /opt/credentialmate/backend.env \
    credentialmate-backend:latest \
    alembic downgrade <revision_id>
```

### Full Rollback Checklist

- [ ] Stop new containers
- [ ] Restore previous Docker images (using backup tags)
- [ ] Rollback database migrations (if needed)
- [ ] Start containers with previous version
- [ ] Verify application works
- [ ] Notify team of rollback
- [ ] Document issues encountered
- [ ] Create incident report

---

## Troubleshooting

### Issue: Containers Won't Start

**Symptoms**: `docker-compose up -d` fails or containers exit immediately

**Diagnosis**:
```bash
# Check container logs
docker-compose -f docker-compose.prod.yml logs

# Check for port conflicts
sudo netstat -tulpn | grep -E '8001|3001'

# Check environment variables
docker-compose -f docker-compose.prod.yml config
```

**Solutions**:
- Check backend.env and frontend.env files exist
- Verify DATABASE_URL is correct
- Check for port conflicts with other applications (e.g., KareMatch)
- Ensure sufficient disk space

### Issue: CORS Errors in Browser

**Symptoms**: Browser console shows "blocked by CORS policy"

**Diagnosis**:
```bash
# Check API URL in frontend container
docker exec credentialmate-frontend-prod sh -c 'echo $NEXT_PUBLIC_API_URL'

# Check for localhost in build
docker exec credentialmate-frontend-prod sh -c 'grep -r "localhost:8000" /app/.next'
```

**Solutions**:
- If API URL is localhost, rebuild frontend with correct build arg:
  ```bash
  docker build -f frontend/Dockerfile.prod \
    --build-arg NEXT_PUBLIC_API_URL=https://credentialmate.com/api \
    -t credentialmate-frontend:latest \
    frontend/
  ```
- Redeploy frontend container

### Issue: Database Connection Failed

**Symptoms**: Backend logs show "connection refused" or "authentication failed"

**Diagnosis**:
```bash
# Test database connection from EC2
psql -h credentialmate-db.cluster-xxx.us-east-1.rds.amazonaws.com \
     -U credentialmate_user \
     -d credentialmate

# Check backend.env DATABASE_URL
cat /opt/credentialmate/backend.env | grep DATABASE_URL
```

**Solutions**:
- Verify RDS security group allows EC2 security group
- Check DATABASE_URL format: `postgresql://user:password@host:5432/dbname`
- Verify RDS instance is running
- Check credentials are correct

### Issue: Out of Disk Space

**Symptoms**: Build fails with "no space left on device"

**Diagnosis**:
```bash
df -h
docker system df
```

**Solutions**:
```bash
# Remove unused Docker resources
docker system prune -af

# Remove old images
docker images | grep credentialmate | grep -v latest | awk '{print $3}' | xargs docker rmi

# Clean up old log files
sudo journalctl --vacuum-time=7d
```

### Issue: 502 Bad Gateway

**Symptoms**: Nginx returns 502 when accessing https://credentialmate.com

**Diagnosis**:
```bash
# Check if backend is running
docker ps | grep backend

# Check backend health
curl http://localhost:8001/api/health

# Check Nginx config
sudo nginx -t

# Check Nginx logs
sudo tail -f /var/log/nginx/error.log
```

**Solutions**:
- Restart backend container
- Check backend.env configuration
- Verify Nginx proxy_pass points to correct port (8001)
- Reload Nginx: `sudo systemctl reload nginx`

---

## Common Issues

### localhost API URL in Production Build

**Problem**: Frontend built with localhost API URL, causing CORS errors

**Prevention**:
- Use `scripts/build-production-images.sh` which sets correct build args
- Run `scripts/verify-docker-image.sh` before deployment
- Check [docs/checklists/DOCKER_REBUILD_CHECKLIST.md](../checklists/DOCKER_REBUILD_CHECKLIST.md)

**Fix**:
```bash
# Rebuild frontend with correct API URL
docker build -f frontend/Dockerfile.prod \
  --build-arg NEXT_PUBLIC_API_URL=https://credentialmate.com/api \
  -t credentialmate-frontend:latest \
  frontend/

# Verify
docker run --rm credentialmate-frontend:latest sh -c 'echo $NEXT_PUBLIC_API_URL'
```

### Port Conflicts with Other Applications

**Problem**: Ports 8001 or 3001 already in use (e.g., by KareMatch)

**Prevention**:
- Document which ports are used by which applications
- Use docker-compose.prod.yml to configure ports

**Fix**:
```bash
# Check what's using the port
sudo netstat -tulpn | grep 8001

# Update docker-compose.prod.yml to use different ports
# OR stop conflicting application
```

### Database Migration Conflicts

**Problem**: Migration fails due to schema conflicts

**Prevention**:
- Always test migrations in staging first
- Create database backup before migrations
- Review migration SQL before running

**Fix**:
```bash
# Rollback migration
docker run --rm \
  --env-file /opt/credentialmate/backend.env \
  credentialmate-backend:latest \
  alembic downgrade -1

# Fix migration file
# Re-deploy with corrected migration
```

---

## Additional Resources

- [Docker Rebuild Checklist](../checklists/DOCKER_REBUILD_CHECKLIST.md)
- [Infrastructure Documentation](../../infrastructure/README.md)
- [AWS Console](https://console.aws.amazon.com)
- [Application Logs](https://credentialmate.com/admin/logs) (if implemented)

---

## Deployment Checklist Summary

Use this quick checklist for each deployment:

### Pre-Deployment
- [ ] Tests passing
- [ ] Environment validation passed
- [ ] Build validation passed
- [ ] Changes documented in CHANGELOG
- [ ] Team notified of deployment

### Deployment
- [ ] Images built successfully
- [ ] Images verified (no localhost in production)
- [ ] Current deployment backed up
- [ ] Images uploaded to EC2
- [ ] Database migrations tested
- [ ] Containers stopped
- [ ] Migrations run
- [ ] Containers started

### Post-Deployment
- [ ] Health checks passing
- [ ] Login flow works
- [ ] API endpoints working
- [ ] No CORS errors in browser console
- [ ] File upload/download works (if applicable)
- [ ] Resource usage normal
- [ ] Logs look healthy
- [ ] Monitoring alerts configured

### Rollback Plan
- [ ] Backup tags created
- [ ] Rollback procedure documented
- [ ] Team knows how to rollback
- [ ] Database backup available

---

**Document Version**: 1.0
**Last Deployment**: 2025-11-10
**Next Review**: 2025-12-01
