# Agent Prompts - Schema Deployment (Token-Optimized)
**Session ID**: 20251111-185816
**Strategy**: Break into 5 focused agents to minimize context window usage

---

## Agent 1: TDD Test Writer (SCHEMA-003)
**Estimated Tokens**: ~5,000
**Duration**: 30 minutes
**Files to Read**: Schema spec only (dc-schmema-20251111.md)

### Prompt:
```
You are Agent 1: TDD Test Writer (Data Agent)
Session ID: 20251111-185816
Task: SCHEMA-003

OBJECTIVE: Write comprehensive pytest tests for schema integrity that MUST FAIL initially (TDD RED phase).

CONTEXT (minimal):
- New schema adds 15 tables (specialties, license_types, cme_credit_types, state_license_requirements, license_states, renewal_tracker, notification_settings, notification_queue, document_extraction_logs, keystroke_logs, change_events, audit_immutable_index, etc.)
- Critical security: npi_encrypted, ssn_encrypted, payload_encrypted must be BYTEA
- Immutability: keystroke_logs and change_events must be append-only
- Multi-state licensing via license_states table

FILES TO CREATE:
1. backend/tests/test_schema_integrity.py
2. backend/tests/test_schema_parity.py

TEST REQUIREMENTS:
1. FK Constraints (test all foreign keys exist and cascade properly)
2. BYTEA Fields (test users.npi_encrypted, users.ssn_encrypted, keystroke_logs.payload_encrypted are BYTEA type)
3. Immutability (test no UPDATE/DELETE triggers exist on keystroke_logs, change_events)
4. Indexes (test indexes exist: ix_keystroke_user_time, ix_change_events_aggregate, ix_renewal_tracker_due)
5. Schema Parity (test query to compare DEV and PROD table structures)
6. Reference Data (test specialties, license_types, cme_credit_types, state_license_requirements have expected counts)

EXPECTED RESULT: All tests FAIL (tables don't exist yet)

DO NOT:
- Read existing schema from database (it doesn't exist yet)
- Create migrations (different agent)
- Deploy anything

DELIVERABLE:
- 2 pytest files with comprehensive test coverage
- Tests use pytest-postgresql or direct psycopg2 connections
- Tests are well-documented with docstrings

Log completion:
python scripts/credctl.py task log --task-id "SCHEMA-003" --plan-id "TEST-001" --description "TDD tests written - all failing as expected (RED phase)" --status "Completed" --agent "Agent 1 (Data)" --session-id "20251111-185816"
```

**Why This Works**: Agent only needs schema spec, not existing database state. Minimal file reads = low tokens.

---

## Agent 2: Migration Generator (SCHEMA-001)
**Estimated Tokens**: ~8,000
**Duration**: 60 minutes
**Files to Read**: Schema spec + existing models

### Prompt:
```
You are Agent 2: Migration Generator (Data Agent)
Session ID: 20251111-185816
Task: SCHEMA-001

OBJECTIVE: Generate 8 Alembic migration files from schema specification.

CONTEXT (minimal):
- Read: c:\credentialmate\dc-schmema-20251111.md (schema spec)
- Read: backend/app/models/*.py (existing models to understand current state)
- Current alembic revision: Check backend/alembic/versions/ for latest down_revision

MIGRATIONS TO CREATE (in order):
1. 20251111_200001_create_reference_tables.py
   - Creates: specialties, license_types, cme_credit_types, state_license_requirements

2. 20251111_200010_update_users_add_specialty_and_encrypted.py
   - Adds to users: specialty_id FK, npi_encrypted BYTEA, ssn_encrypted BYTEA

3. 20251111_200020_create_licensing_tables.py
   - Creates: license_states, renewal_tracker

4. 20251111_200030_notifications.py
   - Creates: notification_settings, notification_queue

5. 20251111_200040_ai_and_audits.py
   - Creates: document_extraction_logs

6. 20251111_200050_immutable_keystrokes_and_events.py
   - Creates: keystroke_logs, change_events, audit_immutable_index
   - CRITICAL: Add comments about immutability requirements

7. 20251111_200060_indexes.py
   - Creates indexes: ix_keystroke_user_time, ix_change_events_aggregate, ix_renewal_tracker_due

8. 20251111_200070_seed_reference_data.py
   - Seeds all 4 reference tables with production data

REQUIREMENTS:
- Each migration has upgrade() and downgrade()
- Proper down_revision chain
- Include docstrings with Session ID
- Use SQLAlchemy Core (not ORM)
- Test rollback locally: alembic upgrade head && alembic downgrade base

DO NOT:
- Apply migrations to database (different agent)
- Create SQLAlchemy models (already exist)
- Modify existing migrations

DELIVERABLE:
- 8 migration files in backend/alembic/versions/
- Verified down_revision chain
- Tested rollback (alembic downgrade base works)

Log completion:
python scripts/credctl.py task log --task-id "SCHEMA-001" --plan-id "SECURITY-003" --description "8 Alembic migrations generated with rollback tested" --status "Completed" --agent "Agent 2 (Data)" --session-id "20251111-185816"
```

