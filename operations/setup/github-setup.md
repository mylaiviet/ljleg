# GitHub Issues & Projects Setup Guide

**Project**: CredentialMate
**Purpose**: Set up GitHub repository with Issues and Projects for tracking
**Last Updated**: 2025-11-04

---

## Step 1: Create GitHub Repository

```bash
# Option A: Create via GitHub CLI (if installed)
gh repo create CredentialMate --private --description "HIPAA-Compliant Physician Credentialing & CME Tracking Platform"

# Option B: Create via GitHub Web UI
# 1. Go to https://github.com/new
# 2. Repository name: CredentialMate
# 3. Description: HIPAA-Compliant Physician Credentialing & CME Tracking Platform
# 4. Visibility: Private (contains business logic)
# 5. Don't initialize (we already have files)
# 6. Click "Create repository"
```

---

## Step 2: Push Existing Code to GitHub

```bash
# Add GitHub remote (replace YOUR_USERNAME with your GitHub username)
git remote add origin https://github.com/YOUR_USERNAME/CredentialMate.git

# Push to GitHub
git branch -M main
git push -u origin main
```

---

## Step 3: Set Up Repository Labels

Navigate to **Settings → Labels** and create these labels:

### Phase Labels
```
phase-1          #0e8a16  Governance Infrastructure
phase-2          #1d76db  Governance Dashboard UI
phase-3          #fbca04  Seed Data & Test Fixtures
week-1           #d93f0b  Core MVP Features
week-2           #c5def5  Enhanced Dashboard
week-3           #bfdadc  AI Document Upload
week-4           #e99695  Production Deployment
```

### Agent Labels
```
agent:claude-code    #5319e7  Backend, Infrastructure, Security
agent:cursor-ai      #0075ca  Frontend, UI, UX
agent:codex          #d876e3  Scripts, Seed Data, Utilities
```

### Priority Labels
```
priority:critical    #b60205  Must have for MVP
priority:high        #d93f0b  Should have for MVP
priority:medium      #fbca04  Nice to have
priority:low         #0e8a16  Can defer
```

### Type Labels
```
type:feature         #a2eeef  New functionality
type:bug             #d73a4a  Bug fixes
type:refactor        #1d76db  Code improvements
type:docs            #0075ca  Documentation
type:test            #c5def5  Testing
type:infra           #5319e7  Infrastructure
type:security        #b60205  Security-related
```

### Status Labels
```
status:blocked       #d73a4a  Blocked by dependency
status:in-review     #fbca04  PR created, awaiting review
status:needs-approval #e99695 Needs user approval
```

---

## Step 4: Create GitHub Issues

### Phase 1 Issues (All Complete - Close These)

**Issue #1: Phase 1A - Conversation Preservation**
```markdown
**Phase**: Phase 1A
**Owner**: Claude Code
**Labels**: phase-1, agent:claude-code, type:docs, priority:critical
**Status**: ✅ Closed

Create comprehensive planning documentation to preserve conversation context.

**Deliverables**:
- [x] 10 planning documents created (60,000+ words)
- [x] All architectural decisions documented
- [x] Lessons learned extracted from old project
- [x] Zero context loss achieved

**Related**: docs/planning/
```

**Issue #2: Phase 1B - Governance System Build**
```markdown
**Phase**: Phase 1B
**Owner**: Claude Code
**Labels**: phase-1, agent:claude-code, type:feature, priority:critical
**Status**: ✅ Closed

Build governance infrastructure for multi-agent AI development.

**Deliverables**:
- [x] Orchestration system (.orchestration/)
- [x] AI agent configurations (.ai/agents/)
- [x] Governance documentation (docs/governance/)
- [x] Documentation standards (ISSUES_LOG, CHANGES_LOG, KNOWLEDGE_BASE)
- [x] Backend governance API (backend/app/routers/governance.py)
- [x] Project configuration (.cursorrules, CLAUDE.md, README.md)
- [x] Git repository initialized

**Related**: .orchestration/, .ai/, docs/governance/
```

**Issue #3: Phase 2 - Governance Dashboard UI**
```markdown
**Phase**: Phase 2
**Owner**: Cursor AI
**Labels**: phase-2, agent:cursor-ai, type:feature, priority:critical
**Status**: ✅ Closed

Build governance dashboard UI with 6 tabs for real-time visibility.

**Deliverables**:
- [x] Next.js 15 project setup
- [x] Main dashboard page at /dashboard/governance
- [x] 6 dashboard components (Changes, Risks, Security, Ownership, Versions, Sync)
- [x] API integration with backend
- [x] Markdown rendering
- [x] Responsive design
- [x] Accessible (WCAG 2.1 AA)

**Related**: frontend/app/dashboard/governance/
**Integrates with**: backend/app/routers/governance.py (Issue #2)
```

