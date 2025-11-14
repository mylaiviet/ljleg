# CredentialMate Development Environment Setup Guide

**Last Updated:** 2025-11-13
**Version:** 2.0
**Status:** Production-Ready Configuration

---

## 🚀 Quick Start (5 Minutes)

### Prerequisites
- **Docker Desktop** installed and running
- **Git** installed
- **Web Browser** (Chrome, Firefox, or Edge)

### Start Everything

```bash
# 1. Clone repository (if not already done)
git clone <repository-url>
cd credentialmate

# 2. Start all services with Docker
docker-compose up -d

# 3. Wait 30 seconds for services to initialize
# Watch the logs if you want to see startup progress:
docker-compose logs -f

# 4. Verify everything is running
bash scripts/verify-integration.sh
```

### Access the Application

- **Frontend:** http://localhost:3000
- **Backend API Docs:** http://localhost:8001/docs
- **Database:** localhost:5435

### Test Login

```
Email: admin@blueshift.com
Password: BlueShift2024!
```

**That's it!** You're ready to develop. 🎉

---

## 📋 Detailed Setup Instructions

### Step 1: Install Prerequisites

#### Windows
```powershell
# Install Docker Desktop
# Download from: https://www.docker.com/products/docker-desktop

# Install Git (if not already installed)
# Download from: https://git-scm.com/download/win

# Verify installations
docker --version
git --version
```

#### macOS
```bash
# Install Docker Desktop
# Download from: https://www.docker.com/products/docker-desktop

# Install Git (if not already installed)
brew install git

# Verify installations
docker --version
git --version
```

#### Linux
```bash
# Install Docker
sudo apt-get update
sudo apt-get install docker.io docker-compose

# Install Git
sudo apt-get install git

# Verify installations
docker --version
docker-compose --version
git --version
```

---

### Step 2: Clone Repository

```bash
# Clone the repository
git clone <repository-url>
cd credentialmate

# Verify you're in the right directory
ls -la
# You should see: docker-compose.yml, frontend/, backend/, scripts/
```

---

### Step 3: Start Docker Services

```bash
# Start all services in detached mode
docker-compose up -d

# Expected output:
# ✔ Container credentialmate-postgres   Started
# ✔ Container credentialmate-backend    Started
# ✔ Container credentialmate-frontend   Started
```

**What's Starting:**
- **PostgreSQL 15.8** - Database on port 5435
- **FastAPI Backend** - Python API on port 8001
- **Next.js Frontend** - React app on port 3000

---

### Step 4: Wait for Initialization

Services need ~30 seconds to fully initialize.

**Watch the logs:**
```bash
# Follow all logs
docker-compose logs -f

# Or watch specific service
docker logs -f credentialmate-backend
docker logs -f credentialmate-frontend
docker logs -f credentialmate-postgres
```

**Look for these success messages:**

**Backend:**
```
INFO:     Application startup complete.
INFO:     Uvicorn running on http://0.0.0.0:8000
```

**Frontend:**
```
✓ Ready in 2.3s
- Local:        http://localhost:3000
```

**Database:**
```
PostgreSQL init process complete; ready for start up.
database system is ready to accept connections
```

Press `Ctrl+C` to stop following logs (containers keep running).

---

### Step 5: Verify System Health

Run the automated validation script:

```bash
bash scripts/verify-integration.sh
```

**Expected Output:**
```
=== CredentialMate Integration Verification ===

1. Backend Health Check...
   ✅ Backend is healthy
2. Frontend -> Backend Connectivity...
   ✅ Frontend can reach backend
3. Backend -> Database Connectivity...
   ✅ Backend can connect to database
4. Admin User Exists...
   ✅ Admin user exists: admin@blueshift.com
5. Container Status...
   ✅ All containers are running
6. Port Mappings...
   ✅ All port mappings correct

✅ All integration checks passed!

System is ready for use:
  - Frontend: http://localhost:3000
  - Backend API: http://localhost:8001
  - Database: localhost:5435
  - Admin: admin@blueshift.com / BlueShift2024!
```

If all checks pass, you're good to go! ✅

---

### Step 6: Access the Application

#### Frontend (Main Application)
**URL:** http://localhost:3000

**Pages:**
- Landing page: http://localhost:3000
- Login: http://localhost:3000/login
- Register: http://localhost:3000/register
- Dashboard: http://localhost:3000/dashboard (after login)

#### Backend API Documentation
**URL:** http://localhost:8001/docs

**Features:**
- Interactive Swagger UI
- Test all API endpoints
- View request/response schemas
- Try authentication flows

#### Database Access

**Connection Details:**
```
Host: localhost
Port: 5435
Database: credentialmate_dev
Username: credentialmate
Password: dev_password_123
```

**Connect with psql:**
```bash
docker exec -it credentialmate-postgres psql -U credentialmate -d credentialmate_dev
```

**Or use a GUI client:**
- pgAdmin
- DBeaver
- DataGrip

---

## 👤 User Accounts

### Admin Accounts

