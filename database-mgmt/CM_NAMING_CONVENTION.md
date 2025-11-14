# CM Resource Naming Convention

**Established:** 2025-11-12
**Status:** Production Standard

All CredentialMate Docker and database resources use timestamp-based naming for complete traceability and version control.

---

## Format

```
CM-YYYYMMDD-HHMM-description
```

**Components:**
- `CM` - CredentialMate prefix
- `YYYYMMDD` - Date (year-month-day)
- `HHMM` - Time in 24-hour format (hour-minute)
- `description` - Brief, hyphen-separated description

---

## Applied Resources

### 1. Docker Images
**Format:** `credentialmate-postgres:CM-YYYYMMDD-HHMM-description`

**Examples:**
```bash
credentialmate-postgres:CM-20251112-2100-with-extensions
credentialmate-postgres:CM-20251112-2056-temp-backup
```

**Special Tags:**
- `CM-CURRENT-PROD` - Current production snapshot (moves with each deployment)
- `CM-ROLLBACK-SAFE` - Emergency rollback point
- `latest` - Latest stable version (Docker convention)

### 2. Backup Files
**Format:** `CM-YYYYMMDD-HHMM-description.dump`

**Examples:**
```bash
backups/daily/CM-20251112-2056-daily.dump
backups/weekly/CM-20251110-0300-weekly.dump
backups/monthly/CM-20251101-0400-monthly.dump
backups/CM-20251112-2056-pre-migration.dump
```

### 3. Docker Containers
**Container Names:**
- `credentialmate-postgres` - Main database (docker-compose managed, simple name)
- `credentialmate-backend` - Backend API
- `credentialmate-frontend` - Frontend app

**Note:** Container names stay simple for docker-compose compatibility. Images use CM timestamps.

### 4. Volumes
**Named Volumes:**
- `credentialmate-postgres-data` - Database persistent storage (simple for docker-compose)
- `credentialmate-backend-cache` - Backend cache (if needed)

**Note:** Volumes use simple names for docker-compose. Snapshots are managed via Docker images.

---

## Benefits

### 1. Chronological Sorting
```bash
$ docker images | grep credentialmate-postgres
credentialmate-postgres   CM-20251112-2100-with-extensions   7bb94dcf974e   2 minutes ago
credentialmate-postgres   CM-20251112-2056-temp-backup       22cf5da830cf   6 minutes ago
credentialmate-postgres   CM-20251111-1957-hipaa-schema      b9bd2dbcf8f2   1 day ago
```

Automatically sorts by date and time!

### 2. Instant Visibility
**No confusion** about:
- Which is the latest?
- When was this created?
- What's in this snapshot?

### 3. Traceability
Link resources to:
- Session logs
- Git commits
- Documentation
- Knowledge base entries

### 4. Professional DevOps Standard
Matches industry best practices:
- AWS ECR tagging patterns
- Kubernetes deployment versions
- CI/CD artifact naming

---

## Usage Examples

### Creating a New Database Snapshot
```bash
# Get current timestamp
TIMESTAMP=$(date +%Y%m%d-%H%M)

# Commit container
docker commit credentialmate-postgres "credentialmate-postgres:CM-$TIMESTAMP-description"

# Tag as current production
docker tag "credentialmate-postgres:CM-$TIMESTAMP-description" "credentialmate-postgres:CM-CURRENT-PROD"
```

### Creating a Backup
```bash
# Get current timestamp
TIMESTAMP=$(date +%Y%m%d-%H%M)

# Create backup
docker exec credentialmate-postgres pg_dump -U credentialmate -Fc credentialmate_dev > "backups/daily/CM-$TIMESTAMP-daily.dump"
```

### Restoring from Specific Point in Time
```bash
# List available backups (automatically sorted)
ls -lt backups/daily/CM-*.dump | head -5

# Restore from specific timestamp
docker exec -i credentialmate-postgres pg_restore -U credentialmate -d credentialmate_dev -c < backups/daily/CM-20251112-2056-daily.dump
```

### Rollback to Safe Point
```bash
# Stop current container
docker stop credentialmate-postgres

# Start from rollback-safe image
docker run -d \
  --name credentialmate-postgres \
  -p 5434:5432 \
  -e POSTGRES_USER=credentialmate \
  -e POSTGRES_PASSWORD=dev_password_123 \
  -e POSTGRES_DB=credentialmate_dev \
  credentialmate-postgres:CM-ROLLBACK-SAFE
```

