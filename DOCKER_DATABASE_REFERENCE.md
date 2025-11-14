# Docker Database Reference - CredentialMate

**Last Updated**: 2025-11-12 21:00:00 CST
**Status**: ✅ PRODUCTION READY (CM Naming Convention)

---

## Current Production Database

### Container
- **Name**: `credentialmate-postgres` (docker-compose managed)
- **Port**: `5434` (host) → `5432` (container)
- **Image**: `credentialmate-postgres:CM-20251112-2100-with-extensions`
- **PostgreSQL Version**: 15.8 (exact RDS match)
- **Status**: Running
- **Schema**: HIPAA-compliant with 18 tables
- **Volume**: `credentialmate-postgres-data` (named volume, persistent)

### Tagged Images (CM Naming Convention)
```
credentialmate-postgres:CM-20251112-2100-with-extensions  (current snapshot)
credentialmate-postgres:CM-CURRENT-PROD                   (production reference - moves)
credentialmate-postgres:CM-ROLLBACK-SAFE                  (emergency rollback to pre-migration)
credentialmate-postgres:latest                            (Docker standard)
```

**See:** [CM_NAMING_CONVENTION.md](database-mgmt/CM_NAMING_CONVENTION.md) for full naming standard.

### Database Connection
```bash
# From backend/.env
DATABASE_URL=postgresql://credentialmate:dev_password_123@localhost:5434/credentialmate_dev

# Direct psql access
docker exec -it credentialmate-postgres psql -U credentialmate -d credentialmate_dev
```

### Installed Extensions (3/4)
- ✅ `uuid-ossp` 1.1 - UUID generation
- ✅ `pgcrypto` 1.3 - HIPAA PHI encryption
- ✅ `citext` 1.6 - Case-insensitive text (emails)
- ⚠️ `vector` (pgvector) - Not available in postgres:15.8-alpine (requires custom image for AI features)

---

## Quick Start Commands

### Start Database Container (Docker Compose)
```bash
# Start all services (database, backend, frontend)
docker-compose up -d

# Or start only database
docker-compose up -d postgres
```

### Verify Database is Ready
```bash
docker exec credentialmate-postgres pg_isready -U credentialmate
# Expected output: /var/run/postgresql:5432 - accepting connections
```

### Start Dev Environment (Full Stack)
```bash
# 1. Start database via docker-compose
docker-compose up -d postgres

# 2. Start backend (in background or new terminal)
cd backend && .venv/Scripts/python.exe -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# 3. Start frontend (in background or new terminal)
cd frontend && npm run dev
```

### Check Container Status
```bash
docker ps -a --filter "name=credentialmate"
```

### View Database Schema
```bash
docker exec credentialmate-postgres psql -U credentialmate -d credentialmate_dev -c '\dt'
```

---

## HIPAA Schema Tables (18 Total)

1. `alembic_version` - Migration tracking
2. `audit_logs` - HIPAA audit trail (45 CFR 164.312(b))
3. `change_events` - Data modification tracking
4. `cme_activities` - CME certificate tracking
5. `compliance_requirements` - State-specific requirements
6. `content_specific_cme` - Content-specific CME tracking
7. `delegations` - Provider delegation relationships
8. `documents` - Document metadata
9. `keystroke_logs` - User activity monitoring
10. `licenses` - License tracking
11. `notification_queue` - Email notification queue
12. `password_reset_tokens` - Password reset functionality
13. `state_cme_requirements` - State CME requirements
14. `state_requirements` - General state requirements
15. `token_blacklist` - JWT token revocation (HIPAA 164.312(d))
16. `user_sessions` - Session management
17. `users` - User accounts (encrypted NPI/SSN fields)
18. (Additional table from current schema)

---

## Backup & Recovery

### Create New Tagged Backup (CM Naming Convention)
```bash
# Get current timestamp
TIMESTAMP=$(date +%Y%m%d-%H%M)

# Create pg_dump backup
docker exec credentialmate-postgres pg_dump -U credentialmate -Fc credentialmate_dev > "backups/CM-$TIMESTAMP-manual.dump"

# Commit container as image snapshot
docker commit credentialmate-postgres "credentialmate-postgres:CM-$TIMESTAMP-snapshot"

# Tag as current production
docker tag "credentialmate-postgres:CM-$TIMESTAMP-snapshot" "credentialmate-postgres:CM-CURRENT-PROD"
```

