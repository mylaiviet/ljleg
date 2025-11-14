# TDD Standards for CredentialMate

**Version:** 1.0
**Last Updated:** 2025-11-11
**Applies To:** All development sessions

---

## Mandatory TDD Cycle

**ALL code changes MUST follow RED → GREEN → REFACTOR:**

### RED Phase: Write Failing Test First
```python
def test_new_feature():
    """Test description of what SHOULD work."""
    # This will FAIL initially
    result = new_feature()
    assert result == expected_value
```

### GREEN Phase: Minimum Code to Pass
```python
def new_feature():
    """Implement minimum code to make test pass."""
    return expected_value
```

### REFACTOR Phase: Improve Quality
- Add error handling
- Optimize performance
- Add documentation
- Improve readability

---

## Test Requirements

- **Coverage:** Minimum 80% for new code
- **All tests must pass** before committing
- **Test files committed WITH implementation** (same commit)
- **No code without tests, no tests without code**

### Test File Naming
- `test_<module_name>.py` for unit tests
- `test_integration_<feature>.py` for integration tests
- `test_e2e_<flow>.py` for end-to-end tests

### Test Class Naming
```python
class TestFeatureName:
    """Test description."""

    def test_specific_behavior(self):
        """Test one specific thing."""
        pass
```

---

## Running Tests

```bash
# Run specific test file
pytest tests/test_feature.py -v

# Run with coverage
pytest tests/test_feature.py -v --cov=app --cov-report=term-missing

# Run all tests
pytest tests/ -v

# Run only failed tests
pytest --lf -v
```

---

## Test Documentation

Each test must have:
- Clear docstring explaining what is tested
- Why it matters (HIPAA compliance, performance, etc.)
- Expected behavior

```python
def test_phi_accessed_flag_set_on_license_read(self):
    """
    Test that phi_accessed flag is TRUE when license endpoint accessed.

    HIPAA Requirement: 45 CFR 164.312(b) - Must track all PHI access

    Expected: When GET /api/licenses/{id} called, audit log created with
    phi_accessed=TRUE and phi_fields=['npi', 'license_number', 'name']
    """
    # Test implementation
```

---

## Performance Tests

Include performance assertions for critical paths:

```python
def test_encryption_performance(self):
    """Test encryption completes in <10ms per field."""
    import time
    start = time.time()
    for i in range(100):
        encrypt_field(f"test_{i}")
    avg_time = (time.time() - start) / 100
    assert avg_time < 0.01, f"Encryption took {avg_time*1000:.2f}ms"
```

---

## Integration Test Pattern

```python
class TestFeatureIntegration:
    """Test feature works end-to-end with database."""

    def test_full_workflow(self):
        """Test complete workflow from API to database."""
        db = SessionLocal()
        try:
            # Setup
            # Action
            # Verify
            pass
        finally:
            # Cleanup
            db.rollback()
            db.close()
```

---

## Enforcement

- **Pre-commit:** Tests must pass before commit allowed
- **CI/CD:** Tests run on all pull requests
- **Code Review:** Reviewers verify TDD was followed
- **Coverage Reports:** Generated on every test run

---

## Resources

- pytest docs: https://docs.pytest.org/
- Coverage.py: https://coverage.readthedocs.io/
- TDD by Example: https://www.oreilly.com/library/view/test-driven-development/0321146530/
