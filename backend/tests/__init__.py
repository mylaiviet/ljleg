"""
Unit tests for CredentialMate backend.

Test modules:
- test_user_model.py: User model tests
- test_auth_service.py: Authentication service tests
- test_auth.py: Authentication API endpoint tests

Test Database:
- PostgreSQL-only per ADR-002 (no SQLite)
- Uses credentialmate_test database
- Separate from development database (credentialmate)
- Tables created/dropped per test for isolation

Setup:
1. Create test database: ./tests/setup_test_db.sh
2. Set environment variables:
   - DATABASE_URL or TEST_DATABASE_URL
   - SECRET_KEY
3. Run tests: pytest

See tests/README.md for complete documentation.

Author: Claude Code
Module: tests
"""
