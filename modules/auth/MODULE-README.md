# Authentication Module

**Module**: auth
**Owner**: Claude Code
**Status**: ✅ Complete - Week 1 MVP
**Version**: 1.0.0
**Last Updated**: 2025-11-04

---

## Overview

The Authentication module provides user registration, login, token management, and profile retrieval for CredentialMate. It implements JWT-based authentication with bcrypt password hashing, following HIPAA security requirements.

### Key Features
- ✅ User registration with NPI validation
- ✅ Email/password authentication
- ✅ JWT token generation (access + refresh tokens)
- ✅ Token refresh mechanism
- ✅ Current user profile retrieval
- ✅ HIPAA-compliant security practices
- ✅ NPI-centric user model (per ADR-006)

---

## Architecture

### Components

```
auth/
├── backend/app/models/user.py          # User model (SQLAlchemy)
├── backend/app/schemas/user.py         # Pydantic schemas
├── backend/app/services/auth_service.py # Business logic
├── backend/app/routers/auth.py         # API endpoints
└── backend/alembic/versions/001_*.py   # Database migration
```

### Database Schema

**Table**: `users`

| Column | Type | Description |
|--------|------|-------------|
| id | UUID | Primary key |
| npi | String(10) | National Provider Identifier (unique, indexed) |
| email | String(255) | User email (unique, indexed) |
| hashed_password | String(255) | Bcrypt hashed password |
| first_name | String(100) | User's first name |
| last_name | String(100) | User's last name |
| role | Enum | User role (provider, admin) |
| is_active | Boolean | Account active status |
| is_verified | Boolean | Email verified status |
| created_at | DateTime | Account creation timestamp |
| updated_at | DateTime | Last update timestamp |
| last_login | DateTime | Last login timestamp (nullable) |
| metadata | JSONB | Extensible metadata (nullable) |

**Indexes**:
- `idx_users_npi` on `npi`
- `idx_users_email` on `email`
- `idx_users_created_at` on `created_at`

**Constraints**:
- `npi` must match regex `^[0-9]{10}$`
- `email` must be unique
- `npi` must be unique

---

## API Endpoints

See [API-CONTRACT.md](API-CONTRACT.md) for complete API documentation.

| Endpoint | Method | Auth | Description |
|----------|--------|------|-------------|
| `/api/auth/register` | POST | None | Register new user |
| `/api/auth/login` | POST | None | Login and get tokens |
| `/api/auth/refresh` | POST | None | Refresh access token |
| `/api/auth/me` | GET | Required | Get current user profile |
| `/api/auth/health` | GET | None | Health check |

---

## Business Logic

### Registration Flow
1. Validate input (email format, NPI format, password strength)
2. Check email uniqueness
3. Check NPI uniqueness
4. Hash password with bcrypt
5. Create user record
6. Return user profile (without sensitive data)

### Login Flow
1. Validate credentials (email + password)
2. Verify user is active
3. Update `last_login` timestamp
4. Generate access token (30 min expiration)
5. Generate refresh token (7 day expiration)
6. Return tokens

### Token Refresh Flow
1. Validate refresh token
2. Extract user ID from token
3. Verify user exists and is active
4. Generate new access token
5. Generate new refresh token
6. Return new tokens

---

## Security Implementation

### Password Hashing
- **Algorithm**: bcrypt
- **Rounds**: 12 (default in passlib)
- **Library**: `passlib[bcrypt]`

### JWT Tokens
- **Algorithm**: HS256
- **Access Token**: 30 minutes expiration
- **Refresh Token**: 7 days expiration
- **Library**: `python-jose[cryptography]`

### Token Payload
```json
{
  "sub": "user-id-uuid",
  "email": "user@example.com",
  "exp": 1730734800,
  "iat": 1730733000,
  "type": "access"
}
```

### HIPAA Compliance
- ✅ Passwords never stored in plain text
- ✅ NPI data marked as PHI in comments
- ✅ Email data marked as PHI
- ✅ No PHI in error messages
- ✅ Audit logging for profile access (planned)
- ✅ Encryption at rest (PostgreSQL + AWS)
- ✅ Encryption in transit (HTTPS in production)

---

## Configuration

### Environment Variables

