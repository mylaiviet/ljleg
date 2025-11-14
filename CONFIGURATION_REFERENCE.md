# CredentialMate Configuration Reference

**Last Updated:** 2025-11-13
**Session:** 20251113-030517 (Phase 4)
**Status:** Production-Ready Configuration

---

## Overview

This document provides the definitive reference for all CredentialMate configuration settings. All port mappings, environment variables, and service configurations are documented here to prevent configuration drift.

---

## Port Mappings

### Production Ports (External → Internal)

| Service    | External Port | Internal Port | Purpose                          |
|------------|---------------|---------------|----------------------------------|
| PostgreSQL | **5435**      | 5432          | Database connections             |
| Backend    | **8001**      | 8000          | FastAPI REST API                 |
| Frontend   | **3000**      | 3000          | Next.js web application          |

### Important Notes

- **Port 5435**: PostgreSQL exposed to host (avoids conflict with standard 5432)
- **Port 8001**: Backend API (avoids conflict with common dev servers on 8000)
- **Port 3000**: Frontend accessible at [http://localhost:3000](http://localhost:3000)

---

## Environment Variables

### Backend Configuration (`backend/.env`)

```bash
# Server Configuration
PORT=8000                    # Internal port (Docker maps to 8001)
HOST=0.0.0.0                 # Listen on all interfaces

# Database Configuration
DATABASE_URL=postgresql://credentialmate:dev_password_123@127.0.0.1:5435/credentialmate_dev

# Security
SECRET_KEY=dev-secret-key-change-in-production-minimum-32-characters

# Environment
ENVIRONMENT=development
DEBUG=true
RELOAD=true

# CORS (Frontend origins)
CORS_ORIGINS=http://localhost:3000,http://localhost:3001,http://127.0.0.1:3000,http://127.0.0.1:3001

# Field-level encryption key for PHI
ENCRYPTION_KEY=P-i6klR5wuLZb6T8-_Afs7QwngUvBIgBF1sBLJDm_90=
```

### Frontend Configuration (`frontend/.env.local`)

```bash
# Server Configuration
PORT=3000

# API Configuration
NEXT_PUBLIC_API_URL=http://localhost:8001    # Must match backend external port

# Feature Flags
NEXT_PUBLIC_USE_MOCK_DATA=false
NEXT_PUBLIC_USE_MOCK_UPLOAD=false
```

### Docker Compose Environment

```yaml
services:
  postgres:
    container_name: credentialmate-postgres
    ports:
      - "5435:5432"
    environment:
      POSTGRES_DB: credentialmate_dev
      POSTGRES_USER: credentialmate
      POSTGRES_PASSWORD: dev_password_123

  backend:
    container_name: credentialmate-backend
    ports:
      - "8001:8000"
    environment:
      DATABASE_URL: postgresql://credentialmate:dev_password_123@credentialmate-postgres:5432/credentialmate_dev

  frontend:
    container_name: credentialmate-frontend
    ports:
      - "3000:3000"
    environment:
      NEXT_PUBLIC_API_URL: http://localhost:8001
```

---

## Database Configuration

### Connection Details

- **Database Name:** `credentialmate_dev`
- **Username:** `credentialmate`
- **Password:** `dev_password_123` (development only)
- **Host (from host machine):** `127.0.0.1:5435`
- **Host (from Docker):** `credentialmate-postgres:5432`
- **PostgreSQL Version:** 15.8

### Alembic Migration Tracking

- **Current Version:** `7f8a1c2d3e4f` (head)
- **Total Tables:** 18
- **Migration Path:**
  ```
  base → a1b2c3d4e5f6 → b2c3d4e5f6a7 → c3d4e5f6a7b8 → 7f8a1c2d3e4f (head)
  ```

---

## Service Connectivity

### Docker Network: `credentialmate_default`

All services communicate via internal Docker network:

- **Frontend → Backend:** `http://credentialmate-backend:8000`
- **Backend → Database:** `postgresql://credentialmate:dev_password_123@credentialmate-postgres:5432/credentialmate_dev`

### External Access (from host machine)

- **Frontend:** [http://localhost:3000](http://localhost:3000)
- **Backend API:** [http://localhost:8001](http://localhost:8001)
- **Database:** `postgresql://credentialmate:dev_password_123@127.0.0.1:5435/credentialmate_dev`

---

## Default Credentials

### Admin User

- **Email:** `admin@example.com`
- **Password:** `admin123`
- **Role:** `admin`
- **Created:** Database seed script

### Important Security Notes

⚠️ **Development Only** - These credentials are for development environments only. Change immediately in production.

---

## Validation Scripts

### Configuration Validation

```bash
bash scripts/validate-config.sh
```

Checks:
- Backend port is 8001 in docker-compose.yml
- Database port is 5435 in docker-compose.yml
- Frontend environment points to port 8001

### Database Validation

```bash
bash scripts/validate-database.sh
```

Checks:
- Alembic version is correct (7f8a1c2d3e4f)
- 18 tables exist
- No schema drift detected

### Integration Validation

```bash
bash scripts/verify-integration.sh
```

Checks:
- Backend health endpoint responds
- Frontend can reach backend via Docker network
- Backend can connect to database
- Admin user exists
- All containers running
- Port mappings correct

---

## Common Configuration Issues

### Issue 1: Port Already in Use

**Symptoms:** Docker fails to start container with "port is already allocated"

**Solution:**
```bash
# Check what's using the port
netstat -ano | findstr :8001

# Kill the process or change port in docker-compose.yml
```

### Issue 2: Frontend Can't Reach Backend

**Symptoms:** CORS errors, network errors in browser console

**Solution:** Verify `frontend/.env.local` has correct API URL:
```bash
NEXT_PUBLIC_API_URL=http://localhost:8001
```

Rebuild frontend container:
```bash
docker-compose up -d --build frontend
```

### Issue 3: Database Connection Refused

**Symptoms:** Backend logs show connection errors

**Solution:** Verify `backend/.env` has correct database URL:
```bash
DATABASE_URL=postgresql://credentialmate:dev_password_123@127.0.0.1:5435/credentialmate_dev
```

Check database is running:
```bash
docker ps | grep credentialmate-postgres
```

### Issue 4: Alembic Version Mismatch

**Symptoms:** "Can't locate revision" errors

**Solution:** See [DATABASE_RECOVERY.md](DATABASE_RECOVERY.md) for Alembic recovery procedures.

---

## Configuration Change Checklist

When changing ports or connection strings:

- [ ] Update `docker-compose.yml` port mappings
- [ ] Update `backend/.env` DATABASE_URL
- [ ] Update `frontend/.env.local` NEXT_PUBLIC_API_URL
- [ ] Update `backend/.env` CORS_ORIGINS if needed
- [ ] Rebuild affected containers
- [ ] Run validation scripts
- [ ] Update this documentation

---

## Related Documentation

- [DATABASE_SCHEMA.md](DATABASE_SCHEMA.md) - Database schema reference
- [TROUBLESHOOTING.md](TROUBLESHOOTING.md) - Common issues and solutions
- [README.md](README.md) - Quick start guide
- [DATABASE_RECOVERY.md](DATABASE_RECOVERY.md) - Database recovery procedures

---

**Maintained by:** Claude Code
**Session Tracker:** TRK-13030533
