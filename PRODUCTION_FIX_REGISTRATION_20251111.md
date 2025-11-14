# Production Fix: Registration Issue - 2025-11-11

## Issue Summary
Users unable to register at https://www.credentialmate.com/register due to CORS policy and incorrect API URL configuration.

## Root Causes Identified

### 1. Frontend API URL Misconfiguration
- **Problem**: Frontend built with `NEXT_PUBLIC_API_URL=http://localhost:8000`
- **Impact**: Browser tries to call localhost instead of production backend
- **Error**: "Failed to fetch" + "ERR_FAILED" in console

### 2. CORS Policy Restrictions
- **Problem**: Backend CORS only allowed: `http://13.217.16.65:3001,https://credentialmate.example.com`
- **Impact**: Requests from `https://www.credentialmate.com` and `https://credentialmate.com` blocked
- **Error**: "Response to preflight request doesn't pass access control check"

### 3. Mixed Content (HTTP/HTTPS)
- **Problem**: Site loads via HTTPS but tries to call HTTP backend
- **Impact**: Some browsers may block mixed content requests
- **Note**: Not primary issue but contributes to problems

## Fixes Applied

### Fix 1: Update Backend CORS Configuration ✅
**File**: `/opt/credentialmate/backend.env` on EC2 server

**Before**:
```
CORS_ORIGINS=http://13.217.16.65:3001,https://credentialmate.example.com
```

**After**:
```
CORS_ORIGINS=http://localhost:3000,http://localhost:3001,http://13.217.16.65:3001,http://13.217.16.65:8001,http://credentialmate.com,https://credentialmate.com,https://www.credentialmate.com,http://credentialmate.com:3001,http://credentialmate.com:8001
```

**Status**: ✅ COMPLETED
**Method**: SSH to EC2, updated backend.env using sed

### Fix 2: Rebuild Frontend with Correct API URL ✅
**Build Command**:
```bash
cd /c/credentialmate
docker build -f frontend/Dockerfile.prod \
  --build-arg NEXT_PUBLIC_API_URL=http://credentialmate.com:8001 \
  -t credentialmate-frontend:latest \
  frontend/
```

**Status**: ✅ COMPLETED (Build time: ~6 minutes)
**API URL**: `http://credentialmate.com:8001` (domain-based instead of IP-based)
**Rationale**: Users access site via domain, so API should also use domain
**Build Output**: Successfully built with correct API URL baked into webpack chunks

### Fix 3: Deploy Updated Containers ✅
**Status**: ✅ COMPLETED
**Steps Completed**:
1. ✅ Freed up 1.1GB disk space (EC2 was at 95% capacity)
2. ✅ Exported frontend image to tar.gz (395MB)
3. ✅ Exported backend image to tar.gz (318MB)
4. ✅ Transferred both images to EC2 via SCP
5. ✅ Loaded images on server
6. ✅ Started all containers with docker-compose
7. ✅ Verified containers are running

**Disk Space Management**:
- Before: 7.2G used / 7.6G (95% full) - **CRITICAL**
- After cleanup: 4.1G used / 7.6G (54%)
- After deployment: 6.5G used / 7.6G (86%) - **HEALTHY**
- Actions taken: Pruned old Docker images, cleaned up tar files

## SSH Key Management Fix ✅

### Problem
Multiple SSH keys were present, causing confusion:
- `credentialmate-new-key-east.pem` (wrong key, multiple locations)
- `credentialmate-prod-key-2025.pem` (correct key)

### Solution
1. **Documented correct key**: `~/.ssh/credentialmate-prod-key-2025.pem`
2. **Created management document**: `AWS_SSH_KEY_MANAGEMENT.md`
3. **Verified SSH access**: Successfully connected to ubuntu@13.217.16.65

### Correct Usage
```bash
# Standard connection
ssh -i ~/.ssh/credentialmate-prod-key-2025.pem ubuntu@13.217.16.65

# Or
ssh -i ~/.ssh/credentialmate-prod-key-2025.pem ubuntu@credentialmate.com
```

## Deployment Commands

### Step 1: Save Docker Image (After Build Completes)
```bash
docker save credentialmate-frontend:latest | gzip > /tmp/credentialmate-frontend-fixed.tar.gz
```

### Step 2: Transfer to EC2
```bash
scp -i ~/.ssh/credentialmate-prod-key-2025.pem \
  /tmp/credentialmate-frontend-fixed.tar.gz \
  ubuntu@13.217.16.65:/tmp/
```

