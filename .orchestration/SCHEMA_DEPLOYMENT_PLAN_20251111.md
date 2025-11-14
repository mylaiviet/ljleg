# Schema Deployment Plan - Comprehensive Enhancement
**Session ID**: 20251111-185816
**Agent**: Claude Code (Data)
**Date**: 2025-11-11
**Source**: [dc-schmema-20251111.md](../dc-schmema-20251111.md)

## Executive Summary

Deploy comprehensive schema enhancement with:
- Multi-state licensing support
- Enhanced CME tracking with credit types
- AI document extraction audit trail
- **Immutable keystroke logging** (HIPAA/SOC2 compliance)
- **Event sourcing** (change_events)
- **Integrity verification** (Merkle roots)

**Critical Requirement**: Ensure DEV and PROD schema parity to prevent drift.

---

## Deployment Strategy: **Verify Once, Replicate Exactly**

### Why This Approach?
1. ✅ **Guarantees schema parity** - no drift between DEV and PROD
2. ✅ **Single source of truth** - DEV becomes the verified template
3. ✅ **Faster execution** - no duplicate work
4. ✅ **Lower risk** - test once, deploy identical
5. ✅ **TDD compliance** - write tests first, verify with tests

### TDD Workflow
```
RED → GREEN → REFACTOR
├─ RED: Write failing tests for schema constraints
├─ GREEN: Deploy schema to DEV, tests pass
└─ REFACTOR: Replicate to PROD, verify parity
```

---

## Task Breakdown (3.25 hours estimated)

### Phase 1: TDD RED - Write Failing Tests (0.5 hours)
**Task**: SCHEMA-003
**Status**: Planned
**Owner**: Claude Code (Data)

**Deliverables**:
- `backend/tests/test_schema_integrity.py` - Test FK constraints, BYTEA fields, immutability
- `backend/tests/test_schema_parity.py` - Verify DEV/PROD schema match
- `backend/tests/test_seed_data.py` - Validate reference data

**Test Coverage**:
```python
# FK Constraints
def test_foreign_key_constraints()
def test_cascade_deletes()

# Encryption Fields (BYTEA)
def test_npi_encrypted_field_exists()
def test_ssn_encrypted_field_exists()
def test_payload_encrypted_field_exists()

# Immutability
def test_keystroke_logs_no_updates()
def test_change_events_append_only()

# Indexes
def test_indexes_exist()
def test_index_performance()

# Parity
def test_schema_parity_dev_prod()
```

**Expected Result**: All tests FAIL (no schema exists yet)

---

### Phase 2: Generate Migrations (1.0 hour)
**Task**: SCHEMA-001
**Status**: In Progress
**Owner**: Claude Code (Data)

**Deliverables**: 8 Alembic migration files in `backend/alembic/versions/`

#### Migration 1: `20251111_200001_create_reference_tables.py`
```python
# Creates: specialties, license_types, cme_credit_types, state_license_requirements
```

#### Migration 2: `20251111_200010_update_users_add_specialty_and_encrypted.py`
```python
# Adds: users.specialty_id FK, users.npi_encrypted BYTEA, users.ssn_encrypted BYTEA
```

#### Migration 3: `20251111_200020_create_licensing_tables.py`
```python
# Creates: license_states (multi-state support), renewal_tracker
```

#### Migration 4: `20251111_200030_notifications.py`
```python
# Creates: notification_settings, notification_queue
```

#### Migration 5: `20251111_200040_ai_and_audits.py`
```python
# Creates: document_extraction_logs (AI parsing audit trail)
```

#### Migration 6: `20251111_200050_immutable_keystrokes_and_events.py` ⚠️ CRITICAL
```python
# Creates: keystroke_logs (immutable, encrypted)
#          change_events (event sourcing)
#          audit_immutable_index (Merkle roots)
# SECURITY: Append-only, no UPDATE/DELETE allowed
```

#### Migration 7: `20251111_200060_indexes.py`
```python
# Creates: Performance indexes on keystroke_logs, change_events, renewal_tracker
```

#### Migration 8: `20251111_200070_seed_reference_data.py`
```python
# Seeds: specialties (10 common), license_types (MD, DO, NP, PA, RN, etc.)
#        cme_credit_types (AMA PRA Cat 1, etc.), state_license_requirements (all 50 states)
```

**Validation**: Run `alembic upgrade head` in test environment

---

### Phase 3: TDD GREEN - Deploy to DEV (0.75 hours)
**Task**: SCHEMA-002
**Status**: Planned
**Owner**: Claude Code (Data)

**Steps**:
1. **Drop & Recreate DEV Database**
   ```bash
   docker exec -it credentialmate-postgres-temp psql -U credentialmate -c "DROP DATABASE IF EXISTS credentialmate_dev;"
   docker exec -it credentialmate-postgres-temp psql -U credentialmate -c "CREATE DATABASE credentialmate_dev;"
   ```

2. **Apply Migrations**
   ```bash
   cd backend
   alembic upgrade head
   ```

3. **Verify Schema**
   ```bash
   pytest backend/tests/test_schema_integrity.py -v
   ```

