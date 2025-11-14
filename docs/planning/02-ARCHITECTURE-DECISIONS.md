# Architecture Decision Records (ADRs)

**Project**: CredentialMate
**Date Range**: 2025-11-04
**Status**: Active planning decisions
**Purpose**: Document all major technical and architectural decisions with context and rationale

---

## Table of Contents

1. [ADR-001: Fresh Start Philosophy](#adr-001-fresh-start-philosophy)
2. [ADR-002: PostgreSQL Only (No SQLite)](#adr-002-postgresql-only-no-sqlite)
3. [ADR-003: Multi-Agent Orchestration System](#adr-003-multi-agent-orchestration-system)
4. [ADR-004: AWS Bedrock for AI (HIPAA Compliance)](#adr-004-aws-bedrock-for-ai-hipaa-compliance)
5. [ADR-005: AWS Infrastructure (Not Lightsail)](#adr-005-aws-infrastructure-not-lightsail)
6. [ADR-006: NPI-Centric Database Design](#adr-006-npi-centric-database-design)
7. [ADR-007: JSONB Extensibility Strategy](#adr-007-jsonb-extensibility-strategy)
8. [ADR-008: Documentation Standards from Day 1](#adr-008-documentation-standards-from-day-1)
9. [ADR-009: Technology Stack Research Before Build](#adr-009-technology-stack-research-before-build)
10. [ADR-010: Governance Infrastructure First](#adr-010-governance-infrastructure-first)
11. [ADR-011: Session Management During Development](#adr-011-session-management-during-development)
12. [ADR-012: Conversation Preservation Priority](#adr-012-conversation-preservation-priority)

---

## ADR-001: Fresh Start Philosophy

**Date**: 2025-11-04
**Status**: ✅ Accepted
**Deciders**: User, Claude Code
**Related**: All subsequent ADRs

### Context

The previous CME Tracker repository had:
- Grown large and difficult to manage
- 58+ files in root directory
- Mixed code quality (some excellent, some problematic)
- Known issues and technical debt
- Valuable learnings from mistakes

**User's statement**:
> "it seems like we are starting fresh--so prob dont need these files, just consider using the learnings and the tools that were used"

### Decision

**Create new "CredentialMate" repository with:**
- ✅ NO code copied from old repo
- ✅ Preserve learnings only (documentation, patterns, mistakes to avoid)
- ✅ Apply best practices from day 1
- ✅ Modern architecture and tools
- ✅ Clean directory structure

**Old "cme-tracker" repo:**
- Set to read-only/archive on GitHub
- Available for reference
- Not for active development

### Rationale

1. **Clean slate** enables modern best practices without legacy constraints
2. **Learning from mistakes** is more valuable than inheriting problematic code
3. **Documentation** from old repo provides comprehensive guidance
4. **Fresh start** allows technology stack re-evaluation
5. **Avoid technical debt** that accumulated in old repo

### Consequences

**Positive:**
- ✅ No legacy code issues
- ✅ Modern architecture from start
- ✅ Apply lessons learned immediately
- ✅ Clean, maintainable codebase
- ✅ Better documentation standards

**Negative:**
- ❌ Some proven code patterns must be rewritten
- ❌ Initial development slightly slower (no copy-paste)
- ❌ Must rebuild working features

**Mitigation:**
- Reference old repo for patterns (don't copy verbatim)
- Comprehensive lessons learned document guides development
- Focus on MVP features first

### Related Decisions
- ADR-008: Documentation Standards from Day 1
- ADR-009: Technology Stack Research Before Build

---

## ADR-002: PostgreSQL Only (No SQLite)

**Date**: 2025-11-04
**Status**: ✅ Accepted
**Deciders**: User
**Related**: ADR-001

### Context

Old CME Tracker repo had:
- SQLite fallback for local development
- PostgreSQL for production
- Frequent "works on my machine" bugs due to environment differences
- Schema drift issues between environments

**User's directive**:
> "I do not want sqllite--it creates too much confusion"

### Decision

**Use PostgreSQL exclusively:**
- ✅ Local development: PostgreSQL via Docker Compose
- ✅ Staging: PostgreSQL (AWS RDS or similar)
- ✅ Production: PostgreSQL (AWS RDS)
- ❌ NO SQLite fallback

**Configuration approach:**
```python
DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    raise ValueError("DATABASE_URL environment variable is required. No SQLite fallback.")

if not DATABASE_URL.startswith("postgresql"):
    raise ValueError("Only PostgreSQL is supported.")
```

### Rationale

1. **Environment parity** - Dev matches production exactly
2. **Eliminate confusion** - One database system to learn
3. **Prevent schema drift** - Same features everywhere
4. **JSONB support** - PostgreSQL-specific features available in dev
5. **pgvector** - ML features testable locally

### Consequences

**Positive:**
- ✅ No "works on my machine" database bugs
- ✅ Test PostgreSQL-specific features locally
- ✅ Simpler configuration (no conditional logic)
- ✅ Better developer experience (consistent)

**Negative:**
- ❌ Requires Docker Compose for local dev
- ❌ Slightly heavier local setup
- ❌ Can't use SQLite CLI for quick queries

**Mitigation:**
- Document Docker Compose setup clearly
- Provide one-command local environment start
- Include pgAdmin or similar for database GUI

### Implementation Notes

- Docker Compose with PostgreSQL 15+
- Consistent port mapping (3002:5432)
- Environment variables for all connection details
- Clear error messages if DATABASE_URL missing

---

## ADR-003: Multi-Agent Orchestration System

**Date**: 2025-11-04
**Status**: ✅ Accepted
**Deciders**: User, Claude Code
**Related**: ADR-010

### Context

Development will involve three AI agents working in parallel:
- **Claude Code** - Backend, infrastructure, architecture
- **Cursor AI** - Frontend, UI components
- **ChatGPT Codex** - Scripts, seed data, utilities

**Challenge**: Prevent conflicts, ensure coordination, maintain quality.

### Decision

**Implement comprehensive orchestration system:**

1. **Agent Ownership (YAML)**:
   - Clear file/module ownership per agent
   - Defined boundaries and responsibilities
   - Machine-readable for validation

2. **API Contracts (YAML)**:
   - Version-tracked interfaces between modules
   - Automated drift detection
   - Integration testing requirements

3. **Sync Checker (Python)**:
   - Validates ownership compliance
   - Checks contract version alignment
   - Verifies documentation completeness
   - Runs in CI/CD pipeline

4. **Safety Rules**:
   - Investigation protocol before fixing
   - 3-strike error handling
   - Confidence thresholds (>90% proceed, <90% ask)
   - Protected resources list

5. **Governance Dashboard**:
   - Live visibility into AI agent work
   - Change tracking and risk monitoring
   - Security checklist status

### Rationale

1. **Parallel development** - Multiple agents work simultaneously without conflicts
2. **Transparency** - All AI actions visible and auditable
3. **Quality control** - Automated checks prevent issues
4. **Safety** - Built-in guardrails prevent breaking changes
5. **HIPAA compliance** - Audit trail for all AI actions

### Consequences

**Positive:**
- ✅ Fast parallel development
- ✅ Clear accountability
- ✅ Automatic conflict detection
- ✅ Comprehensive audit trail
- ✅ Safety guardrails

**Negative:**
- ❌ Upfront orchestration setup time
- ❌ Requires discipline to follow rules
- ❌ Some overhead in governance

**Mitigation:**
- Build governance infrastructure first (Phase 1)
- Automate validation as much as possible
- Clear documentation for all agents

### Implementation Details

**Files created**:
- `.orchestration/AGENT-OWNERSHIP.yaml`
- `.orchestration/CONTRACT-VERSIONS.yaml`
- `.orchestration/SYNC-CHECK.py`
- `.ai/agents/agent-handoff-rules.md`
- `.ai/agents/code-safety-rules.md`
- Individual agent config files

**User's requirement**:
> "if there is an issue, read the documents to understand the data flow or system workflows and investigate before guessing"

---

## ADR-004: AWS Bedrock for AI (HIPAA Compliance)

**Date**: 2025-11-04
**Status**: ✅ Accepted
**Deciders**: User, Claude Code
**Related**: ADR-005

### Context

**HIPAA Compliance Requirement**:
- CredentialMate stores PHI (physician personal information)
- Must comply with HIPAA regulations
- Need AI for document parsing (PDFs, licenses, certificates)

**OpenAI Considerations**:
- No BAA (Business Associate Agreement) available at time of decision
- Sends data to OpenAI servers
- Uses data for model training (opt-out available but complex)
- Violates HIPAA if sending PHI

### Decision

**Use AWS Bedrock with Claude models:**
- ✅ AWS Bedrock for all AI/LLM tasks
- ✅ Claude 3 Haiku for simple parsing
- ✅ Claude 3.5 Sonnet for complex tasks
- ✅ AWS BAA covers Bedrock usage
- ❌ NO OpenAI API calls with PHI

### Rationale

1. **HIPAA BAA available** - AWS signs Business Associate Agreements
2. **No data retention** - Bedrock doesn't store or train on customer data
3. **Encrypted in transit and at rest** - AWS security standards
4. **Audit logging** - CloudTrail tracks all API calls
5. **Same models available** - Claude models accessible via Bedrock

### Consequences

**Positive:**
- ✅ Full HIPAA compliance
- ✅ AWS ecosystem integration (S3, RDS, etc.)
- ✅ Single vendor BAA covers everything
- ✅ No data retention concerns
- ✅ Comprehensive audit logging

**Negative:**
- ❌ Slightly more expensive than OpenAI per token
- ❌ Limited to AWS-supported models
- ❌ Requires AWS account and credentials
- ❌ Slightly different API than OpenAI

**Mitigation:**
- Cost managed by efficient prompting and caching
- Claude models via Bedrock are excellent for document parsing
- boto3 library well-documented
- Abstract AI calls behind interface for potential future changes

### Implementation Notes

```python
# Use boto3 for Bedrock access
import boto3

bedrock = boto3.client('bedrock-runtime', region_name='us-east-1')

# Claude via Bedrock
response = bedrock.invoke_model(
    modelId='anthropic.claude-3-haiku-20240307-v1:0',
    body=json.dumps({
        "anthropic_version": "bedrock-2023-05-31",
        "messages": [{"role": "user", "content": "Parse this PDF..."}],
        "max_tokens": 2000
    })
)
```

---

## ADR-005: AWS Infrastructure (Not Lightsail)

**Date**: 2025-11-04
**Status**: ✅ Accepted
**Deciders**: User, Claude Code
**Related**: ADR-004

### Context

Initial hosting research suggested AWS Lightsail (~$25/month):
- Lightsail Container Service: $10/month
- Lightsail PostgreSQL: $15/month

**Critical discovery**: Lightsail is NOT HIPAA-eligible per AWS documentation.

**User's requirement**:
> "do i need to have it PHI secure, it is essentially a physician registery with their details and history, lots of personal information"

### Decision

**Use HIPAA-eligible AWS services:**
- ✅ AWS EC2 for compute (with BAA)
- ✅ AWS RDS PostgreSQL for database (with BAA)
- ✅ AWS S3 for document storage (with encryption, BAA)
- ✅ AWS Bedrock for AI (with BAA)
- ✅ AWS SES for email (with BAA)
- ❌ NO Lightsail (not HIPAA-eligible)

**Cost estimate**: ~$40-60/month (with reserved instances)

### Rationale

1. **HIPAA compliance mandatory** - Storing PHI requires BAA
2. **EC2 + RDS are HIPAA-eligible** - Covered under AWS BAA
3. **Full control** - More configuration options than Lightsail
4. **Terraform support** - Infrastructure as Code
5. **Scalability** - Easy to upgrade as user base grows

### Consequences

**Positive:**
- ✅ Full HIPAA compliance
- ✅ Comprehensive security features
- ✅ Terraform automation
- ✅ Easy scaling path
- ✅ Enterprise-grade reliability

**Negative:**
- ❌ Higher cost ($40-60/month vs $25/month)
- ❌ More complex setup
- ❌ Requires more AWS knowledge
- ❌ Manual server management (unless using managed services)

**Mitigation:**
- Use Terraform for reproducible setup
- Document infrastructure setup thoroughly
- Consider managed services (RDS, ECS Fargate) to reduce management
- Reserved instances reduce long-term costs

### Scaling Path

1. **30-50 users**: EC2 t3.micro + RDS db.t3.micro (~$40/month)
2. **50-100 users**: EC2 t3.small + RDS db.t3.small (~$60/month)
3. **100-500 users**: EC2 t3.medium + RDS db.t3.medium (~$120/month)
4. **500+ users**: ECS Fargate + auto-scaling (~$200+/month)

---

## ADR-006: NPI-Centric Database Design

**Date**: 2025-11-04
**Status**: ✅ Accepted
**Deciders**: User, Claude Code
**Related**: ADR-007

### Context

CredentialMate is a credentialing platform that needs to track:
- Individual physicians (NPI Type 1)
- Practice/organization affiliations (NPI Type 2)
- Medical licenses (multi-state)
- CME activities
- Malpractice insurance and claims
- Credentials and certifications

**User's requirement**:
> "make sure the database is extensible and ties it a the individual NPI, but can track to practice NPI and TIN"

### Decision

**NPI-centric schema with three core identifiers:**

1. **Individual NPI (Type 1)** - Primary key for providers
2. **Practice NPI (Type 2)** - Practice/organization identifier
3. **TIN (Tax Identification Number)** - Billing entity

**Core tables**:
```
providers (individual_npi as primary identifier)
  ├── medical_licenses (one-to-many)
  ├── cme_activities (one-to-many)
  ├── credentials (one-to-many)
  └── provider_practice_affiliations (many-to-many with practices)

practices (practice_npi as primary identifier)
  ├── tin (tax identification)
  └── provider_practice_affiliations

documents (unstructured data)
  ├── linked to provider_npi
  └── ai_parsing_metadata
```

### Rationale

1. **NPI is universal** - All US healthcare providers have NPIs
2. **Government-issued** - Reliable, verifiable identifier
3. **Supports multi-state** - One provider, multiple licenses
4. **Supports multi-practice** - Providers work at multiple locations
5. **Credentialing standard** - Aligns with industry practices

### Consequences

**Positive:**
- ✅ Industry-standard identifiers
- ✅ Easy to verify data accuracy (NPI registry)
- ✅ Supports complex scenarios (multi-state, multi-practice)
- ✅ Aligns with credentialing workflows
- ✅ Enables data monetization (aggregate by NPI)

**Negative:**
- ❌ More complex than simple user_id
- ❌ Requires NPI validation logic
- ❌ Foreign providers without US NPI need special handling

**Mitigation:**
- Validate NPIs against NPPES registry (NPI Registry API)
- Support provisional records for non-US providers
- Clear data model documentation

### Data Monetization Considerations

**User's goal**: "Our moat will be our ability to use the data and possibly monetize it"

**Enabled by NPI-centric design**:
- Aggregate CME activity by specialty (de-identified)
- State licensing trends by NPI type
- Compliance rates by practice type
- Credentialing timelines benchmarking
- Always maintain HIPAA compliance (Safe Harbor de-identification)

---

## ADR-007: JSONB Extensibility Strategy

**Date**: 2025-11-04
**Status**: ✅ Accepted
**Deciders**: User, Claude Code
**Related**: ADR-006

### Context

**User's vision for CredentialMate**:
- Start with CME tracker MVP
- Expand to full credentialing platform
- Add ML features and predictive analytics
- Ingest unstructured data from various sources

**Challenge**: Schema changes are disruptive and require migrations.

**User's requirement**:
> "I want to make sure that the database is extensible as we add more app and features"

### Decision

**Hybrid schema approach:**

1. **Core fields** - Structured columns for essential, frequently-queried data
2. **JSONB fields** - Flexible storage for variable and future data

**Example**:
```sql
CREATE TABLE providers (
    individual_npi VARCHAR(10) PRIMARY KEY,
    full_name VARCHAR(255) NOT NULL,
    specialty VARCHAR(100),
    primary_state VARCHAR(2),

    -- JSONB for extensibility
    contact_info JSONB,
    additional_specialties JSONB,
    certifications JSONB,
    extended_data JSONB,  -- Anything else we need in future

    created_at TIMESTAMP,
    updated_at TIMESTAMP
);

-- Index for JSONB queries
CREATE INDEX idx_providers_contact_info ON providers USING GIN (contact_info);
```

### Rationale

1. **Future-proof** - Add new fields without migrations
2. **Varied data sources** - Store unstructured data as parsed
3. **PostgreSQL native** - JSONB is performant and queryable
4. **ML features** - Store embeddings, predictions, metadata
5. **Rapid iteration** - Don't wait for migrations to add features

### Consequences

**Positive:**
- ✅ Add features without schema migrations
- ✅ Store variable data structures
- ✅ Fast iteration and experimentation
- ✅ Backwards compatible (old records don't need new fields)
- ✅ Query nested data with PostgreSQL operators

**Negative:**
- ❌ Less type safety than structured columns
- ❌ Can become "junk drawer" if not disciplined
- ❌ Harder to understand schema from DDL alone
- ❌ Requires JSONB query knowledge

**Mitigation:**
- Document JSONB field structure in README
- Use Pydantic schemas to validate JSONB content
- Migrate frequently-used JSONB fields to structured columns
- Regular schema reviews to identify promotion candidates

### Example Usage

```python
# Pydantic schema for JSONB validation
class ContactInfo(BaseModel):
    email: str
    phone: Optional[str]
    fax: Optional[str]
    address: Optional[dict]

# Store in JSONB
provider.contact_info = ContactInfo(
    email="doctor@example.com",
    phone="555-1234"
).dict()

# Query JSONB
session.query(Provider).filter(
    Provider.contact_info['email'].astext == 'doctor@example.com'
)
```

---

## ADR-008: Documentation Standards from Day 1

**Date**: 2025-11-04
**Status**: ✅ Accepted
**Deciders**: User, Claude Code
**Related**: ADR-001

### Context

**Key learning from CME Tracker**:
> "The comprehensive documentation system became a key success factor"

**What worked in old repo**:
- DOCUMENTATION-STANDARDS.md with templates
- Three living logs: ISSUES_LOG, CHANGES_LOG, KNOWLEDGE_BASE
- YAML frontmatter with CST timezone
- AI agent enforcement via .cursorrules and CLAUDE.md
- Pre-commit hooks for validation

**Result**: Fast debugging, no lost learnings, complete audit trail.

### Decision

**Implement proven documentation system immediately:**

1. **Create DOCUMENTATION-STANDARDS.md** before writing code
2. **Create three living logs** on day 1:
   - `ISSUES_LOG.md` - Searchable error patterns and solutions
   - `CHANGES_LOG.md` - Session-based change tracking
   - `KNOWLEDGE_BASE.md` - Tool updates, learnings, protected resources

3. **Enforce standards via AI agents**:
   - `.cursorrules` for Cursor AI
   - `CLAUDE.md` for Claude Code (auto-loading)

4. **Use consistent formats**:
   - Timezone: ALWAYS CST (Central Standard Time)
   - Filename: `[CATEGORY]-YYYY-MM-DD-HHhMM-[TOPIC].md`
   - YAML frontmatter for all documents

5. **Implement pre-commit hooks** for validation

### Rationale

1. **Proven system** - Worked exceptionally well in CME Tracker
2. **Search before fixing** - Saves hours of debugging time
3. **AI consistency** - Both Cursor and Claude follow same rules
4. **Audit trail** - Complete change history for HIPAA
5. **Knowledge preservation** - No lost context

### Consequences

**Positive:**
- ✅ Faster debugging (search ISSUES_LOG first)
- ✅ Complete audit trail for compliance
- ✅ AI agents enforce standards automatically
- ✅ Professional, maintainable documentation
- ✅ No duplicate problem-solving

**Negative:**
- ❌ Overhead of maintaining documentation
- ❌ Learning curve for documentation standards
- ❌ Pre-commit hooks slow down commits slightly

**Mitigation:**
- Make documentation part of "done" definition
- Provide templates for common doc types
- Clear examples in DOCUMENTATION-STANDARDS.md
- Fast pre-commit hooks (< 5 seconds)

### Implementation Priority

**Phase 1A** (highest priority):
- Create DOCUMENTATION-STANDARDS.md
- Create ISSUES_LOG.md, CHANGES_LOG.md, KNOWLEDGE_BASE.md
- Set up .cursorrules and CLAUDE.md
- Configure pre-commit hooks

---

## ADR-009: Technology Stack Research Before Build

**Date**: 2025-11-04
**Status**: ✅ Accepted
**Deciders**: User, Claude Code
**Related**: ADR-001

### Context

**Current stack from CME Tracker**:
- Backend: FastAPI (Python), SQLAlchemy, PostgreSQL
- Frontend: Next.js 14, React 19, TypeScript, Tailwind
- Infrastructure: Docker Compose, AWS

**Considerations**:
- Tools have evolved (2024-2025)
- TypeScript full-stack gaining popularity
- New ORMs with better type safety
- Modern auth solutions available

**User's statement**:
> "I will do research on better tools options while you build phase 1"

### Decision

**Research modern alternatives before committing to stack:**

**Phase 1 approach**:
- User researches alternatives during governance build
- Claude Code builds governance infrastructure (stack-agnostic)
- Decide on final stack together after research

**Research areas**:
1. Backend: FastAPI vs Django Ninja vs NestJS (TypeScript) vs Go
2. ORM: SQLAlchemy vs Prisma vs Drizzle ORM
3. Auth: Custom JWT vs Auth.js vs Supertokens vs WorkOS
4. Frontend: Next.js 15 vs Remix vs SvelteKit
5. State management: Context vs Zustand vs Jotai
6. Components: shadcn/ui vs Headless UI vs Ark UI

**Criteria**:
- HIPAA compliance features
- Strong TypeScript support
- Production-ready and maintained
- Open-source preferred
- Cost-effective

### Rationale

1. **Fresh start** - Opportunity to use modern tools
2. **Technology evolves** - 2025 best practices may differ from 2024
3. **Type safety matters** - Full-stack TypeScript worth considering
4. **User input** - Non-technical user can research with AI assistance
5. **Avoid regret** - Better to decide upfront than migrate later

### Consequences

**Positive:**
- ✅ Use 2025 best practices
- ✅ Consider modern alternatives
- ✅ User involvement in technical decisions
- ✅ Potential for better type safety
- ✅ Opportunity to improve on old stack

**Negative:**
- ❌ Delays feature development slightly
- ❌ Risk of analysis paralysis
- ❌ Unknown tools have learning curve
- ❌ Migration harder if wrong choice

**Mitigation:**
- Time-box research (Phase 1 duration: 2-3 hours)
- Proven stack (CME Tracker) as fallback
- Focus on HIPAA compliance as primary criterion
- Start with governance (stack-agnostic)

### Open Questions (To Be Resolved)

1. FastAPI vs NestJS? (Python vs TypeScript backend)
2. SQLAlchemy vs Prisma? (ORM choice affects type safety)
3. Custom JWT vs managed auth? (Build vs buy)
4. Next.js 15 vs alternatives? (Server-side rendering needs)
5. Full-stack TypeScript vs Python/TypeScript split?

---

## ADR-010: Governance Infrastructure First

**Date**: 2025-11-04
**Status**: ✅ Accepted
**Deciders**: User, Claude Code
**Related**: ADR-003

### Context

**Multi-agent development requires coordination**:
- Three AI agents working in parallel
- Risk of conflicts and breaking changes
- Need for transparency and accountability

**User's goal**: Safe, coordinated parallel development.

### Decision

**Build governance infrastructure BEFORE feature development:**

**Phase 1: Governance (BEFORE any features)**
- Orchestration system (.orchestration/)
- AI agent configs (.ai/agents/)
- Documentation standards
- Governance dashboard backend
- Sync checker validation

**Phase 2+: Feature development with governance in place**

### Rationale

1. **Safety first** - Guardrails before parallel work
2. **Clear ownership** - Define boundaries upfront
3. **Automated validation** - Catch issues early
4. **Audit trail** - Track all changes from start
5. **HIPAA compliance** - Governance required for PHI handling

### Consequences

**Positive:**
- ✅ Safe parallel development from start
- ✅ Clear agent responsibilities
- ✅ Automatic conflict detection
- ✅ Complete audit trail
- ✅ Confidence in multi-agent work

**Negative:**
- ❌ Delays feature development by 2-3 hours
- ❌ Overhead of governance system
- ❌ Complexity upfront

**Mitigation:**
- Time investment pays off in faster parallel development
- Governance prevents costly conflicts later
- Automated validation reduces manual work

### Implementation

**Phase 1B deliverables**:
- `.orchestration/AGENT-OWNERSHIP.yaml`
- `.orchestration/CONTRACT-VERSIONS.yaml`
- `.orchestration/SYNC-CHECK.py`
- `.ai/agents/` (5 config files)
- `docs/governance/` (3 tracking files)
- Backend governance API endpoint

---

## ADR-011: Session Management During Development

**Date**: 2025-11-04
**Status**: ✅ Accepted
**Deciders**: User, Claude Code
**Related**: ADR-012

### Context

**Initial plan**: Close current folder, create new repo location, then open new folder.

**User's concern**:
> "is there any harm to keep this folder open for now because it will close out the editor and your memory will be lost"

**Critical insight**: Closing folder would:
- End Claude Code session
- Lose conversation context
- Lose detailed planning in memory
- Force re-explaining everything

### Decision

**Keep current folder open during Phase 1:**

**Approach**:
1. Keep `cme-tracker` folder open (preserves session)
2. Create `CredentialMate/` subdirectory in OneDrive location directly
3. Build Phase 1 with full context maintained
4. After Phase 1 complete, can open new folder if needed

**Paths**:
- Current: `C:\Users\mylai\CascadeProjects\cme-tracker\` (stay open)
- New project: `C:\Users\mylai\OneDrive - Delightful Healthcare\CredentialMate\` (create here)

### Rationale

1. **Preserve context** - Conversation history retained
2. **Allow questions** - User can ask during work
3. **No interruption** - Smooth workflow
4. **Efficiency** - No session restart overhead

### Consequences

**Positive:**
- ✅ Full context maintained
- ✅ User can monitor progress
- ✅ Questions answered immediately
- ✅ No wasted explanation time

**Negative:**
- ❌ Two project folders visible (minor)
- ❌ Must remember context when switching

**Mitigation:**
- Clear path to new project in OneDrive
- Old folder ignored during new work

---

## ADR-012: Conversation Preservation Priority

**Date**: 2025-11-04
**Status**: ✅ Accepted
**Deciders**: User, Claude Code
**Related**: ADR-008

### Context

**User's concern**:
> "one last thing, what about preserving all this great conversation, I dont have a way to export the conversation"

**Critical issue**:
- This conversation contains invaluable planning context
- User has no built-in export feature
- If session ends, context could be lost
- Difficult to recreate this level of detail

### Decision

**Create comprehensive written documentation FIRST:**

**Phase 1A (NEW highest priority)**: Conversation preservation
- 10 planning documents capturing all context
- Complete transcript of planning session
- Comprehensive lessons learned
- All architecture decisions
- HIPAA strategy
- AI orchestration design
- Business requirements
- Tech stack rationale
- Deployment strategy
- Implementation roadmap

**Before Phase 1B**: Ensure zero context loss.

### Rationale

1. **Irreplaceable context** - This conversation took hours
2. **No export feature** - Must preserve manually
3. **Future onboarding** - New agents/developers need context
4. **HIPAA audit** - Decision rationale documented
5. **Safety net** - If session crashes, nothing lost

### Consequences

**Positive:**
- ✅ Complete context preserved
- ✅ Multiple redundancy layers
- ✅ Future-proof documentation
- ✅ Onboarding becomes easy
- ✅ Decision rationale captured

**Negative:**
- ❌ 30 minutes upfront time
- ❌ Comprehensive docs to write

**Mitigation:**
- Time well-spent (prevents hours of re-explanation)
- Use previous conversation summary as base
- Focus on decisions and rationale

### Implementation

**10 documents created in Phase 1A**:
1. Complete conversation transcript
2. Comprehensive lessons learned
3. Architecture decisions (this document)
4. HIPAA compliance strategy
5. AI orchestration design
6. Business requirements
7. Tech stack rationale
8. Deployment strategy
9. Implementation roadmap
10. Planning docs index

**Result**: Zero context loss guaranteed.

---

## Summary of Decisions

### Core Architecture
- ✅ ADR-001: Fresh start (no old code)
- ✅ ADR-002: PostgreSQL only
- ✅ ADR-006: NPI-centric database
- ✅ ADR-007: JSONB extensibility

### Security & Compliance
- ✅ ADR-004: AWS Bedrock for AI
- ✅ ADR-005: AWS infrastructure (HIPAA)

### Development Process
- ✅ ADR-003: Multi-agent orchestration
- ✅ ADR-008: Documentation standards
- ✅ ADR-010: Governance first

### Project Management
- ✅ ADR-009: Technology research before build
- ✅ ADR-011: Session management
- ✅ ADR-012: Conversation preservation

---

## Document Metadata

**File**: `02-ARCHITECTURE-DECISIONS.md`
**Type**: Living document
**Created**: 2025-11-04
**Status**: Active
**Purpose**: Record all major technical decisions with rationale
**Related Docs**: All planning documents

---

**Note**: This document will be updated as new architecture decisions are made during CredentialMate development.
