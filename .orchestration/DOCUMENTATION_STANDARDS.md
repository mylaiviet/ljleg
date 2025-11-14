# Documentation Standards for CredentialMate

**Version:** 1.0
**Last Updated:** 2025-11-11
**Applies To:** All development sessions

---

## Session Tracking (MANDATORY)

### Every Code File Must Include Session ID

**Migration files:**
```python
"""migration_description

Revision ID: <generated>
Revises: <parent>
Create Date: 2025-11-11 <time>

Session ID: 20251111-HHMMSS
Agent: Agent Name (Specialization)
Task: TASK-ID - Brief description

<Detailed description>
"""
```

**Python modules:**
```python
"""
Module description.

Author: Agent Name (Specialization)
Session: 20251111-HHMMSS
Task: TASK-ID
Compliance: HIPAA 45 CFR 164.xxx
"""
```

---

## Docstring Standards

### Functions/Methods
```python
def function_name(arg1: type, arg2: type) -> return_type:
    """
    One-line summary.

    Detailed description of what this function does and why it exists.

    Args:
        arg1: Description of arg1
        arg2: Description of arg2

    Returns:
        Description of return value

    Raises:
        ErrorType: When this error occurs

    HIPAA Compliance:
        - 45 CFR 164.xxx: Specific requirement met

    Performance:
        - <10ms typical execution time

    Example:
        >>> function_name("test", 123)
        "result"
    """
```

### Classes
```python
class ClassName:
    """
    One-line summary.

    Detailed description of class purpose and usage.

    Attributes:
        attr1: Description
        attr2: Description

    HIPAA Compliance:
        - Requirement details

    Usage:
        >>> obj = ClassName()
        >>> obj.method()
    """
```

---

## Commit Message Standards

### Format
```
[Session: SESSION-ID] [Task: TASK-ID] Short description (50 chars)

Detailed description of changes (wrap at 72 characters).
Explain WHY, not just WHAT.

TDD Approach:
- RED: Created test_feature.py (N tests)
- GREEN: Implemented feature to pass tests
- REFACTOR: Optimized performance, added documentation

Test Results:
- test_feature.py: N/N PASS
- test_integration.py: N/N PASS
- Coverage: XX% (target: 80%)

HIPAA Compliance:
- ✅ 45 CFR 164.xxx: Requirement met
- ✅ Performance: <XXms requirement met

Files Created:
- path/to/file.py (N lines)

Files Modified:
- path/to/file.py (+N/-M lines)

Closes: ISSUE-ID

🤖 Generated with [Claude Code](https://claude.com/claude-code)

Co-Authored-By: Claude <noreply@anthropic.com>
```

### Commit Types
- `[Bug Fix]` - Fixes a bug
- `[Feature]` - New feature
- `[Refactor]` - Code refactoring
- `[Docs]` - Documentation only
- `[Tests]` - Test additions/changes
- `[Migration]` - Database migration
- `[Integration]` - Integration work

---

## Knowledge Base Documents

Create `KB-XXX-<topic>.md` for reusable knowledge:

```markdown
# KB-XXX: Topic Title

**Created:** YYYY-MM-DD
**Session:** SESSION-ID
**Agent:** Agent Name
**Tags:** tag1, tag2, tag3

## Problem
What problem does this solve?

## Solution
Step-by-step solution.

## Code Examples
Reusable code snippets.

## Testing Strategy
How to test this pattern.

## Lessons Learned
- Key insight 1
- Key insight 2

## Related Documents
- KB-YYY: Related topic
- Link to external resource
```

### When to Create KB Documents
- Solved a tricky problem
- Discovered a pattern worth reusing
- Found a gotcha that others should know
- Implemented a HIPAA compliance pattern
- Optimized a performance issue

---

## Migration Documentation

### Migration File Header (MANDATORY)
```python
"""migration_name

Revision ID: <alembic-generated>
Revises: <parent-revision>
Create Date: <timestamp>

Session ID: <session-id>
Agent: <agent-name>
Task: <task-id> - <description>

CRITICAL: <Critical information about this migration>

Changes:
1. <Change description>
2. <Change description>

TESTING:
- Run test_file.py before/after
- Expected: X/X tests PASS

ROLLBACK SAFETY:
- <Reversibility notes>
- <Data safety notes>
"""
```

---

## Code Comments

### When to Comment
- **DO:** Explain WHY, not WHAT
- **DO:** Document HIPAA compliance requirements
- **DO:** Explain non-obvious algorithms
- **DO:** Note performance considerations
- **DON'T:** Comment obvious code
- **DON'T:** Leave commented-out code

### HIPAA Compliance Comments
```python
# HIPAA 45 CFR 164.312(b): Audit Controls
# Must log ALL PHI access events with timestamp, user, action
audit_service.log_phi_access(...)
```

### Performance Comments
```python
# Performance: <50ms for 1M+ records
# Uses composite index (timestamp, phi_accessed)
query = db.query(AuditLog).filter(...)
```

---

## README Updates

When adding new features, update relevant README sections:
- Installation steps (if dependencies added)
- Configuration (if new env vars needed)
- Usage examples
- API documentation

---

## Inline Documentation

### Type Hints (MANDATORY)
```python
def process_user(
    user_id: UUID,
    action: str,
    metadata: Optional[Dict[str, Any]] = None
) -> AuditLog:
    """Process user action."""
    pass
```

### Constants
```python
# HIPAA requirement: 15-minute inactivity timeout
INACTIVITY_TIMEOUT_MS = 15 * 60 * 1000

# Performance target: <50ms for compliance queries
AUDIT_QUERY_TIMEOUT_MS = 50
```

---

## Documentation Checklist

Before committing, verify:
- [ ] All functions have docstrings
- [ ] Session ID in file headers
- [ ] Commit message follows standards
- [ ] HIPAA compliance documented
- [ ] Performance notes included
- [ ] Examples provided for complex code
- [ ] KB document created (if applicable)
- [ ] README updated (if needed)

---

## Tools

### Generate docstring template
```python
# In VS Code: Use autoDocstring extension
# In PyCharm: Alt+Enter on function name
```

### Validate commit messages
```bash
# Use commitlint or custom script
git log --oneline -1 | grep "\[Session:"
```

### Check documentation coverage
```bash
# Use interrogate
pip install interrogate
interrogate -v app/
```

---

## Resources

- Google Python Style Guide: https://google.github.io/styleguide/pyguide.html
- NumPy Docstring Guide: https://numpydoc.readthedocs.io/
- Conventional Commits: https://www.conventionalcommits.org/