4. **Document Results**
   - Table count: `SELECT count(*) FROM information_schema.tables WHERE table_schema='public';`
   - Row counts: `SELECT 'specialties', count(*) FROM specialties UNION ALL SELECT 'license_types', count(*) FROM license_types;`
   - Generate MD5 checksum of schema

**Expected Result**: All tests PASS (GREEN phase complete)

**Deliverables**:
- ✅ DEV database with 23 tables
- ✅ All TDD tests passing
- ✅ Seed data counts documented
- ✅ `schema_checksum_dev.md5`

---

### Phase 4: Export Verified Schema (0.25 hours)
**Task**: SCHEMA-004
**Status**: Planned
**Owner**: Claude Code (Data)

**Steps**:
1. **Export Schema-Only**
   ```bash
   docker exec credentialmate-postgres-temp pg_dump \
     -U credentialmate \
     -d credentialmate_dev \
     --schema-only \
     --no-owner \
     --no-privileges \
     > schema_verified_20251111.sql
   ```

2. **Generate Checksum**
   ```bash
   md5sum schema_verified_20251111.sql > schema_checksum.md5
   ```

3. **Create Parity Validation Query**
   ```sql
   -- schema_parity_query.sql
   SELECT
     schemaname,
     tablename,
     array_agg(column_name || ':' || data_type ORDER BY ordinal_position) as columns,
     md5(array_agg(column_name || ':' || data_type ORDER BY ordinal_position)::text) as column_hash
   FROM pg_tables t
   JOIN information_schema.columns c ON t.tablename = c.table_name
   WHERE schemaname = 'public'
   GROUP BY schemaname, tablename
   ORDER BY tablename;
   ```

**Deliverables**:
- `schema_verified_20251111.sql` (single source of truth)
- `schema_checksum.md5`
- `schema_parity_query.sql`

---

### Phase 5: TDD REFACTOR - Replicate to PROD (0.5 hours)
**Task**: SCHEMA-005
**Status**: Planned
**Owner**: Claude Code (Data)

**Prerequisites**:
- PROD database connection configured
- PROD credentials secured (encrypted)

**Steps**:
1. **Configure PROD Connection**
   ```bash
   # .env.production (encrypted, not in git)
   DATABASE_URL=postgresql://credentialmate:STRONG_PASSWORD@prod-host:5432/credentialmate_prod
   ```

2. **Apply Verified Schema**
   ```bash
   psql -h <prod-host> -U credentialmate -d credentialmate_prod < schema_verified_20251111.sql
   ```

3. **Verify Parity**
   ```bash
   # Run parity query on DEV
   psql -h localhost -p 5435 -U credentialmate -d credentialmate_dev -f schema_parity_query.sql > dev_schema.txt

   # Run parity query on PROD
   psql -h <prod-host> -U credentialmate -d credentialmate_prod -f schema_parity_query.sql > prod_schema.txt

   # Compare checksums
   diff dev_schema.txt prod_schema.txt
   ```

4. **Run TDD Tests Against PROD**
   ```bash
   DATABASE_URL=<prod-url> pytest backend/tests/test_schema_integrity.py -v
   ```

**Expected Result**:
- Zero diff between DEV and PROD schema
- All TDD tests pass on PROD
- Identical MD5 checksums

**Deliverables**:
- ✅ PROD schema matching DEV exactly
- ✅ Parity validation report (zero drift)
- ✅ `.env.production` (encrypted)
- ✅ All TDD tests passing on both environments

---

## Schema Summary

### New Tables (15)
1. `specialties` - Medical specialties reference
2. `license_types` - License type codes (MD, DO, NP, etc.)
3. `cme_credit_types` - CME credit categories
4. `state_license_requirements` - State-specific CME requirements (50 states)
5. `license_states` - Multi-state license instances
6. `renewal_tracker` - License renewal tracking with notifications
7. `notification_settings` - User notification preferences
8. `notification_queue` - Outbound notification queue
9. `document_extraction_logs` - AI parsing audit trail
10. `keystroke_logs` ⚠️ - **Immutable keystroke audit** (encrypted)
11. `change_events` ⚠️ - **Event sourcing primitives** (append-only)
12. `audit_immutable_index` ⚠️ - **Integrity manifests** (Merkle roots)

### Enhanced Tables (3)
1. `users` - Added `specialty_id` FK, `npi_encrypted`, `ssn_encrypted`
2. `licenses` - Enhanced with `license_type_id` FK
3. `cme_activities` - Enhanced with `cme_credit_type_id` FK, `extraction_log_id` FK

### Existing Tables (8)
- users, licenses, cme_activities, documents, delegations, notification_settings, audit_logs, alembic_version

**Total Tables**: 23 (after migration)

---

## Security & Compliance

### HIPAA Requirements ✅
- ✅ PHI encrypted at rest (`npi_encrypted`, `ssn_encrypted` as BYTEA)
- ✅ Access logging (all changes tracked in `change_events`)
- ✅ Immutable audit trail (`keystroke_logs`, `change_events`)
- ✅ Integrity verification (`audit_immutable_index` with Merkle roots)