| Email | Password | Role | Access |
|-------|----------|------|--------|
| admin@blueshift.com | BlueShift2024! | Super Admin | Full system access |
| support@blueshift.com | BlueShift2024! | Support Admin | Support functions |
| compliance@blueshift.com | BlueShift2024! | Compliance Admin | Compliance features |

### Provider Accounts (Sample)

**Password for all providers:** `Provider2024!`

- provider.md1@example.com through provider.md18@example.com
- provider.do1@example.com through provider.do7@example.com

### Delegate Accounts

**Password for all delegates:** `Delegate2024!`

- delegate1@credentialmate.com
- delegate2@credentialmate.com
- delegate3@credentialmate.com
- delegate4@credentialmate.com

---

## 🛠️ Common Development Tasks

### View Logs

```bash
# All services
docker-compose logs -f

# Specific service
docker logs -f credentialmate-backend
docker logs -f credentialmate-frontend
docker logs -f credentialmate-postgres

# Last 50 lines
docker logs --tail 50 credentialmate-backend
```

### Restart Services

```bash
# Restart all services
docker-compose restart

# Restart specific service
docker-compose restart backend
docker-compose restart frontend
docker-compose restart postgres
```

### Rebuild Containers

```bash
# Rebuild all (after code changes)
docker-compose up -d --build

# Rebuild specific service
docker-compose up -d --build backend
docker-compose up -d --build frontend
```

### Stop Services

```bash
# Stop all (containers remain)
docker-compose stop

# Stop and remove containers
docker-compose down

# Stop and remove containers + volumes (deletes database!)
docker-compose down -v
```

### Database Operations

```bash
# Connect to database
docker exec -it credentialmate-postgres psql -U credentialmate -d credentialmate_dev

# Run SQL query
docker exec credentialmate-postgres psql -U credentialmate -d credentialmate_dev -c "SELECT COUNT(*) FROM users;"

# Create database backup
docker exec credentialmate-postgres pg_dump -U credentialmate -d credentialmate_dev -F c > backup.dump

# Restore database backup
docker cp backup.dump credentialmate-postgres:/tmp/backup.dump
docker exec credentialmate-postgres pg_restore -U credentialmate -d credentialmate_dev /tmp/backup.dump

# Seed fresh data
docker exec credentialmate-backend python app/scripts/seed_users_admins.py
```

### Backend Operations

```bash
# Run migrations
docker exec credentialmate-backend alembic upgrade head

# Check migration status
docker exec credentialmate-backend alembic current

# Check for schema drift
docker exec credentialmate-backend alembic check

# Run tests
docker exec credentialmate-backend pytest

# Run specific test file
docker exec credentialmate-backend pytest tests/test_auth.py

# Access Python shell
docker exec -it credentialmate-backend python
```

### Frontend Operations

```bash
# Access frontend container shell
docker exec -it credentialmate-frontend sh

# View frontend build logs
docker logs credentialmate-frontend

# Rebuild frontend after .env.local changes
docker-compose up -d --build frontend
```

---

## 🔍 Validation & Testing

### Configuration Validation

```bash
# Validate all configuration
bash scripts/validate-config.sh

# Expected: All port mappings correct
```

### Database Validation

```bash
# Validate database schema
bash scripts/validate-database.sh

# Expected:
# - Alembic version: 7f8a1c2d3e4f (head)
# - 18 tables present
# - No schema drift
```

### Integration Validation

```bash
# Full integration check
bash scripts/verify-integration.sh

# Expected: All 6 checks passing
```

### Run Backend Tests

```bash
# All tests
docker exec credentialmate-backend pytest

# With coverage
docker exec credentialmate-backend pytest --cov=app --cov-report=html

# Specific test file
docker exec credentialmate-backend pytest tests/test_auth.py -v

# Integration tests only
docker exec credentialmate-backend pytest -m integration
```

---

## 🐛 Troubleshooting

### Port Already in Use

**Error:** `port is already allocated`

**Solution:**
```bash
# Find what's using the port
netstat -ano | findstr :8001
netstat -ano | findstr :5435
netstat -ano | findstr :3000

# Kill the process or change ports in docker-compose.yml
```

### Container Won't Start

**Check logs:**
```bash
docker logs credentialmate-backend
docker logs credentialmate-frontend
docker logs credentialmate-postgres
```

**Common fixes:**
```bash
# Restart Docker Desktop
# Then:
docker-compose down
docker-compose up -d

# Or rebuild:
docker-compose up -d --build
```

### Database Connection Errors

**Verify database is running:**
```bash
docker ps | grep postgres

# Check database accepts connections
docker exec credentialmate-postgres psql -U credentialmate -d credentialmate_dev -c "SELECT 1;"
```

**Check backend .env file:**
```bash
# Should have:
DATABASE_URL=postgresql://credentialmate:dev_password_123@127.0.0.1:5435/credentialmate_dev
```

### Frontend Can't Reach Backend

**Check frontend environment:**
```bash
docker exec credentialmate-frontend printenv NEXT_PUBLIC_API_URL

# Should output: http://localhost:8001
```

