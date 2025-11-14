# Week 1 MVP Development Kickoff

**Project**: CredentialMate
**Phase**: Week 1 - Core MVP Features
**Start Date**: 2025-11-04 (Ready to Begin)
**Duration**: 1 week
**Orchestrator**: Claude Code

---

## Status Summary

### ✅ Phase 1-3 Complete (100%)
- ✅ Phase 1A: Conversation Preservation (Claude Code)
- ✅ Phase 1B: Governance System Build (Claude Code)
- ✅ Phase 2: Governance Dashboard UI (Cursor AI)
- ✅ Phase 3: Seed Data & Test Fixtures (ChatGPT Codex)

### 🚀 Week 1 Ready to Start (0%)
**All three agents can now begin coordinated parallel development**

---

## Infrastructure Status

### ✅ Backend Infrastructure (Complete)
Claude Code has prepared the complete backend foundation:

**Created Files**:
- `backend/main.py` - FastAPI application entry point
- `backend/app/core/config.py` - Environment-based configuration
- `backend/app/core/database.py` - PostgreSQL session management
- `backend/app/core/security.py` - JWT authentication utilities
- `backend/DATABASE-SCHEMA.md` - Complete schema documentation
- `backend/requirements.txt` - All Python dependencies
- `docker-compose.yml` - Development environment
- `.env.example` - Environment variables template

**Backend Structure**:
```
backend/
├── main.py                    # FastAPI app entry point
├── Dockerfile                 # Container definition
├── requirements.txt           # Python dependencies
├── DATABASE-SCHEMA.md         # Schema documentation
└── app/
    ├── core/
    │   ├── config.py          # Configuration management
    │   ├── database.py        # DB session management
    │   └── security.py        # JWT & password hashing
    ├── models/                # SQLAlchemy models (Week 1)
    ├── schemas/               # Pydantic schemas (Week 1)
    ├── routers/               # API endpoints (Week 1)
    │   └── governance.py      # ✅ Already exists (Phase 1B)
    └── services/              # Business logic (Week 1)
```

### ✅ Database Schema (Documented)
Per ADR-002 (PostgreSQL only) and ADR-006 (NPI-centric design):

**Week 1 Models**:
1. **User**: Authentication and profile (with NPI)
2. **License**: Medical licenses (multi-state support)
3. **CMEActivity**: CME activity tracking

See [backend/DATABASE-SCHEMA.md](backend/DATABASE-SCHEMA.md) for complete schema details.

### ✅ Development Environment (Ready)
```bash
# Start development environment
docker-compose up -d

# Services:
# - PostgreSQL: localhost:5432
# - Backend API: localhost:8000
# - Frontend: localhost:3000
# - pgAdmin: localhost:5050 (optional, use --profile tools)
```

---

## Week 1 Objectives

### Core Features to Build
1. **User Authentication**: Register, login, JWT tokens
2. **License Management**: Multi-state license tracking
3. **CME Activity Tracking**: Log CME activities
4. **Compliance Dashboard**: Per-state compliance status

### Success Criteria
- [ ] User can register and login
- [ ] User can add licenses for multiple states
- [ ] User can log CME activities
- [ ] Dashboard shows compliance status per state
- [ ] Gap analysis shows hours needed per state
- [ ] All tests passing
- [ ] API contracts documented
- [ ] No security vulnerabilities

---

## Agent Assignments

### 🔵 Claude Code (Backend & Infrastructure)

**Primary Responsibilities**:
- Backend API development (FastAPI)
- Database models (SQLAlchemy)
- Business logic services
- API endpoint implementation
- Database migrations (Alembic)
- Testing (pytest)
- API contract documentation

**Week 1 Deliverables**:

#### 1. User Authentication Module
- [ ] `backend/app/models/user.py` - User model with NPI
- [ ] `backend/app/schemas/user.py` - Pydantic schemas (UserCreate, UserLogin, UserResponse)
- [ ] `backend/app/schemas/auth.py` - Token schemas
- [ ] `backend/app/routers/auth.py` - Auth endpoints (register, login, refresh)
- [ ] `backend/app/services/user_service.py` - User business logic
- [ ] `backend/alembic/versions/001_create_users_table.py` - Migration
- [ ] `backend/tests/test_auth.py` - Auth tests
- [ ] `modules/auth/API-CONTRACT.md` - API documentation

**Auth Endpoints**:
```
POST /api/auth/register        # Register new user
POST /api/auth/login           # Login and get JWT
POST /api/auth/refresh         # Refresh access token
GET  /api/auth/me              # Get current user info
```

