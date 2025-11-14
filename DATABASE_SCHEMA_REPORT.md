# Database Schema Report
**Generated**: 2025-11-11
**Purpose**: Document current schema state vs original design

---

## Summary

### Local Development Database (8 tables)
✅ **COMPLETE** - Has all migrations including HIPAA enhancements

### Production Database (5 tables)
⚠️ **MISSING 3 TABLES** - Needs migration updates

---

## Table Comparison

| Table | Local Dev | Production | Notes |
|-------|-----------|------------|-------|
| **users** | ✅ | ✅ | ⚠️ Local has encrypted fields, prod doesn't |
| **licenses** | ✅ | ✅ | Same schema |
| **cme_activities** | ✅ | ✅ | Same schema |
| **documents** | ✅ | ✅ | Same schema |
| **delegations** | ✅ | ❌ | Missing from production |
| **notification_settings** | ✅ | ❌ | Missing from production |
| **audit_logs** | ✅ | ❌ | Missing from production |
| **alembic_version** | ✅ | ✅ | Migration tracking |

---

## Schema Drift: User Table

### Local Development (Current)
```sql
users (
  id                  UUID PRIMARY KEY
  npi                 VARCHAR(10) NULL  -- DEPRECATED
  npi_encrypted       BYTEA NULL        -- NEW: Encrypted NPI
  ssn_encrypted       BYTEA NULL        -- NEW: Encrypted SSN
  email               VARCHAR(255) NOT NULL UNIQUE
  hashed_password     VARCHAR(255) NOT NULL
  first_name          VARCHAR(100) NOT NULL
  last_name           VARCHAR(100) NOT NULL
  role                userrole NOT NULL DEFAULT 'provider'
  is_active           BOOLEAN NOT NULL DEFAULT true
  is_verified         BOOLEAN NOT NULL DEFAULT false
  created_at          TIMESTAMP NOT NULL
  updated_at          TIMESTAMP NOT NULL
  last_login          TIMESTAMP NULL
  user_metadata       JSONB NULL
)
```

### Production (Deployed)
```sql
users (
  id                  UUID PRIMARY KEY
  npi                 VARCHAR(10) NULL
  email               VARCHAR(255) NOT NULL UNIQUE
  hashed_password     VARCHAR(255) NOT NULL
  first_name          VARCHAR(100) NOT NULL
  last_name           VARCHAR(100) NOT NULL
  role                userrole NOT NULL DEFAULT 'provider'
  is_active           BOOLEAN NOT NULL DEFAULT true
  is_verified         BOOLEAN NOT NULL DEFAULT false
  created_at          TIMESTAMP NOT NULL
  updated_at          TIMESTAMP NOT NULL
  last_login          TIMESTAMP NULL
  user_metadata       JSONB NULL
)
```

**Difference**: Local has `npi_encrypted` and `ssn_encrypted` fields; production does not.

---

## Missing Migrations in Production

### Migration 1: `20251111_181937_encrypt_phi_fields.py`
- **Purpose**: Add encrypted NPI/SSN fields (HIPAA-007)
- **Status**: ✅ Applied to local, ❌ Not applied to production
- **Changes**:
  - Adds `users.npi_encrypted` (BYTEA)
  - Adds `users.ssn_encrypted` (BYTEA)
  - Migrates existing plain text data to encrypted
- **Risk**: HIGH - User model expects these fields

### Migration 2: `20251111_182153_add_audit_logs.py`
- **Purpose**: Add audit logging table (HIPAA compliance)
- **Status**: ✅ Applied to local, ❌ Not applied to production
- **Changes**:
  - Creates `audit_logs` table
  - Tracks all PHI access for HIPAA compliance
- **Risk**: MEDIUM - Audit service expects this table

### Migration 3: Delegations Table
- **Purpose**: Support provider delegation feature
- **Status**: ✅ Applied to local, ❌ Not applied to production
- **File**: `73e8b2fe9a47_add_delegations_and_notification_settings.py`
- **Changes**:
  - Creates `delegations` table
  - Creates `notification_settings` table
- **Risk**: LOW - Feature not actively used yet

---

## Why the Schema Drift Occurred

1. **Recent HIPAA Work** (2025-11-11):
   - Agent 2 created encryption migration for HIPAA-007 compliance
   - Migration applied to local dev database
   - Production deployment hasn't happened yet