**If wrong, fix frontend/.env.local:**
```bash
# Edit frontend/.env.local
NEXT_PUBLIC_API_URL=http://localhost:8001

# Rebuild frontend
docker-compose up -d --build frontend
```

### Login Not Working

**Check admin user exists:**
```bash
docker exec credentialmate-postgres psql -U credentialmate -d credentialmate_dev -c \
  "SELECT email, role FROM users WHERE role = 'admin';"
```

**Reseed users if needed:**
```bash
docker exec credentialmate-backend python app/scripts/seed_users_admins.py
```

**Current admin credentials:**
- Email: `admin@blueshift.com`
- Password: `BlueShift2024!`

### More Help

See the comprehensive troubleshooting guide:
```bash
cat TROUBLESHOOTING.md
```

Or check configuration reference:
```bash
cat CONFIGURATION_REFERENCE.md
```

---

## 📚 Additional Resources

### Documentation Files

- **[CONFIGURATION_REFERENCE.md](CONFIGURATION_REFERENCE.md)** - Complete configuration guide
- **[DATABASE_SCHEMA.md](DATABASE_SCHEMA.md)** - Database structure and relationships
- **[TROUBLESHOOTING.md](TROUBLESHOOTING.md)** - Common issues and solutions
- **[README.md](README.md)** - Project overview and quick start

### Validation Scripts

- **[scripts/verify-integration.sh](scripts/verify-integration.sh)** - Full integration check
- **[scripts/validate-config.sh](scripts/validate-config.sh)** - Configuration validation
- **[scripts/validate-database.sh](scripts/validate-database.sh)** - Database validation

### API Documentation

- Swagger UI: http://localhost:8001/docs
- ReDoc: http://localhost:8001/redoc
- OpenAPI JSON: http://localhost:8001/openapi.json

---

## 🔄 Development Workflow

### Daily Startup

```bash
# 1. Start Docker Desktop
# 2. Start services
docker-compose up -d

# 3. Verify system
bash scripts/verify-integration.sh

# 4. Start coding!
```

### After Code Changes

**Backend changes:**
```bash
# Restart backend (hot reload enabled)
docker-compose restart backend

# Or rebuild if requirements.txt changed
docker-compose up -d --build backend
```

**Frontend changes:**
```bash
# Next.js has hot reload - changes appear automatically
# Only rebuild if package.json changed
docker-compose up -d --build frontend
```

**Database schema changes:**
```bash
# Create migration
docker exec credentialmate-backend alembic revision --autogenerate -m "description"

# Apply migration
docker exec credentialmate-backend alembic upgrade head

# Verify
bash scripts/validate-database.sh
```

### Before Committing

```bash
# 1. Run all validation
bash scripts/validate-config.sh
bash scripts/validate-database.sh
bash scripts/verify-integration.sh

# 2. Run tests
docker exec credentialmate-backend pytest

# 3. Check logs for errors
docker-compose logs | grep -i error

# 4. Commit your changes
git add .
git commit -m "Your message"
```

### End of Day

```bash
# Stop services (saves resources)
docker-compose stop

# Or leave running if you'll restart tomorrow
# Services will auto-start with Docker Desktop
```

---

## 🎯 Quick Reference

### Essential Commands

```bash
# Start everything
docker-compose up -d

# Stop everything
docker-compose stop

# Restart everything
docker-compose restart

# View logs
docker-compose logs -f

# Rebuild after changes
docker-compose up -d --build

# Validate system
bash scripts/verify-integration.sh

# Database shell
docker exec -it credentialmate-postgres psql -U credentialmate -d credentialmate_dev

# Backend shell
docker exec -it credentialmate-backend bash

# Frontend shell
docker exec -it credentialmate-frontend sh
```

### Essential URLs

```
Frontend:        http://localhost:3000
Login:           http://localhost:3000/login
Backend API:     http://localhost:8001/docs
Database:        localhost:5435
```

### Essential Credentials

```
Admin:           admin@blueshift.com / BlueShift2024!
Provider:        provider.md1@example.com / Provider2024!
Delegate:        delegate1@credentialmate.com / Delegate2024!
Database:        credentialmate / dev_password_123
```

---

## ✅ Success Checklist

Before you start developing, verify:

- [ ] Docker Desktop is running
- [ ] All 3 containers are running (`docker ps`)
- [ ] Backend health check passes (http://localhost:8001/health)
- [ ] Frontend loads (http://localhost:3000)
- [ ] Can login with admin@blueshift.com
- [ ] All validation scripts pass
- [ ] Database has users (`docker exec credentialmate-postgres psql -U credentialmate -d credentialmate_dev -c "SELECT COUNT(*) FROM users;"`)

---

**Happy Coding!** 🚀

**Questions or Issues?**
- Check [TROUBLESHOOTING.md](TROUBLESHOOTING.md)
- View logs: `docker-compose logs -f`
- Run validation: `bash scripts/verify-integration.sh`

---

**Last Updated:** 2025-11-13
**Maintained by:** Claude Code
**Session:** 20251113-030517
