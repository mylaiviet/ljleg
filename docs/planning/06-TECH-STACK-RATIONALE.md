# Technology Stack Rationale & Research

**Project**: CredentialMate
**Date**: 2025-11-04
**Status**: Research phase - Final stack TBD
**Purpose**: Document technology choices and alternatives considered

---

## Executive Summary

**Current Status**: Technology stack NOT finalized

**Approach**:
- User researching alternatives during Phase 1
- Claude Code documenting known options and trade-offs
- Final decision to be made together after research complete

**Baseline** (from CME Tracker):
- Backend: FastAPI (Python), SQLAlchemy, PostgreSQL
- Frontend: Next.js 14, React, TypeScript, Tailwind
- Infrastructure: Docker Compose, AWS

**Open for Evaluation**:
- Full-stack TypeScript (NestJS backend) vs Python/TypeScript split
- Prisma (TypeScript ORM) vs SQLAlchemy (Python)
- Managed auth (Auth.js, Supertokens) vs custom JWT
- Alternative frontend frameworks
- Modern state management solutions

---

## Decision Framework

### Key Criteria (in priority order)

1. **HIPAA Compliance** (Must-have)
   - Audit logging capabilities
   - Encryption support
   - BAA availability (for managed services)
   - Proven security track record

2. **Type Safety** (High priority)
   - End-to-end type safety (database → API → frontend)
   - Catch errors at compile time, not runtime
   - Better IDE support and refactoring

3. **Developer Experience** (High priority)
   - Modern tooling and ecosystem
   - Good documentation
   - Active community
   - AI agent familiarity

4. **Production-Ready** (Must-have)
   - Actively maintained
   - Stable releases
   - Enterprise adoption
   - Clear upgrade path

5. **Cost-Effective** (Important)
   - Open-source preferred
   - Self-hosting option
   - Reasonable pricing for managed services

6. **Performance** (Important but not critical for MVP)
   - Adequate for 30-500 users initially
   - Clear scaling path
   - Good benchmarks

---

## Backend Options

### Option A: FastAPI (Python) - Baseline

**What it is**: Modern Python web framework with automatic OpenAPI docs

**Pros**:
- ✅ Familiar from CME Tracker experience
- ✅ Excellent async support
- ✅ Auto-generated API documentation (OpenAPI/Swagger)
- ✅ Pydantic for request/response validation
- ✅ Type hints (Python 3.11+)
- ✅ Fast development with Python
- ✅ Rich ecosystem (boto3 for AWS, many libraries)
- ✅ Good for AI/ML integration (if needed later)

**Cons**:
- ❌ Python type system less strict than TypeScript
- ❌ No compile-time type checking
- ❌ ORM (SQLAlchemy) less type-safe than Prisma
- ❌ Separate language from frontend (context switching)

**HIPAA**: ✅ No issues, full control over security implementation

**Verdict**: **Solid choice, proven in CME Tracker**

---

### Option B: NestJS (TypeScript) - Alternative

**What it is**: Progressive Node.js framework, inspired by Angular

**Pros**:
- ✅ Full-stack TypeScript (same language as frontend)
- ✅ Excellent TypeScript support
- ✅ Dependency injection (testability)
- ✅ Built-in support for validation, guards, interceptors
- ✅ Modular architecture (scales well)
- ✅ Can use Prisma for type-safe database access
- ✅ Large enterprise adoption

**Cons**:
- ❌ Less familiar (new learning curve)
- ❌ More boilerplate than FastAPI
- ❌ Heavier framework (more opinionated)
- ❌ AWS SDK (Node) less familiar than boto3 (Python)

**HIPAA**: ✅ No issues, full control

**Verdict**: **Worth considering for full-stack TypeScript benefits**

---

### Option C: Django + Django Ninja - Alternative

**What it is**: Django with FastAPI-style endpoints (Django Ninja)

**Pros**:
- ✅ Django's mature ecosystem (auth, admin, ORM)
- ✅ Django Ninja adds FastAPI-like experience
- ✅ Built-in admin panel (useful for early development)
- ✅ Excellent documentation
- ✅ Proven at scale