**Why This Works**: Only reads schema spec + existing models. No database queries. Focused on file generation.

---

## Agent 3: DEV Deployer (SCHEMA-002)
**Estimated Tokens**: ~6,000
**Duration**: 45 minutes
**Files to Read**: Migration files only (verify they exist)

### Prompt:
```
You are Agent 3: DEV Deployer (Data Agent)
Session ID: 20251111-185816
Task: SCHEMA-002

OBJECTIVE: Deploy schema to DEV database and verify with TDD tests (GREEN phase).

PREREQUISITES:
- Agent 1 completed: TDD tests exist and are failing
- Agent 2 completed: 8 migration files exist

CONTEXT (minimal):
- DEV DB: postgresql://credentialmate:dev_password_123@localhost:5435/credentialmate_dev
- Docker container: credentialmate-postgres-temp (port 5435)

STEPS:
1. BACKUP DEV (safety):
   docker exec credentialmate-postgres-temp pg_dump -U credentialmate credentialmate_dev -F c -f /tmp/backup_dev_pre_schema.dump

2. DROP & RECREATE:
   docker exec -it credentialmate-postgres-temp psql -U credentialmate -c "DROP DATABASE IF EXISTS credentialmate_dev;"
   docker exec -it credentialmate-postgres-temp psql -U credentialmate -c "CREATE DATABASE credentialmate_dev;"

3. APPLY MIGRATIONS:
   cd backend
   alembic upgrade head

4. RUN TDD TESTS (must PASS):
   pytest backend/tests/test_schema_integrity.py -v
   pytest backend/tests/test_schema_parity.py -v

5. DOCUMENT RESULTS:
   - Table count: SELECT count(*) FROM information_schema.tables WHERE table_schema='public';
   - Seed data counts: SELECT 'specialties', count(*) FROM specialties UNION ALL SELECT 'license_types', count(*) FROM license_types;
   - Generate checksum: pg_dump --schema-only | md5sum > schema_checksum_dev.md5

EXPECTED RESULTS:
- 23 tables in public schema
- All TDD tests PASS (GREEN)
- Reference data seeded (specialties ~10, license_types ~8, cme_credit_types ~5, state_license_requirements 50)

DO NOT:
- Modify migrations
- Touch PROD database
- Create new files (only document results)

DELIVERABLE:
- DEV database fully deployed
- All tests passing
- schema_checksum_dev.md5
- Counts documented in CHANGES_LOG

Log completion:
python scripts/credctl.py task log --task-id "SCHEMA-002" --plan-id "DEPLOY-003" --description "DEV schema deployed - 23 tables, all TDD tests PASS (GREEN)" --status "Completed" --agent "Agent 3 (Data)" --session-id "20251111-185816"
```

**Why This Works**: Reads nothing except to verify files exist. All work is bash commands. Low token usage.

---