### Phase 3 Issue (In Progress)

**Issue #4: Phase 3 - Seed Data & Test Fixtures**
```markdown
**Phase**: Phase 3
**Owner**: ChatGPT Codex
**Labels**: phase-3, agent:codex, type:feature, priority:critical
**Status**: 🔄 In Progress

Generate seed data and test fixtures for development and testing.

**Deliverables**:
- [ ] State CME requirements for all 50 states (seed_data/state_requirements/all_states.json)
- [ ] Test fixture script: generate_users.py
- [ ] Test fixture script: generate_licenses.py
- [ ] Test fixture script: generate_activities.py
- [ ] Documentation: seed_data/README.md
- [ ] Documentation: scripts/test_fixtures/README.md

**Acceptance Criteria**:
- [ ] All 50 states documented with varied requirements
- [ ] Scripts generate valid data (no errors)
- [ ] No real PHI in generated data
- [ ] All data marked "FAKE - FOR TESTING ONLY"
- [ ] Scripts are idempotent
- [ ] README files complete

**Related**: seed_data/, scripts/test_fixtures/
```

### Week 1 Issues (Create These Now)

**Issue #5: Week 1 - User Authentication Module (Backend)**
```markdown
**Phase**: Week 1
**Owner**: Claude Code
**Labels**: week-1, agent:claude-code, type:feature, priority:critical
**Milestone**: MVP Week 1

Build JWT-based authentication system.

**Deliverables**:
- [ ] User model with NPI field
- [ ] Pydantic schemas for auth
- [ ] Auth endpoints (login, register, refresh token)
- [ ] JWT creation and validation
- [ ] Password hashing (bcrypt)
- [ ] Alembic migration for users table
- [ ] Unit tests
- [ ] Integration tests
- [ ] API-CONTRACT.md documentation

**Acceptance Criteria**:
- [ ] Users can register with email/password
- [ ] Users can login and receive JWT
- [ ] JWT validation works
- [ ] Passwords are hashed
- [ ] Tests pass
- [ ] HIPAA compliant (audit logging)

**Related**: backend/app/models/user.py, backend/app/routers/auth.py
**Dependencies**: None
```

**Issue #6: Week 1 - User Authentication UI (Frontend)**
```markdown
**Phase**: Week 1
**Owner**: Cursor AI
**Labels**: week-1, agent:cursor-ai, type:feature, priority:critical
**Milestone**: MVP Week 1

Build login and registration pages.

**Deliverables**:
- [ ] Login page (/login)
- [ ] Registration page (/register)
- [ ] Login form component
- [ ] Registration form component
- [ ] Auth hooks (useAuth)
- [ ] Token storage utilities
- [ ] Protected route wrapper
- [ ] Form validation (Zod)

**Acceptance Criteria**:
- [ ] Users can register via form
- [ ] Users can login via form
- [ ] JWT stored securely
- [ ] Protected routes work
- [ ] Error handling works
- [ ] Responsive design
- [ ] Accessible (WCAG 2.1 AA)

**Related**: frontend/app/login/, frontend/app/register/
**Dependencies**: Issue #5 (Backend auth must be complete)
```

**Issue #7: Week 1 - License Management Module (Backend)**
```markdown
**Phase**: Week 1
**Owner**: Claude Code
**Labels**: week-1, agent:claude-code, type:feature, priority:critical
**Milestone**: MVP Week 1

Build license management CRUD endpoints.

**Deliverables**:
- [ ] License model (multi-state support)
- [ ] Pydantic schemas
- [ ] CRUD endpoints
- [ ] Business logic service
- [ ] Alembic migration
- [ ] Unit tests
- [ ] Integration tests
- [ ] API-CONTRACT.md documentation

**Acceptance Criteria**:
- [ ] Users can create licenses
- [ ] Users can list their licenses
- [ ] Users can update licenses
- [ ] Users can delete licenses
- [ ] Multi-state support works
- [ ] Tests pass
- [ ] Authorization enforced (users can only access their own licenses)

**Related**: backend/app/models/license.py, backend/app/routers/licenses.py
**Dependencies**: Issue #5 (Auth required)
```

