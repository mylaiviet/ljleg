# Documentation Standards

**Project**: CredentialMate
**Purpose**: Enforce consistent, high-quality documentation across all AI agents
**Last Updated**: 2025-11-04

---

## Why Documentation Standards Matter

**Lesson from CME Tracker** (Issue 15 from 01-LESSONS-LEARNED.md):
> "Living documentation system (ISSUES_LOG.md, CHANGES_LOG.md, KNOWLEDGE_BASE.md) was exceptional. It prevented repeated mistakes, provided historical context, and enabled AI agents to learn from past issues."

**Key Benefits**:
1. **Zero Context Loss**: Every decision, issue, and change is documented
2. **Prevent Repeated Mistakes**: Search past issues before creating new solutions
3. **Enable AI Coordination**: Agents can understand what others have done
4. **Historical Context**: Know why decisions were made
5. **Faster Onboarding**: New team members can get up to speed quickly

---

## Required Documentation Files

All AI agents **MUST** maintain these files:

### 1. ISSUES_LOG.md
**Purpose**: Document every issue encountered and how it was solved

**Location**: Project root

**Update Frequency**: Immediately when issue is encountered

**Format**:
```markdown
## ISSUE-[NUMBER]: [Brief Description]

**Date**: YYYY-MM-DD HH:MM CST
**Agent**: [Agent Name]
**Module**: [Module Name]
**Severity**: [Critical / High / Medium / Low]

### Problem
[Detailed description of the issue]

### Error Message
```
[Exact error message if applicable]
```

### Root Cause
[What caused this issue]

### Solution
[How it was fixed]

### Prevention Strategy
[How to prevent this in the future]

### Related Issues
- ISSUE-[NUMBER] (if applicable)

### Related Files
- path/to/file1.py
- path/to/file2.tsx
```

**Example**:
```markdown
## ISSUE-001: JWT Token Subject Type Error

**Date**: 2025-11-04 10:30 CST
**Agent**: Claude Code
**Module**: auth
**Severity**: High

### Problem
JWT token creation failing with error: "Expected str, got int"

### Error Message
```
TypeError: Expected str, got int for 'sub' claim
```

### Root Cause
User ID (integer) was passed directly to JWT encoder instead of converting to string

### Solution
Convert user_id to string before creating JWT token:
```python
token = create_jwt({"sub": str(user.id)})
```

### Prevention Strategy
- Add type hints to JWT creation function
- Add validation in Pydantic schema
- Document JWT payload format in API-CONTRACT.md

### Related Files
- backend/app/core/security.py
```

---

### 2. CHANGES_LOG.md
**Purpose**: Document every code change made by AI agents

**Location**: Project root

**Update Frequency**: Immediately after making changes (before committing)

**Format**:
```markdown
## [YYYY-MM-DD HH:MM CST] - [Agent Name]

### [Feature/Bug/Refactor]: [Brief Description]

**Module**: [Module Name]
**Branch**: [Branch Name]
**Status**: [In Progress / Completed]

**Files Changed**:
- `path/to/file1.py` - [What changed]
- `path/to/file2.tsx` - [What changed]

**Rationale**: [Why this change was made]

**Impact**: [What this affects]

**Breaking Changes**: [Yes/No - If yes, describe]

**Tests**: [Test status]

**Review**: [PR link or status]
```

**Example**:
```markdown
## [2025-11-04 10:45 CST] - Claude Code

### Feature: JWT Authentication

**Module**: auth
**Branch**: backend/auth-jwt
**Status**: Completed

**Files Changed**:
- `backend/app/core/security.py` - Added JWT creation and validation functions
- `backend/app/routers/auth.py` - Added login and registration endpoints
- `backend/app/models/user.py` - Added User model

**Rationale**: Implement secure JWT-based authentication for API endpoints

**Impact**: Enables user authentication for all modules

**Breaking Changes**: No (initial implementation)

**Tests**: Unit tests passing, integration tests passing

**Review**: PR #1 created, awaiting review
```

---

### 3. KNOWLEDGE_BASE.md
**Purpose**: Document patterns, best practices, and critical information

**Location**: Project root

**Update Frequency**: When new patterns or lessons are discovered

**Format**:
```markdown
## [Category]: [Topic]

**Date Added**: YYYY-MM-DD
**Agent**: [Agent Name]

### Description
[What this is about]

### When to Use
[When this pattern/knowledge applies]

### Example
[Code example or detailed explanation]

### Related
- ISSUE-[NUMBER]
- Other related knowledge base entries
```

**Example**:
```markdown
## Backend: SQLAlchemy Model Pattern

**Date Added**: 2025-11-04
**Agent**: Claude Code

### Description
Standard pattern for creating SQLAlchemy models with audit fields

### When to Use
Every database model should follow this pattern

### Example
```python
from sqlalchemy import Column, Integer, String, DateTime
from sqlalchemy.sql import func
from app.database import Base

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
```

### Related
- docs/planning/01-LESSONS-LEARNED.md (Issue 5: Schema Drift)
```

---

## Module-Level Documentation

Every module **MUST** have:

### MODULE-README.md
**Purpose**: Overview of module functionality, API contracts, and integration

**Location**: `modules/[module-name]/MODULE-README.md`

