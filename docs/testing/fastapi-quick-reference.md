# FastAPI Testing Quick Reference

**Purpose**: Fast lookup guide for common testing patterns in FastAPI
**Last Updated**: 2025-11-05
**Based On**: ISSUE-005 (Upload API testing session)

---

## Problem: Tests Failing with 403 Forbidden

### Symptom
```python
assert response.status_code == 200
E   assert 403 == 200  # Getting 403 instead of expected 200
```

### Root Cause
Using `@patch` for FastAPI dependencies **doesn't work**. FastAPI's dependency injection system operates at the application level, not import level.

### Solution
Use `app.dependency_overrides` instead:

```python
from main import app
from app.core.security import get_current_user_id

# Define mock function
def mock_get_current_user_id():
    return "test-user-123"

# Override dependency globally
app.dependency_overrides[get_current_user_id] = mock_get_current_user_id

# Now all tests will use mock auth
client = TestClient(app)
```

---

## Problem: Testing Unauthorized Access (401)

### Symptom
Need to test that endpoint returns 401 when not authenticated, but global auth override prevents this.

### Solution
Temporarily replace override with 401 raiser:

```python
def test_unauthorized_access(self):
    # Define 401 raiser
    def raise_unauthorized():
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Temporarily override
    app.dependency_overrides[get_current_user_id] = raise_unauthorized

    # Test...
    response = client.get("/protected-endpoint")
    assert response.status_code == 401

    # Restore original mock
    app.dependency_overrides[get_current_user_id] = mock_get_current_user_id
```

---

## Problem: Integration Tests Using Real External Services

### Symptom
```
ERROR: An error occurred (ValidationException) when calling AWS...
```

Integration tests trying to call real AWS/database instead of mocks.

### Root Cause
Module-level service initialization:

```python
# app/routers/upload.py (module level)
document_parser = DocumentParserService()  # Uses real AWS!
```

### Solution
Replace module-level instance in test:

```python
def test_end_to_end_with_mock_service(self):
    import app.routers.upload as upload_module
    original_parser = upload_module.document_parser

    # Create mock instance
    mock_parser = DocumentParserService(use_mock=True)
    upload_module.document_parser = mock_parser

    try:
        # Run test
        response = client.post("/api/upload/parse-document", ...)
        assert response.status_code == 200
    finally:
        # ALWAYS restore original
        upload_module.document_parser = original_parser
```

---

## Cheat Sheet: When to Use What

### Use `app.dependency_overrides`

**When**:
- Function is used in `Depends()` parameter
- Authentication/authorization dependencies
- Database session dependencies

**Example**:
```python
@router.get("/users")
async def get_users(user_id: str = Depends(get_current_user_id)):
    # Use app.dependency_overrides[get_current_user_id]
```

### Use `@patch` from unittest.mock

**When**:
- Non-dependency service functions
- External API calls
- File system operations
- Utility functions

**Example**:
```python
@patch('app.services.email.send_email')
def test_sends_email(mock_send):
    mock_send.return_value = True
    # Test code
```

### Replace Module-Level Instances

**When**:
- Integration tests with external services
- Service classes initialized at module level
- Need mock mode for AWS/database/APIs

**Example**:
```python
original = module.service
module.service = MockService()
try:
    # Test
finally:
    module.service = original
```

---

## Error Code → Fix Mapping

| Error Code | Meaning | Most Likely Fix |
|------------|---------|----------------|
| **403 Forbidden** | Dependency override not working | Use `app.dependency_overrides` instead of `@patch` |
| **401 Unauthorized** | Auth logic rejecting request | Check token validation, use temporary 401 override for testing |
| **422 Unprocessable Entity** | Request validation failed | Check required fields, Pydantic schema |
| **ValidationException (AWS)** | Using real AWS in test | Replace service instance with `use_mock=True` |
| **TypeError: None is not callable** | Set override to None instead of function | Use function that raises exception, not None |

---

## Test Template