Required:
```bash
DATABASE_URL=postgresql://user:pass@localhost:5432/credentialmate
SECRET_KEY=your-secret-key-min-32-chars
```

Optional:
```bash
ENVIRONMENT=development
ACCESS_TOKEN_EXPIRE_MINUTES=30
REFRESH_TOKEN_EXPIRE_DAYS=7
ALGORITHM=HS256
```

### Settings (app/core/config.py)
- `ACCESS_TOKEN_EXPIRE_MINUTES`: Default 30 minutes
- `REFRESH_TOKEN_EXPIRE_DAYS`: Default 7 days
- `ALGORITHM`: Default HS256

---

## Testing

### Manual Testing

1. **Start backend server**:
```bash
cd backend
uvicorn main:app --reload
```

2. **Register a user**:
```bash
curl -X POST http://localhost:8000/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "email": "test@example.com",
    "password": "TestPass123",
    "npi": "1234567890",
    "first_name": "Test",
    "last_name": "User"
  }'
```

3. **Login**:
```bash
curl -X POST http://localhost:8000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "test@example.com",
    "password": "TestPass123"
  }'
```

4. **Get profile**:
```bash
curl http://localhost:8000/api/auth/me \
  -H "Authorization: Bearer <access_token_from_login>"
```

### Unit Tests

**Location**: `backend/tests/test_auth.py` (to be implemented)

Test coverage:
- User registration with valid data
- User registration with duplicate email/NPI
- Password hashing and verification
- Token generation and validation
- Login with valid/invalid credentials
- Token refresh with valid/invalid tokens
- Profile retrieval with valid/invalid tokens

---

## Dependencies

### Python Packages
```
fastapi==0.104.1
sqlalchemy==2.0.23
alembic==1.12.1
passlib[bcrypt]==1.7.4
python-jose[cryptography]==3.3.0
pydantic==2.5.0
pydantic-settings==2.1.0
psycopg2-binary==2.9.9
```

### Database
- PostgreSQL 15+ (per ADR-002)

---

## Database Migration

### Run Migration
```bash
cd backend
alembic upgrade head
```

### Rollback Migration
```bash
alembic downgrade -1
```

### Check Current Version
```bash
alembic current
```

### Migration History
- **001_create_users_table**: Initial users table with NPI-centric design

---

## Future Enhancements (Post-MVP)

### Week 2+
- Email verification system
- Password reset flow
- Rate limiting on auth endpoints
- Session management (revoke tokens)
- Multi-factor authentication (2FA)
- OAuth integration (Google, Microsoft)

### Security Improvements
- Audit logging for all PHI access
- Failed login attempt tracking
- IP-based rate limiting
- Account lockout after failed attempts
- Password complexity requirements enforcement

---

## Troubleshooting

### Issue: "DATABASE_URL not set"
**Solution**: Set DATABASE_URL environment variable or create `.env` file in backend directory.

### Issue: "Email already registered"
**Solution**: User with this email already exists. Use different email or login instead.

### Issue: "Invalid authentication credentials"
**Solution**: Token is invalid or expired. Login again to get new tokens.

### Issue: "NPI must be exactly 10 digits"
**Solution**: Ensure NPI is a string of exactly 10 numeric digits (e.g., "1234567890").

### Issue: Migration fails
**Solution**:
1. Check DATABASE_URL is correct
2. Ensure PostgreSQL is running
3. Check database exists: `CREATE DATABASE credentialmate;`
4. Run: `alembic upgrade head`

---

## Related Documentation

- [API-CONTRACT.md](API-CONTRACT.md) - Complete API documentation
- [DATABASE-SCHEMA.md](../../backend/DATABASE-SCHEMA.md) - Database schema
- [ADR-006](../../docs/planning/02-ARCHITECTURE-DECISIONS.md#adr-006) - NPI-Centric Design
- [HIPAA-COMPLIANCE-STRATEGY.md](../../docs/planning/03-HIPAA-COMPLIANCE-STRATEGY.md) - HIPAA requirements

---

## Support

**Backend Issues**: Claude Code
**Frontend Integration**: Cursor AI
**API Questions**: See API-CONTRACT.md
**Security Concerns**: Escalate to user

---

**Module Owner**: Claude Code
**Last Updated**: 2025-11-04
**Status**: ✅ Ready for Frontend Integration
