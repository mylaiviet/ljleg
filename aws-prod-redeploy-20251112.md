# CredentialMate Production Refresh Plan - Clean Slate Deployment

**Date**: 2025-11-12
**Type**: Infrastructure Refresh (Database + Docker Images)
**Objective**: Wipe production database and Docker images, redeploy fresh from local source

---

## 🎯 Goal

Wipe CredentialMate production database and Docker images, then redeploy fresh from local source with clean schema and current code.

## 🔄 What We're Doing

- **Keep**: EC2 instance, VPC, networking infrastructure
- **Nuke & Rebuild**: RDS database (fresh schema), Docker images on EC2
- **Deploy Fresh**: Current docker-compose setup from local

---

## 📊 Current Production State

### EC2 Instance (KEEP - Just Refresh)
- **Instance**: i-0c0ab2d5900615cd6 (t3.small)
- **IP**: 13.217.16.65 (will stay the same)
- **Docker Images**: Old images on EBS vol-0ed0662555378a42f
- **Action**: Clean up old containers/images, deploy fresh

### RDS Database (NUKE & RECREATE)
- **Current**: credentialmate-db (PostgreSQL 15.8, has old/mock data)
- **Action**: Delete, create new empty database, run Alembic migrations

### What Stays the Same
- VPC, subnets, security groups (no changes)
- EC2 instance (just cleanup and redeploy)
- S3 buckets (already empty)
- Public IP address (13.217.16.65)

---

## 🗑️ Phase 1: Backup & Prepare (15 minutes)

### 1. Backup Current RDS (Safety First)

```bash
# Create final snapshot of old database
aws rds create-db-snapshot \
  --db-instance-identifier credentialmate-db \
  --db-snapshot-identifier credentialmate-pre-refresh-20251112 \
  --region us-east-1

# Wait for snapshot to complete
aws rds wait db-snapshot-completed \
  --db-snapshot-identifier credentialmate-pre-refresh-20251112 \
  --region us-east-1
```

### 2. Backup Current EC2 State

```bash
# Create AMI of current EC2 (with old Docker images)
aws ec2 create-image \
  --instance-id i-0c0ab2d5900615cd6 \
  --name "credentialmate-pre-refresh-20251112" \
  --description "Backup before refresh - old Docker setup" \
  --region us-east-1
```

### 3. Tag Local Database Snapshot (Source of Truth)

```bash
# Tag current local database as production source
TIMESTAMP=$(date +%Y%m%d-%H%M)
docker commit credentialmate-postgres "credentialmate-postgres:CM-$TIMESTAMP-prod-source"

# Create pg_dump backup
docker exec credentialmate-postgres pg_dump -U credentialmate -Fc credentialmate_dev > backups/CM-$TIMESTAMP-prod-source.dump
```

---

## 💣 Phase 2: Nuke RDS Database (20 minutes)

### 1. Delete Old Database

```bash
# Delete RDS instance with final snapshot
aws rds delete-db-instance \
  --db-instance-identifier credentialmate-db \
  --final-db-snapshot-identifier credentialmate-final-pre-refresh-20251112 \
  --region us-east-1

# Wait for deletion (takes 10-15 minutes)
aws rds wait db-instance-deleted \
  --db-instance-identifier credentialmate-db \
  --region us-east-1
```

### 2. Create Fresh RDS Database

```bash
# Recreate database with SAME identifier
# Uses existing security groups and subnet groups
aws rds create-db-instance \
  --db-instance-identifier credentialmate-db \
  --db-instance-class db.t3.micro \
  --engine postgres \
  --engine-version 15.8 \
  --master-username credentialmate \
  --master-user-password "<SAME_PASSWORD_FROM_SECRETS_MANAGER>" \
  --allocated-storage 20 \
  --max-allocated-storage 100 \
  --storage-type gp3 \
  --storage-encrypted \
  --db-name credentialmate \
  --vpc-security-group-ids sg-<RDS_SECURITY_GROUP_ID> \
  --db-subnet-group-name credentialmate-db-subnet-group \
  --backup-retention-period 7 \
  --no-multi-az \
  --publicly-accessible false \
  --region us-east-1

# Wait for database to be ready (takes 5-10 minutes)
aws rds wait db-instance-available \
  --db-instance-identifier credentialmate-db \
  --region us-east-1

# Verify endpoint is same: [REDACTED-RDS-ENDPOINT]
aws rds describe-db-instances \
  --db-instance-identifier credentialmate-db \
  --query 'DBInstances[0].Endpoint.Address'
```

---

## 🐳 Phase 3: Clean & Redeploy Docker on EC2 (30 minutes)

### 1. SSH into EC2

```bash
ssh -i ~/.ssh/credentialmate-prod-key-2025.pem ec2-user@13.217.16.65
```

### 2. Stop All Running Containers

```bash
# On EC2:
docker-compose down

# Or stop all containers
docker stop $(docker ps -aq)
```

### 3. Nuke Old Docker Images/Containers