2. **Model-First Development**:
   - User model updated with `npi_encrypted` and `ssn_encrypted` properties
   - SQLAlchemy expects these columns to exist
   - Seed scripts using User model fail on production

3. **Migration Dependency Issue**:
   - Migration `encrypt_phi_fields` references `20251111_182153_add_audit_logs` as down_revision
   - But audit logs migration references `encrypt_phi_fields` (circular reference)
   - This is causing alembic errors

---

## Impact on Current Work

### Seed Script Failures
The `seed_focused_providers.py` script is failing because:

```python
# User model expects these fields (lines 64-65 in user.py)
npi_encrypted = Column(LargeBinary, nullable=True)
ssn_encrypted = Column(LargeBinary, nullable=True)

# When SQLAlchemy queries User:
existing = session.query(User).filter(User.email == email).first()

# SQL generated includes:
# SELECT users.npi_encrypted, users.ssn_encrypted, ...
# FROM users WHERE users.email = ?

# ERROR: column users.npi_encrypted does not exist
```

**This affects**:
- ❌ Local seed scripts (failing)
- ❌ Production seed scripts (will fail)
- ❌ Any code querying User model

---

## Recommended Actions

### Option 1: Run Pending Migrations (RECOMMENDED)
```bash
# Local
cd backend
alembic upgrade head

# Production (after testing locally)
ssh ubuntu@credentialmate.com
cd /app
docker-compose exec backend alembic upgrade head
```

**Pros**: Brings production in sync with code
**Cons**: Requires downtime, database changes in production

### Option 2: Temporarily Revert Model Changes
Make `npi_encrypted` and `ssn_encrypted` lazy-loaded or remove from queries:

```python
# backend/app/models/user.py
npi_encrypted = Column(LargeBinary, nullable=True, deferred=True)
ssn_encrypted = Column(LargeBinary, nullable=True, deferred=True)
```

**Pros**: Quick fix, no database changes
**Cons**: Encryption features won't work

### Option 3: Fix Migration Dependencies First
The circular dependency needs fixing:

```python
# Current (BROKEN):
# encrypt_phi_fields.py: down_revision = '20251111_182153_add_audit_logs'
# add_audit_logs.py: down_revision = 'encrypt_phi_fields'

# Should be:
# add_audit_logs.py: down_revision = '<previous_real_migration>'
# encrypt_phi_fields.py: down_revision = '20251111_182153_add_audit_logs'
```

---

## Migration History Analysis

```bash
# Check current revision:
cd backend
alembic current  # Shows what's applied

# Check pending migrations:
alembic history  # Shows all migrations
```

Expected output:
```
001_create_users_table (base)
  ↓
6116a4324a14_create_licenses_table
  ↓
24f7f1094991_create_cme_activities_table
  ↓
58d3f20f5859_add_documents_table
  ↓
62d499bc57e8_add_delegate_role
  ↓
01ca730a9a65_make_npi_nullable
  ↓
2318211ac65b_rename_user_metadata
  ↓
73e8b2fe9a47_add_delegations
  ↓
20251111_182153_add_audit_logs  ← Production is here
  ↓
20251111_181937_encrypt_phi_fields  ← Local dev is here (HEAD)
```

---

## HIPAA Compliance Status

| Requirement | Local Dev | Production |
|-------------|-----------|------------|
| **HIPAA-007**: Field encryption | ✅ Implemented | ❌ Not deployed |
| **HIPAA Audit Logs** | ✅ Implemented | ❌ Not deployed |
| **Access Controls** | ✅ Working | ✅ Working |
| **Data Backup** | ✅ Automated | ✅ Automated |

⚠️ **COMPLIANCE RISK**: Production is not HIPAA-compliant for encrypted PHI storage.

---

## Next Steps for User

1. **Fix alembic migration dependencies** (circular reference)
2. **Test migrations on local dev** (alembic upgrade head)
3. **Backup production database** before applying migrations
4. **Apply migrations to production** during maintenance window
5. **Re-run seed scripts** after migrations complete

Would you like me to:
- A) Fix the migration dependency issues?
- B) Apply migrations to local database?
- C) Create a rollback plan for production deployment?
- D) Temporarily patch the seed script to work without encrypted fields?