### SOC2 Requirements ✅
- ✅ Detailed access logs with actor attribution
- ✅ Change tracking with before/after states
- ✅ Tamper-evident audit trail (hash chaining)
- ✅ Least privilege enforcement (FK constraints)

### Password Security ⚠️ CRITICAL
**NEVER log raw passwords or password keystrokes!**
- Client must mask password fields before transmission
- Log authentication events (login_success, login_failure), NOT credentials
- Payload example: `{"field":"password","masked":true}`

---

## Rollback Strategy

### If Migration Fails in DEV
```bash
# Rollback to previous migration
alembic downgrade -1

# Or rollback all schema changes
alembic downgrade base
```

### If PROD Deployment Fails
```bash
# Restore from pre-deployment backup
pg_restore -h <prod-host> -U credentialmate -d credentialmate_prod backup_pre_schema_20251111.dump
```

### Backup Before Deployment
```bash
# DEV backup
pg_dump -h localhost -p 5435 -U credentialmate credentialmate_dev -F c -f backup_dev_20251111.dump

# PROD backup (REQUIRED before deployment)
pg_dump -h <prod-host> -U credentialmate credentialmate_prod -F c -f backup_prod_20251111.dump
```

---

## Success Criteria

### Phase 1 (TDD RED) ✅
- [ ] All schema integrity tests written
- [ ] All tests FAIL (expected)
- [ ] Test coverage: FK constraints, BYTEA fields, immutability, indexes

### Phase 2 (Migrations) ✅
- [ ] 8 migration files generated
- [ ] Down_revision chain correct
- [ ] Rollback functions implemented
- [ ] `alembic upgrade head` succeeds in test env

### Phase 3 (TDD GREEN - DEV) ✅
- [ ] DEV database dropped and recreated
- [ ] All migrations applied successfully
- [ ] All TDD tests PASS
- [ ] 23 tables present in DEV
- [ ] Reference data seeded (4 tables)
- [ ] Schema checksum generated

### Phase 4 (Export) ✅
- [ ] Schema-only SQL export created
- [ ] MD5 checksum generated
- [ ] Parity validation query created

### Phase 5 (TDD REFACTOR - PROD) ✅
- [ ] PROD connection configured (encrypted)
- [ ] Pre-deployment backup taken
- [ ] Verified schema applied to PROD
- [ ] Parity validation: zero diff between DEV and PROD
- [ ] All TDD tests PASS on PROD
- [ ] MD5 checksums match

---

## Risk Mitigation

| Risk | Impact | Mitigation |
|------|--------|------------|
| Schema drift between DEV and PROD | High | Use single exported schema, verify with checksum |
| Migration fails mid-way | High | Wrap migrations in transactions, test rollback |
| FK constraint violations | Medium | Seed reference tables first, validate order |
| Data loss in PROD | Critical | **MANDATORY backup before deployment** |
| Immutability constraints not enforced | High | Add DB triggers or row-level security |
| Password logging | Critical | Client-side masking, never log raw credentials |

---

## Timeline

| Phase | Duration | Start | End |
|-------|----------|-------|-----|
| TDD RED - Write Tests | 0.5 hrs | T+0 | T+30min |
| Generate Migrations | 1.0 hrs | T+30min | T+90min |
| TDD GREEN - Deploy DEV | 0.75 hrs | T+90min | T+135min |
| Export Schema | 0.25 hrs | T+135min | T+150min |
| TDD REFACTOR - Deploy PROD | 0.5 hrs | T+150min | T+180min |
| **TOTAL** | **3.0 hrs** | | |

*Buffer: 0.25 hrs for unexpected issues*

---

## Related Issues

- **ISSUE-036**: Schema deployment with parity requirement (High)
- **ISSUE-037**: TDD approach for schema validation (Medium)

## Related Tasks

- **SCHEMA-001**: Generate migrations (In Progress)
- **SCHEMA-002**: Deploy DEV (Planned)
- **SCHEMA-003**: Write TDD tests (Planned)
- **SCHEMA-004**: Export schema (Planned)
- **SCHEMA-005**: Deploy PROD (Planned)

## Knowledge Base

- KB-TBD: Schema deployment patterns
- KB-TBD: TDD for database migrations
- KB-TBD: Schema parity validation techniques
- KB-TBD: Immutable audit trail implementation

---

## Appendix: Schema Comparison

### Before Deployment (Existing)
- 8 tables total
- No multi-state licensing
- Basic CME tracking (no credit types)
- Standard audit_logs (mutable)
- No keystroke logging

### After Deployment (Enhanced)
- **23 tables total** (+15 new)
- Multi-state licensing with `license_states`
- Enhanced CME with `cme_credit_types`
- **Immutable audit trail** (`keystroke_logs`, `change_events`)
- **Event sourcing** capabilities
- **Integrity verification** (`audit_immutable_index`)
- HIPAA/SOC2 compliant audit system

---

**Next Steps**: Begin SCHEMA-001 (Generate Migrations)

**Session**: 20251111-185816
**Agent**: Claude Code (Data)
**Status**: Ready to execute
