# AWS Production Schema Replication Guide

**Session:** 20251112-012347
**Agent:** DataMigration Specialist (Data/Backend)
**Date:** 2025-11-12
**Purpose:** Comprehensive guide for replicating CredentialMate database schema to AWS RDS PostgreSQL

---

## Table of Contents

1. [Current State Assessment](#current-state-assessment)
2. [Pre-Migration Checklist](#pre-migration-checklist)
3. [AWS RDS Setup](#aws-rds-setup)
4. [Schema Replication Methods](#schema-replication-methods)
5. [Migration Execution](#migration-execution)
6. [Testing & Validation](#testing--validation)
7. [Rollback Procedures](#rollback-procedures)
8. [Post-Migration Operations](#post-migration-operations)
9. [Troubleshooting](#troubleshooting)

---

## Current State Assessment

### Local Development Database

**Configuration:**
- Database: PostgreSQL 15
- Port: 5435 (Docker)
- Database Name: `credentialmate_dev`
- User: `credentialmate`
- Connection String: `postgresql://credentialmate:dev_password_123@localhost:5435/credentialmate_dev`

### Current Schema State

**Migration Status:**
- Current Migration: `11d8c9984bc6` (head)
- Total Tables: **16**
- Migration Tool: Alembic

**Database Tables:**
1. `audit_logs` - HIPAA audit trail with 10-year retention
2. `change_events` - Immutable change tracking
3. `cme_activities` - CME activity tracking
4. `content_specific_cme` - Content-specific CME requirements
5. `delegations` - Admin delegation system
6. `documents` - Document metadata and S3 references
7. `exemptions_equivalents` - State CME exemptions
8. `keystroke_logs` - Immutable keystroke audit logs
9. `licenses` - Medical license tracking
10. `notification_settings` - User notification preferences
11. `password_reset_tokens` - Password reset flow
12. `special_population_requirements` - Special population CME
13. `state_board_contacts` - State medical board contact info
14. `state_cme_base_requirements` - 50-state CME requirements
15. `token_blacklist` - Revoked JWT tokens
16. `users` - User accounts with encrypted PHI fields

**Migration Chain:**
```
<base> → 93d17fe9693c → 86e0910c9000 → 11d8c9984bc6 (head)
```

**Key Features:**
- HIPAA-compliant audit logging
- Encrypted PHI fields (BYTEA columns)
- Immutability constraints (keystroke_logs, change_events)
- Foreign key integrity constraints
- Performance indexes on frequently queried columns
- UUID primary keys throughout

---

## Pre-Migration Checklist

### 1. Document Current State

```bash
# Export current schema DDL
cd backend
python -m alembic upgrade head  # Ensure migrations are current

# Export schema to SQL file (for reference)
docker exec credentialmate-db pg_dump \
  -U credentialmate \
  -d credentialmate_dev \
  --schema-only \
  --no-owner \
  --no-privileges \
  -f schema_export_$(date +%Y%m%d).sql

# Count rows in each table
docker exec credentialmate-db psql \
  -U credentialmate \
  -d credentialmate_dev \
  -c "SELECT schemaname, tablename, n_live_tup as row_count
      FROM pg_stat_user_tables
      ORDER BY n_live_tup DESC;"
```

### 2. Verify Migration Files

```bash
# List all migration files
ls -la backend/alembic/versions/

# Verify migration chain
cd backend && python -m alembic history

# Check for pending migrations
cd backend && python -m alembic current
```

**Expected Output:**
```
11d8c9984bc6 (head)
```

### 3. Test Migrations (Clean Database)

```bash
# Create test database
docker exec credentialmate-db psql -U credentialmate -c "CREATE DATABASE credentialmate_test;"

# Run migrations on test database
cd backend
DATABASE_URL="postgresql://credentialmate:dev_password_123@localhost:5435/credentialmate_test" \
  python -m alembic upgrade head

# Verify table count
docker exec credentialmate-db psql \
  -U credentialmate \
  -d credentialmate_test \
  -c "SELECT COUNT(*) FROM information_schema.tables WHERE table_schema = 'public';"

# Should output: 16 tables

# Clean up test database
docker exec credentialmate-db psql -U credentialmate -c "DROP DATABASE credentialmate_test;"
```

### 4. Package Migration Files

```bash
# Create migration package for deployment
mkdir -p deployment/migrations
cp -r backend/alembic deployment/migrations/
cp backend/alembic.ini deployment/migrations/
cp backend/.env.example deployment/migrations/.env.production.template

# Create deployment manifest
cat > deployment/migrations/MANIFEST.md <<'EOF'
# Migration Deployment Package

**Created:** $(date)
**Source Database:** credentialmate_dev (PostgreSQL 15)
**Target:** AWS RDS PostgreSQL 15
**Current Migration:** 11d8c9984bc6

## Contents
- alembic/ - Alembic migration files
- alembic.ini - Alembic configuration
- .env.production.template - Environment template

## Tables (16 total)
See AWS_SCHEMA_REPLICATION_GUIDE.md for full list

## Deployment Command
```bash
alembic upgrade head
```
EOF
```

---

## AWS RDS Setup

### Option 1: Using Terraform (Recommended)

See [09-AWS-MIGRATION-PLAN.md](docs/planning/09-AWS-MIGRATION-PLAN.md) for full Terraform configuration.

**Quick Setup:**

```hcl
# infrastructure/terraform/modules/rds/main.tf
resource "aws_db_instance" "credentialmate" {
  identifier           = "credentialmate-${var.environment}"
  engine               = "postgres"
  engine_version       = "15.4"
  instance_class       = var.db_instance_class  # db.t3.micro or db.t3.small
  allocated_storage    = 20
  storage_encrypted    = true  # HIPAA requirement
  kms_key_id          = aws_kms_key.rds.arn

  db_name  = "credentialmate"
  username = "credentialmate_admin"
  password = var.db_master_password  # From Secrets Manager

  # Multi-AZ for production
  multi_az = var.environment == "production" ? true : false

  # Networking
  db_subnet_group_name   = aws_db_subnet_group.main.name
  vpc_security_group_ids = [var.db_security_group_id]
  publicly_accessible    = false

  # Backups
  backup_retention_period = 7  # Days
  backup_window          = "03:00-04:00"  # UTC
  maintenance_window     = "Mon:04:00-Mon:05:00"

  # Encryption
  storage_encrypted = true

  # Performance Insights
  enabled_cloudwatch_logs_exports = ["postgresql", "upgrade"]
  performance_insights_enabled    = true

  # Tags
  tags = {
    Name        = "CredentialMate-${var.environment}"
    Environment = var.environment
    HIPAA       = "true"
    ManagedBy   = "Terraform"
  }

  # Prevent accidental deletion
  deletion_protection = var.environment == "production" ? true : false
  skip_final_snapshot = var.environment != "production"
  final_snapshot_identifier = var.environment == "production" ? "credentialmate-final-${formatdate("YYYYMMDD-hhmm", timestamp())}" : null
}

# KMS key for encryption
resource "aws_kms_key" "rds" {
  description             = "KMS key for RDS encryption - CredentialMate ${var.environment}"
  deletion_window_in_days = 10
  enable_key_rotation     = true

  tags = {
    Name        = "credentialmate-rds-${var.environment}"
    Environment = var.environment
    HIPAA       = "true"
  }
}

output "rds_endpoint" {
  value     = aws_db_instance.credentialmate.endpoint
  sensitive = true
}

output "rds_database_name" {
  value = aws_db_instance.credentialmate.db_name
}
```

**Deploy RDS:**

```bash
cd infrastructure/terraform
terraform init
terraform plan -out=tfplan
terraform apply tfplan

# Get RDS endpoint
terraform output rds_endpoint
# Example: credentialmate-production.cluster-abc123.us-east-1.rds.amazonaws.com:5432
```

### Option 2: AWS Console (Manual)

1. **Navigate to RDS Console**
   - Go to: https://console.aws.amazon.com/rds
   - Click "Create database"

2. **Engine Configuration**
   - Engine: PostgreSQL
   - Version: 15.4 (latest 15.x)
   - Template: Production (for Multi-AZ)

3. **Settings**
   - DB instance identifier: `credentialmate-production`
   - Master username: `credentialmate_admin`
   - Master password: (Generate and store in Secrets Manager)

4. **Instance Configuration**
   - DB instance class: `db.t3.micro` (initial) or `db.t3.small` (recommended)
   - Storage type: General Purpose SSD (gp3)
   - Allocated storage: 20 GB
   - Enable storage autoscaling: Yes (max: 100 GB)

5. **Connectivity**
   - VPC: Select your VPC
   - Subnet group: Create new (private subnets)
   - Public access: No
   - VPC security group: Create new → Allow 5432 from app servers only

6. **Database Authentication**
   - Password authentication

7. **Additional Configuration**
   - Initial database name: `credentialmate`
   - Backup retention: 7 days
   - Encryption: Enable (use default AWS KMS key or custom)
   - Enable Enhanced Monitoring: Yes
   - Enable Performance Insights: Yes
   - Enable CloudWatch Logs: postgresql, upgrade

8. **Create Database**
   - Review settings
   - Click "Create database"
   - Wait 10-15 minutes for provisioning

9. **Store Credentials**
   ```bash
   # Store RDS credentials in AWS Secrets Manager
   aws secretsmanager create-secret \
     --name credentialmate/production/database \
     --description "CredentialMate production database credentials" \
     --secret-string '{
       "username": "credentialmate_admin",
       "password": "YOUR_GENERATED_PASSWORD",
       "engine": "postgres",
       "host": "credentialmate-production.cluster-abc123.us-east-1.rds.amazonaws.com",
       "port": 5432,
       "dbname": "credentialmate"
     }' \
     --region us-east-1
   ```

### Verify RDS Connectivity

```bash
# From EC2 instance or local machine with VPN/bastion
psql -h credentialmate-production.cluster-abc123.us-east-1.rds.amazonaws.com \
     -U credentialmate_admin \
     -d credentialmate

# Should prompt for password and connect
# Type \q to quit
```

---

## Schema Replication Methods

### Method 1: Alembic Migrations (RECOMMENDED)

**Advantages:**
- Version controlled
- Reproducible
- Rollback support
- Matches development exactly
- Industry standard

**Process:**

1. **Prepare Environment Variables**

Create `backend/.env.production`:

```bash
# AWS RDS Production Database
DATABASE_URL=postgresql://credentialmate_admin:PASSWORD@credentialmate-production.cluster-abc123.us-east-1.rds.amazonaws.com:5432/credentialmate

# Application Settings
SECRET_KEY=production_secret_key_from_secrets_manager
ENVIRONMENT=production
DEBUG=false
CORS_ORIGINS=https://credentialmate.com

# AWS Configuration
AWS_REGION=us-east-1
AWS_S3_BUCKET=credentialmate-documents-production
AWS_BEDROCK_MODEL_ID=anthropic.claude-3-sonnet-20240229-v1:0

# Email (AWS SES)
SMTP_HOST=email-smtp.us-east-1.amazonaws.com
SMTP_PORT=587
SMTP_USER=your-ses-smtp-user
SMTP_PASSWORD=your-ses-smtp-password
FROM_EMAIL=noreply@credentialmate.com
```

2. **Test Connection**

```bash
# From EC2 instance or deployment machine
cd backend

# Load production environment
export $(cat .env.production | xargs)

# Test database connection
python -c "
from sqlalchemy import create_engine, text
import os

engine = create_engine(os.getenv('DATABASE_URL'))
with engine.connect() as conn:
    result = conn.execute(text('SELECT version()'))
    print('Connection successful!')
    print(result.fetchone()[0])
"
```

**Expected Output:**
```
Connection successful!
PostgreSQL 15.4 on x86_64-pc-linux-gnu, compiled by gcc...
```

3. **Run Migrations**

```bash
cd backend

# Check current state (should be empty on new DB)
alembic current
# Output: (no version)

# Run all migrations to head
alembic upgrade head

# Verify migration completed
alembic current
# Output: 11d8c9984bc6 (head)
```

4. **Verify Schema Created**

```bash
# Check tables created
psql -h credentialmate-production.cluster-abc123.us-east-1.rds.amazonaws.com \
     -U credentialmate_admin \
     -d credentialmate \
     -c "SELECT COUNT(*) FROM information_schema.tables WHERE table_schema = 'public';"

# Should output: 16

# List all tables
psql -h credentialmate-production.cluster-abc123.us-east-1.rds.amazonaws.com \
     -U credentialmate_admin \
     -d credentialmate \
     -c "SELECT tablename FROM pg_tables WHERE schemaname = 'public' ORDER BY tablename;"
```

**Expected Tables:**
```
     tablename
------------------------
 alembic_version
 audit_logs
 change_events
 cme_activities
 content_specific_cme
 delegations
 documents
 exemptions_equivalents
 keystroke_logs
 licenses
 notification_settings
 password_reset_tokens
 special_population_requirements
 state_board_contacts
 state_cme_base_requirements
 token_blacklist
 users
(17 rows)
```

Note: `alembic_version` table is automatically created by Alembic to track migrations.

---

### Method 2: pg_dump/pg_restore (Schema Only)

**Use Case:** Quick backup or verification only. NOT recommended for initial deployment.

```bash
# Export schema from local
docker exec credentialmate-db pg_dump \
  -U credentialmate \
  -d credentialmate_dev \
  --schema-only \
  --no-owner \
  --no-privileges \
  -f /tmp/schema_backup.sql

docker cp credentialmate-db:/tmp/schema_backup.sql ./schema_backup.sql

# Import to AWS RDS
psql -h credentialmate-production.cluster-abc123.us-east-1.rds.amazonaws.com \
     -U credentialmate_admin \
     -d credentialmate \
     -f schema_backup.sql
```

**WARNING:** This method bypasses Alembic version tracking. Use Method 1 (Alembic) for production.

---

## Migration Execution

### Pre-Production Deployment Workflow

```bash
# 1. SSH to EC2 instance or bastion host
ssh -i ~/.ssh/credentialmate-production.pem ec2-user@ec2-instance-ip

# 2. Clone repository or pull latest code
cd /opt/credentialmate
git pull origin master

# 3. Set up Python environment
cd backend
python3.11 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# 4. Configure production environment
# Option A: Load from AWS Secrets Manager (recommended)
aws secretsmanager get-secret-value \
  --secret-id credentialmate/production/env \
  --query SecretString \
  --output text > .env.production

# Option B: Create manually
cat > .env.production <<'EOF'
DATABASE_URL=postgresql://credentialmate_admin:PASSWORD@RDS_ENDPOINT:5432/credentialmate
SECRET_KEY=...
# ... other variables
EOF

export $(cat .env.production | xargs)

# 5. Test database connectivity
python -c "
from sqlalchemy import create_engine, text
import os
engine = create_engine(os.getenv('DATABASE_URL'))
with engine.connect() as conn:
    print('Database connection: OK')
    result = conn.execute(text('SELECT version()'))
    print(result.fetchone()[0])
"

# 6. Check migration status
alembic current

# 7. Preview migrations that will be applied
alembic upgrade head --sql  # Shows SQL without executing

# 8. Run migrations
alembic upgrade head

# 9. Verify completion
alembic current
# Should output: 11d8c9984bc6 (head)

# 10. Verify table count
python -c "
from app.core.database import Base
from app import models
print(f'Expected tables: {len(Base.metadata.tables)}')
"

psql -h RDS_ENDPOINT -U credentialmate_admin -d credentialmate \
  -c "SELECT COUNT(*) FROM information_schema.tables WHERE table_schema = 'public';"
```

### Production Deployment Checklist

- [ ] RDS instance provisioned and accessible
- [ ] Security groups configured (EC2 → RDS on port 5432)
- [ ] Database credentials stored in Secrets Manager
- [ ] EC2 instance has IAM role for Secrets Manager access
- [ ] Backend code deployed to EC2
- [ ] Python dependencies installed
- [ ] `.env.production` configured with correct DATABASE_URL
- [ ] Database connectivity tested successfully
- [ ] Alembic migration dry-run completed (`--sql` flag)
- [ ] Backup plan documented (automated RDS backups enabled)
- [ ] Rollback procedure documented
- [ ] Monitoring configured (CloudWatch RDS metrics)

### Execute Migration

```bash
# Final production migration
cd /opt/credentialmate/backend
source venv/bin/activate
export $(cat .env.production | xargs)

# Last check
alembic current

# Execute
alembic upgrade head

# Verify
alembic current
```

---

## Testing & Validation

### 1. Schema Validation

```bash
# Compare table count
LOCAL_TABLES=$(docker exec credentialmate-db psql -U credentialmate -d credentialmate_dev -tAc "SELECT COUNT(*) FROM information_schema.tables WHERE table_schema = 'public';")

RDS_TABLES=$(psql -h RDS_ENDPOINT -U credentialmate_admin -d credentialmate -tAc "SELECT COUNT(*) FROM information_schema.tables WHERE table_schema = 'public';")

echo "Local tables: $LOCAL_TABLES"
echo "RDS tables: $RDS_TABLES"

# Should match (16 + 1 alembic_version = 17 total)
```

### 2. Foreign Key Validation

```bash
# Check all foreign keys are created
psql -h RDS_ENDPOINT -U credentialmate_admin -d credentialmate <<'EOF'
SELECT
    tc.table_name,
    kcu.column_name,
    ccu.table_name AS foreign_table_name,
    ccu.column_name AS foreign_column_name
FROM information_schema.table_constraints AS tc
JOIN information_schema.key_column_usage AS kcu
  ON tc.constraint_name = kcu.constraint_name
  AND tc.table_schema = kcu.table_schema
JOIN information_schema.constraint_column_usage AS ccu
  ON ccu.constraint_name = tc.constraint_name
  AND ccu.table_schema = tc.table_schema
WHERE tc.constraint_type = 'FOREIGN KEY'
ORDER BY tc.table_name, kcu.column_name;
EOF
```

### 3. Index Validation

```bash
# List all indexes
psql -h RDS_ENDPOINT -U credentialmate_admin -d credentialmate <<'EOF'
SELECT
    tablename,
    indexname,
    indexdef
FROM pg_indexes
WHERE schemaname = 'public'
ORDER BY tablename, indexname;
EOF
```

### 4. Constraint Validation

```bash
# Check constraints (NOT NULL, CHECK, etc.)
psql -h RDS_ENDPOINT -U credentialmate_admin -d credentialmate <<'EOF'
SELECT
    conname AS constraint_name,
    conrelid::regclass AS table_name,
    contype AS constraint_type,
    pg_get_constraintdef(oid) AS definition
FROM pg_constraint
WHERE connamespace = 'public'::regnamespace
ORDER BY conrelid::regclass::text, contype;
EOF
```

### 5. Column Validation

```bash
# Compare column definitions
psql -h RDS_ENDPOINT -U credentialmate_admin -d credentialmate <<'EOF'
SELECT
    table_name,
    column_name,
    data_type,
    is_nullable,
    column_default
FROM information_schema.columns
WHERE table_schema = 'public'
ORDER BY table_name, ordinal_position;
EOF
```

### 6. Test CRUD Operations

```python
# Create test script: test_aws_schema.py
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
import os
from app.models import User
from app.core.security import get_password_hash

# Connect to AWS RDS
DATABASE_URL = os.getenv('DATABASE_URL')
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)
db = SessionLocal()

try:
    # Test 1: Create user
    test_user = User(
        email="test@credentialmate.com",
        hashed_password=get_password_hash("testpass123"),
        first_name="Test",
        last_name="User",
        specialty="Internal Medicine"
    )
    db.add(test_user)
    db.commit()
    db.refresh(test_user)
    print(f"✓ User created with ID: {test_user.id}")

    # Test 2: Read user
    user = db.query(User).filter(User.email == "test@credentialmate.com").first()
    assert user is not None
    print(f"✓ User retrieved: {user.first_name} {user.last_name}")

    # Test 3: Update user
    user.specialty = "Cardiology"
    db.commit()
    print(f"✓ User updated: specialty = {user.specialty}")

    # Test 4: Delete user
    db.delete(user)
    db.commit()
    print("✓ User deleted")

    # Test 5: Verify cascade deletes work
    # (test with user → licenses → cme_activities)

    print("\n✅ All CRUD tests passed!")

except Exception as e:
    print(f"❌ Test failed: {e}")
    db.rollback()
finally:
    db.close()
```

Run test:
```bash
cd /opt/credentialmate/backend
source venv/bin/activate
export $(cat .env.production | xargs)
python test_aws_schema.py
```

### 7. Performance Validation

```bash
# Check query performance
psql -h RDS_ENDPOINT -U credentialmate_admin -d credentialmate <<'EOF'
EXPLAIN ANALYZE
SELECT u.*, l.*, c.*
FROM users u
LEFT JOIN licenses l ON l.user_id = u.id
LEFT JOIN cme_activities c ON c.user_id = u.id
WHERE u.email = 'admin@credentialmate.com';
EOF
```

---

## Rollback Procedures

### Scenario 1: Migration Fails Midway

```bash
# Check current migration state
alembic current

# Rollback to previous version
alembic downgrade -1

# Or rollback to specific version
alembic downgrade 86e0910c9000

# Or rollback all migrations
alembic downgrade base
```

### Scenario 2: Corrupted Schema

```bash
# Option A: Drop and recreate database
psql -h RDS_ENDPOINT -U credentialmate_admin -d postgres <<'EOF'
DROP DATABASE credentialmate;
CREATE DATABASE credentialmate;
EOF

# Re-run migrations
alembic upgrade head

# Option B: Restore from RDS snapshot
aws rds restore-db-instance-from-db-snapshot \
  --db-instance-identifier credentialmate-production-restored \
  --db-snapshot-identifier credentialmate-snapshot-before-migration
```

### Scenario 3: Data Integrity Issues

```bash
# Restore from point-in-time backup (if within retention window)
aws rds restore-db-instance-to-point-in-time \
  --source-db-instance-identifier credentialmate-production \
  --target-db-instance-identifier credentialmate-production-restored \
  --restore-time 2025-11-12T00:00:00Z
```

---

## Post-Migration Operations

### 1. Create Application User (Non-Admin)

```sql
-- Connect as admin
psql -h RDS_ENDPOINT -U credentialmate_admin -d credentialmate

-- Create application user with limited privileges
CREATE USER credentialmate_app WITH PASSWORD 'secure_app_password_here';

-- Grant necessary privileges
GRANT CONNECT ON DATABASE credentialmate TO credentialmate_app;
GRANT USAGE ON SCHEMA public TO credentialmate_app;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO credentialmate_app;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO credentialmate_app;

-- Set default privileges for future tables
ALTER DEFAULT PRIVILEGES IN SCHEMA public
  GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO credentialmate_app;
ALTER DEFAULT PRIVILEGES IN SCHEMA public
  GRANT USAGE, SELECT ON SEQUENCES TO credentialmate_app;
```

Update `.env.production`:
```bash
# Use app user instead of admin for runtime
DATABASE_URL=postgresql://credentialmate_app:secure_app_password_here@RDS_ENDPOINT:5432/credentialmate
```

### 2. Seed Reference Data and Initial Users

CredentialMate uses a comprehensive seeding system organized in **5 phases** to replicate your local database exactly:

#### Local Database Current State

Your local database contains:
- **Users:** 13 (admins, delegates, providers)
- **Licenses:** 18
- **CME Activities:** 78
- **Documents:** 35
- **Audit Logs:** 2,202
- **Change Events:** 1,200
- **Token Blacklist:** 150
- **Delegations:** 9
- **Notification Settings:** 12
- **State Requirements:** 6
- **Content Requirements:** 6

#### AWS Production Seeding Strategy

**Option A: Seed Reference Data Only (Recommended for Production)**

Start with reference data only, real users will register themselves:

```bash
cd /opt/credentialmate/backend
source venv/bin/activate
export $(cat .env.production | xargs)

# Phase 1: Seed State CME Requirements (50 states + territories)
python -m app.scripts.populate_cme_data

# This will create:
# - State base requirements (~50-67 records)
# - Content-specific CME requirements (varies by state)
# - Exemptions/equivalents
# - Special population requirements
# - State board contacts

# Verify reference data
python -c "
from app.core.database import SessionLocal
from app.models.cme_requirements import StateCMEBaseRequirement, StateBoardContact

db = SessionLocal()
state_count = db.query(StateCMEBaseRequirement).count()
contact_count = db.query(StateBoardContact).count()
print(f'State requirements: {state_count}')
print(f'Board contacts: {contact_count}')
db.close()
"

# Expected output:
# State requirements: 50-67
# Board contacts: 50-67
```

**Option B: Seed Complete Test Dataset (Staging/Testing Only)**

Replicate your entire local database for staging/testing:

```bash
cd /opt/credentialmate/backend
source venv/bin/activate
export $(cat .env.production | xargs)

# Run complete seed orchestrator
python -m app.scripts.seed_all_data \
  --provider-count=25 \
  --delegate-count=4

# This runs all 5 phases:
# Phase 1: Reference Data (state CME requirements)
# Phase 2: Users & Admins (25 providers, 4 delegates, 3 admins)
# Phase 3: Provider Credentials (licenses, documents)
# Phase 4: CME Activities
# Phase 5: Audit Activity (audit logs, change events, token blacklist)

# Total execution time: 30-60 seconds
```

**Expected Output:**
```
======================================================================
PHASE 1: REFERENCE DATA
======================================================================
Populating state CME requirements...
OK Reference data populated

======================================================================
PHASE 2: USERS & ADMINS
======================================================================
OK Phase 2 complete: 32 users created

======================================================================
PHASE 3: PROVIDER CREDENTIALS
======================================================================
OK Phase 3 complete: 45 licenses, 30 documents

======================================================================
PHASE 4: CME ACTIVITIES
======================================================================
OK Phase 4 complete: 120 CME activities

======================================================================
PHASE 5: AUDIT ACTIVITY
======================================================================
OK Phase 5 complete: 500 audit logs, 200 change events

======================================================================
FINAL SUMMARY
======================================================================

User Management:
  OK Users: 32
  OK Notification Settings: 32
  OK Delegations: 8

Provider Credentials:
  OK Licenses: 45
  OK Documents: 30

CME Tracking:
  OK CME Activities: 120

Audit & Compliance:
  OK Audit Logs: 500
  OK Change Events: 200
  OK Token Blacklist: 50

Reference Data:
  OK State Requirements: 67
  OK Content Requirements: 150

OK Total records: 1,234
⏱  Duration: 45.2 seconds
```

#### Seeding Options & Flags

```bash
# Full seed with specific counts
python -m app.scripts.seed_all_data \
  --provider-count=50 \
  --delegate-count=10

# Clear existing data before seeding
python -m app.scripts.seed_all_data --clear

# Clear ALL data including reference data
python -m app.scripts.seed_all_data --clear-all

# Seed only specific phase
python -m app.scripts.seed_all_data --phase=users
python -m app.scripts.seed_all_data --phase=credentials
python -m app.scripts.seed_all_data --phase=cme
python -m app.scripts.seed_all_data --phase=audit

# Dry run (validate without changes)
python -m app.scripts.seed_all_data --dry-run
```

#### Seed Data Details

**Phase 1: Reference Data**
- **State CME Requirements:** All 50 states + territories
- **Content-Specific CME:** Opioid safety, pain management, ethics, etc.
- **Exemptions/Equivalents:** Board certification, teaching, etc.
- **Special Requirements:** Geriatrics, pediatrics, etc.
- **Board Contacts:** URLs, emails, phone numbers

**Phase 2: Users & Admins**
- **3 BlueShift Admins:**
  - `admin@blueshift.com` (Super Admin)
  - `compliance@blueshift.com` (Compliance Officer)
  - `support@blueshift.com` (Support Specialist)
  - Password: `BlueShift2024!`
- **4-10 Delegates:** Staff members with limited access
- **25+ Providers:** 70% MD, 30% DO with realistic specialties
- **Notification Settings:** Created for all users
- **Delegations:** Providers → Delegates relationships

**Phase 3: Provider Credentials**
- **Licenses:** Multi-state licenses (1-3 per provider)
  - States: CA, NY, TX, FL, IL, PA, OH, MI, NC, GA
  - Types: MD, DO
  - Status: Active, Expiring Soon, Expired (realistic mix)
  - Renewal cycles: 12-36 months
- **Documents:** CME certificates, license scans
  - S3 storage (mock paths for testing)
  - Realistic filenames and metadata

**Phase 4: CME Activities**
- **Activities:** 3-8 per provider
  - Categories: Category 1 (AMA PRA), Category 2 (Self-study)
  - Types: Live Course, Online Module, Journal Article, Conference
  - Credits: 0.5-50 hours
  - Completion dates: Last 2 years
  - State-specific: Linked to license states

**Phase 5: Audit Activity**
- **Audit Logs:** HIPAA-compliant audit trail
  - User logins, data access, modifications
  - PHI access tracking
  - IP addresses, user agents
- **Change Events:** Immutable event sourcing
  - License updates, CME additions
  - Document uploads, status changes
- **Token Blacklist:** Revoked JWT tokens

#### Create Production Admin User

For production, create one real admin user (not test data):

```bash
cd /opt/credentialmate/backend

# Method 1: Using Python script
python -c "
from app.core.database import SessionLocal
from app.models.user import User, UserRole
from app.core.security import hash_password
from app.models.notification_settings import NotificationSettings
import uuid

db = SessionLocal()
try:
    admin = User(
        id=uuid.uuid4(),
        email='admin@credentialmate.com',
        hashed_password=hash_password('CHANGE_ME_SECURE_PASSWORD'),
        first_name='Admin',
        last_name='User',
        role=UserRole.ADMIN,
        is_active=True,
        is_verified=True
    )
    db.add(admin)
    db.flush()

    # Create notification settings
    notif = NotificationSettings(
        id=uuid.uuid4(),
        user_id=admin.id,
        email_enabled=True,
        license_expiration_days=30,
        cme_deadline_days=60,
        compliance_status_changes=True,
        weekly_summary=True
    )
    db.add(notif)
    db.commit()
    print(f'Admin user created: {admin.email}')
    print(f'User ID: {admin.id}')
except Exception as e:
    db.rollback()
    print(f'Error: {e}')
finally:
    db.close()
"

# Method 2: Using bcrypt to hash password separately
python -c "
from passlib.context import CryptContext
pwd_context = CryptContext(schemes=['bcrypt'], deprecated='auto')
print(pwd_context.hash('YOUR_SECURE_PASSWORD_HERE'))
"
# Then manually insert into database
```

#### Validate Seeded Data

```bash
# Run validation script
python -m app.scripts.validate_seed_data

# Expected checks:
# ✓ All users have notification settings
# ✓ All licenses belong to valid users
# ✓ All CME activities linked to valid users
# ✓ All documents have valid user_id
# ✓ Foreign key integrity maintained
# ✓ Encrypted fields properly encrypted
# ✓ No orphaned records
```

#### Alternative: Import from Local Database

If you want to export your exact local data to production:

```bash
# On local machine - Export data (WITHOUT schema)
docker exec credentialmate-db pg_dump \
  -U credentialmate \
  -d credentialmate_dev \
  --data-only \
  --inserts \
  --column-inserts \
  -f credentialmate_data_export.sql

# Transfer to EC2
scp -i ~/.ssh/credentialmate-production.pem \
  credentialmate_data_export.sql \
  ec2-user@EC2-IP:/tmp/

# On EC2 - Import data
psql -h RDS_ENDPOINT \
  -U credentialmate_admin \
  -d credentialmate \
  -f /tmp/credentialmate_data_export.sql

# Clean up
rm /tmp/credentialmate_data_export.sql
```

**WARNING:** This exports encrypted PHI data. Only use for staging, NOT production with real patient data.

#### Seeding Checklist

- [ ] Schema migrated successfully (`alembic current` shows head)
- [ ] Environment variables configured (.env.production)
- [ ] Database connectivity tested
- [ ] Reference data seeded (state CME requirements)
- [ ] Admin user created (production) OR test users seeded (staging)
- [ ] Notification settings created for all users
- [ ] Data validated (foreign keys, encrypted fields)
- [ ] Row counts verified (matches expectations)
- [ ] Application can authenticate users
- [ ] Compliance dashboard shows data

### 3. Configure Automated Backups

```bash
# Verify RDS automated backups
aws rds describe-db-instances \
  --db-instance-identifier credentialmate-production \
  --query 'DBInstances[0].[BackupRetentionPeriod,PreferredBackupWindow]'

# Should output: [7, "03:00-04:00"] (7 days retention, 3-4 AM UTC backup)

# Create manual snapshot for safe keeping
aws rds create-db-snapshot \
  --db-instance-identifier credentialmate-production \
  --db-snapshot-identifier credentialmate-initial-schema-$(date +%Y%m%d)
```

### 4. Enable CloudWatch Monitoring

```bash
# Create CloudWatch alarms for RDS
aws cloudwatch put-metric-alarm \
  --alarm-name credentialmate-rds-cpu-high \
  --alarm-description "Alert when RDS CPU exceeds 80%" \
  --metric-name CPUUtilization \
  --namespace AWS/RDS \
  --statistic Average \
  --period 300 \
  --threshold 80 \
  --comparison-operator GreaterThanThreshold \
  --evaluation-periods 2 \
  --dimensions Name=DBInstanceIdentifier,Value=credentialmate-production \
  --alarm-actions arn:aws:sns:us-east-1:123456789:credentialmate-alerts

# Database connections alarm
aws cloudwatch put-metric-alarm \
  --alarm-name credentialmate-rds-connections-high \
  --metric-name DatabaseConnections \
  --namespace AWS/RDS \
  --statistic Average \
  --period 300 \
  --threshold 80 \
  --comparison-operator GreaterThanThreshold \
  --evaluation-periods 2 \
  --dimensions Name=DBInstanceIdentifier,Value=credentialmate-production \
  --alarm-actions arn:aws:sns:us-east-1:123456789:credentialmate-alerts

# Free storage alarm
aws cloudwatch put-metric-alarm \
  --alarm-name credentialmate-rds-storage-low \
  --metric-name FreeStorageSpace \
  --namespace AWS/RDS \
  --statistic Average \
  --period 300 \
  --threshold 10737418240 \
  --comparison-operator LessThanThreshold \
  --evaluation-periods 1 \
  --dimensions Name=DBInstanceIdentifier,Value=credentialmate-production \
  --alarm-actions arn:aws:sns:us-east-1:123456789:credentialmate-alerts
```

### 5. Update Application Configuration

```bash
# Update backend to use production database
cd /opt/credentialmate/backend

# Restart application with new DATABASE_URL
docker-compose -f docker-compose.prod.yml down
docker-compose -f docker-compose.prod.yml up -d

# Verify application connects to RDS
docker logs credentialmate-backend-prod | grep "Database"
```

---

## Troubleshooting

### Issue 1: "alembic.util.exc.CommandError: Can't locate revision identified by"

**Cause:** Alembic version table out of sync

**Solution:**
```bash
# Check alembic_version table
psql -h RDS_ENDPOINT -U credentialmate_admin -d credentialmate \
  -c "SELECT * FROM alembic_version;"

# If empty or incorrect, manually stamp the correct version
alembic stamp head

# Or stamp specific version
alembic stamp 11d8c9984bc6
```

### Issue 2: "relation already exists"

**Cause:** Migration run multiple times or manual schema creation

**Solution:**
```bash
# Drop all tables and start fresh
psql -h RDS_ENDPOINT -U credentialmate_admin -d credentialmate <<'EOF'
DROP SCHEMA public CASCADE;
CREATE SCHEMA public;
GRANT ALL ON SCHEMA public TO credentialmate_admin;
GRANT ALL ON SCHEMA public TO public;
EOF

# Re-run migrations
alembic upgrade head
```

### Issue 3: "permission denied for schema public"

**Cause:** User lacks privileges

**Solution:**
```bash
# Connect as admin and grant privileges
psql -h RDS_ENDPOINT -U credentialmate_admin -d credentialmate <<'EOF'
GRANT ALL ON SCHEMA public TO credentialmate_app;
GRANT ALL ON ALL TABLES IN SCHEMA public TO credentialmate_app;
GRANT ALL ON ALL SEQUENCES IN SCHEMA public TO credentialmate_app;
EOF
```

### Issue 4: Connection timeout to RDS

**Cause:** Security group not allowing traffic from EC2

**Solution:**
```bash
# Check security group rules
aws ec2 describe-security-groups \
  --group-ids sg-xxxxx \
  --query 'SecurityGroups[0].IpPermissions'

# Add rule if missing
aws ec2 authorize-security-group-ingress \
  --group-id sg-rds-xxxxx \
  --protocol tcp \
  --port 5432 \
  --source-group sg-ec2-xxxxx
```

### Issue 5: "too many connections"

**Cause:** Connection pool not configured correctly

**Solution:**
```python
# In app/core/database.py
engine = create_engine(
    settings.DATABASE_URL,
    pool_size=10,          # Max connections to maintain
    max_overflow=20,       # Additional connections if needed
    pool_pre_ping=True,    # Verify connections before use
    pool_recycle=3600      # Recycle connections after 1 hour
)
```

---

## Summary Checklist

### Pre-Migration
- [ ] Local database schema documented
- [ ] Migration files reviewed and tested
- [ ] AWS RDS instance provisioned (PostgreSQL 15)
- [ ] RDS encrypted at rest (HIPAA requirement)
- [ ] Multi-AZ enabled for production
- [ ] Automated backups enabled (7-day retention)
- [ ] Security groups configured
- [ ] Database credentials stored in Secrets Manager
- [ ] Connectivity tested from EC2 to RDS

### Migration Execution
- [ ] Backend code deployed to EC2
- [ ] Python environment set up (venv)
- [ ] Dependencies installed (`requirements.txt`)
- [ ] Production environment variables configured
- [ ] Database connection tested
- [ ] Migration dry-run completed (`alembic upgrade head --sql`)
- [ ] Migrations executed (`alembic upgrade head`)
- [ ] Migration version verified (`alembic current`)
- [ ] Table count verified (16 tables + alembic_version)

### Post-Migration
- [ ] Foreign keys validated
- [ ] Indexes validated
- [ ] Constraints validated
- [ ] CRUD operations tested
- [ ] Reference data seeded (state requirements, board contacts)
- [ ] Application user created (non-admin)
- [ ] Application configured to use RDS
- [ ] CloudWatch monitoring enabled
- [ ] RDS alarms configured
- [ ] Manual snapshot created
- [ ] Documentation updated

### Production Readiness
- [ ] Performance tested (query response times)
- [ ] Load tested (connection pooling)
- [ ] Backup and restore tested
- [ ] Rollback procedure documented
- [ ] On-call runbook created
- [ ] Team trained on troubleshooting

---

## Key Commands Reference

```bash
# Check migration status
alembic current

# View migration history
alembic history

# Run migrations
alembic upgrade head

# Rollback one migration
alembic downgrade -1

# Preview migration SQL
alembic upgrade head --sql

# Stamp version without running migrations
alembic stamp 11d8c9984bc6

# Connect to RDS
psql -h RDS_ENDPOINT -U credentialmate_admin -d credentialmate

# List tables
psql -h RDS_ENDPOINT -U credentialmate_admin -d credentialmate -c "\dt"

# Export schema
pg_dump -h RDS_ENDPOINT -U credentialmate_admin -d credentialmate --schema-only

# Create RDS snapshot
aws rds create-db-snapshot \
  --db-instance-identifier credentialmate-production \
  --db-snapshot-identifier my-snapshot-name
```

---

## Additional Resources

- [Alembic Documentation](https://alembic.sqlalchemy.org/)
- [AWS RDS PostgreSQL Best Practices](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/CHAP_PostgreSQL.html)
- [HIPAA on AWS](https://aws.amazon.com/compliance/hipaa-compliance/)
- [PostgreSQL Security Best Practices](https://www.postgresql.org/docs/15/security-best-practices.html)
- [CredentialMate AWS Migration Plan](docs/planning/09-AWS-MIGRATION-PLAN.md)
- [CredentialMate Production Deployment Runbook](docs/runbooks/PRODUCTION_DEPLOYMENT.md)

---

**Document Version:** 1.0
**Last Updated:** 2025-11-12
**Maintained By:** DataMigration Specialist (Data/Backend Agent)
**Session:** 20251112-012347

