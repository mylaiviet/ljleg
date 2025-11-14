# CredentialMate

**HIPAA-Compliant Physician Credentialing & CME Tracking Platform**

[![License](https://img.shields.io/badge/license-Proprietary-red.svg)]()
[![Status](https://img.shields.io/badge/status-Phase%201B-blue.svg)]()
[![HIPAA](https://img.shields.io/badge/HIPAA-Compliant-green.svg)]()

---

## Overview

CredentialMate is a comprehensive HIPAA-compliant platform for managing physician credentialing, medical licenses, and CME (Continuing Medical Education) tracking across all 50 states.

**Current Status**: Phase 1B - Governance Infrastructure Build

**Tech Stack**:
- **Backend**: FastAPI, SQLAlchemy, PostgreSQL, AWS Bedrock
- **Frontend**: Next.js 15, React 19, TypeScript, Tailwind CSS, shadcn/ui
- **Infrastructure**: AWS (EC2, RDS, S3, Bedrock), Terraform, Docker
- **Development**: Multi-agent AI orchestration (Claude Code, Cursor AI, ChatGPT Codex)

---

## Quick Start

### Prerequisites
- Docker Desktop (recommended) OR
- Python 3.11+, Node.js 18+, PostgreSQL 15+
- AWS Account (with BAA for production)

### Quick Start with Docker (Recommended)

**The fastest way to run CredentialMate:**

```bash
# Clone repository
git clone <repository-url>
cd credentialmate

# Start all services
docker-compose up -d

# Wait 30 seconds for services to initialize

# Verify system is ready
bash scripts/verify-integration.sh
```

**Access the application:**
- **Frontend:** http://localhost:3000
- **Backend API:** http://localhost:8001/docs (Swagger UI)
- **Database:** localhost:5435

**Default credentials:**
- Email: `admin@example.com`
- Password: `admin123`

**System validation:**
```bash
# Validate configuration
bash scripts/validate-config.sh

# Validate database schema
bash scripts/validate-database.sh

# Verify integration
bash scripts/verify-integration.sh
```

**Stop services:**
```bash
docker-compose down
```

**View logs:**
```bash
# All services
docker-compose logs -f

# Specific service
docker logs -f credentialmate-backend
```

### Manual Installation (Alternative)

If not using Docker:

```bash
# Clone repository
git clone <repository-url>
cd CredentialMate

# Backend setup
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt

# Optional: Install Tesseract OCR for enhanced document classification
# Windows (via Chocolatey):
# choco install tesseract -y
# Then install Python wrapper:
# pip install pytesseract

# Frontend setup
cd ../frontend
npm install

# Environment setup
cp .env.example .env
# Edit .env with your configuration
```

**Note on Tesseract OCR**: Tesseract OCR is optional but recommended for optimal document classification performance. It enables pattern matching optimization for driver licenses, DEA certificates, and instruction documents. The system gracefully degrades if Tesseract is not installed, using ML classification only. See [backend/tests/TWO_STAGE_CLASSIFICATION_SUMMARY.md](backend/tests/TWO_STAGE_CLASSIFICATION_SUMMARY.md) for details.

### Running Locally (Without Docker)

**Option 1: Automated Restart (Recommended)**

```bash
# From project root
.\scripts\restart-dev-servers.bat
```

This script will:
- Kill any existing server processes
- Clear Python cache
- Start backend on port 8000
- Start frontend on port 3000
- Open two terminal windows showing server logs

**Option 2: Manual Start**

```bash
# Terminal 1: Backend
cd backend
.venv\Scripts\activate  # On Windows
uvicorn main:app --reload --host 0.0.0.0 --port 8000

# Terminal 2: Frontend
cd frontend
npm run dev
```

**Important Notes**:
- **Ports are IMMUTABLE**: Backend=8000, Frontend=3000 (hardcoded in CORS, API calls, env vars)
- **Wait for frontend**: Next.js takes 30-60 seconds to compile. Look for `✓ Ready` message
- **Navigate to `/login`**: Don't use root `/` (shows blank redirect page)
- **Troubleshooting**: See [docs/DEV_SERVER_RESTART_GUIDE.md](docs/DEV_SERVER_RESTART_GUIDE.md)

Visit: http://localhost:3000/login

---

## Governance Dashboard

CredentialMate includes an interactive governance dashboard that visualizes all project orchestration data.

### Generating the Dashboard

```bash
# From project root
npm run dashboard
```

**Output:** `dashboard.html` (open in any browser)

### Dashboard Features

- **Overview Metrics**: Active sessions, total tasks, issues, completion rates
- **Sessions Panel**: View all sessions with detailed drill-down modals
- **DASH Tasks Progress**: Real-time tracking of 46 Dashboard Enhancement Initiative tasks
- **Issues Tracking**: All issues with severity indicators and status tracking
- **Search**: Real-time fuzzy search across all data
- **VSCode Integration**: Click 📝 buttons to open CSV files at specific lines in your IDE
- **CSV Viewer**: Click 👁 buttons to view CSV data inline
- **Auto-Regeneration**: Dashboard updates automatically after CSV commits (60-second debounce)

### Quick Dashboard Guide

1. **Generate**: `npm run dashboard`
2. **Open**: Double-click `dashboard.html` or run `start dashboard.html` (Windows) / `open dashboard.html` (macOS)
3. **Search**: Use search box to filter sessions, tasks, or issues
4. **Drill-Down**: Click any session to see detailed information
5. **VSCode Links**: Click 📝 to open CSV files in your editor
6. **Refresh**: After CSV changes, regenerate dashboard to see updates

### Documentation

- [DASHBOARD_USER_GUIDE.md](DASHBOARD_USER_GUIDE.md) - Complete dashboard user guide (520 lines)
- [GOVERNANCE_QUICKSTART.md](GOVERNANCE_QUICKSTART.md) - Quick start guide with dashboard section

---

## Project Structure

```
CredentialMate/
├── .ai/                          # AI agent configurations
│   └── agents/                   # Agent-specific configs
│       ├── claude-code-config.md
│       ├── cursor-ai-config.md
│       ├── codex-config.md
│       ├── code-safety-rules.md
│       └── agent-handoff-rules.md
│
├── .orchestration/               # Governance system
│   ├── AGENT-OWNERSHIP.yaml     # File ownership rules
│   ├── CONTRACT-VERSIONS.yaml   # API contract versions
│   └── SYNC-CHECK.py            # Sync validation script
│
├── backend/                      # FastAPI backend
│   └── app/
│       ├── core/                # Security, config, database
│       ├── models/              # SQLAlchemy models
│       ├── schemas/             # Pydantic schemas
│       ├── routers/             # API endpoints
│       └── services/            # Business logic
│
├── frontend/                     # Next.js frontend
│   └── src/
│       ├── app/                 # Next.js pages
│       ├── components/          # React components
│       ├── contexts/            # State management
│       └── hooks/               # Custom hooks
│
├── infrastructure/               # Terraform, Docker
│   ├── terraform/
│   └── docker/
│
├── docs/                         # Documentation
│   ├── planning/                # Planning documents (10 files, 60,000+ words)
│   ├── governance/              # Governance dashboard data
│   ├── runbooks/                # Operational runbooks
│   │   └── PRODUCTION_DEPLOYMENT.md  # Production deployment guide
│   ├── checklists/              # Process checklists
│   │   └── DOCKER_REBUILD_CHECKLIST.md  # Docker build validation
│   └── ui/                      # UI documentation
│
├── modules/                      # Feature modules
│   ├── auth/                    # Authentication
│   ├── cme_activities/          # CME tracking
│   ├── licenses/                # License management
│   ├── dashboard/               # Compliance dashboard
│   └── ai_upload/               # AI document parsing
│
├── scripts/                      # Utility scripts
│   ├── validate-docker-build.sh      # Pre-build validation
│   ├── validate-env-files.py         # Environment file validation
│   ├── build-production-images.sh    # Build script with validation
│   ├── verify-docker-image.sh        # Post-build verification
│   ├── seed_data/
│   └── maintenance/
│
├── seed_data/                    # Seed data
│   ├── state_requirements/      # CME requirements (50 states)
│   └── sample_documents/        # Sample PDFs
│
├── tests/                        # Tests
│   ├── integration/
│   └── fixtures/
│
├── CHANGES_LOG.md               # All code changes (living log)
├── ISSUES_LOG.md                # All issues encountered (living log)
├── KNOWLEDGE_BASE.md            # Patterns & best practices
├── DOCUMENTATION-STANDARDS.md   # Documentation requirements
├── CLAUDE.md                    # Claude Code configuration
├── .cursorrules                 # Cursor AI configuration
└── README.md                    # This file
```

---

## Features

### MVP (4 Weeks)

**Week 1-2: Core Dashboard**
- ✅ User registration & login (JWT auth)
- ✅ Provider profile management
- ✅ Medical license CRUD (multi-state)
- ✅ Basic CME activity logging
- ✅ Compliance dashboard

**Week 3: Enhanced Features**
- ✅ AI-powered document upload (AWS Bedrock)
- ✅ State CME requirements database (50 states)
- ✅ Calendar view with expirations
- ✅ Delegation system (admins manage providers)

**Week 4: Production**
- ✅ Testing (unit, integration, E2E)
- ✅ Security audit
- ✅ HIPAA compliance verification
- ✅ AWS deployment
- ✅ 10+ beta users onboarded

### Post-MVP
- Advanced analytics & risk scoring
- Email campaigns & notifications
- Organization/practice management
- SSO (SAML, OAuth)
- API access for integrations
- Full credentialing platform (malpractice, privileging, etc.)

---

## Architecture Decisions

See [docs/planning/02-ARCHITECTURE-DECISIONS.md](docs/planning/02-ARCHITECTURE-DECISIONS.md) for complete ADRs.

**Key Decisions**:
1. **ADR-001**: Fresh Start Philosophy (new repo, no code copied)
2. **ADR-002**: PostgreSQL Only (no SQLite fallback)
3. **ADR-003**: Multi-Agent Orchestration System
4. **ADR-004**: AWS Bedrock for AI (HIPAA Compliance)
5. **ADR-006**: NPI-Centric Database Design
6. **ADR-010**: Governance Infrastructure First

---

## Multi-Agent Development

CredentialMate is built using coordinated AI agents:

### Claude Code (Lead Developer & Architect)
- **Owns**: Backend, infrastructure, database, security
- **Tech**: Python, FastAPI, SQLAlchemy, PostgreSQL, Terraform, AWS

### Cursor AI (Frontend Developer & UI Specialist)
- **Owns**: Frontend, UI components, user experience
- **Tech**: TypeScript, Next.js, React, Tailwind CSS, shadcn/ui

### ChatGPT Codex (Utility Builder & Script Generator)
- **Owns**: Scripts, seed data, test fixtures
- **Tech**: Python, Bash, JavaScript

**Coordination**:
- Ownership defined in `.orchestration/AGENT-OWNERSHIP.yaml`
- API contracts in `modules/*/API-CONTRACT.md`
- Sync validation via `SYNC-CHECK.py`
- Safety rules in `.ai/agents/code-safety-rules.md`

---

## Documentation

### Planning Documentation (60,000+ words)
See [docs/planning/README.md](docs/planning/README.md) for navigation.

**Essential Reading**:
1. [01-LESSONS-LEARNED.md](docs/planning/01-LESSONS-LEARNED.md) - Avoid past mistakes (18,000 words)
2. [02-ARCHITECTURE-DECISIONS.md](docs/planning/02-ARCHITECTURE-DECISIONS.md) - 12 ADRs
3. [03-HIPAA-COMPLIANCE-STRATEGY.md](docs/planning/03-HIPAA-COMPLIANCE-STRATEGY.md) - HIPAA requirements
4. [04-AI-ORCHESTRATION-DESIGN.md](docs/planning/04-AI-ORCHESTRATION-DESIGN.md) - Multi-agent coordination
5. [08-PHASE-PLAN.md](docs/planning/08-PHASE-PLAN.md) - Implementation roadmap

### Living Documentation
- **CHANGES_LOG.md**: Every code change made by AI agents
- **ISSUES_LOG.md**: Every issue encountered and solved
- **KNOWLEDGE_BASE.md**: Patterns, best practices, critical info
- **DOCUMENTATION-STANDARDS.md**: Documentation requirements

---

## HIPAA Compliance

CredentialMate is designed to be HIPAA-compliant from day one:

**Technical Safeguards**:
- ✅ Encryption at rest (AES-256) - AWS RDS, S3
- ✅ Encryption in transit (TLS 1.2+) - All connections
- ✅ Access controls (RBAC) - Principle of least privilege
- ✅ Audit logging (10-year retention) - All PHI access
- ✅ AWS Bedrock (HIPAA-compliant AI with BAA)

**Administrative Safeguards**:
- ✅ Security risk assessment
- ✅ Security policies documented
- ✅ Business Associate Agreements (BAAs)
- ✅ Incident response plan

See [docs/planning/03-HIPAA-COMPLIANCE-STRATEGY.md](docs/planning/03-HIPAA-COMPLIANCE-STRATEGY.md) for complete strategy.

---

## Development Workflow

### For AI Agents

**Before starting work:**
1. Read relevant documentation (max 10 minutes)
2. Check ISSUES_LOG.md for similar issues
3. Check KNOWLEDGE_BASE.md for patterns
4. Review API-CONTRACT.md for integration

**Before committing:**
1. Update CHANGES_LOG.md
2. Update ISSUES_LOG.md (if issues found)
3. Update MODULE-README.md (if module changed)
4. Run tests
5. Run `python .orchestration/SYNC-CHECK.py`

**Safety Rules:**
- Follow 3-strike error handling protocol
- Ask for help when <90% confident
- Never break working code
- Coordinate on breaking API changes
- Document every change

See [.ai/agents/code-safety-rules.md](.ai/agents/code-safety-rules.md) for complete rules.

### For Humans

**Contributing:**
1. Review planning documentation
2. Understand multi-agent coordination
3. Follow git workflow (feature branches)
4. Update living documentation
5. Request review from relevant agent

---

## CI/CD Pipeline

### Workflow Overview
Workflow defined in [.github/workflows/ci.yml](.github/workflows/ci.yml) and triggers on:
- Pushes to `master`/`develop`
- Pull requests into `master`
- Manual `workflow_dispatch`

### Jobs
- **`backend-tests`**: PostgreSQL 15, Python 3.11, Alembic migrations, pytest with coverage → Codecov
- **`frontend-tests`**: Node 18, npm ci, test:run, production build verification
- **`security-scan`**: Trivy vulnerability scanner → GitHub Security (SARIF)
- **`deploy-staging`**: Auto-deploy on `develop` branch (after tests pass)
- **`deploy-production`**: Deploy on `master` branch (requires manual approval)

### Branch Protection (master)
✅ **Enabled** - Direct pushes blocked, all changes via PR

**Required Checks**:
- ✅ backend-tests (must pass)
- ✅ frontend-tests (must pass)
- ✅ security-scan (must pass)

**Review Requirements**:
- 1 approving review required
- Stale reviews dismissed on new commits
- Code owners auto-requested (see [.github/CODEOWNERS](.github/CODEOWNERS))
- Enforced for admins (HIPAA compliance)

### Environment Protection
- **Staging**: Auto-deploy on `develop` branch
- **Production**: Requires manual approval from @mylaiviet before deployment

### Automated Security
- **Dependabot**: Weekly dependency updates ([.github/dependabot.yml](.github/dependabot.yml))
  - Backend (pip), Frontend (npm), GitHub Actions
  - Major version updates ignored for stability
- **Trivy Scanning**: Vulnerability detection on every PR
- **Codecov**: Code coverage tracking (set `CODECOV_TOKEN` in repo secrets)

---

## Testing

```bash
# Backend tests
cd backend
pytest

# Frontend tests
cd frontend
npm test

# E2E tests
cd frontend
npm run test:e2e

# Sync check
python .orchestration/SYNC-CHECK.py
```

---

## Deployment

**Development**: Docker Compose
**Production**: AWS (EC2, RDS, S3, Bedrock)

### Quick Links

- **[Production Deployment Runbook](docs/runbooks/PRODUCTION_DEPLOYMENT.md)** - Complete deployment guide
- **[Docker Rebuild Checklist](docs/checklists/DOCKER_REBUILD_CHECKLIST.md)** - Prevent common build mistakes
- **[Deployment Strategy](docs/planning/07-DEPLOYMENT-STRATEGY.md)** - Overall strategy and architecture

### Building Docker Images

**IMPORTANT**: Before building Docker images, always run the validation scripts to prevent configuration errors.

```bash
# Validate environment configuration
python scripts/validate-env-files.py --env production

# Validate Docker build readiness
./scripts/validate-docker-build.sh production

# Build production images (with validation)
./scripts/build-production-images.sh

# Verify built images
./scripts/verify-docker-image.sh credentialmate-frontend:latest production
```

### Local Development

```bash
# Using Docker Compose
docker-compose up

# Using development servers (recommended)
./scripts/restart-dev-servers.bat
```

### Production Deployment

```bash
# Infrastructure provisioning (one-time)
cd infrastructure/terraform
terraform init
terraform plan
terraform apply

# Application deployment (ongoing)
# See: docs/runbooks/PRODUCTION_DEPLOYMENT.md for complete steps
./scripts/build-production-images.sh
# ... follow runbook for deployment steps
```

### Common Deployment Issues

1. **CORS Errors (localhost API URL in production)**
   - **Cause**: Frontend built with .env.local containing localhost
   - **Prevention**: Use `scripts/build-production-images.sh` which sets correct build args
   - **Fix**: See [Docker Rebuild Checklist](docs/checklists/DOCKER_REBUILD_CHECKLIST.md)

2. **Port Conflicts**
   - **Production ports**: Backend=8001, Frontend=3001 (avoids conflicts with other apps)
   - **Development ports**: Backend=8000, Frontend=3000

3. **Out of Disk Space**
   - **Cause**: Docker images and layers consume disk space
   - **Fix**: `docker system prune -af`

See [Production Deployment Runbook](docs/runbooks/PRODUCTION_DEPLOYMENT.md#troubleshooting) for more troubleshooting.

---

## Security

**Reporting Security Issues**: Please email security@[domain] (do not create public issues)

**Security Checklist**: See [docs/governance/SECURITY-CHECKLIST.md](docs/governance/SECURITY-CHECKLIST.md)

---

## License

Proprietary. All rights reserved.

---

## Support

- **Documentation**: [docs/planning/README.md](docs/planning/README.md)
- **Issues**: Check ISSUES_LOG.md first
- **Patterns**: Check KNOWLEDGE_BASE.md first

---

## Roadmap

### Current Status (Updated: 2025-11-09)

**Total Tasks: 76** (up from 68)
- ✅ **Completed**: 14 tasks (18.4%)
- 🔄 **In Progress**: 5 tasks
- 📋 **Planned**: 57 tasks
- 🆕 **New Today**: 8 production readiness tasks
- ⬆️ **Priority Upgraded**: 3 tasks (CALENDAR-001/002, ONBOARD-001)

### Updated Timeline (10-12 Weeks)

**Weeks 1-3: Phase 1 - Critical Path Unblocking**
- 🔴 Document Pipeline (DOC-001 to DOC-008) - 8 tasks
- 🔴 Security Foundation (SECURITY-001 to SECURITY-004) - 4 tasks
- 🔴 Billing System (BILLING-001 to BILLING-003) - 3 tasks
- 🔴 Compliance Gap Analysis (COMP-001, in progress)

**Weeks 4-6: Phase 2 - Production Readiness**
- 🔴 Deployment Infrastructure (DEPLOY-001 to DEPLOY-005) - 5 tasks
- 🔴 Testing Suite (TEST-001 to TEST-005) - 5 tasks
- 🔴 **NEW: Production Ops** (PROD-001 to PROD-008) - 8 tasks
  - HIPAA compliance verification
  - Disaster recovery testing
  - Beta user onboarding
  - Production runbook
  - Backup restoration testing
  - Email templates
  - On-call setup
  - BAA tracking

**Weeks 7-9: Phase 3 - Enhanced Features**
- 🟡 Notifications & Alerts (NOTIF-001 to NOTIF-004) - 4 tasks
- 🟡 Compliance & Reporting (COMP-002 to REPORT-003) - 7 tasks
- 🟡 Delegation System (DELEG-001 to DELEG-003) - 3 tasks
- 🟡 Calendar Integration (CALENDAR-001/002, upgraded priority)

**Week 10: Phase 4 - Launch Prep**
- 🔴 User Onboarding (ONBOARD-001, upgraded to critical)
- 🟢 Polish & final testing
- 🟢 Beta user onboarding (10+ users)

### Key Changes from Original Plan
- **Timeline extended**: 4 weeks → 10-12 weeks
- **8 new production tasks** added for production readiness
- **3 priority upgrades** for MVP-critical features
- **Focus shift**: Document pipeline and security before advanced features

See [docs/planning/08-PHASE-PLAN.md](docs/planning/08-PHASE-PLAN.md) for detailed roadmap.

---

**Built with AI orchestration by Claude Code, Cursor AI, and ChatGPT Codex**
