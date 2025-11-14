# Session Workflow Updates - 2025-11-08

**Session**: 20251108-223312
**Agent**: Claude Code (Orchestration)
**Status**: ✅ COMPLETED

---

## Summary

Updated session start/end workflows to require **agent specialization declarations** and modernized documentation workflow to use CSV tracking with .md files as human-readable documentation.

---

## Changes Made

### 1. Agent Specialization System

**NEW REQUIREMENT**: All agents must declare their specialization at session start.

**Agent Types**:
- **Frontend** - React, Next.js, UI/UX, client-side code
- **Backend** - FastAPI, APIs, database, server-side code
- **AI/ML** - Document parsing, AWS Bedrock, LLM integration, AI features
- **QA** - Testing, quality assurance, test automation
- **Data** - Database migrations, data seeding, schema changes
- **Orchestration** - Project management, session tracking, infrastructure

**Why AI/ML for Document Parsing**:
Document parsing uses AWS Bedrock (Claude LLM) for classification and extraction, making it an AI/ML task, not just backend work.

---

## Updated Files

### SESSION_START_CHECKLIST.md

**Key Changes**:
1. **Step 0**: Added agent specialization declaration requirement
   - Must declare specialization before starting session
   - Examples for each agent type
   - Session tracking includes specialization tag

2. **Step 1**: Modernized context loading
   - Use `credctl.py` commands for sessions and issues
   - Read .md files for changes and tasks (CSV migration in progress)
   - Domain-specific context filtering

3. **Optional KB Review**: Lessons organized by specialization
   - Frontend: React patterns, SSR, hydration
   - Backend: FastAPI, schemas, APIs
   - AI/ML: Bedrock, prompts, classification
   - QA: Testing, CI/CD
   - Data: Migrations, seeding
   - Orchestration: Workflows, governance

**Before**:
```bash
python scripts/credctl.py session start \
  --type Development \
  --agent "Claude Code" \
  --summary "Implementing features"
```

**After**:
```bash
echo "I am Claude Code, an AI/ML agent"
python scripts/credctl.py session start \
  --type Development \
  --agent "Claude Code (AI/ML)" \
  --summary "Optimizing document classification prompts"
```

---

### SESSION_END_CHECKLIST.md

**Key Changes**:

1. **Step 2 (Task Locks)**: Include specialization in task updates
   ```markdown
   **Locked by**: Claude Code (Backend) (RELEASED)
   **Session**: 20251108-223312
   ```

2. **Step 3 (Document Changes)**: New format with specialization
   ```markdown
   ### [timestamp] - [Agent Name] (Session: [Session_ID])

   #### [Feature/Fix/Refactor] - Brief Title

   **Module**: [Module affected]
   **Status**: ✅ COMPLETED
   **Agent Specialization**: [Frontend|Backend|AI/ML|QA|Data|Orchestration]
   ```

3. **Step 4 (Log Issues)**: Include specialization in issue reports
   ```markdown
   **Agent**: Claude Code (AI/ML)
   **Session ID**: 20251108-223312
   ```

4. **Step 5 (Handoffs)**: Tag target specialization
   ```markdown
   **From**: Claude Code (Backend)
   **To**: Frontend Agent
   ```

5. **Step 6 (Commits)**: Include specialization in commit messages
   ```bash
   git commit -m "[Session: 20251108-223312] [AI/ML] Fix classification

   Updated Bedrock prompts...
   ```

---

## Documentation Workflow

### Current State (Hybrid Approach)

**For Reading** (Context Loading):
- ✅ Use `credctl.py` commands for sessions and issues
- ✅ Read `.md` files for changes and tasks (human-readable)
- ✅ Knowledge base organized by specialization

**For Writing** (Documentation):
- ✅ Write to `.md` files using documented formats
- ✅ CSV files updated automatically via converter script
- ✅ Both .md and .csv stay in sync

**Why This Approach**:
1. `.md` files are human-readable and easy to edit
2. CSV files provide structured data for querying and automation
3. Converter ensures both stay synchronized
4. Agents can read/write naturally while maintaining data integrity

---

## Migration Status

### Completed ✅
- [x] CSV converter fixed and tested
- [x] ISSUES_LOG: 21 entries with full details
- [x] CHANGES_LOG: 16 entries with complete documentation
- [x] KNOWLEDGE_BASE: 37 entries migrated
- [x] Agent specialization system defined
- [x] Session start/end checklists updated

### In Progress ⚠️
- [ ] TASKS.md → PROJECT_PLAN.csv migration (manual .md updates for now)
- [ ] Automated sync between .md and .csv files
- [ ] credctl commands for all operations

### Planned 📋
- [ ] Pre-commit hook to run CSV converter
- [ ] GitHub Actions to validate CSV integrity
- [ ] Dashboard for session metrics by specialization

---

## Examples by Specialization

### Frontend Agent Session
```bash
echo "I am Claude Code, a Frontend agent"
python scripts/credctl.py session start \
  --type Development \
  --agent "Claude Code (Frontend)" \
  --summary "Building document upload UI with drag-and-drop"
```

### Backend Agent Session
```bash
echo "I am Claude Code, a Backend agent"
python scripts/credctl.py session start \
  --type Development \
  --agent "Claude Code (Backend)" \
  --summary "Creating documents REST API with CRUD operations"
```

### AI/ML Agent Session
```bash
echo "I am Claude Code, an AI/ML agent"
python scripts/credctl.py session start \
  --type Development \
  --agent "Claude Code (AI/ML)" \
  --summary "Tuning Bedrock prompts for DEA certificate extraction"
```

---

## Benefits

1. **Better Organization**: Sessions tagged by specialization
2. **Clearer Handoffs**: Know which agent type to hand work to
3. **Focused Context**: Load only relevant issues/lessons
4. **Audit Trail**: Track which specialization worked on what
5. **Resource Planning**: See workload distribution across specializations
6. **Knowledge Sharing**: Lessons organized by domain

---

## Next Steps

1. Run converter after major documentation updates:
   ```bash
   python scripts/validation/md_to_csv_converter.py --convert-all
   ```

2. Validate CSV integrity:
   ```bash
   python scripts/validation/validate_csv_integrity.py --check-all
   ```

3. Commit with proper tagging:
   ```bash
   git commit -m "[Session: 20251108-223312] [Orchestration] Update session workflows

   Added agent specialization requirements to start/end checklists
   Fixed CSV migration and converter script

   🤖 Generated with Claude Code
   Co-Authored-By: Claude <noreply@anthropic.com>"
   ```

---

## Questions?

See:
- [SESSION_START_CHECKLIST.md](SESSION_START_CHECKLIST.md) - Updated workflow
- [SESSION_END_CHECKLIST.md](SESSION_END_CHECKLIST.md) - Updated cleanup steps
- [SESSION_TRACKING_SUMMARY.md](SESSION_TRACKING_SUMMARY.md) - Overall system