**Cons**:
- ❌ Heavier than FastAPI (more batteries included)
- ❌ Django ORM less flexible than SQLAlchemy
- ❌ Async support less mature than FastAPI
- ❌ More opinionated (less flexibility)

**HIPAA**: ✅ No issues

**Verdict**: **Overkill for CredentialMate, FastAPI better fit**

---

### Recommendation: FastAPI vs NestJS

**If prioritizing**:
- **Speed to MVP**: FastAPI (familiar, fast development)
- **Type safety**: NestJS (end-to-end TypeScript)
- **Team TypeScript preference**: NestJS
- **AI/ML features**: FastAPI (better Python ML libraries)

**My leaning**: **FastAPI** (proven, familiar, faster to MVP)

**But**: Open to NestJS if user research shows strong TypeScript preference

---

## Database ORM Options

### Option A: SQLAlchemy (Python) - Baseline

**What it is**: Mature Python ORM with comprehensive features

**Pros**:
- ✅ Familiar from CME Tracker
- ✅ Extremely powerful and flexible
- ✅ Excellent PostgreSQL support
- ✅ Supports complex queries and relationships
- ✅ Alembic for migrations (proven)
- ✅ Large ecosystem and community

**Cons**:
- ❌ Less type-safe than Prisma
- ❌ No compile-time query validation
- ❌ Manual type annotations needed
- ❌ Can be verbose

**Verdict**: **Solid, proven choice**

---

### Option B: Prisma (TypeScript) - Alternative

**What it is**: Next-generation ORM with excellent TypeScript support

**Pros**:
- ✅ Excellent TypeScript integration
- ✅ Type-safe database access (compile-time errors)
- ✅ Auto-generated types from schema
- ✅ Great developer experience
- ✅ Built-in migrations
- ✅ Prisma Studio (database GUI)
- ✅ Growing rapidly, strong momentum

**Cons**:
- ❌ Requires TypeScript backend (NestJS, not FastAPI)
- ❌ Less mature than SQLAlchemy
- ❌ Can be slow for complex queries
- ❌ Limited to supported databases (PostgreSQL OK)

**Verdict**: **Excellent if using NestJS, not an option with FastAPI**

---

### Option C: Drizzle ORM (TypeScript) - Alternative

**What it is**: Lightweight TypeScript ORM, SQL-like syntax

**Pros**:
- ✅ Lightweight (closer to SQL)
- ✅ Excellent TypeScript support
- ✅ Fast (less abstraction overhead)
- ✅ Flexible (write raw SQL when needed)

**Cons**:
- ❌ Less mature than Prisma or SQLAlchemy
- ❌ Smaller community
- ❌ Requires TypeScript backend

**Verdict**: **Interesting but less proven than Prisma**

---

### Recommendation: SQLAlchemy vs Prisma

**If using FastAPI**: SQLAlchemy (only option)
**If using NestJS**: Prisma (best TypeScript experience)

**Decision depends on backend choice** (FastAPI vs NestJS)

---

## Frontend Options

### Option A: Next.js 15 (App Router) - Baseline

**What it is**: React framework with SSR, excellent DX