```python
"""
Test module for [feature name]
"""

import pytest
from fastapi.testclient import TestClient
from unittest.mock import Mock, patch

from main import app
from app.core.security import get_current_user_id

# Test client
client = TestClient(app)

# Mock authentication globally
def mock_get_current_user_id():
    """Mock authentication to bypass security in tests."""
    return "test-user-123"

app.dependency_overrides[get_current_user_id] = mock_get_current_user_id

# Fixtures
@pytest.fixture
def sample_data():
    """Provide test data."""
    return {"key": "value"}

# Tests
class TestFeatureEndpoints:
    """Tests for feature API endpoints."""

    def test_success_case(self, sample_data):
        """Test successful request."""
        response = client.post("/api/endpoint", json=sample_data)

        assert response.status_code == 200
        json_data = response.json()
        assert json_data["success"] is True

    def test_unauthorized(self):
        """Test unauthorized access."""
        def raise_unauthorized():
            from fastapi import HTTPException, status
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Not authenticated",
                headers={"WWW-Authenticate": "Bearer"},
            )

        app.dependency_overrides[get_current_user_id] = raise_unauthorized

        response = client.post("/api/endpoint", json={})

        app.dependency_overrides[get_current_user_id] = mock_get_current_user_id

        assert response.status_code == 401

    def test_validation_error(self):
        """Test request validation."""
        response = client.post("/api/endpoint", json={})  # Missing required fields

        assert response.status_code == 422

class TestFeatureIntegration:
    """Integration tests with mocked services."""

    def test_end_to_end(self, sample_data):
        """Test full workflow with mock services."""
        import app.routers.feature as feature_module
        original_service = feature_module.service

        mock_service = MockService(use_mock=True)
        feature_module.service = mock_service

        try:
            response = client.post("/api/endpoint", json=sample_data)
            assert response.status_code == 200
        finally:
            feature_module.service = original_service
```

---

## Service Mock Pattern

```python
class MyService:
    """Service that can use real or mock mode."""

    def __init__(self, use_mock: bool = False):
        self.use_mock = use_mock

        if not use_mock and EXTERNAL_SERVICE_AVAILABLE:
            self.client = create_real_client()
        else:
            self.client = None
            self.use_mock = True  # Auto-enable if unavailable

    def process(self, data):
        if self.use_mock:
            return self._mock_response()
        else:
            return self.client.call_api(data)

    def _mock_response(self):
        """Return realistic mock data for testing."""
        return {
            "success": True,
            "data": "mock_value",
            "timestamp": time.time()
        }
```

---

## Common Pitfalls

### ❌ DON'T: Use @patch for dependencies

```python
# This won't work!
@patch('app.routers.upload.get_current_user_id')
def test_endpoint(mock_auth):
    mock_auth.return_value = "user-123"
    # Test will still get 403
```

### ✅ DO: Use app.dependency_overrides

```python
# This works!
app.dependency_overrides[get_current_user_id] = mock_get_current_user_id
# Test will use mock auth
```

### ❌ DON'T: Set override to None

```python
# This causes "TypeError: None is not callable"
app.dependency_overrides[get_current_user_id] = None
```

### ✅ DO: Use function that raises exception

```python
# This works!
def raise_401():
    raise HTTPException(status_code=401)

app.dependency_overrides[get_current_user_id] = raise_401
```

### ❌ DON'T: Forget to restore overrides

```python
# This affects other tests!
app.dependency_overrides[get_current_user_id] = special_mock
# Test runs...
# Next test uses special_mock when it shouldn't
```

### ✅ DO: Always use try/finally

```python
# This is safe!
original = app.dependency_overrides[get_current_user_id]
app.dependency_overrides[get_current_user_id] = special_mock

try:
    # Test code
finally:
    app.dependency_overrides[get_current_user_id] = original
```

---

## Quick Debug Checklist

When tests fail with unexpected status codes:

1. ☑ Is the function used in `Depends()`?
   - Yes → Use `app.dependency_overrides`
   - No → Use `@patch`

2. ☑ Are you getting 403 Forbidden?
   - Check dependency overrides are set
   - Verify override function returns correct value
   - Check function reference matches exactly

3. ☑ Are you testing external services?
   - Replace module-level instances with mocks
   - Use `use_mock=True` flag
   - Check service initialization

4. ☑ Need to test 401 Unauthorized?
   - Temporarily replace override with 401 raiser
   - Remember to restore original after test
   - Use try/finally for safety

5. ☑ Tests passing but coverage low?
   - Check error handling branches
   - Add tests for edge cases
   - Test validation errors

---

## References

- Full session: TEST_SESSION_UPLOAD_API_2025-11-05.md
- Issue details: ISSUES_LOG.md → ISSUE-005
- FastAPI docs: https://fastapi.tiangolo.com/advanced/testing-dependencies/
- Example code: backend/tests/test_upload.py