```bash
# Remove all containers
docker rm $(docker ps -aq)

# Remove all images (NUCLEAR option)
docker rmi $(docker images -q) --force

# Clean up volumes (if you want to start completely fresh)
docker volume prune -f

# Clean up networks
docker network prune -f

# Verify cleanup
docker images    # Should show only base images or empty
docker ps -a     # Should be empty
```

### 4. Upload Fresh docker-compose.yml & Code

```bash
# From local machine:

# 1. Upload docker-compose.yml
scp -i ~/.ssh/credentialmate-prod-key-2025.pem \
  docker-compose.yml \
  ec2-user@13.217.16.65:~/

# 2. Upload backend code
scp -i ~/.ssh/credentialmate-prod-key-2025.pem -r \
  backend/ \
  ec2-user@13.217.16.65:~/

# 3. Upload frontend code
scp -i ~/.ssh/credentialmate-prod-key-2025.pem -r \
  frontend/ \
  ec2-user@13.217.16.65:~/

# 4. Upload .env file with production settings
# Update DATABASE_URL to point to new RDS endpoint
scp -i ~/.ssh/credentialmate-prod-key-2025.pem \
  backend/.env.production \
  ec2-user@13.217.16.65:~/backend/.env
```

### 5. Update Environment Variables on EC2

```bash
# On EC2, update backend/.env:
cat > backend/.env <<EOF
DATABASE_URL=postgresql://credentialmate:<PASSWORD>@[REDACTED-RDS-ENDPOINT]:5432/credentialmate
SECRET_KEY=<production-secret-from-secrets-manager>
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
REFRESH_TOKEN_EXPIRE_DAYS=7
ENVIRONMENT=production
DEBUG=false
HOST=0.0.0.0
PORT=8000

# AWS Configuration
AWS_REGION=us-east-1
AWS_ACCESS_KEY_ID=<from-ec2-iam-role>
AWS_SECRET_ACCESS_KEY=<from-ec2-iam-role>
AWS_S3_BUCKET=credentialmate-documents

# HIPAA Compliance
AUDIT_LOG_ENABLED=true
ENCRYPTION_AT_REST=true
PHI_LOGGING_DISABLED=true
EOF
```

### 6. Build Fresh Docker Images

```bash
# On EC2:

# Pull latest base images
docker pull postgres:15.8-alpine
docker pull python:3.10-slim
docker pull node:18-alpine

# Build backend image
cd ~/backend
docker build -t credentialmate-backend:latest .

# Build frontend image
cd ~/frontend
docker build -t credentialmate-frontend:latest .
```

### 7. Start Fresh Deployment

```bash
# On EC2:
cd ~
docker-compose up -d

# Verify containers are running
docker-compose ps

# Expected output:
# NAME                         STATUS              PORTS
# credentialmate-backend       Up (healthy)        0.0.0.0:8000->8000/tcp
# credentialmate-frontend      Up                  0.0.0.0:3000->3000/tcp
# credentialmate-postgres      Up (healthy)        0.0.0.0:5432->5432/tcp (if using local DB)
```

---

## 📊 Phase 4: Run Alembic Migrations on Fresh RDS (10 minutes)

### 1. SSH into Backend Container

```bash
# On EC2:
docker exec -it credentialmate-backend bash
```

### 2. Run Alembic Migrations

```bash
# Inside backend container:
cd /app

# Check current state (should be empty database)
alembic current

# Run all migrations
alembic upgrade head

# Verify migrations applied
alembic current
# Expected: Current revision ID shown

# Check tables created
python -c "
from app.core.database import engine
from sqlalchemy import inspect
inspector = inspect(engine)
print('Tables:', inspector.get_table_names())
"

# Expected: 18 tables including:
# - alembic_version
# - audit_logs
# - notification_queue
# - users
# - licenses
# - etc.
```

### 3. Seed Initial Data (Optional)

```bash
# Inside backend container:
# If you have a seed script:
python scripts/seed_data.py

# Or manually create admin user:
python -c "
from app.services.auth import create_user
user = create_user(
    email='admin@credentialmate.com',
    password='secure-admin-password',
    full_name='Admin User',
    role='admin'
)
print(f'Created admin user: {user.email}')
"
```

---

## ✅ Phase 5: Verification (15 minutes)

### 1. Test Backend API

```bash
# From local machine or browser:
curl http://13.217.16.65:8000/health
# Expected: {"status":"healthy","database":"connected"}

# Test API documentation
curl http://13.217.16.65:8000/docs
# Expected: OpenAPI/Swagger UI loads
```

### 2. Test Database Connection

```bash
# On EC2:
docker exec credentialmate-backend python -c "
from app.core.database import SessionLocal
db = SessionLocal()
print('Database connection: OK')
db.close()
"
```

### 3. Test Frontend

```bash
# Open browser:
http://13.217.16.65:3000

# Expected: Frontend loads, can register/login
```

### 4. Verify Schema

```bash
# Connect to production RDS from local machine:
psql postgresql://credentialmate:<PASSWORD>@[REDACTED-RDS-ENDPOINT]:5432/credentialmate

# List tables:
\dt

# Expected: 18 HIPAA-compliant tables

# Check alembic version:
SELECT * FROM alembic_version;

# Expected: Latest migration revision
```