**Pros**:
- ✅ Proven in CME Tracker
- ✅ Excellent developer experience
- ✅ Server-side rendering (SSR) for SEO
- ✅ App Router (modern, improved from Pages Router)
- ✅ Built-in API routes (could host simple endpoints)
- ✅ Vercel deployment (easy, though we'll use AWS)
- ✅ Large ecosystem and community

**Cons**:
- ❌ Can be complex (many features)
- ❌ Build times can be slow with large apps
- ❌ Frequent breaking changes between major versions

**Verdict**: **Excellent choice, industry standard**

---

### Option B: Remix - Alternative

**What it is**: Full-stack React framework, emphasizes web fundamentals

**Pros**:
- ✅ Simpler mental model than Next.js
- ✅ Better form handling (progressive enhancement)
- ✅ Nested routing
- ✅ Fewer client-side JavaScript (faster)
- ✅ Growing adoption

**Cons**:
- ❌ Smaller ecosystem than Next.js
- ❌ Less familiar
- ❌ Fewer ready-made templates/examples
- ❌ Acquired by Shopify (uncertain future direction)

**Verdict**: **Interesting but Next.js safer bet**

---

### Option C: SvelteKit - Alternative

**What it is**: Framework built on Svelte (different paradigm from React)

**Pros**:
- ✅ Simpler than React (less boilerplate)
- ✅ Excellent performance
- ✅ Great developer experience
- ✅ Built-in state management

**Cons**:
- ❌ Completely different from React (no component reuse)
- ❌ Smaller ecosystem
- ❌ Less corporate backing
- ❌ Fewer AI agents familiar with Svelte

**Verdict**: **Interesting but risky for AI agent development**

---

### Recommendation: Stick with Next.js 15

**Reasons**:
- Proven in CME Tracker
- Cursor AI very familiar with React/Next.js
- Large ecosystem of components
- Safe, industry-standard choice

**No strong reason to switch**

---

## Authentication Options

### Option A: Custom JWT - Baseline

**What CME Tracker used**: Custom JWT with python-jose

**Pros**:
- ✅ Full control
- ✅ No external dependencies
- ✅ Proven in CME Tracker
- ✅ Simple for basic auth

**Cons**:
- ❌ Must implement refresh tokens, password reset, MFA
- ❌ Security responsibility on us
- ❌ More code to maintain

**Verdict**: **Works, but more maintenance**

---

### Option B: Auth.js (NextAuth v5) - Alternative

**What it is**: Authentication for Next.js apps

**Pros**:
- ✅ Handles: login, signup, password reset, MFA, OAuth
- ✅ Integrates with Next.js (same language)
- ✅ Database session storage (or JWT)
- ✅ Well-maintained, large community

**Cons**:
- ❌ Primarily for Next.js (backend would need separate auth)
- ❌ Some complexity in setup
- ❌ May be overkill for simple use case

**Verdict**: **Good for frontend, but backend still needs separate solution**

---

### Option C: Supertokens - Alternative

**What it is**: Open-source authentication with backend + frontend SDKs

**Pros**:
- ✅ Open-source, self-hostable
- ✅ Backend SDKs (Python, Node.js)
- ✅ Frontend SDKs (React)
- ✅ Handles: sessions, MFA, password reset
- ✅ HIPAA-compliant (self-hosted)

**Cons**:
- ❌ Additional service to manage
- ❌ Learning curve
- ❌ Less familiar to AI agents

**Verdict**: **Interesting, but adds complexity**

---

### Option D: WorkOS - Alternative

**What it is**: Enterprise authentication platform

**Pros**:
- ✅ Handles: SSO, SAML, directory sync
- ✅ Enterprise features (good for future)
- ✅ Well-maintained

**Cons**:
- ❌ Paid service (~$50/month+)
- ❌ Requires BAA for HIPAA (available but adds cost)
- ❌ External dependency

**Verdict**: **Overkill for MVP, maybe for enterprise tier later**

---

### Recommendation: Custom JWT for MVP

**Reasons**:
- Proven in CME Tracker
- Simple for MVP (no SSO needed initially)
- Full control for HIPAA compliance
- Can migrate to managed auth later if needed

**Future**: Consider Supertokens or WorkOS for enterprise features

---

## State Management (Frontend)

### Option A: React Context - Baseline

**Pros**:
- ✅ Built into React
- ✅ No extra dependencies
- ✅ Simple for small apps

**Cons**:
- ❌ Can cause unnecessary re-renders
- ❌ Not ideal for large apps
- ❌ No devtools

**Verdict**: **Sufficient for MVP**

---

### Option B: Zustand - Alternative

**What it is**: Lightweight state management library

**Pros**:
- ✅ Very simple API
- ✅ No boilerplate
- ✅ Good performance
- ✅ Devtools support
- ✅ Tiny bundle size

**Cons**:
- ❌ Another dependency

**Verdict**: **Better than Context, worth considering**

---

### Option C: TanStack Query (React Query) - Alternative

**What it is**: Server state management library

**Pros**:
- ✅ Excellent for API data fetching
- ✅ Automatic caching and refetching
- ✅ Optimistic updates
- ✅ Industry standard for server state

**Cons**:
- ❌ Doesn't handle client-side state
- ❌ Learning curve

**Verdict**: **Excellent for API data, use WITH Zustand for client state**

---

### Recommendation: Zustand + TanStack Query

**Combination**:
- Zustand for UI state (sidebar open, current tab, etc.)
- TanStack Query for server data (providers, licenses, CME activities)

**Benefits**: Best of both worlds, industry best practice

---

## UI Component Libraries

### Option A: shadcn/ui (Radix + Tailwind)

**What it is**: Copy-paste components, not an npm package

**Pros**:
- ✅ Full control (own the code)
- ✅ Excellent accessibility (Radix primitives)
- ✅ Tailwind styling (customizable)
- ✅ Beautiful out of the box
- ✅ Growing rapidly in popularity

**Cons**:
- ❌ Must copy-paste (not versioned package)
- ❌ Updates require manual copying

**Verdict**: **Excellent choice, modern best practice**

---

### Option B: Headless UI (Tailwind team)

**Pros**:
- ✅ Official Tailwind components
- ✅ Excellent accessibility
- ✅ npm package (versioned)

**Cons**:
- ❌ Less comprehensive than shadcn/ui
- ❌ Need to style everything yourself

**Verdict**: **Good, but shadcn/ui more complete**

---

### Recommendation: shadcn/ui

**Reasons**:
- Industry momentum
- Beautiful defaults
- Great accessibility
- Cursor AI familiar with it

---

## Infrastructure

### Already Decided: AWS with HIPAA BAA

**Services**:
- EC2 (application)
- RDS PostgreSQL (database)
- S3 (documents)
- Bedrock (AI)
- SES (email)
- CloudWatch (monitoring)
- CloudTrail (audit)

**Automation**: Terraform for Infrastructure as Code

**No alternatives considered** (HIPAA compliance requirement)

---

## Final Recommendations (Pending User Research)

### Recommended Stack

**Backend**:
- FastAPI (Python 3.11+)
- SQLAlchemy 2.0
- Alembic migrations
- Custom JWT authentication
- boto3 for AWS services

**Frontend**:
- Next.js 15 (App Router)
- React 19
- TypeScript
- Tailwind CSS
- shadcn/ui components
- Zustand (client state)
- TanStack Query (server state)

**Database**:
- PostgreSQL 15+
- JSONB for extensibility
- pgvector for ML features (future)

**Infrastructure**:
- Docker Compose (local dev)
- AWS (EC2, RDS, S3, Bedrock, etc.)
- Terraform
- GitHub Actions (CI/CD)

**Why**: Proven, familiar, fastest to MVP, HIPAA-compliant

---

### Alternative Stack (If Full-Stack TypeScript Preferred)

**Backend**:
- NestJS (TypeScript)
- Prisma (ORM)
- Passport (authentication)
- AWS SDK for JavaScript

**Frontend**: Same as above

**Trade-off**: Better type safety, slower to MVP (learning curve)

---

## Open Questions for User Research

1. **Backend language**: Python (FastAPI) vs TypeScript (NestJS)?
2. **Value of full-stack TypeScript**: Worth the learning curve?
3. **ORM**: SQLAlchemy (Python) vs Prisma (TypeScript)?
4. **Authentication**: Custom JWT vs managed (Supertokens)?
5. **State management**: Context vs Zustand + TanStack Query?

**Next Step**: User shares research findings, we decide together

---

## Document Metadata

**File**: `06-TECH-STACK-RATIONALE.md`
**Type**: Living document
**Created**: 2025-11-04
**Status**: Research phase (TBD)
**Purpose**: Document technology choices and alternatives
**Related Docs**: 02-ARCHITECTURE-DECISIONS.md (ADR-009)

---

This document will be updated once final technology stack is decided after user research.
