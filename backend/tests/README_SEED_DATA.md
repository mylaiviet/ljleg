# Seed Data Generation System

**Session**: 20251111-230103
**Agent**: Data Architect (Data)

Comprehensive seed data generation for CredentialMate CME compliance application. Creates realistic, dashboard-ready test data across all 15 database tables with proper relationships, HIPAA compliance, and state-specific CME requirements.

## Table of Contents

- [Overview](#overview)
- [Quick Start](#quick-start)
- [Architecture](#architecture)
- [Data Generated](#data-generated)
- [Usage Guide](#usage-guide)
- [Validation](#validation)
- [Testing](#testing)
- [Sample Queries](#sample-queries)
- [Troubleshooting](#troubleshooting)

---

## Overview

### What Gets Created

When you run the complete seed, you'll generate approximately **2,500-4,000 records** across all tables:

| Category | Tables | Records | Purpose |
|----------|--------|---------|---------|
| **User Management** | users, notification_settings, delegations | 40-58 | Admins, providers, delegates |
| **Credentials** | licenses, documents | 100-150 | Multi-state licenses, DEA, docs |
| **CME Tracking** | cme_activities | 150-250 | Linked to state requirements |
| **Reference Data** | state requirements (5 tables) | 400-575 | All 50 states + requirements |
| **Audit Trail** | audit_logs, change_events, tokens | 1,570-2,950 | HIPAA compliance, dashboards |

### Key Features

✅ **BlueShift Admin Users** - 3 admins with different access levels
✅ **70% MD / 30% DO** - Realistic provider distribution
✅ **All 50 States** - Complete US coverage
✅ **Compliance Patterns** - 60% compliant, 25% at-risk, 15% non-compliant
✅ **PHI Encryption** - NPI and SSN encrypted per HIPAA
✅ **Audit Trail** - Admin PHI access logged for dashboards
✅ **State CME Requirements** - Linked via `requirement_id`

---

## Quick Start

### 1. Generate All Seed Data

```bash
# From backend directory
cd backend

# Full seed (all phases)
python -m app.scripts.seed_all_data

# Or with specific options
python -m app.scripts.seed_all_data --provider-count=30 --delegate-count=5
```

### 2. Validate Data

```bash
# Run validation script
python -m app.scripts.validate_seed_data

# Run TDD tests
pytest tests/test_complete_seed_data.py -v
```

### 3. Test Dashboards

```bash
# Start application
uvicorn app.main:app --reload

# Access dashboards
# Admin: http://localhost:8000/admin
# Provider: http://localhost:8000/dashboard
```

---

## Architecture

### Script Organization

```
backend/app/scripts/
├── seed_all_data.py                # Master orchestrator
├── seed_users_admins.py            # Phase 2: Users & admins
├── seed_provider_credentials.py    # Phase 3: Licenses & documents
├── seed_cme_activities.py          # Phase 4: CME activities
├── seed_audit_activity.py          # Phase 5: Audit logs
├── validate_seed_data.py           # Post-load validation
└── populate_cme_data.py            # Phase 1: Reference data (existing)
```

### Execution Flow

```
1. Reference Data
   └─ State CME requirements (50 states)
   └─ Content-specific requirements (200+ topics)
   └─ Exemptions and special populations

2. Users & Admins
   └─ BlueShift admins (3)
   └─ Delegates (4)
   └─ Providers (25, 70% MD / 30% DO)
   └─ Notification settings (1 per user)
   └─ Delegations (12+)

3. Provider Credentials
   └─ Licenses (50-75 across all 50 states)
   └─ DEA registrations (60% of providers)
   └─ Controlled substance licenses (30% of providers)
   └─ Documents (50-75: licenses, DEA, certs)

4. CME Activities
   └─ 150-250 activities
   └─ Linked to state requirements
   └─ Compliance patterns (100%, 75%, 50%, 25%)

5. Audit Activity
   └─ 1,000-2,000 audit logs
   └─ Admin PHI access events
   └─ 500-800 change events
   └─ 50-100 token blacklist entries
```

---

## Data Generated

### BlueShift Admin Users

| Email | Role | Department | Access Level |
|-------|------|------------|--------------|
| admin@blueshift.com | Super Admin | Executive | Full system access |
| compliance@blueshift.com | Compliance Admin | Compliance Ops | Read-only, reporting |
| support@blueshift.com | Support Admin | Customer Support | Limited provider access |

**Default Password**: `BlueShift2024!`

### Provider Users

- **25 providers** (configurable with `--provider-count`)
- **70% MD, 30% DO** distribution
- **Encrypted NPI and SSN** (HIPAA compliant)
- **Specialties**: Internal Medicine, Family Medicine, Emergency Medicine, etc.
- **Board Certified**: ~75% of providers

**Default Password**: `Provider2024!`

### Delegate Users

- **4 delegates** (configurable with `--delegate-count`)
- **Manage 3-4 providers each**
- **Permissions**: view_licenses, manage_cme, upload_documents, etc.

**Default Password**: `Delegate2024!`

### Licenses

- **50-75 total licenses**
- **All 50 US states** represented
- **Multi-state providers**: 40% have 2-3 licenses
- **DEA numbers**: 60% of providers
- **Controlled substance licenses**: 30% of providers
- **Statuses**: 90% active, 10% expired (for compliance testing)

### CME Activities

- **150-250 total activities**
- **Topics**: OPIOID_PRESCRIBING, MEDICAL_ETHICS, PAIN_MANAGEMENT, CULTURAL_COMPETENCY, etc.
- **Linked to state requirements**: 70% via `state_requirement_topic_ids`
- **Credits**: 1-20 hours (weighted toward 1-5 hours)
- **Completion dates**: Last 1-3 years, more recent for compliant providers

### Documents

- **50-75 total documents**
- **Types**: state_license (40%), dea (30%), board_certification (20%), cme (10%)
- **Statuses**: approved (80%), parsed (15%), pending (5%)
- **Confidence scores**: 0.85-0.99
- **Extracted data**: Realistic parsed metadata

### Audit Logs

- **1,000-2,000 total entries**
- **Login/Logout**: 200 events
- **Provider activities**: 500 events (own data)
- **Admin PHI access**: 400 events (CRITICAL for dashboards)
- **Resource types**: User, License, CMEActivity, Document, Authentication
- **PHI tracking**: `phi_accessed=True` with `phi_fields` array

---

## Usage Guide

### Command-Line Options

```bash
# Full seed with defaults
python -m app.scripts.seed_all_data

# Clear and reseed
python -m app.scripts.seed_all_data --clear

# Clear including reference data
python -m app.scripts.seed_all_data --clear-all

# Specific phase only
python -m app.scripts.seed_all_data --phase=users
python -m app.scripts.seed_all_data --phase=cme

# Custom counts
python -m app.scripts.seed_all_data --provider-count=30 --delegate-count=5

# Dry run (no changes)
python -m app.scripts.seed_all_data --dry-run
```

### Available Phases

| Phase | Description | Dependencies |
|-------|-------------|--------------|
| `reference` | State CME requirements | None |
| `users` | Users, admins, delegates | None |
| `credentials` | Licenses, documents | users |
| `cme` | CME activities | users, credentials, reference |
| `audit` | Audit logs, change events | users, credentials, cme |
| `all` | All phases (default) | - |

### Running Individual Scripts

```bash
# Phase 2: Users & Admins
python -m app.scripts.seed_users_admins

# Phase 3: Credentials
python -m app.scripts.seed_provider_credentials

# Phase 4: CME Activities
python -m app.scripts.seed_cme_activities

# Phase 5: Audit Activity
python -m app.scripts.seed_audit_activity
```

---

## Validation

### Automated Validation

```bash
# Run validation script
python -m app.scripts.validate_seed_data
```

**Validates:**
- ✓ Record counts (expected ranges)
- ✓ Provider distribution (70% MD, 30% DO)
- ✓ State coverage (all 50 states)
- ✓ Foreign key integrity
- ✓ Unique constraints
- ✓ HIPAA compliance (encryption, audit logs)
- ✓ CME requirement linkage
- ✓ Dashboard data readiness

**Exit Codes:**
- `0` - All validations passed
- `1` - Validation failed (errors found)

### Manual Checks

```sql
-- Check user counts
SELECT role, COUNT(*) FROM users GROUP BY role;

-- Check license distribution
SELECT state, COUNT(*) FROM licenses GROUP BY state ORDER BY COUNT(*) DESC LIMIT 10;

-- Check PHI access logging
SELECT user_role, COUNT(*) FROM audit_logs WHERE phi_accessed = true GROUP BY user_role;

-- Check CME linkage
SELECT
  COUNT(*) as total,
  SUM(CASE WHEN state_requirement_topic_ids IS NOT NULL THEN 1 ELSE 0 END) as linked
FROM cme_activities;
```

---

## Testing

### TDD Test Suite

```bash
# Run all seed data tests
pytest backend/tests/test_complete_seed_data.py -v

# Run specific test class
pytest backend/tests/test_complete_seed_data.py::TestProviderDistribution -v

# Run with coverage
pytest backend/tests/test_complete_seed_data.py --cov=app.scripts --cov-report=html
```

### Test Coverage

| Test Class | Tests | Focus |
|------------|-------|-------|
| `TestSeedDataVolume` | 10 | Record counts |
| `TestProviderDistribution` | 4 | MD/DO ratio, state coverage |
| `TestBlueShiftAdmins` | 3 | Admin user structure |
| `TestCompliancePatterns` | 3 | Compliance variety |
| `TestCMERequirementLinkage` | 4 | State requirement links |
| `TestHIPAACompliance` | 5 | Encryption, PHI tracking |
| `TestActivityTracking` | 7 | Audit logs, events |
| `TestDataIntegrity` | 6 | Foreign keys, constraints |
| `TestDocumentManagement` | 4 | Document processing |
| `TestDelegationRelationships` | 3 | Delegation access |
| `TestReferenceData` | 3 | State requirements |

**Total**: 52 test cases

---

## Sample Queries

### Admin Dashboard Metrics

```sql
-- Provider compliance summary
SELECT
  u.id,
  u.email,
  u.first_name,
  u.last_name,
  COUNT(DISTINCT l.id) as total_licenses,
  COUNT(DISTINCT CASE WHEN l.status = 'active' THEN l.id END) as active_licenses,
  COUNT(DISTINCT c.id) as total_cme_activities,
  SUM(c.credits) as total_cme_hours
FROM users u
LEFT JOIN licenses l ON u.id = l.user_id
LEFT JOIN cme_activities c ON u.id = c.user_id
WHERE u.role = 'provider'
GROUP BY u.id, u.email, u.first_name, u.last_name
ORDER BY u.email;
```

### PHI Access Report (HIPAA)

```sql
-- Admin PHI access in last 30 days
SELECT
  user_email,
  user_role,
  resource_type,
  COUNT(*) as access_count,
  COUNT(DISTINCT resource_id) as unique_resources,
  MIN(timestamp) as first_access,
  MAX(timestamp) as last_access
FROM audit_logs
WHERE phi_accessed = true
  AND user_role = 'admin'
  AND timestamp >= NOW() - INTERVAL '30 days'
GROUP BY user_email, user_role, resource_type
ORDER BY access_count DESC;
```

### Compliance Gap Analysis

```sql
-- Providers with missing opioid training
SELECT
  u.id,
  u.email,
  l.state,
  req.hours_required as required_hours,
  COALESCE(SUM(cme.credits), 0) as completed_hours,
  req.hours_required - COALESCE(SUM(cme.credits), 0) as gap_hours
FROM users u
JOIN licenses l ON u.id = l.user_id
JOIN content_specific_cme req ON l.state = SUBSTRING(req.state_code, 1, 2)
LEFT JOIN cme_activities cme ON u.id = cme.user_id
  AND cme.state_requirement_topic_ids @> ARRAY[req.requirement_id]::jsonb
WHERE req.topic_category = 'OPIOID_PRESCRIBING'
  AND u.role = 'provider'
GROUP BY u.id, u.email, l.state, req.hours_required
HAVING COALESCE(SUM(cme.credits), 0) < req.hours_required
ORDER BY gap_hours DESC;
```

### License Expiration Report

```sql
-- Licenses expiring in next 90 days
SELECT
  u.email,
  l.state,
  l.license_number,
  l.expiration_date,
  l.expiration_date - CURRENT_DATE as days_until_expiration,
  CASE
    WHEN l.expiration_date - CURRENT_DATE <= 30 THEN 'Critical'
    WHEN l.expiration_date - CURRENT_DATE <= 60 THEN 'High'
    ELSE 'Medium'
  END as urgency
FROM licenses l
JOIN users u ON l.user_id = u.id
WHERE l.status = 'active'
  AND l.expiration_date <= CURRENT_DATE + INTERVAL '90 days'
ORDER BY l.expiration_date ASC;
```

### Activity Trending

```sql
-- Daily login activity (last 30 days)
SELECT
  DATE(timestamp) as login_date,
  user_role,
  COUNT(*) as login_count,
  COUNT(DISTINCT user_id) as unique_users
FROM audit_logs
WHERE action_type = 'LOGIN'
  AND timestamp >= NOW() - INTERVAL '30 days'
GROUP BY DATE(timestamp), user_role
ORDER BY login_date DESC, user_role;
```

### Document Processing Stats

```sql
-- Document processing metrics
SELECT
  document_type,
  document_status,
  COUNT(*) as count,
  AVG(confidence_score) as avg_confidence,
  MIN(confidence_score) as min_confidence,
  MAX(confidence_score) as max_confidence
FROM documents
GROUP BY document_type, document_status
ORDER BY document_type, document_status;
```

---

## Troubleshooting

### Common Issues

#### 1. Foreign Key Violations

**Error**: `ForeignKeyViolation: insert or update on table violates foreign key constraint`

**Solution**:
```bash
# Run phases in order
python -m app.scripts.seed_all_data --phase=users
python -m app.scripts.seed_all_data --phase=credentials
python -m app.scripts.seed_all_data --phase=cme
python -m app.scripts.seed_all_data --phase=audit
```

#### 2. Unique Constraint Violations

**Error**: `UniqueViolation: duplicate key value violates unique constraint`

**Solution**:
```bash
# Clear existing data first
python -m app.scripts.seed_all_data --clear
```

#### 3. Missing Reference Data

**Error**: `No state CME requirements found`

**Solution**:
```bash
# Populate reference data first
python -m app.scripts.populate_cme_data

# Or use --clear-all to reset everything
python -m app.scripts.seed_all_data --clear-all
```

#### 4. Encryption Service Errors

**Error**: `EncryptionService not initialized`

**Solution**:
```bash
# Ensure .env has encryption key
echo "ENCRYPTION_KEY=your-32-byte-base64-encoded-key" >> .env

# Or generate new key
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

#### 5. Low CME Linkage

**Warning**: `Low CME linkage: 30% (expected 50%+)`

**Cause**: Reference data not populated before CME activities

**Solution**:
```bash
# Clear and reseed with reference data
python -m app.scripts.seed_all_data --clear-all
```

### Performance Optimization

For large datasets (100+ providers):

```bash
# Increase batch sizes (edit scripts)
# Use connection pooling
# Disable SQLAlchemy logging
export SQLALCHEMY_WARN_20=0
```

### Debugging

Enable debug logging:

```python
# In seed script
import logging
logging.basicConfig(level=logging.DEBUG)
```

Check database state:

```sql
-- Count all records
SELECT
  'users' as table_name, COUNT(*) as count FROM users
UNION ALL
SELECT 'licenses', COUNT(*) FROM licenses
UNION ALL
SELECT 'cme_activities', COUNT(*) FROM cme_activities
UNION ALL
SELECT 'audit_logs', COUNT(*) FROM audit_logs;
```

---

## Advanced Usage

### Custom Compliance Patterns

Edit `seed_cme_activities.py`:

```python
# Change compliance distribution
num_compliant = int(len(providers) * 0.80)  # 80% compliant
num_at_risk = int(len(providers) * 0.15)    # 15% at-risk
num_non_compliant = int(len(providers) * 0.05)  # 5% non-compliant
```

### Custom State Distribution

Edit `seed_provider_credentials.py`:

```python
# Prioritize specific states
HIGH_VOLUME_STATES = ['CA', 'TX', 'FL', 'NY', 'IL']  # Add more states
```

### Custom Admin Users

Edit `seed_users_admins.py`:

```python
admins = [
    {
        "email": "your-admin@company.com",
        "first_name": "Your",
        "last_name": "Admin",
        "admin_level": "super_admin",
        # ...
    }
]
```

---

## Migration Guide

### From Empty Database

```bash
# 1. Run migrations
alembic upgrade head

# 2. Seed data
python -m app.scripts.seed_all_data

# 3. Validate
python -m app.scripts.validate_seed_data

# 4. Test
pytest tests/test_complete_seed_data.py -v
```

### From Existing Data

```bash
# 1. Backup database
pg_dump credentialmate > backup.sql

# 2. Clear seed data (keeps reference data)
python -m app.scripts.seed_all_data --clear

# 3. Re-seed
python -m app.scripts.seed_all_data

# 4. Restore if needed
psql credentialmate < backup.sql
```

---

## License & Attribution

**Session**: 20251111-230103
**Agent**: Data Architect (Data)
**Project**: CredentialMate CME Compliance Application

---

## Support

For issues or questions:
1. Check [Troubleshooting](#troubleshooting)
2. Run validation: `python -m app.scripts.validate_seed_data`
3. Check logs in console output
4. Review test failures: `pytest tests/test_complete_seed_data.py -v`

**Generated with TDD approach following governance standards.**
