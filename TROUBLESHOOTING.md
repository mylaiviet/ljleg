# CredentialMate Troubleshooting Guide

**Last Updated:** 2025-11-13
**Session:** 20251113-030517 (Phase 4)

---

## Quick Diagnostic Commands

Run these first to identify issues:

```bash
# Check all containers are running
docker ps

# Check backend health
docker exec credentialmate-backend curl -s http://localhost:8000/health

# Check database connection
docker exec credentialmate-postgres psql -U credentialmate -d credentialmate_dev -c "SELECT 1"

# View recent logs
docker logs --tail 50 credentialmate-backend
docker logs --tail 50 credentialmate-frontend
docker logs --tail 50 credentialmate-postgres

# Run validation scripts
bash scripts/validate-config.sh
bash scripts/validate-database.sh
bash scripts/verify-integration.sh
```

---

## Common Issues

### 1. Port Already in Use

**Symptoms:**
```
Error: bind: address already in use
Cannot start container: port is already allocated
```

**Diagnosis:**
```bash
# Check what's using the ports
netstat -ano | findstr :8001
netstat -ano | findstr :5435
netstat -ano | findstr :3000
```

**Solutions:**

**Option A: Stop conflicting process**
```bash
# Kill process by PID (from netstat output)
taskkill /PID <PID> /F
```

**Option B: Change CredentialMate ports**
1. Edit `docker-compose.yml`:
   ```yaml
   ports:
     - "8002:8000"  # Change 8001 to 8002
   ```
2. Update `frontend/.env.local`:
   ```bash
   NEXT_PUBLIC_API_URL=http://localhost:8002
   ```
3. Rebuild containers:
   ```bash
   docker-compose down
   docker-compose up -d
   ```

---

### 2. Frontend Can't Reach Backend (CORS Errors)

**Symptoms:**
```
Access to fetch at 'http://localhost:8001' blocked by CORS policy
Network Error: Failed to fetch
```

**Diagnosis:**
```bash
# Check frontend env
docker exec credentialmate-frontend printenv NEXT_PUBLIC_API_URL

# Should output: http://localhost:8001
```

**Solutions:**

**Fix 1: Update frontend/.env.local**
```bash
# Edit frontend/.env.local
NEXT_PUBLIC_API_URL=http://localhost:8001  # Must match backend port

# Rebuild frontend
docker-compose up -d --build frontend
```

**Fix 2: Check backend CORS settings**
```bash
# backend/.env should include:
CORS_ORIGINS=http://localhost:3000,http://localhost:3001,http://127.0.0.1:3000

# Restart backend
docker-compose restart backend
```

**Fix 3: Verify port mapping**
```bash
docker port credentialmate-backend 8000
# Should show: 0.0.0.0:8001
```

---

### 3. Database Connection Refused

**Symptoms:**
```
psycopg2.OperationalError: connection refused
FATAL: database "credentialmate_dev" does not exist
```

**Diagnosis:**
```bash
# Check database is running
docker ps | grep credentialmate-postgres

# Check database exists
docker exec credentialmate-postgres psql -U credentialmate -l
```

**Solutions:**

**Fix 1: Database not running**
```bash
docker-compose up -d postgres
```

**Fix 2: Wrong port in backend/.env**
```bash
# Edit backend/.env
DATABASE_URL=postgresql://credentialmate:dev_password_123@127.0.0.1:5435/credentialmate_dev
                                                                       ^^^^ Must be 5435

# Restart backend
docker-compose restart backend
```

**Fix 3: Database doesn't exist**
```bash
# Create database
docker exec credentialmate-postgres psql -U credentialmate -c "CREATE DATABASE credentialmate_dev;"

# Run migrations
docker exec credentialmate-backend alembic upgrade head
```

---

### 4. Alembic Migration Errors

**Symptoms:**
```
Can't locate revision identified by '58d3f20f5859'
Target database is not up to date
```

**Diagnosis:**
```bash
# Check current version
docker exec credentialmate-backend alembic current

# Expected output: 7f8a1c2d3e4f (head)
```

**Solutions:**