---

## Automated Backup Scripts

### Daily Backups (30-day retention)
```bash
#!/bin/bash
# scripts/backup_database.sh

TIMESTAMP=$(date +%Y%m%d-%H%M)
BACKUP_DIR="./backups/daily"

# Create backup
docker exec credentialmate-postgres pg_dump -U credentialmate -Fc credentialmate_dev > "$BACKUP_DIR/CM-$TIMESTAMP-daily.dump"

# Create image snapshot
docker commit credentialmate-postgres "credentialmate-postgres:CM-$TIMESTAMP-daily-snapshot"

# Cleanup old backups (30 days)
find $BACKUP_DIR -name "CM-*-daily.dump" -mtime +30 -delete

echo "Daily backup created: CM-$TIMESTAMP-daily.dump"
```

### Weekly Backups (90-day retention)
```bash
#!/bin/bash
# scripts/backup_database_weekly.sh

TIMESTAMP=$(date +%Y%m%d-%H%M)
BACKUP_DIR="./backups/weekly"

docker exec credentialmate-postgres pg_dump -U credentialmate -Fc credentialmate_dev > "$BACKUP_DIR/CM-$TIMESTAMP-weekly.dump"
docker commit credentialmate-postgres "credentialmate-postgres:CM-$TIMESTAMP-weekly-snapshot"

find $BACKUP_DIR -name "CM-*-weekly.dump" -mtime +90 -delete

echo "Weekly backup created: CM-$TIMESTAMP-weekly.dump"
```

### Monthly Backups (1-year retention)
```bash
#!/bin/bash
# scripts/backup_database_monthly.sh

TIMESTAMP=$(date +%Y%m%d-%H%M)
BACKUP_DIR="./backups/monthly"

docker exec credentialmate-postgres pg_dump -U credentialmate -Fc credentialmate_dev > "$BACKUP_DIR/CM-$TIMESTAMP-monthly.dump"
docker commit credentialmate-postgres "credentialmate-postgres:CM-$TIMESTAMP-monthly-snapshot"

find $BACKUP_DIR -name "CM-*-monthly.dump" -mtime +365 -delete

echo "Monthly backup created: CM-$TIMESTAMP-monthly.dump"
```

---

## Cleanup Policy

### Image Retention
**Keep:**
- Last 3 daily snapshots
- Last 4 weekly snapshots
- Last 12 monthly snapshots
- `CM-CURRENT-PROD` (always)
- `CM-ROLLBACK-SAFE` (until next stable release)
- `latest` (always)

**Remove:**
- Snapshots older than retention policy
- Snapshots superseded by stable releases
- Temporary/debugging snapshots (clearly labeled)

### Backup File Retention
**Tiered Strategy:**
- **Daily**: 30 days
- **Weekly**: 90 days
- **Monthly**: 365 days (1 year)

**HIPAA Compliance Note:**
For production, extend monthly retention to **6 years** (HIPAA requirement for medical records).

---

## Migration from Old Naming

### Before (Inconsistent)
```
credentialmate-postgres-temp (container)
credentialmate-postgres:20251112-195700-hipaa-schema (image)
credentialmate-postgres:hipaa-prod (image)
credentialmate-postgres:latest (image)
```

### After (CM Convention)
```
credentialmate-postgres (container - docker-compose managed)
credentialmate-postgres:CM-20251112-2100-with-extensions (specific snapshot)
credentialmate-postgres:CM-CURRENT-PROD (production reference)
credentialmate-postgres:CM-ROLLBACK-SAFE (safe rollback point)
credentialmate-postgres:latest (Docker standard)
```

---

## Related Documentation

- [DOCKER_DATABASE_REFERENCE.md](../DOCKER_DATABASE_REFERENCE.md) - Current database setup
- [DEV_ENVIRONMENT_STARTUP_ISSUES_20251111.md](../DEV_ENVIRONMENT_STARTUP_ISSUES_20251111.md) - Startup guide
- [ai_prompt_postgres_rds_parity.md](ai_prompt_postgres_rds_parity.md) - RDS parity requirements

---

**Approved:** 2025-11-12
**Implemented:** Session 20251112-2056
**Status:** Active Production Standard
