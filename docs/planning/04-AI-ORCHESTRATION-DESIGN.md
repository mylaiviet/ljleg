# AI Agent Orchestration System Design

**Project**: CredentialMate
**Date**: 2025-11-04
**Status**: Active design document
**Purpose**: Multi-agent AI development system with safety guardrails and transparency

---

## Table of Contents

1. [Executive Summary](#executive-summary)
2. [The Three AI Agents](#the-three-ai-agents)
3. [Ownership Model](#ownership-model)
4. [Safety Rules & Guardrails](#safety-rules--guardrails)
5. [Error Handling Protocol](#error-handling-protocol)
6. [Investigation Protocol](#investigation-protocol)
7. [Handoff Procedures](#handoff-procedures)
8. [API Contract Management](#api-contract-management)
9. [Governance Dashboard](#governance-dashboard)
10. [CI/CD Integration](#cicd-integration)
11. [Communication Channels](#communication-channels)

---

## Executive Summary

CredentialMate will be developed by **three AI agents working in parallel**:
- **Claude Code** - Backend, database, infrastructure, architecture
- **Cursor AI** - Frontend, UI components, user experience
- **ChatGPT Codex** - Scripts, seed data, utilities, test fixtures

**Challenge**: How to coordinate multiple AI agents safely without conflicts?

**Solution**: Comprehensive orchestration system with:
- ✅ Clear ownership boundaries (YAML-defined)
- ✅ API contracts for module integration
- ✅ Automated sync validation
- ✅ Safety rules and confidence thresholds
- ✅ 3-strike error handling protocol
- ✅ Investigation-before-fixing requirement
- ✅ Live governance dashboard for transparency

**Key User Requirements**:
> "if there is an issue, read the documents to understand the data flow or system workflows and investigate before guessing"

> "if the code was already working, don't break it because you are fixing something else"

> "I want you to think thru how each AI will stop and ask for help or a second opinion when you are not more than 90% sure"

---

## The Three AI Agents

### Agent 1: Claude Code

**Role**: Lead Developer & Architect

**Responsibilities**:
- Backend development (FastAPI, SQLAlchemy)
- Database design and migrations (Alembic)
- Infrastructure as Code (Terraform)
- AWS configuration and deployment
- Security and HIPAA compliance
- API endpoint development
- Documentation standards enforcement

**Owns**:
```
backend/**
  ├── app/
  │   ├── core/      # Security, config
  │   ├── models/    # Database models
  │   ├── schemas/   # Pydantic schemas
  │   ├── routers/   # API endpoints
  │   └── services/  # Business logic

infrastructure/**
  ├── terraform/
  └── docker/

modules/*/backend/**  # Backend portions of each module

.orchestration/        # Governance system
docs/                  # Documentation (shared with others)
```

**Tools/Languages**: Python, FastAPI, SQLAlchemy, PostgreSQL, Terraform, Docker

**Strengths**:
- Strong backend architecture
- Database design expertise
- Security and compliance knowledge
- Infrastructure automation

**Limitations**:
- Limited frontend/UI expertise
- Less familiar with modern React patterns

---

### Agent 2: Cursor AI

**Role**: Frontend Developer & UI Specialist

**Responsibilities**:
- Frontend development (Next.js, React, TypeScript)
- UI component development
- User experience design
- Client-side state management
- API integration (consuming backend endpoints)
- Responsive design implementation
- Browser testing and debugging

**Owns**:
```
frontend/**
  ├── src/
  │   ├── app/         # Next.js pages
  │   ├── components/  # React components
  │   ├── contexts/    # State management
  │   ├── hooks/       # Custom React hooks
  │   └── utils/       # Frontend utilities

modules/*/frontend/**  # Frontend portions of each module

docs/ui/               # UI documentation
```

**Tools/Languages**: TypeScript, Next.js, React, Tailwind CSS, HTML/CSS

**Strengths**:
- Modern React development
- UI/UX design
- Component architecture
- Browser-specific knowledge

**Limitations**:
- Limited backend knowledge
- Less familiar with database design
- No infrastructure expertise

---

### Agent 3: ChatGPT Codex

**Role**: Utility Builder & Script Generator

**Responsibilities**:
- Utility scripts (Python, Bash)
- Seed data generation
- Test fixtures and mock data
- Data migration scripts
- One-off maintenance tasks
- CSV/JSON data processing
- Documentation generation

**Owns**:
```
scripts/**
  ├── seed_data/
  ├── migrations/
  ├── utilities/
  └── maintenance/

seed_data/**
  ├── state_requirements/
  ├── sample_documents/
  └── test_fixtures/

tests/fixtures/**

docs/scripts/          # Script documentation
```

**Tools/Languages**: Python, Bash, JavaScript, data processing libraries

**Strengths**:
- Quick script generation
- Data manipulation
- Test data creation
- Utility functions

**Limitations**:
- Less architectural knowledge
- Not suitable for complex features
- Limited debugging capabilities

---

## Ownership Model

### YAML Configuration: `.orchestration/AGENT-OWNERSHIP.yaml`

```yaml
version: 1.0
last_updated: 2025-11-04T00:00:00-06:00  # CST timezone

# Define which agent owns which files/directories
agents:
  claude_code:
    role: Lead Developer & Architect
    primary_responsibility: Backend, infrastructure, database, security

    owns:
      # Backend
      - path: "backend/**"
        permissions: [read, write, delete]
        exceptions:
          - "backend/package.json"  # Generated, don't edit manually

      # Infrastructure
      - path: "infrastructure/**"
        permissions: [read, write, delete]

      # Module backends
      - path: "modules/*/backend/**"
        permissions: [read, write, delete]

      # Orchestration system
      - path: ".orchestration/**"
        permissions: [read, write]

      # Documentation (shared)
      - path: "docs/**"
        permissions: [read, write]
        note: "Shared with all agents, coordinate changes"

    can_read:
      - "frontend/**"  # Read-only access to understand integration
      - "scripts/**"

    cannot_touch:
      - "frontend/node_modules/**"
      - ".next/**"

  cursor_ai:
    role: Frontend Developer & UI Specialist
    primary_responsibility: Frontend, UI components, user experience

    owns:
      # Frontend
      - path: "frontend/**"
        permissions: [read, write, delete]
        exceptions:
          - "frontend/.next/**"  # Build artifacts, don't commit

      # Module frontends
      - path: "modules/*/frontend/**"
        permissions: [read, write, delete]

      # UI documentation (shared)
      - path: "docs/ui/**"
        permissions: [read, write]

    can_read:
      - "backend/app/routers/**"  # Read API endpoints to understand contracts
      - "backend/app/schemas/**"  # Read Pydantic schemas for types

    cannot_touch:
      - "backend/**"  # No backend modifications
      - "infrastructure/**"
      - ".orchestration/**"

  chatgpt_codex:
    role: Utility Builder & Script Generator
    primary_responsibility: Scripts, seed data, test fixtures

    owns:
      # Scripts
      - path: "scripts/**"
        permissions: [read, write, delete]

      # Seed data
      - path: "seed_data/**"
        permissions: [read, write, delete]

      # Test fixtures
      - path: "tests/fixtures/**"
        permissions: [read, write, delete]

      # Script documentation
      - path: "docs/scripts/**"
        permissions: [read, write]

    can_read:
      - "backend/app/models/**"  # Read models to generate seed data
      - "frontend/src/components/**"  # Read components to create fixtures

    cannot_touch:
      - "backend/app/core/**"  # No security/config changes
      - "infrastructure/**"
      - "frontend/src/**"  # No frontend code

# Shared ownership (requires coordination)
shared:
  - path: "docs/**"
    agents: [claude_code, cursor_ai, chatgpt_codex]
    rule: "Coordinate changes, update CHANGES_LOG.md"

  - path: "README.md"
    agents: [claude_code, cursor_ai]
    rule: "Claude Code owns structure, Cursor AI updates UI sections"

# Protected resources (require explicit permission)
protected:
  - path: "backend/app/core/security.py"
    reason: "HIPAA compliance verified, critical security"
    owner: claude_code
    modification_requires: "User approval + security review"

  - path: "backend/app/database.py"
    reason: "Stable configuration, production-tested"
    owner: claude_code
    modification_requires: "User approval + testing"

  - path: "infrastructure/terraform/main.tf"
    reason: "Production infrastructure"
    owner: claude_code
    modification_requires: "User approval + dry-run"
```

### Validation Script: `.orchestration/SYNC-CHECK.py`

```python
#!/usr/bin/env python3
"""
SYNC-CHECK.py
Purpose: Validate agent ownership, API contract alignment, and documentation completeness.
Exit code: 0 = all checks passed, 1 = issues found
"""

import yaml
import os
import sys
from pathlib import Path

def load_yaml(path):
    """Load YAML file safely."""
    with open(path, 'r', encoding='utf-8') as f:
        return yaml.safe_load(f)

def check_file_exists(path):
    """Check if file or directory exists."""
    return os.path.exists(path)

def check_ownership_violations():
    """Check if files are owned by correct agents based on git history."""
    violations = []

    ownership = load_yaml('.orchestration/AGENT-OWNERSHIP.yaml')

    # Check if any agent modified files they don't own
    # (Would integrate with git log analysis in real implementation)

    return violations

def check_api_contract_sync():
    """Verify API contract versions match between backend and frontend."""
    mismatches = []

    contracts = load_yaml('.orchestration/CONTRACT-VERSIONS.yaml')

    for module, config in contracts.get("modules", {}).items():
        backend_contract = config.get("api_contract")
        frontend_expected = config.get("frontend_expects", backend_contract)

        if backend_contract != frontend_expected:
            mismatches.append({
                "module": module,
                "backend_version": backend_contract,
                "frontend_expects": frontend_expected,
                "issue": "Version mismatch - frontend may break"
            })

        # Check if contract file exists
        contract_file = f"modules/{module}/API-CONTRACT.md"
        if not check_file_exists(contract_file):
            mismatches.append({
                "module": module,
                "issue": f"Missing API contract documentation: {contract_file}"
            })

    return mismatches

def check_module_documentation():
    """Ensure each module has required documentation."""
    missing_docs = []

    contracts = load_yaml('.orchestration/CONTRACT-VERSIONS.yaml')

    for module in contracts.get("modules", {}):
        required_files = [
            f"modules/{module}/MODULE-README.md",
            f"modules/{module}/API-CONTRACT.md"
        ]

        for required_file in required_files:
            if not check_file_exists(required_file):
                missing_docs.append(required_file)

    return missing_docs

def check_protected_resources():
    """Verify protected resources haven't been modified without approval."""
    violations = []

    ownership = load_yaml('.orchestration/AGENT-OWNERSHIP.yaml')
    protected = ownership.get("protected", [])

    # In real implementation, would check git history for modifications
    # to protected files and verify approval in commit messages

    return violations

def main():
    """Run all sync checks."""
    print("🔍 CredentialMate Sync Checker")
    print("=" * 50)

    all_passed = True

    # Check 1: Ownership violations
    print("\n1. Checking ownership compliance...")
    ownership_violations = check_ownership_violations()
    if ownership_violations:
        print(f"   ❌ Found {len(ownership_violations)} ownership violations")
        for violation in ownership_violations:
            print(f"      - {violation}")
        all_passed = False
    else:
        print("   ✅ No ownership violations")

    # Check 2: API contract sync
    print("\n2. Checking API contract synchronization...")
    contract_issues = check_api_contract_sync()
    if contract_issues:
        print(f"   ❌ Found {len(contract_issues)} contract issues")
        for issue in contract_issues:
            print(f"      - Module: {issue.get('module')}")
            print(f"        Issue: {issue.get('issue')}")
        all_passed = False
    else:
        print("   ✅ All contracts synchronized")

    # Check 3: Module documentation
    print("\n3. Checking module documentation...")
    missing_docs = check_module_documentation()
    if missing_docs:
        print(f"   ❌ Missing {len(missing_docs)} required documentation files")
        for doc in missing_docs:
            print(f"      - {doc}")
        all_passed = False
    else:
        print("   ✅ All module documentation present")

    # Check 4: Protected resources
    print("\n4. Checking protected resources...")
    protected_violations = check_protected_resources()
    if protected_violations:
        print(f"   ❌ Found {len(protected_violations)} protected resource violations")
        for violation in protected_violations:
            print(f"      - {violation}")
        all_passed = False
    else:
        print("   ✅ No protected resource violations")

    # Summary
    print("\n" + "=" * 50)
    if all_passed:
        print("✅ All checks passed. System synchronized.")
        sys.exit(0)
    else:
        print("❌ Some checks failed. Please review issues above.")
        sys.exit(1)

if __name__ == "__main__":
    main()
```

---

## Safety Rules & Guardrails

### Investigation Protocol (ALWAYS DO THIS FIRST)

**File**: `.ai/agents/code-safety-rules.md`

```markdown
# Code Safety Rules - MANDATORY FOR ALL AGENTS

## 🔴 CRITICAL: Investigation Protocol

**Before touching ANY code, you MUST:**

1. [ ] Read relevant documentation (max 10 minutes)
   - Check README.md for context
   - Check MODULE-README.md if working in a module
   - Check API-CONTRACT.md for integration points

2. [ ] Understand the data flow
   - Trace the request/response path
   - Identify all affected components
   - Check database queries and relationships

3. [ ] Search existing codebase
   - grep for similar patterns
   - Check if solution already exists elsewhere
   - Look for related functions/classes

4. [ ] Check ISSUES_LOG.md
   - Search for similar error patterns
   - Reference existing solutions if found
   - Avoid solving same problem twice

5. [ ] Read related code
   - Open files that will be affected
   - Understand current implementation
   - Identify potential side effects

**TIME LIMIT**: Max 10 minutes of investigation
**IF YOU SKIP THIS**: You will likely break something

## 🚨 When to STOP and Ask for Help

### Immediate Stop Conditions (Ask Human)
- ✋ Security-related changes (authentication, authorization, encryption)
- ✋ Database schema changes (breaking changes)
- ✋ Payment processing code (Stripe integration)
- ✋ Production deployment decisions
- ✋ Deleting code or files (unless clearly dead code)
- ✋ Changes to protected resources (see KNOWLEDGE_BASE.md)

### Ask for Second Opinion (Another AI Agent)
- 🤝 Stuck on same error for 3 attempts (3-strike rule)
- 🤝 Confidence <90% on solution
- 🤝 Multiple valid approaches exist
- 🤝 Change affects another agent's code
- 🤝 Breaking API contract (need coordination)

### Confidence Thresholds
- **>90% confident**: Proceed with implementation
- **80-90% confident**: Ask another AI agent for review
- **<80% confident**: Ask human for guidance

## 🛡️ Protected Resources

**NEVER edit these without explicit user permission:**

From KNOWLEDGE_BASE.md:
- `backend/app/core/security.py` - HIPAA compliance verified
- `backend/app/database.py` - Stable, production-tested
- `infrastructure/terraform/main.tf` - Production infrastructure

**If you need to edit a protected resource:**
1. STOP immediately
2. Document WHY it needs to change
3. Ask user: "This file is protected. May I proceed with edits?"
4. Wait for explicit approval

## ⚠️ If Code Was Working, Don't Break It

**Principle**: Additive > Destructive

When fixing Issue A:
1. [ ] Identify files affected by Issue A
2. [ ] Identify files that might be affected indirectly
3. [ ] Test affected functionality BEFORE your fix
4. [ ] Apply your fix
5. [ ] Test affected functionality AFTER your fix
6. [ ] Test RELATED functionality (don't break Feature B)

**Log WHY you made the change** in CHANGES_LOG.md:
- What was broken
- Why this fix was chosen
- What might be affected
- How to rollback if needed
```

### Error Handling Protocol: 3-Strike Rule

**File**: `.ai/agents/agent-handoff-rules.md`

```markdown
# AI Agent Handoff Rules

## 🔄 Error Handling: 3-Strike Rule

When you encounter an error, you get **3 attempts** to fix it:

### Attempt 1: Direct Fix (Confidence >90%)
**Duration**: 5-10 minutes

1. Read the error message carefully
2. Check ISSUES_LOG.md for similar errors
3. Apply direct fix if confident
4. Test fix
5. If fixed: ✅ Update CHANGES_LOG.md and ISSUES_LOG.md
6. If not fixed: → Go to Attempt 2

### Attempt 2: Research & Alternative Approach
**Duration**: 10-15 minutes

1. Research the error (web search, documentation)
2. Try a different approach
3. Check if issue is environmental
4. Test alternative fix
5. If fixed: ✅ Document in ISSUES_LOG.md with research notes
6. If not fixed: → Go to Attempt 3

### Attempt 3: Deep Dive (Last Chance)
**Duration**: 15-20 minutes

1. Investigate root cause thoroughly
2. Check related systems (database, network, dependencies)
3. Try most comprehensive fix
4. Add extensive logging
5. Test with different scenarios
6. If fixed: ✅ Document thoroughly (this was hard)
7. If not fixed: → Escalate

### Escalation Process

**After 3 failed attempts:**

1. **Document what you tried**:
   ```
   Issue: [Error message]
   Attempt 1: [What you tried] → [Result]
   Attempt 2: [What you tried] → [Result]
   Attempt 3: [What you tried] → [Result]
   Current state: [Broken/Partially working/Unknown]
   ```

2. **Determine escalation path**:

   **If: Another AI agent might know**
   - Ask Cursor AI if frontend-related
   - Ask Claude Code if backend-related
   - Ask Codex if scripting-related

   **If: Human intervention needed**
   - Create GitHub issue
   - Tag user for help
   - Document in ISSUES_LOG.md as "Needs Review"
   - Continue with other tasks (don't block)

3. **What NOT to do**:
   - ❌ Try same fix 10 times hoping it works
   - ❌ Make random changes
   - ❌ Break working code to fix unrelated issue
   - ❌ Give up without documenting what was tried

## 🤝 Agent-to-Agent Communication

### When to Loop in Another Agent

**Cursor AI → Claude Code**:
- "Backend API returning unexpected data format"
- "Need clarification on API contract"
- "Database query needed for frontend feature"

**Claude Code → Cursor AI**:
- "Frontend not consuming API correctly"
- "Need UI component to display backend data"
- "Breaking API change, need frontend update"

**Any Agent → ChatGPT Codex**:
- "Need test data for this feature"
- "Need script to migrate data"
- "Need utility function for data processing"

### Communication Format

```markdown
## Agent Handoff Request

**From**: [Your agent name]
**To**: [Target agent name]
**Priority**: [High/Medium/Low]
**Context**: [Brief description of situation]

**What I need**:
[Specific request]

**What I've tried**:
- [Attempt 1]
- [Attempt 2]
- [Attempt 3]

**Related files**:
- path/to/file.py
- path/to/another.tsx

**Deadline**: [If time-sensitive]
```
```

---

## API Contract Management

### Contract Version Tracking

**File**: `.orchestration/CONTRACT-VERSIONS.yaml`

```yaml
version: 1.0
last_synced: 2025-11-04T00:00:00-06:00

# Module API contracts
modules:
  auth:
    api_contract: v1.0
    backend_version: v1.0
    frontend_expects: v1.0
    owner: claude_code
    consumers: [cursor_ai]
    last_updated: 2025-11-04
    breaking_changes: false

  cme_activities:
    api_contract: v1.0
    backend_version: v1.0
    frontend_expects: v1.0
    owner: claude_code
    consumers: [cursor_ai]
    last_updated: 2025-11-04
    breaking_changes: false

  licenses:
    api_contract: v1.0
    backend_version: v1.0
    frontend_expects: v1.0
    owner: claude_code
    consumers: [cursor_ai]
    last_updated: 2025-11-04
    breaking_changes: false

  dashboard:
    api_contract: v1.0
    backend_version: v1.0
    frontend_expects: v1.0
    owner: claude_code
    consumers: [cursor_ai]
    last_updated: 2025-11-04
    breaking_changes: false

  ai_upload:
    api_contract: v1.0
    backend_version: v1.0
    frontend_expects: v1.0
    owner: claude_code
    consumers: [cursor_ai]
    last_updated: 2025-11-04
    breaking_changes: false

# Sync policy
sync_policy:
  - rule: "Flag drift if backend contract version != frontend expected version"
  - rule: "Require integration tests after any version bump"
  - rule: "Breaking changes require both agents to coordinate"
  - rule: "Document all breaking changes in MODULE-README.md"

# Integration testing requirements
integration_tests:
  required_for:
    - "Backend version bump"
    - "Frontend version bump"
    - "Breaking changes"
  location: "tests/integration/"
  run_before_merge: true
```

### Module API Contract Template

**File**: `modules/[module-name]/API-CONTRACT.md`

```markdown
# API Contract: [Module Name]

**Version**: v1.0
**Owner**: [Agent name]
**Consumers**: [Agent names]
**Last Updated**: YYYY-MM-DD HH:MM CST

---

## Endpoints

### GET /api/[module]/[resource]

**Purpose**: [What this endpoint does]

**Authentication**: Required (Bearer token)

**Request**:
```http
GET /api/[module]/[resource] HTTP/1.1
Authorization: Bearer {token}
```

**Response** (200 OK):
```json
{
  "field1": "string",
  "field2": 123,
  "field3": {
    "nested": "object"
  }
}
```

**Error Responses**:
- 401 Unauthorized: Missing or invalid token
- 403 Forbidden: Insufficient permissions
- 404 Not Found: Resource doesn't exist

---

### POST /api/[module]/[resource]

**Purpose**: [What this endpoint does]

**Authentication**: Required

**Request**:
```http
POST /api/[module]/[resource] HTTP/1.1
Authorization: Bearer {token}
Content-Type: application/json

{
  "field1": "string",
  "field2": 123
}
```

**Validation Rules**:
- `field1`: Required, max 255 characters
- `field2`: Required, positive integer

**Response** (201 Created):
```json
{
  "id": "generated-id",
  "field1": "string",
  "field2": 123,
  "created_at": "2025-11-04T10:30:00-06:00"
}
```

---

## TypeScript Types (for Frontend)

```typescript
// Generated from Pydantic schemas
interface [Resource] {
  id: string;
  field1: string;
  field2: number;
  created_at: string;  // ISO 8601
}

interface [Resource]Create {
  field1: string;
  field2: number;
}
```

---

## Breaking Changes Log

**v1.0** (2025-11-04):
- Initial contract version

---

## Integration Tests

Location: `tests/integration/test_[module]_api.py`

Required tests:
- [ ] Authentication (401 when no token)
- [ ] Authorization (403 when insufficient permissions)
- [ ] Create resource (POST)
- [ ] Read resource (GET)
- [ ] Update resource (PUT/PATCH)
- [ ] Delete resource (DELETE)
- [ ] Validation errors (400)
```

---

## Governance Dashboard

### Backend API: `backend/app/routers/governance.py`

```python
from fastapi import APIRouter
import yaml
import os

router = APIRouter(prefix="/api/governance", tags=["governance"])

def read_yaml(path):
    """Read YAML file safely."""
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return yaml.safe_load(f)
    return {}

def read_markdown(path):
    """Read markdown file."""
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return f.read()
    return ""

@router.get("/")
async def get_governance_data():
    """Get all governance data for dashboard."""
    base_docs = "docs/governance"
    base_orch = ".orchestration"

    return {
        "change_dashboard": read_markdown(f"{base_docs}/CHANGE-DASHBOARD.md"),
        "risk_register": read_markdown(f"{base_docs}/RISK-REGISTER.md"),
        "security_checklist": read_markdown(f"{base_docs}/SECURITY-CHECKLIST.md"),
        "ownership": read_yaml(f"{base_orch}/AGENT-OWNERSHIP.yaml"),
        "contracts": read_yaml(f"{base_orch}/CONTRACT-VERSIONS.yaml")
    }

@router.get("/sync-status")
async def get_sync_status():
    """Run sync checker and return status."""
    import subprocess

    result = subprocess.run(
        ["python", ".orchestration/SYNC-CHECK.py"],
        capture_output=True,
        text=True
    )

    return {
        "passed": result.returncode == 0,
        "output": result.stdout,
        "errors": result.stderr if result.returncode != 0 else None
    }
```

### Frontend Dashboard: `frontend/app/dashboard/governance/page.tsx`

Cursor AI will build this in Phase 2, displaying:
- Change log table (recent AI agent changes)
- Risk register (security and technical risks)
- Security checklist (module-by-module status)
- Agent ownership summary
- Contract version status
- Sync checker results

---

## CI/CD Integration

### GitHub Actions Workflow

**File**: `.github/workflows/sync-check.yml`

```yaml
name: Governance Sync Check

on:
  pull_request:
    branches: [main, develop]
  push:
    branches: [main, develop]

jobs:
  sync-check:
    runs-on: ubuntu-latest

    steps:
      - name: Checkout code
        uses: actions/checkout@v3

      - name: Set up Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.11'

      - name: Install dependencies
        run: |
          pip install pyyaml

      - name: Run sync checker
        run: |
          python .orchestration/SYNC-CHECK.py

      - name: Comment on PR (if failed)
        if: failure()
        uses: actions/github-script@v6
        with:
          script: |
            github.rest.issues.createComment({
              issue_number: context.issue.number,
              owner: context.repo.owner,
              repo: context.repo.repo,
              body: '❌ Governance sync check failed. Please review sync-check output and fix issues before merging.'
            })
```

---

## Communication Channels

### Documentation Updates

**Shared responsibility** for `docs/`:
- All agents can read all docs
- All agents can write to assigned sections
- Must update CHANGES_LOG.md when modifying docs
- Coordinate if changing shared documents

### Git Workflow

**Branch naming**:
- Claude Code: `backend/[feature-name]`, `infra/[change]`
- Cursor AI: `frontend/[feature-name]`, `ui/[component]`
- ChatGPT Codex: `scripts/[script-name]`, `data/[dataset]`

**Commit messages**:
```
[Agent] Category: Short description

Longer description if needed.

Agent: Claude Code
Module: auth
Files: backend/app/routers/auth.py
Closes: #123
```

**Pull requests**:
- Create PR when feature/module complete
- Reference issue numbers
- Include testing evidence
- Tag other agents if integration needed
- Must pass sync-check before merge

---

## Document Metadata

**File**: `04-AI-ORCHESTRATION-DESIGN.md`
**Type**: Living document
**Created**: 2025-11-04
**Status**: Active
**Purpose**: Multi-agent AI development orchestration system
**Related Docs**: 02-ARCHITECTURE-DECISIONS.md (ADR-003)

---

This orchestration system ensures safe, coordinated, and transparent AI-driven development for CredentialMate.