#### 2. License Management Module
- [ ] `backend/app/models/license.py` - License model (multi-state)
- [ ] `backend/app/schemas/license.py` - Pydantic schemas
- [ ] `backend/app/routers/licenses.py` - CRUD endpoints
- [ ] `backend/app/services/license_service.py` - License business logic
- [ ] `backend/alembic/versions/002_create_licenses_table.py` - Migration
- [ ] `backend/tests/test_licenses.py` - License tests
- [ ] `modules/licenses/API-CONTRACT.md` - API documentation

**License Endpoints**:
```
POST   /api/licenses           # Create new license
GET    /api/licenses           # List user's licenses
GET    /api/licenses/{id}      # Get license details
PUT    /api/licenses/{id}      # Update license
DELETE /api/licenses/{id}      # Delete license
```

#### 3. CME Activity Module
- [ ] `backend/app/models/cme_activity.py` - CMEActivity model
- [ ] `backend/app/schemas/cme_activity.py` - Pydantic schemas
- [ ] `backend/app/routers/cme_activities.py` - CRUD endpoints
- [ ] `backend/app/services/cme_service.py` - CME business logic
- [ ] `backend/alembic/versions/003_create_cme_activities_table.py` - Migration
- [ ] `backend/tests/test_cme_activities.py` - CME tests
- [ ] `modules/cme_activities/API-CONTRACT.md` - API documentation

**CME Endpoints**:
```
POST   /api/cme-activities     # Log new CME activity
GET    /api/cme-activities     # List user's activities
GET    /api/cme-activities/{id} # Get activity details
PUT    /api/cme-activities/{id} # Update activity
DELETE /api/cme-activities/{id} # Delete activity
```

#### 4. Compliance Dashboard API
- [ ] `backend/app/routers/dashboard.py` - Dashboard endpoints
- [ ] `backend/app/services/compliance_service.py` - Compliance calculations
- [ ] `backend/tests/test_dashboard.py` - Dashboard tests
- [ ] `modules/dashboard/API-CONTRACT.md` - API documentation

**Dashboard Endpoints**:
```
GET /api/dashboard/compliance    # Per-state compliance status
GET /api/dashboard/gap-analysis  # Hours needed per state
GET /api/dashboard/summary       # Overall summary stats
```

**Coordination Points**:
- Share API contracts with Cursor AI as each endpoint is completed
- Provide data structures for frontend integration
- Coordinate on authentication flow (JWT storage, refresh logic)
- Review Cursor AI's API integration requests

---

### 🟢 Cursor AI (Frontend & UI)

