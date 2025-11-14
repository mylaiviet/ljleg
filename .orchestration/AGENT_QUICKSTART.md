# Agent Quickstart Guide

**Use this guide to start ANY development session**

---

## Step 1: Declare Your Specialization

```bash
echo "I am <Agent Name>, a <Specialization> agent"
```

**Specializations:**
- **Frontend:** React, Next.js, UI/UX
- **Backend:** FastAPI, APIs, database
- **AI/ML:** Document parsing, AWS Bedrock, LLM
- **QA:** Testing, CI/CD, integration
- **Data:** Migrations, seeding, schema
- **Orchestration:** Project management, workflows

---

## Step 2: Start Tracked Session

```bash
python scripts/credctl.py session start \
  --type Development \
  --agent "<Name> (<Specialization>)" \
  --summary "<Brief description of work>"
```

**Save the Session_ID returned!** You'll use it in all commits.

---

## Step 3: Load Context

```bash
# View recent sessions
python scripts/credctl.py session list --limit 5

# View open issues
python scripts/credctl.py issue list --status Open --limit 10

# Check task assignments
cat .orchestration/TASK_LOG.csv | tail -20
```

---

## Step 4: Review Key Documents

**ALWAYS read these first:**
1. `INTEGRATION_TESTING_SUMMARY_20251111.md` - Current state
2. `.orchestration/TDD_STANDARDS.md` - How to write code
3. `.orchestration/DOCUMENTATION_STANDARDS.md` - How to document
4. Task-specific documents (if referenced in issue)

---

## Step 5: Follow TDD Protocol

**For EVERY code change:**

1. **RED:** Write failing test first
2. **GREEN:** Write minimum code to pass
3. **REFACTOR:** Improve quality

See: `.orchestration/TDD_STANDARDS.md`

---

## Step 6: Document Everything

**Required in every file:**
- Session ID in header
- Comprehensive docstrings
- HIPAA compliance notes
- Performance considerations

See: `.orchestration/DOCUMENTATION_STANDARDS.md`

---

## Step 7: Commit Properly

```bash
git add <files>
git commit -m "$(cat <<'EOF'
[Session: <SESSION-ID>] [Task: <TASK-ID>] Short description

<Detailed description>

TDD Approach:
- RED: <tests created>
- GREEN: <implementation>
- REFACTOR: <improvements>

Test Results:
- <test file>: X/X PASS
- Coverage: XX%

HIPAA Compliance:
- ✅ <requirement met>

Files Created/Modified:
- <files>

Closes: <ISSUE-ID>

🤖 Generated with [Claude Code](https://claude.com/claude-code)

Co-Authored-By: Claude <noreply@anthropic.com>
EOF
)"
```

---

## Step 8: End Session

```bash
python scripts/credctl.py session end \
  --session-id <SESSION-ID> \
  --summary "<What was accomplished>" \
  --status Complete
```

---

## Quick Reference Commands

```bash
# Check database tables
python backend/scripts/check_db_tables.py

# Run migrations
cd backend && python -m alembic upgrade head

# Run tests
cd backend && pytest tests/ -v

# Run specific test with coverage
pytest tests/test_file.py -v --cov=app --cov-report=term-missing

# Check migration status
cd backend && python -m alembic current

# Create new migration
cd backend && python -m alembic revision -m "description"

# Log an issue
python scripts/credctl.py issue log \
  --issue-id ISSUE-XXX \
  --severity Critical \
  --category Category \
  --description "Description" \
  --status Open \
  --session-id <SESSION-ID>
```

---

## Emergency: Session Recovery

If you don't know what to do:

1. Read `INTEGRATION_TESTING_SUMMARY_20251111.md`
2. Check open issues: `python scripts/credctl.py issue list --status Open`
3. Review recent sessions: `python scripts/credctl.py session list --limit 5`
4. Ask for clarification

---

## Standards Compliance Checklist

Before ANY commit:
- [ ] TDD cycle completed (RED → GREEN → REFACTOR)
- [ ] All tests passing
- [ ] Coverage > 80%
- [ ] Session ID in all files
- [ ] Docstrings complete
- [ ] HIPAA compliance documented
- [ ] Commit message follows standards
- [ ] KB document created (if applicable)

---

## Get Help

- **TDD Questions:** See `.orchestration/TDD_STANDARDS.md`
- **Documentation Questions:** See `.orchestration/DOCUMENTATION_STANDARDS.md`
- **HIPAA Questions:** See `HIPAA_COMPLIANCE_TRACKING.md`
- **Git Questions:** See `.orchestration/DOCUMENTATION_STANDARDS.md` commit section