### Restore from Backup File
```bash
# Stop docker-compose services
docker-compose down

# Start only postgres
docker-compose up -d postgres

# Wait for database to be ready
docker exec credentialmate-postgres pg_isready -U credentialmate

# Restore from backup (use specific CM-timestamped backup)
docker exec -i credentialmate-postgres pg_restore -U credentialmate -d credentialmate_dev -c < backups/CM-20251112-2056-pre-migration.dump
```

### Restore from Tagged Image Snapshot
```bash
# Stop current services
docker-compose down

# Remove current volume (CAUTION: This deletes data!)
docker volume rm credentialmate-postgres-data

# Start new container from specific image
docker run -d \
  --name credentialmate-postgres \
  -p 5434:5432 \
  -e POSTGRES_USER=credentialmate \
  -e POSTGRES_PASSWORD=dev_password_123 \
  -e POSTGRES_DB=credentialmate_dev \
  -v credentialmate-postgres-data:/var/lib/postgresql/data \
  credentialmate-postgres:CM-20251112-2100-with-extensions
```

---

## Troubleshooting

### Port Already in Use
```bash
# Check what's using port 5434
netstat -ano | findstr :5434

# Kill process (use PowerShell on Windows)
powershell.exe -Command "Stop-Process -Id <PID> -Force"
```

### Container Won't Start
```bash
# Check logs
docker logs credentialmate-postgres

# Or via docker-compose
docker-compose logs postgres

# Check if port is available
docker port credentialmate-postgres
```

### Database Connection Refused
```bash
# Verify container is running
docker ps | grep credentialmate-postgres

# Verify PostgreSQL is accepting connections
docker exec credentialmate-postgres pg_isready -U credentialmate

# Check backend/.env has correct port (5434)
grep DATABASE_URL backend/.env

# Restart docker-compose services
docker-compose restart postgres
```

---

## DO NOT USE (Legacy/Removed)

❌ **credentialmate-postgres-temp** - Old temporary container on port 5435 (migrated to docker-compose)
❌ **Port 5435** - Old temporary container port (now standardized to 5434)
❌ **Port 5436** - Wrong docker-compose port from old configuration
❌ **Non-CM named images** - Any images without CM-YYYYMMDD-HHMM format (e.g., `20251112-195700-hipaa-schema`)
❌ **Anonymous volumes** - All data now in named volume `credentialmate-postgres-data`

---

## Related Documentation

- [CM_NAMING_CONVENTION.md](database-mgmt/CM_NAMING_CONVENTION.md) - Official CM resource naming standard
- [ai_prompt_postgres_rds_parity.md](database-mgmt/ai_prompt_postgres_rds_parity.md) - PostgreSQL RDS parity requirements
- [DEV_ENVIRONMENT_STARTUP_ISSUES_20251111.md](DEV_ENVIRONMENT_STARTUP_ISSUES_20251111.md) - Complete startup guide with troubleshooting
- [KB-064](.orchestration/KNOWLEDGE_BASE.csv) - Post-HIPAA database configuration
- Session 20251111-195014 - HIPAA clean slate schema deployment
- Session 20251112-2056 - CM naming convention implementation & docker-compose migration
- [ISSUES_LOG.csv](.orchestration/ISSUES_LOG.csv) - Issue ISSUE-036 (WSL2 port forwarding)

---

**Last Updated**: 2025-11-12 21:00:00 CST (Migration to docker-compose + CM naming convention)
**Current Image**: `credentialmate-postgres:CM-20251112-2100-with-extensions`
**PostgreSQL Version**: 15.8 (exact RDS match from infrastructure/terraform/main.tf)
**Container**: `credentialmate-postgres` (docker-compose managed)
**Port**: 5434 (standardized)
**Volume**: `credentialmate-postgres-data` (named volume, persistent)