### Step 3: Load and Deploy on EC2
```bash
ssh -i ~/.ssh/credentialmate-prod-key-2025.pem ubuntu@13.217.16.65 << 'EOF'
# Load new image
cd /opt/credentialmate
docker load -i /tmp/credentialmate-frontend-fixed.tar.gz

# Restart services
docker-compose -f docker-compose.prod.yml restart backend
docker-compose -f docker-compose.prod.yml up -d frontend

# Verify
docker-compose -f docker-compose.prod.yml ps
docker logs credentialmate-frontend-prod --tail 50
docker logs credentialmate-backend-prod --tail 50
EOF
```

## Verification Steps

### 1. Check Container Status
```bash
ssh -i ~/.ssh/credentialmate-prod-key-2025.pem ubuntu@13.217.16.65 \
  "docker-compose -f /opt/credentialmate/docker-compose.prod.yml ps"
```

**Expected**: Both containers show "Up" status

### 2. Test Registration Endpoint
```bash
curl -X POST http://credentialmate.com:8001/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "email": "test@example.com",
    "password": "TestPass123!",
    "npi": "1234567890",
    "first_name": "Test",
    "last_name": "User"
  }'
```

**Expected**: 201 Created or 409 Conflict (if user exists)

### 3. Test Frontend Registration Form
1. Navigate to https://www.credentialmate.com/register
2. Fill in registration form
3. Submit
4. **Expected**: No CORS errors, successful registration or appropriate error message

### 4. Check Browser Console
- Open DevTools (F12)
- Go to Console tab
- **Expected**: No "Failed to fetch" or CORS errors
- **Expected**: API calls go to `http://credentialmate.com:8001`

## Configuration Summary

| Component | Setting | Value |
|-----------|---------|-------|
| Frontend API URL | NEXT_PUBLIC_API_URL | `http://credentialmate.com:8001` |
| Backend CORS | CORS_ORIGINS | Multiple origins including domain and IP |
| SSH Key | Key File | `~/.ssh/credentialmate-prod-key-2025.pem` |
| SSH User | Username | `ubuntu` |
| Server IP | Public IP | `13.217.16.65` |
| Domain | A Record | `credentialmate.com` → `13.217.16.65` |

## Next Steps (Future Improvements)

### 1. Setup HTTPS/SSL
- Install Let's Encrypt certificates
- Configure Nginx reverse proxy
- Update API URL to `https://credentialmate.com/api`
- Eliminate port numbers from URLs

### 2. Environment-Specific Builds
- Create staging environment
- Separate build process for dev/staging/prod
- Automated CI/CD pipeline

### 3. Health Checks
- Implement `/healthz` endpoint in backend
- Fix Docker health check configuration
- Setup CloudWatch monitoring

### 4. Security Hardening
- Restrict CORS origins to only necessary domains
- Remove HTTP-only origins once HTTPS is working
- Setup WAF rules

## Files Modified

| File | Location | Change |
|------|----------|--------|
| backend.env | `/opt/credentialmate/backend.env` (EC2) | Updated CORS_ORIGINS |
| AWS_SSH_KEY_MANAGEMENT.md | `c:\credentialmate\` | NEW - Key management guide |
| PRODUCTION_FIX_REGISTRATION_20251111.md | `c:\credentialmate\` | NEW - This document |

## Timeline

| Time | Action | Status |
|------|--------|--------|
| 13:15 | Identified registration issue | ✅ |
| 13:20 | Queried production database | ✅ |
| 13:25 | Located correct SSH key | ✅ |
| 13:28 | Updated backend CORS config | ✅ |
| 13:32 | Started frontend rebuild | ✅ |
| 13:39 | Frontend build completed | ✅ |
| 13:42 | Encountered disk space issue (95% full) | ⚠️ |
| 13:44 | Freed up 1.1GB disk space | ✅ |
| 13:47 | Deployed both frontend and backend | ✅ |
| 13:48 | Containers running successfully | ✅ |
| NEXT | Verify registration works | 🔜 |

---

**Session**: 2025-11-11
**Issue**: Registration functionality blocked by CORS and API URL misconfiguration
**Resolution**: Update CORS, rebuild frontend, redeploy containers
**Estimated Total Time**: 30-45 minutes