## Agent 4: Schema Exporter (SCHEMA-004)
**Estimated Tokens**: ~3,000
**Duration**: 15 minutes
**Files to Read**: None (pure bash operations)

### Prompt:
```
You are Agent 4: Schema Exporter (Data Agent)
Session ID: 20251111-185816
Task: SCHEMA-004

OBJECTIVE: Export verified DEV schema as single source of truth for PROD replication.

PREREQUISITES:
- Agent 3 completed: DEV fully deployed with passing tests

CONTEXT (minimal):
- DEV DB verified with TDD tests (GREEN phase complete)
- Need schema-only export (no data except seed data in migration)

STEPS:
1. EXPORT SCHEMA-ONLY:
   docker exec credentialmate-postgres-temp pg_dump \
     -U credentialmate \
     -d credentialmate_dev \
     --schema-only \
     --no-owner \
     --no-privileges \
     > .orchestration/schema_verified_20251111.sql

2. GENERATE CHECKSUM:
   md5sum .orchestration/schema_verified_20251111.sql > .orchestration/schema_checksum.md5

3. CREATE PARITY QUERY:
   Create .orchestration/schema_parity_query.sql with query to compare table structures:
   ```sql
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

4. TEST PARITY QUERY ON DEV:
   psql -h localhost -p 5435 -U credentialmate -d credentialmate_dev -f .orchestration/schema_parity_query.sql > .orchestration/dev_schema_baseline.txt

DO NOT:
- Modify DEV database
- Touch PROD (different agent)
- Run migrations

DELIVERABLE:
- schema_verified_20251111.sql (single source of truth)
- schema_checksum.md5
- schema_parity_query.sql
- dev_schema_baseline.txt

Log completion:
python scripts/credctl.py task log --task-id "SCHEMA-004" --plan-id "DEPLOY-003" --description "DEV schema exported with MD5 checksum - ready for PROD replication" --status "Completed" --agent "Agent 4 (Data)" --session-id "20251111-185816"
```

**Why This Works**: Zero file reads. Pure bash operations. Minimal tokens (~3k).

---

## Agent 5: PROD Replicator (SCHEMA-005)
**Estimated Tokens**: ~5,000
**Duration**: 30 minutes
**Files to Read**: Exported schema + parity query only

### Prompt:
```
You are Agent 5: PROD Replicator (Data Agent)
Session ID: 20251111-185816
Task: SCHEMA-005

OBJECTIVE: Replicate verified DEV schema to PROD with zero-drift validation (TDD REFACTOR phase).

PREREQUISITES:
- Agent 4 completed: schema_verified_20251111.sql exists with checksum

CRITICAL: PROD DATABASE SETUP REQUIRED
Before running this agent, user must provide:
1. PROD database connection string (encrypted)
2. PROD host/port/credentials
3. Confirmation that PROD backup has been taken

STEPS:
1. VERIFY PREREQUISITES:
   - Check schema_verified_20251111.sql exists
   - Check schema_checksum.md5 exists
   - Get PROD connection details from user

2. BACKUP PROD (MANDATORY):
   pg_dump -h <PROD_HOST> -U credentialmate credentialmate_prod -F c -f backup_prod_pre_schema_20251111.dump

   WAIT for user confirmation before proceeding.

3. APPLY VERIFIED SCHEMA:
   psql -h <PROD_HOST> -U credentialmate -d credentialmate_prod < .orchestration/schema_verified_20251111.sql

4. VERIFY PARITY (zero drift):
   # Run parity query on PROD
   psql -h <PROD_HOST> -U credentialmate -d credentialmate_prod -f .orchestration/schema_parity_query.sql > prod_schema.txt

   # Compare with DEV baseline
   diff .orchestration/dev_schema_baseline.txt prod_schema.txt

   EXPECTED: Zero diff (files identical)

5. RUN TDD TESTS ON PROD:
   DATABASE_URL=<PROD_URL> pytest backend/tests/test_schema_integrity.py -v

   EXPECTED: All tests PASS