**Issue #8: Week 1 - License Management UI (Frontend)**
```markdown
**Phase**: Week 1
**Owner**: Cursor AI
**Labels**: week-1, agent:cursor-ai, type:feature, priority:critical
**Milestone**: MVP Week 1

Build license management UI.

**Deliverables**:
- [ ] License list page
- [ ] Add license page
- [ ] Edit license page
- [ ] License card component
- [ ] License form component
- [ ] License data hooks (TanStack Query)

**Acceptance Criteria**:
- [ ] Users can view all their licenses
- [ ] Users can add new licenses
- [ ] Users can edit licenses
- [ ] Users can delete licenses
- [ ] Form validation works
- [ ] Responsive design
- [ ] Accessible

**Related**: frontend/app/dashboard/licenses/
**Dependencies**: Issue #6 (Auth UI), Issue #7 (Backend API)
```

**Issue #9: Week 1 - CME Activity Module (Backend)**
```markdown
**Phase**: Week 1
**Owner**: Claude Code
**Labels**: week-1, agent:claude-code, type:feature, priority:critical
**Milestone**: MVP Week 1

Build CME activity tracking CRUD endpoints.

**Deliverables**:
- [ ] CMEActivity model
- [ ] Pydantic schemas
- [ ] CRUD endpoints
- [ ] Business logic service
- [ ] Alembic migration
- [ ] Unit tests
- [ ] Integration tests
- [ ] API-CONTRACT.md documentation

**Acceptance Criteria**:
- [ ] Users can log CME activities
- [ ] Users can list their activities
- [ ] Users can update activities
- [ ] Users can delete activities
- [ ] Categories supported
- [ ] Tests pass
- [ ] Authorization enforced

**Related**: backend/app/models/cme_activity.py, backend/app/routers/cme_activities.py
**Dependencies**: Issue #5 (Auth required)
```

**Issue #10: Week 1 - CME Activity UI (Frontend)**
```markdown
**Phase**: Week 1
**Owner**: Cursor AI
**Labels**: week-1, agent:cursor-ai, type:feature, priority:critical
**Milestone**: MVP Week 1

Build CME activity tracking UI.

**Deliverables**:
- [ ] CME activity list page
- [ ] Add CME activity page
- [ ] Edit CME activity page
- [ ] Activity card component
- [ ] Activity form component
- [ ] CME data hooks

**Acceptance Criteria**:
- [ ] Users can view all their activities
- [ ] Users can log new activities
- [ ] Users can edit activities
- [ ] Users can delete activities
- [ ] Form validation works
- [ ] Responsive design
- [ ] Accessible

**Related**: frontend/app/dashboard/cme/
**Dependencies**: Issue #6 (Auth UI), Issue #9 (Backend API)
```

**Issue #11: Week 1 - Compliance Dashboard (Backend)**
```markdown
**Phase**: Week 1
**Owner**: Claude Code
**Labels**: week-1, agent:claude-code, type:feature, priority:critical
**Milestone**: MVP Week 1

Build compliance dashboard API.

**Deliverables**:
- [ ] Dashboard router
- [ ] Compliance calculation service
- [ ] GET /api/dashboard/compliance endpoint
- [ ] GET /api/dashboard/gap-analysis endpoint
- [ ] Unit tests
- [ ] Integration tests
- [ ] API-CONTRACT.md documentation

**Acceptance Criteria**:
- [ ] Compliance status calculated per state
- [ ] Gap analysis shows hours needed
- [ ] Calculations are accurate
- [ ] Tests pass
- [ ] Performance optimized

**Related**: backend/app/routers/dashboard.py, backend/app/services/compliance_service.py
**Dependencies**: Issue #7 (Licenses), Issue #9 (CME activities), Issue #4 (State requirements data)
```

**Issue #12: Week 1 - Compliance Dashboard UI (Frontend)**
```markdown
**Phase**: Week 1
**Owner**: Cursor AI
**Labels**: week-1, agent:cursor-ai, type:feature, priority:critical
**Milestone**: MVP Week 1

Build compliance dashboard UI.

**Deliverables**:
- [ ] Compliance overview page
- [ ] State status card component
- [ ] Gap analysis component
- [ ] Compliance data hooks

**Acceptance Criteria**:
- [ ] Dashboard shows per-state compliance
- [ ] Gap analysis displays hours needed
- [ ] Color-coded status (compliant/at-risk/expired)
- [ ] Responsive design
- [ ] Accessible

**Related**: frontend/app/dashboard/compliance/
**Dependencies**: Issue #6 (Auth UI), Issue #11 (Backend API)
```

