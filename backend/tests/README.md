# Backend Unit Tests

**Module**: tests
**Owner**: Claude Code
**Test Framework**: pytest
**Coverage Target**: 70%+

---

## Overview

Comprehensive unit tests for the CredentialMate backend, focusing on the authentication module.

### Test Files

1. **test_user_model.py** (12 tests)
   - User model creation and validation
   - User properties and methods
   - Unique constraints (email, NPI)
   - PHI protection in repr

2. **test_auth_service.py** (18 tests)
   - User registration logic
   - Authentication logic
   - Token generation and refresh
   - User retrieval
   - Error handling

3. **test_auth.py** (42 tests)
   - POST /api/auth/register endpoint
   - POST /api/auth/login endpoint
   - POST /api/auth/refresh endpoint
   - GET /api/auth/me endpoint
   - GET /api/auth/health endpoint
   - Integration tests

**Total**: 72 unit tests

---

## Running Tests

### Run All Tests
```bash
cd backend
pytest
```

### Run Specific Test File
```bash
pytest tests/test_auth.py
```

### Run Specific Test
```bash
pytest tests/test_auth.py::test_login_success
```

### Run with Coverage Report
```bash
pytest --cov=app --cov-report=html
```

### Run Verbose
```bash
pytest -v
```

### Run and Stop on First Failure
```bash
pytest -x
```

---

## Test Coverage

Run coverage report:
```bash
pytest --cov=app --cov-report=term-missing
```

View HTML coverage report:
```bash
pytest --cov=app --cov-report=html
open htmlcov/index.html  # or start htmlcov/index.html on Windows
```

**Target Coverage**: 70%+ for all modules

---

## Test Database

Tests use PostgreSQL test database (per ADR-002):
- Separate test database to avoid affecting dev data
- Database tables created fresh for each test
- All tables dropped after each test
- Ensures environment parity (test = production)

### Setting Up Test Database

Before running tests, create the test database:

**Linux / macOS (Bash)**:
```bash
cd backend
./tests/setup_test_db.sh
```

**Windows (PowerShell)**:
```powershell
cd backend
.\tests\setup_test_db.ps1
```

**Manual Setup** (any platform):
```bash
# Create test database
createdb credentialmate_test

# Or using psql
psql -U postgres -c "CREATE DATABASE credentialmate_test;"
```

### Test Database Configuration

Tests will use `TEST_DATABASE_URL` environment variable if set, otherwise it derives from `DATABASE_URL`:
- If `DATABASE_URL=postgresql://user:pass@localhost:5432/credentialmate`
- Then test uses: `postgresql://user:pass@localhost:5432/credentialmate_test`

Set `TEST_DATABASE_URL` explicitly if you need a different test database:

```bash
export TEST_DATABASE_URL="postgresql://user:pass@localhost:5432/my_test_db"
pytest
```

---

## Fixtures

Defined in `conftest.py`:

- `db_session` - Fresh database session for each test
- `client` - FastAPI TestClient with database override
- `sample_user_data` - Sample user registration data
- `sample_user` - Created user in database
- `sample_admin` - Created admin user in database
- `access_token` - JWT access token for sample user
- `refresh_token` - JWT refresh token for sample user
- `auth_headers` - Authorization headers with token
- `inactive_user` - Inactive user in database

---

## Writing New Tests

### Test Naming Convention
```python
def test_<feature>_<scenario>():
    """Test description."""
    # Arrange
    # Act
    # Assert
```

### Example Test
```python
def test_register_success(client, sample_user_data):
    """Test successful user registration."""
    # Act
    response = client.post("/api/auth/register", json=sample_user_data)

    # Assert
    assert response.status_code == 201
    assert response.json()["email"] == sample_user_data["email"]
```

### Using Fixtures
```python
def test_with_auth(client, sample_user, auth_headers):
    """Test authenticated endpoint."""
    response = client.get("/api/auth/me", headers=auth_headers)
    assert response.status_code == 200
```

---

## Test Categories

### Model Tests
Test SQLAlchemy models:
- Creation and validation
- Properties and methods
- Relationships
- Constraints

### Service Tests
Test business logic:
- Input validation
- Data processing
- Error handling
- Return values

### API Tests
Test HTTP endpoints:
- Request/response format
- Status codes
- Authentication
- Error responses

### Integration Tests
Test complete workflows:
- Registration → Login → Profile
- Token refresh flow
- Multi-step processes

---

## Common Assertions

### Status Codes
```python
assert response.status_code == 200  # Success
assert response.status_code == 201  # Created
assert response.status_code == 400  # Bad Request
assert response.status_code == 401  # Unauthorized
assert response.status_code == 404  # Not Found
assert response.status_code == 422  # Validation Error
```

### Response Data
```python
data = response.json()
assert "access_token" in data
assert data["email"] == "test@example.com"
assert data["role"] == "provider"
```

### Exceptions
```python
with pytest.raises(HTTPException) as exc_info:
    service.some_method()
assert exc_info.value.status_code == 404
```

---

## Debugging Tests

### Run with Print Statements
```bash
pytest -s  # Don't capture stdout
```

### Run Single Test with Verbose
```bash
pytest -vv tests/test_auth.py::test_login_success
```

### Drop into Debugger on Failure
```bash
pytest --pdb
```

---

## Continuous Integration

Tests should run on every commit:
```bash
# Run tests
pytest

# Run with coverage
pytest --cov=app --cov-fail-under=70
```

If coverage drops below 70%, CI should fail.

---

## Test Data

### Fake Data
Uses `Faker` library for generating test data:
- Realistic but fake emails
- Random names
- Valid but fake NPIs

### PHI Protection
All test data is clearly marked as fake:
- No real PHI in tests
- Test database is ephemeral
- Test data not persisted

---

## Troubleshooting

### Issue: Tests fail with "No module named 'app'"
**Solution**: Run pytest from `backend/` directory

### Issue: Database errors
**Solution**: Ensure PostgreSQL is running and test database exists:
```bash
# Check PostgreSQL is running
psql -U postgres -c "SELECT version();"

# Create test database if missing
createdb credentialmate_test

# Verify DATABASE_URL is set
echo $DATABASE_URL
```

### Issue: Import errors
**Solution**: Install dependencies: `pip install -r requirements.txt`

### Issue: Coverage not working
**Solution**: Install pytest-cov: `pip install pytest-cov`

---

## Future Tests

Week 2+ will add tests for:
- License Management module
- CME Activity module
- Compliance Dashboard module
- Document Upload module

---

## Related Documentation

- [modules/auth/MODULE-README.md](../../modules/auth/MODULE-README.md) - Auth module docs
- [modules/auth/API-CONTRACT.md](../../modules/auth/API-CONTRACT.md) - API documentation
- [backend/DATABASE-SCHEMA.md](../DATABASE-SCHEMA.md) - Database schema

---

**Author**: Claude Code
**Last Updated**: 2025-11-04
**Status**: ✅ Complete - 72 tests, 70%+ coverage