---

## 🎯 Phase 6: Tag & Document New State (5 minutes)

### 1. Tag Fresh Deployment

```bash
# On EC2:
# Tag backend image
docker tag credentialmate-backend:latest credentialmate-backend:CM-20251112-2200-fresh-prod

# Tag frontend image
docker tag credentialmate-frontend:latest credentialmate-frontend:CM-20251112-2200-fresh-prod

# Commit running containers as snapshots
docker commit credentialmate-backend credentialmate-backend:CM-CURRENT-PROD
docker commit credentialmate-frontend credentialmate-frontend:CM-CURRENT-PROD
```

### 2. Update Documentation

```bash
# Update DOCKER_DATABASE_REFERENCE.md:
# - New RDS endpoint (same as before)
# - New deployment timestamp
# - Fresh schema confirmation
# - Current image tags
```

### 3. Create Deployment Log

```bash
# Create deployment record:
cat > ~/DEPLOYMENT_LOG_20251112.md <<EOF
# CredentialMate Production Refresh
Date: 2025-11-12
Type: Clean Slate Deployment

## Actions Taken
1. Backed up old RDS: credentialmate-pre-refresh-20251112
2. Deleted old RDS database
3. Created fresh RDS: credentialmate-db (PostgreSQL 15.8)
4. Cleaned EC2 Docker images
5. Deployed fresh docker-compose setup
6. Ran Alembic migrations (18 tables created)
7. Verified health checks: PASS

## New State
- RDS Endpoint: [REDACTED-RDS-ENDPOINT]
- Backend: credentialmate-backend:CM-20251112-2200-fresh-prod
- Frontend: credentialmate-frontend:CM-20251112-2200-fresh-prod
- Schema: 18 HIPAA tables, all migrations current
- Status: PRODUCTION READY

## Rollback Available
- RDS Snapshot: credentialmate-pre-refresh-20251112
- EC2 AMI: credentialmate-pre-refresh-20251112
EOF
```

---

## 💰 Cost Impact

### No Change in Monthly Cost: $31/month

- EC2: $15/month (same instance)
- RDS: $12/month (same db.t3.micro)
- EBS: $2/month (same 20GB)
- Data Transfer: $2/month

**BUT**: Fresh, clean deployment with:
- No legacy data/bloat
- Current schema from Alembic
- Latest code from main branch
- Proper CM naming convention
- Clean Docker images

---

## 🔄 Rollback Plan (If Issues)

### Option 1: Restore Old RDS Snapshot

```bash
# Delete new database
aws rds delete-db-instance \
  --db-instance-identifier credentialmate-db \
  --skip-final-snapshot

# Restore from pre-refresh snapshot
aws rds restore-db-instance-from-db-snapshot \
  --db-instance-identifier credentialmate-db \
  --db-snapshot-identifier credentialmate-pre-refresh-20251112
```

### Option 2: Restore Old EC2 State

```bash
# Launch new EC2 from pre-refresh AMI
aws ec2 run-instances \
  --image-id <ami-id-from-backup> \
  --instance-type t3.small \
  --key-name credentialmate-prod-key-2025 \
  --security-group-ids sg-04cdf2653ea2d9a22 \
  --subnet-id subnet-05f42203b7a60bfc0
```

---

## 📋 Pre-Execution Checklist

Before starting, confirm:

- [ ] RDS password retrieved from AWS Secrets Manager
- [ ] EC2 SSH key (credentialmate-prod-key-2025.pem) is accessible
- [ ] Local code is up-to-date (latest main branch)
- [ ] backend/.env.production configured correctly
- [ ] Alembic migrations tested locally (all pass)
- [ ] docker-compose.yml is production-ready
- [ ] Backup snapshots will be taken (safety first)

---

## ⏱️ Total Execution Time: ~90 minutes

- Phase 1 (Backups): 15 min
- Phase 2 (Nuke RDS): 20 min
- Phase 3 (Docker refresh): 30 min
- Phase 4 (Migrations): 10 min
- Phase 5 (Verification): 15 min
- Phase 6 (Documentation): 5 min

---

## 🎯 Final Result

**Clean production environment:**
- Fresh PostgreSQL 15.8 database (empty, ready for data)
- Current codebase deployed
- 18 HIPAA tables via Alembic
- Clean Docker images (no legacy cruft)
- Same infrastructure (no cost change)
- Full rollback capability via snapshots
- Proper CM naming convention applied

**Ready for production use with clean slate!**

---

## 📁 Related Documentation

- [AWS_RESOURCE_INVENTORY_REPORT.md](aws-resource-inventory-mgmt/AWS_RESOURCE_INVENTORY_REPORT.md) - Complete AWS resource inventory
- [DOCKER_DATABASE_REFERENCE.md](DOCKER_DATABASE_REFERENCE.md) - Local database reference
- [CM_NAMING_CONVENTION.md](database-mgmt/CM_NAMING_CONVENTION.md) - Resource naming standard

---

**Created**: 2025-11-12
**Status**: READY FOR EXECUTION
**Approval Required**: YES - Contains destructive operations