---

## Step 5: Create GitHub Project Board

1. Go to **Projects → New Project**
2. Name: "CredentialMate MVP Development"
3. Template: Board
4. Create columns:
   - **Backlog** (Not started)
   - **In Progress** (Currently working)
   - **In Review** (PR created)
   - **Done** (Completed)

5. Add all issues to the board
6. Move completed issues to "Done"
7. Move Issue #4 to "In Progress"
8. Keep Week 1 issues in "Backlog"

---

## Step 6: Create Milestones

Navigate to **Issues → Milestones → New Milestone**

### Milestone 1: Phase 1-3 (Governance & Seed Data)
- **Due Date**: 2025-11-04 (Complete)
- **Description**: Governance infrastructure, dashboard UI, and seed data
- **Issues**: #1, #2, #3, #4

### Milestone 2: MVP Week 1 (Core Features)
- **Due Date**: 2025-11-11
- **Description**: User auth, license tracking, CME logging, compliance dashboard
- **Issues**: #5, #6, #7, #8, #9, #10, #11, #12

### Milestone 3: MVP Week 2 (Enhanced Dashboard)
- **Due Date**: 2025-11-18
- **Description**: Calendar view, expiration tracking, delegation system
- **Issues**: (To be created)

### Milestone 4: MVP Week 3 (AI Document Upload)
- **Due Date**: 2025-11-25
- **Description**: PDF upload, AWS Bedrock integration, AI extraction
- **Issues**: (To be created)

### Milestone 5: MVP Week 4 (Production Deployment)
- **Due Date**: 2025-12-02
- **Description**: Testing, security audit, AWS deployment
- **Issues**: (To be created)

---

## Step 7: Set Up Branch Protection

Navigate to **Settings → Branches → Add branch protection rule**

**Branch name pattern**: `main`

**Rules to enable**:
- [x] Require a pull request before merging
- [x] Require approvals: 1 (you approve AI agent work)
- [x] Require status checks to pass before merging
  - [x] SYNC-CHECK.py validation (when CI/CD set up)
- [x] Require conversation resolution before merging
- [x] Include administrators

---

## Step 8: Set Up GitHub Actions (Optional - CI/CD)

Create `.github/workflows/sync-check.yml`:

```yaml
name: Governance Sync Check

on:
  pull_request:
    branches: [main]
  push:
    branches: [main]

jobs:
  sync-check:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3

      - name: Set up Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.11'

      - name: Install dependencies
        run: pip install pyyaml

      - name: Run SYNC-CHECK.py
        run: python .orchestration/SYNC-CHECK.py
```

---

## Commands Cheat Sheet

```bash
# Create issue via CLI
gh issue create --title "Title" --body "Description" --label "phase-1,agent:claude-code"

# Create PR via CLI
gh pr create --title "Title" --body "Description" --base main --head feature-branch

# List issues
gh issue list

# View issue
gh issue view 5

# Close issue
gh issue close 5

# Link PR to issue
gh pr create --title "Fix #5: Description"  # PR will auto-close issue when merged

# View project board
gh project list
```

---

## Integration with Markdown Checklists

**PROJECT-TRACKER.md** (master source of truth)
- Maintained by all agents
- Updated weekly
- Comprehensive view of all work

**GitHub Issues** (task management)
- One issue per deliverable
- Links to PROJECT-TRACKER.md sections
- Enables PR linking and automation

**Both work together**:
1. Check PROJECT-TRACKER.md for overall progress
2. Create GitHub Issues for specific tasks
3. Link PRs to Issues
4. Update PROJECT-TRACKER.md when Issues close

---

## Next Steps

1. **Create GitHub repository** (if not already created)
2. **Push existing code** to GitHub
3. **Set up labels** as specified above
4. **Create Issues #1-#12** (copy templates above)
5. **Create Project board** and add all issues
6. **Create Milestones** for each week
7. **Set up branch protection** on main
8. **Optional**: Set up GitHub Actions for CI/CD

---

**Maintained By**: Claude Code
**Last Updated**: 2025-11-04
**Related**: PROJECT-TRACKER.md, .orchestration/SYNC-CHECK.py