**Contents**:
```markdown
# [Module Name] Module

## Overview
[What this module does]

## Ownership
**Backend**: Claude Code
**Frontend**: Cursor AI
**Status**: [In Progress / Completed]

## Features
- [Feature 1]
- [Feature 2]

## API Endpoints
See [API-CONTRACT.md](./API-CONTRACT.md) for details.

## Database Models
- [Model 1]
- [Model 2]

## Integration Points
- [What other modules this depends on]
- [What other modules depend on this]

## Testing
- Unit tests: [Location]
- Integration tests: [Location]

## Known Issues
- [Link to ISSUES_LOG.md entries]

## Future Enhancements
- [Planned features]
```

---

### API-CONTRACT.md
**Purpose**: Define API endpoints, request/response formats, and versioning

**Location**: `modules/[module-name]/API-CONTRACT.md`

**Template**: See `.ai/agents/agent-handoff-rules.md` for complete template

**Key Sections**:
- Version and ownership
- Endpoint definitions (method, path, auth, request, response)
- TypeScript types (for frontend)
- Breaking changes log
- Integration tests

---

## Code Comments

### When to Comment

**Always comment**:
- Complex algorithms or business logic
- Non-obvious code ("Why" not "What")
- Security-critical code
- HIPAA compliance requirements
- Workarounds or temporary solutions

**Don't comment**:
- Self-explanatory code
- Obvious operations
- Redundant comments

### Comment Style

**Python (Backend)**:
```python
def calculate_cme_hours(activities: List[CMEActivity]) -> float:
    """
    Calculate total CME hours from activities.

    Note: State requirements may specify different calculation methods.
    Currently using simple sum, but future versions may need weighted calculations.

    Args:
        activities: List of CME activities

    Returns:
        Total CME hours as float

    Raises:
        ValueError: If activities contain invalid hour values
    """
    # Filter out activities with zero or negative hours (data quality issue)
    valid_activities = [a for a in activities if a.hours > 0]

    return sum(a.hours for a in valid_activities)
```

**TypeScript (Frontend)**:
```typescript
/**
 * Fetch CME activities for a user
 *
 * Note: This function handles pagination automatically and caches results.
 * Cache is invalidated when new activities are added.
 *
 * @param userId - The user ID
 * @returns Promise resolving to array of CME activities
 * @throws Error if API request fails
 */
async function fetchCMEActivities(userId: string): Promise<CMEActivity[]> {
  // Check cache first to avoid unnecessary API calls
  const cached = cmeCache.get(userId);
  if (cached && !isStale(cached)) {
    return cached.data;
  }

  // ... rest of implementation
}
```

---

## Git Commit Messages

### Format
```
[Agent] Category: Short description

Longer description if needed (max 72 chars per line).

Agent: [Agent Name]
Module: [Module Name]
Files: [Key files changed]
Closes: #[Issue Number]
Related: ISSUE-[NUMBER] from ISSUES_LOG.md
```

### Categories
- **Feature**: New functionality
- **Bug**: Bug fixes
- **Refactor**: Code improvements
- **Docs**: Documentation updates
- **Test**: Test additions/updates
- **Infra**: Infrastructure changes
- **Security**: Security-related changes

### Example
```
[Claude Code] Feature: JWT Authentication

Implement JWT-based authentication with secure token generation,
validation, and refresh token support.

Agent: Claude Code
Module: auth
Files: backend/app/core/security.py, backend/app/routers/auth.py
Closes: #1
Related: ISSUE-001 from ISSUES_LOG.md
```

---

## Documentation Review Checklist

Before committing code, verify:

- [ ] CHANGES_LOG.md updated with change details
- [ ] ISSUES_LOG.md updated (if issue encountered)
- [ ] KNOWLEDGE_BASE.md updated (if new pattern discovered)
- [ ] MODULE-README.md updated (if module changed)
- [ ] API-CONTRACT.md updated (if API changed)
- [ ] Code comments added for complex logic
- [ ] Git commit message follows format
- [ ] Related issues linked

---

## Enforcement

### Automated Checks (CI/CD)
- Verify CHANGES_LOG.md updated in each PR
- Check commit message format
- Validate documentation files exist

### Manual Reviews
- User reviews CHANGES_LOG.md regularly
- Agents cross-reference each other's documentation
- Weekly documentation health check

### Consequences of Non-Compliance
- PR blocked until documentation updated
- Agent asked to revise before proceeding
- Risk of repeated mistakes increases

---

## Documentation Standards Summary

### The 3 Sacred Files (Project Root)
1. **ISSUES_LOG.md** - Every issue encountered
2. **CHANGES_LOG.md** - Every code change made
3. **KNOWLEDGE_BASE.md** - Patterns and best practices

### Module Documentation
1. **MODULE-README.md** - Module overview
2. **API-CONTRACT.md** - API specification

### Code Documentation
1. **Docstrings** - For functions and classes
2. **Inline Comments** - For complex logic
3. **Git Commits** - Clear, structured messages

---

**Remember**: Documentation is not optional. It is the foundation of our multi-agent development system and the key to avoiding repeated mistakes.

See [docs/planning/01-LESSONS-LEARNED.md](docs/planning/01-LESSONS-LEARNED.md#issue-15) for why this matters.