**Fix 1: Ghost version (version doesn't exist in code)**

See [DATABASE_RECOVERY.md](DATABASE_RECOVERY.md) for full procedure.

Quick fix:
```bash
# Connect to database
docker exec credentialmate-postgres psql -U credentialmate -d credentialmate_dev

# Update to head version
UPDATE alembic_version SET version_num = '7f8a1c2d3e4f';
\q

# Verify
docker exec credentialmate-backend alembic current
# Should show: 7f8a1c2d3e4f (head)
```

**Fix 2: Schema drift (models don't match database)**
```bash
# Check for drift
docker exec credentialmate-backend alembic check

# If drift detected, create migration
docker exec credentialmate-backend alembic revision --autogenerate -m "fix schema drift"

# Apply migration
docker exec credentialmate-backend alembic upgrade head
```

---

### 5. Login Fails with Valid Credentials

**Symptoms:**
```
401 Unauthorized
Invalid credentials
Email or password incorrect
```

**Diagnosis:**
```bash
# Check admin user exists
docker exec credentialmate-postgres psql -U credentialmate -d credentialmate_dev -c \
  "SELECT email, role, is_active FROM users WHERE email = 'admin@example.com';"

# Should return: admin@example.com | admin | t
```

**Solutions:**

**Fix 1: Admin user doesn't exist**
```bash
# Create admin user (requires backend Python environment)
docker exec credentialmate-backend python -c "
from app.database import SessionLocal
from app.models.user import User
from app.services.auth_service import AuthService

db = SessionLocal()
auth = AuthService(db)
user = auth.create_admin(
    email='admin@example.com',
    password='admin123',
    first_name='Admin',
    last_name='User'
)
db.commit()
print(f'Created admin: {user.email}')
"
```

**Fix 2: Password incorrect**
```bash
# Reset admin password
docker exec credentialmate-backend python -c "
from app.database import SessionLocal
from app.models.user import User
from passlib.context import CryptContext

db = SessionLocal()
pwd_context = CryptContext(schemes=['bcrypt'], deprecated='auto')

user = db.query(User).filter(User.email == 'admin@example.com').first()
user.hashed_password = pwd_context.hash('admin123')
db.commit()
print('Password reset to: admin123')
"
```

**Fix 3: Account deactivated**
```bash
# Reactivate user
docker exec credentialmate-postgres psql -U credentialmate -d credentialmate_dev -c \
  "UPDATE users SET is_active = true WHERE email = 'admin@example.com';"
```

---

### 6. Container Keeps Restarting

**Symptoms:**
```
docker ps shows container restarting every few seconds
Container exits immediately after starting
```

**Diagnosis:**
```bash
# Check container logs
docker logs credentialmate-backend --tail 100

# Check exit code
docker inspect credentialmate-backend --format='{{.State.ExitCode}}'
```

**Common Causes:**

**Cause 1: Missing environment variable**
```bash
# Check all required vars are set
docker exec credentialmate-backend env | grep DATABASE_URL
docker exec credentialmate-backend env | grep SECRET_KEY
```

**Cause 2: Database not ready (backend waits for DB)**
```bash
# Ensure postgres is healthy first
docker-compose up -d postgres
sleep 10
docker-compose up -d backend
```

**Cause 3: Python module import error**
```bash
# Check for Python errors in logs
docker logs credentialmate-backend 2>&1 | grep -i "error\|traceback\|importerror"

# Rebuild if needed
docker-compose build --no-cache backend
docker-compose up -d backend
```

---

### 7. File Upload Failures

**Symptoms:**
```
500 Internal Server Error on file upload
"Failed to parse document"
Upload hangs indefinitely
```

**Diagnosis:**
```bash
# Check S3 mock is enabled (dev environment)
docker exec credentialmate-backend printenv USE_MOCK_DOCUMENT_PARSER
# Should output: true

# Check backend logs for upload errors
docker logs credentialmate-backend | grep -i "upload\|document\|parser"
```

**Solutions:**

**Fix 1: AWS credentials not set (even for mock)**
```bash
# backend/.env should have (dev values OK for mock)
AWS_ACCESS_KEY_ID=your-access-key-id
AWS_SECRET_ACCESS_KEY=your-secret-access-key
AWS_S3_BUCKET=your-bucket-name
USE_MOCK_DOCUMENT_PARSER=true

# Restart backend
docker-compose restart backend
```

**Fix 2: File too large**
```
# Check NGINX client_max_body_size if using reverse proxy
# Default FastAPI limit is 20MB
```

**Fix 3: Invalid file type**
```
# Supported types: PDF, PNG, JPG, TIFF
# Check file MIME type matches extension
```

---

### 8. Frontend Shows "API Unavailable"

**Symptoms:**
```
Frontend loads but shows "Cannot connect to API"
All API calls fail with network errors
```

**Diagnosis:**
```bash
# Test from frontend container
docker exec credentialmate-frontend wget -q -O- http://credentialmate-backend:8000/health

# Should return: {"status":"healthy"...}
```

**Solutions:**

**Fix 1: Backend not running**
```bash
docker-compose up -d backend
```

**Fix 2: Docker network issue**
```bash
# Recreate network
docker-compose down
docker network prune -f
docker-compose up -d
```

**Fix 3: Wrong API URL in frontend**
```bash
# Check frontend environment
docker exec credentialmate-frontend printenv | grep API_URL

# Should show:
# NEXT_PUBLIC_API_URL=http://localhost:8001

# If incorrect, rebuild frontend:
# 1. Fix frontend/.env.local
# 2. docker-compose up -d --build frontend
```

---

## Database Recovery Procedures

### Full Database Recovery

If database is corrupted or migrations are broken:

1. **Create backup** (if data exists):
   ```bash
   docker exec credentialmate-postgres pg_dump -U credentialmate -d credentialmate_dev -F c > backup.dump
   ```

2. **Drop and recreate database**:
   ```bash
   docker exec credentialmate-postgres psql -U credentialmate -c "DROP DATABASE credentialmate_dev;"
   docker exec credentialmate-postgres psql -U credentialmate -c "CREATE DATABASE credentialmate_dev;"
   ```

3. **Run migrations**:
   ```bash
   docker exec credentialmate-backend alembic upgrade head
   ```

4. **Verify schema**:
   ```bash
   bash scripts/validate-database.sh
   ```

5. **Restore data** (if needed):
   ```bash
   docker exec -i credentialmate-postgres pg_restore -U credentialmate -d credentialmate_dev < backup.dump
   ```

### Alembic Version Recovery

See [DATABASE_RECOVERY.md](DATABASE_RECOVERY.md) for detailed Alembic recovery procedures.

---

## Performance Issues

### Slow API Responses

**Diagnosis:**
```bash
# Check database query performance
docker exec credentialmate-postgres psql -U credentialmate -d credentialmate_dev -c \
  "SELECT query, calls, total_time, mean_time FROM pg_stat_statements ORDER BY mean_time DESC LIMIT 10;"

# Check container resource usage
docker stats --no-stream
```

**Solutions:**
- Add indexes to frequently queried columns
- Enable query result caching
- Increase container memory limits in docker-compose.yml
- Use database connection pooling (already configured in SQLAlchemy)

### High Memory Usage

**Diagnosis:**
```bash
docker stats credentialmate-backend --no-stream
docker stats credentialmate-postgres --no-stream
```

**Solutions:**
```yaml
# Add resource limits to docker-compose.yml
services:
  backend:
    deploy:
      resources:
        limits:
          memory: 2G
        reservations:
          memory: 512M
```

---

## Logging & Debugging

### Enable Debug Logging

**Backend:**
```bash
# Edit backend/.env
DEBUG=true
LOG_LEVEL=DEBUG

# Restart
docker-compose restart backend
```

**Frontend:**
```bash
# Edit frontend/.env.local
NEXT_PUBLIC_DEBUG=true

# Rebuild
docker-compose up -d --build frontend
```

### View Realtime Logs

```bash
# Follow all logs
docker-compose logs -f

# Follow specific service
docker logs -f credentialmate-backend

# Filter by keyword
docker logs credentialmate-backend 2>&1 | grep -i error
```

### Export Logs for Support

```bash
# Export all container logs
docker-compose logs > logs-$(date +%Y%m%d-%H%M).txt

# Export database state
bash scripts/validate-database.sh > db-state.txt
bash scripts/validate-config.sh > config-state.txt
bash scripts/verify-integration.sh > integration-state.txt
```

---

## Emergency Reset

If all else fails, complete system reset:

⚠️ **WARNING: This deletes all data!**

```bash
# Stop and remove all containers
docker-compose down -v

# Remove all images (optional, forces rebuild)
docker images | grep credentialmate | awk '{print $3}' | xargs docker rmi

# Clean rebuild
docker-compose build --no-cache
docker-compose up -d

# Verify
bash scripts/verify-integration.sh
```

---

## Getting Help

### Before Reporting Issues

1. Run diagnostic commands (top of this document)
2. Export logs: `docker-compose logs > logs.txt`
3. Run validation scripts
4. Check this troubleshooting guide

### Reporting Issues

Include:
- Output of `docker ps`
- Output of `docker-compose logs`
- Output of validation scripts
- Steps to reproduce the issue
- Expected vs actual behavior

---

## Related Documentation

- [CONFIGURATION_REFERENCE.md](CONFIGURATION_REFERENCE.md) - Configuration settings
- [DATABASE_SCHEMA.md](DATABASE_SCHEMA.md) - Database structure
- [DATABASE_RECOVERY.md](DATABASE_RECOVERY.md) - Database recovery procedures
- [README.md](README.md) - Quick start guide

---

**Maintained by:** Claude Code
**Session Tracker:** TRK-13030533