**Primary Responsibilities**:
- Frontend development (Next.js, React)
- UI component development (shadcn/ui, Tailwind)
- User experience design
- API integration (consuming Claude Code's endpoints)
- Responsive design
- Browser testing

**Week 1 Deliverables**:

#### 1. Authentication Pages
- [ ] `frontend/app/login/page.tsx` - Login page
- [ ] `frontend/app/register/page.tsx` - Registration page
- [ ] `frontend/components/auth/login-form.tsx` - Login form component
- [ ] `frontend/components/auth/register-form.tsx` - Registration form component
- [ ] `frontend/hooks/use-auth.ts` - Authentication hook (login, logout, refresh)
- [ ] `frontend/lib/auth.ts` - Auth utilities (token storage, validation)
- [ ] `frontend/components/auth/protected-route.tsx` - Protected route wrapper

**Auth Flow**:
1. User registers via `/register`
2. User logs in via `/login`, receives JWT
3. JWT stored in httpOnly cookie (secure)
4. Protected routes check JWT, redirect if expired
5. Refresh token flow implemented

#### 2. Dashboard Layout
- [ ] `frontend/app/dashboard/layout.tsx` - Dashboard layout with navigation
- [ ] `frontend/app/dashboard/page.tsx` - Dashboard home (overview)
- [ ] `frontend/components/dashboard/nav.tsx` - Navigation sidebar
- [ ] `frontend/components/dashboard/header.tsx` - Header with user menu
- [ ] `frontend/components/dashboard/stats-card.tsx` - Stats display component

#### 3. License Management UI
- [ ] `frontend/app/dashboard/licenses/page.tsx` - License list page
- [ ] `frontend/app/dashboard/licenses/new/page.tsx` - Add license page
- [ ] `frontend/app/dashboard/licenses/[id]/page.tsx` - Edit license page
- [ ] `frontend/components/licenses/license-card.tsx` - License display card
- [ ] `frontend/components/licenses/license-form.tsx` - License form component
- [ ] `frontend/hooks/use-licenses.ts` - License data hooks (TanStack Query)

**License UI Features**:
- List view with filtering by state/status
- Add license form with state selection
- Edit license form
- Delete confirmation dialog
- Expiration warnings (visual indicators)

#### 4. CME Activity UI
- [ ] `frontend/app/dashboard/cme/page.tsx` - CME activity list
- [ ] `frontend/app/dashboard/cme/new/page.tsx` - Add CME activity
- [ ] `frontend/app/dashboard/cme/[id]/page.tsx` - Edit CME activity
- [ ] `frontend/components/cme/activity-card.tsx` - Activity display card
- [ ] `frontend/components/cme/activity-form.tsx` - Activity form component
- [ ] `frontend/hooks/use-cme-activities.ts` - CME data hooks (TanStack Query)

**CME UI Features**:
- List view with filtering by category/state
- Add activity form with category selection
- Edit activity form
- Delete confirmation dialog
- Credit totals by category

#### 5. Compliance Dashboard UI
- [ ] `frontend/app/dashboard/compliance/page.tsx` - Compliance overview
- [ ] `frontend/components/compliance/state-status-card.tsx` - Per-state status
- [ ] `frontend/components/compliance/gap-analysis.tsx` - Gap analysis display
- [ ] `frontend/components/compliance/progress-bar.tsx` - Progress indicator
- [ ] `frontend/hooks/use-compliance.ts` - Compliance data hooks

**Compliance UI Features**:
- Per-state compliance status (compliant/at-risk/expired)
- Gap analysis showing hours needed
- Color-coded status indicators
- Progress bars for each requirement category

**Coordination Points**:
- Read API-CONTRACT.md files from Claude Code's modules
- Request API changes via GitHub issues or comments
- Test frontend with mock data first, then integrate with backend
- Coordinate on data structures and validation rules
- **NEVER start backend servers** - ask Claude Code or human

**Important Reminders** (from .cursorrules):
- ❌ **NEVER start backend servers** (uvicorn, fastapi, etc.) without human approval
- ✅ **When testing, assume backend is running** at http://localhost:8000
- ✅ **Test frontend-only** (your domain)
- ❓ **If backend needed**: Ask Claude Code or human first

---

### 🟣 ChatGPT Codex (Scripts & Support)

**Primary Responsibilities**:
- Supporting scripts and utilities
- Test data generation (already complete in Phase 3)
- Data migration scripts (if needed)
- Automation scripts
- Documentation support

**Week 1 Deliverables** (As Needed):

#### Available Support
- [ ] Load seed data into database (if requested)
- [ ] Generate additional test fixtures (if requested)
- [ ] Create data migration scripts (if needed)
- [ ] Automate repetitive tasks (if requested)
- [ ] Update documentation (if requested)

**Phase 3 Deliverables** (Already Complete ✅):
- ✅ `seed_data/state_requirements/all_states.json` - 50-state CME requirements
- ✅ `scripts/test_fixtures/generate_users.py` - Generate fake users
- ✅ `scripts/test_fixtures/generate_licenses.py` - Generate fake licenses
- ✅ `scripts/test_fixtures/generate_activities.py` - Generate fake activities
- ✅ Generated test data: 100 users, 200 licenses, 500 activities

**Coordination Points**:
- Respond to script requests from Claude Code or Cursor AI
- Assist with data-related tasks
- Support testing efforts with additional test data
- Document any new scripts or utilities created

---

## Development Workflow

### Daily Workflow

#### 1. Morning Standup (Async via CHANGES_LOG.md)
- Review CHANGES_LOG.md for updates from other agents
- Update PROJECT-TRACKER.md with your progress
- Check for blocking issues in ISSUES_LOG.md

#### 2. Development
- Work on assigned deliverables
- Test your changes locally
- Document as you go

#### 3. Evening Update
- Update CHANGES_LOG.md with your changes
- Run SYNC-CHECK.py before creating PR
- Create PR if deliverable complete
- Update PROJECT-TRACKER.md checkboxes

### Code Quality Standards

#### Backend (Claude Code)
- Type hints on all functions
- Docstrings for all public functions
- Unit tests for all services
- Integration tests for all endpoints
- Pytest coverage >80%

#### Frontend (Cursor AI)
- TypeScript strict mode
- Component tests (React Testing Library)
- Accessible (WCAG 2.1 AA)
- Responsive design (mobile-first)
- Error handling for all API calls

### Testing Requirements

#### Backend Tests
```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=app --cov-report=html

# Run specific test file
pytest tests/test_auth.py
```

#### Frontend Tests
```bash
# Run all tests
npm test

# Run with coverage
npm test -- --coverage

# Run specific test file
npm test -- auth.test.tsx
```

### API Contract Validation

After each endpoint is complete:
1. Claude Code documents in `API-CONTRACT.md`
2. Cursor AI reads contract and implements frontend
3. Both agents test integration
4. Run `SYNC-CHECK.py` to validate

---

## Communication Protocol

### When to Ask Claude Code (Orchestrator)
- Architecture questions
- Database schema changes
- API contract changes
- Deployment questions
- Security concerns
- HIPAA compliance questions

### When to Ask User
- Design decisions (UI/UX)
- Business logic clarifications
- Feature priority changes
- Production deployment approval
- Security exceptions

### When to Collaborate
- API integration issues (Claude Code + Cursor AI)
- Data structure design (all agents)
- Testing strategies (all agents)
- Documentation improvements (all agents)

---

## Getting Started

### For Claude Code
```bash
# 1. Start development environment
docker-compose up -d postgres

# 2. Create .env file
cp .env.example .env

# 3. Install dependencies
cd backend
pip install -r requirements.txt

# 4. Initialize database
alembic init alembic
alembic revision --autogenerate -m "Create initial tables"
alembic upgrade head

# 5. Start backend
python main.py

# Backend running at http://localhost:8000
# API docs at http://localhost:8000/api/docs
```

### For Cursor AI
```bash
# 1. Ensure backend is running
# (Ask Claude Code if not running)

# 2. Install dependencies
cd frontend
npm install

# 3. Create .env.local
echo "NEXT_PUBLIC_API_URL=http://localhost:8000" > .env.local

# 4. Start frontend
npm run dev

# Frontend running at http://localhost:3000
```

### For ChatGPT Codex
```bash
# Phase 3 complete - standing by for Week 1 support requests
# Available for:
# - Script creation
# - Data generation
# - Automation tasks
# - Documentation updates
```

---

## Success Metrics

### Week 1 Goals
- [ ] All 4 backend modules complete (auth, licenses, cme, dashboard)
- [ ] All 5 frontend pages complete (login, register, licenses, cme, compliance)
- [ ] Integration tests passing
- [ ] API contracts documented
- [ ] SYNC-CHECK.py passes
- [ ] Zero P0/P1 security vulnerabilities
- [ ] Documentation updated

### Demo-Ready Features
By end of Week 1, users should be able to:
1. ✅ Register and login
2. ✅ Add licenses for multiple states
3. ✅ Log CME activities
4. ✅ View compliance status per state
5. ✅ See gap analysis (hours needed)

---

## Important Reminders

### For All Agents
- ✅ Update CHANGES_LOG.md before committing
- ✅ Run SYNC-CHECK.py before creating PR
- ✅ Document in ISSUES_LOG.md if blocked
- ✅ Update PROJECT-TRACKER.md checkboxes
- ✅ Follow safety rules from `.ai/agents/code-safety-rules.md`
- ✅ Check ownership in `.orchestration/AGENT-OWNERSHIP.yaml`

### Per ADR-002 (PostgreSQL Only)
- ❌ NO SQLite fallback
- ✅ PostgreSQL required for all environments
- ✅ Use docker-compose for local dev

### Per ADR-006 (NPI-Centric Design)
- ✅ NPI as primary identifier for physicians
- ✅ User model includes NPI field
- ✅ Foreign keys reference user_id (not NPI directly)

### HIPAA Compliance
- ❌ NO PHI in logs
- ✅ Encrypt all PHI fields
- ✅ Audit all PHI access
- ✅ Use HTTPS in production

---

## Questions?

**For Architecture/Backend**: Ask Claude Code (orchestrator)
**For Frontend/UI**: Ask Cursor AI
**For Scripts/Data**: Ask ChatGPT Codex
**For Business/Design**: Ask User

---

**Ready to Begin Week 1 MVP Development!** 🚀

**Orchestrator**: Claude Code
**Last Updated**: 2025-11-04 23:30 CST
**Related**: PROJECT-TRACKER.md, CHANGES_LOG.md, DATABASE-SCHEMA.md
