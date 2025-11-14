# Production Deployment Instructions

## Docker Image Ready

The corrected frontend Docker image has been built and is ready for deployment:

**Image Details:**
- Tag: `credentialmate-frontend:1.0.0`
- Git Commit: `f6778cd`
- Build Date: 2025-11-11T03:44:55Z
- File: `credentialmate-frontend-1.0.0.tar` (323MB)

**What was fixed:**
- Removed `/api` suffix from `NEXT_PUBLIC_API_URL` in Dockerfile.prod
- Frontend code already adds `/api`, so `https://credentialmate.com/api + /api/auth/login` was causing 404
- Now correctly points to: `https://credentialmate.com/api/auth/login`

## Deployment to AWS EC2

### Step 1: Transfer Image to EC2

```bash
# From your local machine (where the .tar file is)
scp -i <your-key.pem> credentialmate-frontend-1.0.0.tar ec2-user@[REDACTED-PUBLIC-IP]:/tmp/
```

### Step 2: SSH into EC2 and Deploy

```bash
ssh -i <your-key.pem> ec2-user@[REDACTED-PUBLIC-IP]

# Once on EC2:
cd /opt/credentialmate

# Backup current deployment
docker-compose ps > backup-$(date +%Y%m%d-%H%M%S).txt
docker images | grep credentialmate >> backup-$(date +%Y%m%d-%H%M%S).txt

# Load the new image
docker load -i /tmp/credentialmate-frontend-1.0.0.tar

# Verify it loaded
docker images | grep credentialmate-frontend

# Restart with new image
docker-compose up -d --force-recreate frontend

# Check status
docker-compose ps

# Check logs
docker logs credentialmate-frontend-prod
```

### Step 3: Test Production Login

Once deployed, test the login at:

```
https://credentialmate.com/login
```

**Test Credentials:**
- Email: `admin@test.com`
- Password: `test123`

Or:
- Email: `provider@test.com`
- Password: `test123`

### Expected Result:

✅ Login succeeds and redirects to dashboard
- No more "Not Found" errors
- Network tab shows request to: `https://credentialmate.com/api/auth/login` (correct URL)

### Rollback (if needed):

```bash
# Revert to previous image
docker-compose down
docker load -i backup/credentialmate-frontend-previous.tar
docker-compose up -d
```

## TDD Test Results

**Phase 3 Testing:**
- ✅ Image builds successfully
- ✅ Container starts and serves pages
- ✅ No `/api/api` double-paths in compiled code
- ✅ Image labels and metadata correct
- ✅ Image size reasonable (322MB)

**Phase 6 Testing (After Deployment):**
- 🔄 Login endpoint should now work
- 🔄 Verify API calls use correct URL
- 🔄 Check dashboard loads after successful login

## Important Notes

1. **API URL is baked into the Docker image at build time** - this is correct behavior for Next.js NEXT_PUBLIC_ variables
2. **Localhost fallback is intentional** - it's a safe default if the env var isn't set
3. **The fix is the Dockerfile change** - removing `/api` suffix prevents double paths
4. **Session tracking:** Session ID 20251110-214411

## Files Modified

- `frontend/Dockerfile.prod` - Removed `/api` from NEXT_PUBLIC_API_URL default
- `frontend/lib/error-messages.ts` - Created missing utility module
- `docs/checklists/DOCKER_REBUILD_CHECKLIST.md` - Updated API URL examples
- `scripts/test_docker_build.sh` - Added TDD tests

## Questions?

Refer to:
- `docs/checklists/DOCKER_REBUILD_CHECKLIST.md` - Complete build checklist
- `docs/runbooks/PRODUCTION_DEPLOYMENT.md` - Full deployment runbook