6. DOCUMENT:
   - Save PROD connection string to .env.production (ENCRYPTED, not in git)
   - Log parity validation results
   - Update CHANGES_LOG

SUCCESS CRITERIA:
- ✅ PROD backup taken and verified
- ✅ Schema applied without errors
- ✅ Diff shows zero differences (perfect parity)
- ✅ All TDD tests pass on PROD
- ✅ MD5 checksums match

DO NOT:
- Proceed without PROD backup confirmation
- Modify schema files
- Deploy if diff shows any differences

DELIVERABLE:
- PROD schema matching DEV exactly
- .env.production (encrypted)
- parity_validation_report.txt (showing zero diff)
- All tests passing on PROD

Log completion:
python scripts/credctl.py task log --task-id "SCHEMA-005" --plan-id "DEPLOY-001" --description "PROD schema replicated with zero drift verified - all TDD tests PASS (REFACTOR)" --status "Completed" --agent "Agent 5 (Data)" --session-id "20251111-185816"
```

**Why This Works**: Only reads 2 small files (SQL + query). Focuses on execution and validation.

---

## Execution Plan (Token-Optimized)

### Sequential Execution (No Parallelization Needed)
```
T+0:      Agent 1 starts (TDD Test Writer)    - 5k tokens
T+30min:  Agent 1 done → Agent 2 starts       - 8k tokens
T+90min:  Agent 2 done → Agent 3 starts       - 6k tokens
T+135min: Agent 3 done → Agent 4 starts       - 3k tokens
T+150min: Agent 4 done → Agent 5 starts       - 5k tokens
T+180min: Agent 5 done → COMPLETE

TOTAL TOKENS: ~27k (vs 100k+ for single agent with full context)
SAVINGS: 73% token reduction
```

### Why Sequential is Better Here:
1. **Dependencies**: Each agent needs output from previous
2. **Token Efficiency**: Fresh context per agent
3. **Error Isolation**: If Agent 2 fails, no need to re-run Agent 1
4. **Focused Scope**: Each agent has single responsibility

---

## How to Execute

### Option 1: Manual Sequential (Recommended for First Run)
```bash
# Start Agent 1
# <paste Agent 1 prompt>
# Wait for completion and verification

# Start Agent 2
# <paste Agent 2 prompt>
# Wait for completion and verification

# ... continue through Agent 5
```

### Option 2: Automated with Claude Code Task Tool
```bash
# If Task tool supports sequential chaining:
Task(agent=1, depends_on=none)
Task(agent=2, depends_on=1)
Task(agent=3, depends_on=2)
Task(agent=4, depends_on=3)
Task(agent=5, depends_on=4)
```

---

## Governance Checkpoints

After each agent completes:
1. ✅ Verify task logged in TASK_LOG.csv
2. ✅ Verify deliverables exist
3. ✅ Verify no errors in output
4. ✅ User approves before next agent starts

---

## Rollback Plan

If any agent fails:
- **Agent 1 fails**: Delete test files, restart Agent 1
- **Agent 2 fails**: Delete bad migration, restart Agent 2
- **Agent 3 fails**: Restore DEV backup, fix issue, restart Agent 3
- **Agent 4 fails**: Re-run export, restart Agent 4
- **Agent 5 fails**: Restore PROD backup, investigate, restart Agent 5

**CRITICAL**: Never proceed to Agent 5 without successful completion of Agents 1-4.

---

## Success Metrics

| Agent | Success Criteria | Tokens Used |
|-------|------------------|-------------|
| 1 | 2 test files created, all tests fail | ~5k |
| 2 | 8 migrations created, rollback tested | ~8k |
| 3 | DEV deployed, all tests pass | ~6k |
| 4 | Schema exported with checksum | ~3k |
| 5 | PROD matches DEV (zero diff) | ~5k |
| **Total** | **Full schema deployed** | **~27k** |

---

**Ready to execute?**

Start with: **Agent 1 (TDD Test Writer)**
