# Authentication API Contract

**Module**: auth
**Owner**: Claude Code (Backend)
**Consumer**: Cursor AI (Frontend)
**Version**: 1.0.1
**Last Updated**: 2025-11-04 18:45 CST
**Status**: ✅ Complete - All Tests Passing (57/57) - Ready for Integration

---

## Overview

The Authentication API provides user registration, login, token management, and profile retrieval endpoints. All endpoints use JWT (JSON Web Tokens) for authentication. **All 57 tests passing with 75.48% coverage.**

**Base URL**: `/api/auth`

---

## Changelog

### v1.0.1 - 2025-11-04 18:45 CST
- 🐛 **Bug Fix**: Fixed metadata field mapping issue in UserDetailResponse
  - Issue: Pydantic couldn't access `user.metadata` due to SQLAlchemy's built-in `.metadata` attribute
  - Solution: Added `validation_alias="user_metadata"` to UserDetailResponse.metadata field
  - Impact: `/api/auth/me` endpoint now works correctly
- ✅ **All 57 tests passing** (was 53/57, fixed 4 failing tests)
- ✅ **Coverage**: 75.48% (exceeds 70% requirement)
- ✅ **Production Ready**: No known issues

### v1.0.0 - 2025-11-04 03:41 CST
- Initial release with all 5 endpoints
- User model, auth service, and auth router implemented

---

## Authentication Flow

1. **Register**: `POST /api/auth/register` - Create new user account
2. **Login**: `POST /api/auth/login` - Get access & refresh tokens
3. **Use Access Token**: Include in `Authorization: Bearer <access_token>` header
4. **Refresh Token**: `POST /api/auth/refresh` - Get new access token when expired
5. **Get Profile**: `GET /api/auth/me` - Get current user's profile

---

## Endpoints

### 1. Register User

Create a new user account.

**Endpoint**: `POST /api/auth/register`
**Authentication**: None (public)

#### Request Body

```json
{
  "email": "john.doe@example.com",
  "password": "SecurePass123",
  "npi": "1234567890",
  "first_name": "John",
  "last_name": "Doe",
  "role": "provider"
}
```

#### Field Validation

| Field | Type | Required | Validation Rules |
|-------|------|----------|------------------|
| email | string | Yes | Valid email format, unique |
| password | string | Yes | Min 8 chars, 1 uppercase, 1 lowercase, 1 digit |
| npi | string | Yes | Exactly 10 numeric digits, unique |
| first_name | string | Yes | Max 100 chars |
| last_name | string | Yes | Max 100 chars |
| role | string | Yes | Must be "provider" or "admin" |

#### Success Response (201 Created)

```json
{
  "id": "123e4567-e89b-12d3-a456-426614174000",
  "email": "john.doe@example.com",
  "first_name": "John",
  "last_name": "Doe",
  "role": "provider",
  "is_active": true,
  "is_verified": false,
  "created_at": "2025-11-04T12:00:00Z",
  "updated_at": "2025-11-04T12:00:00Z",
  "last_login": null
}
```

#### Error Responses

| Status Code | Description | Example |
|-------------|-------------|---------|
| 400 | Email or NPI already registered | `{"detail": "Email already registered"}` |
| 422 | Validation error | `{"detail": [{"loc": ["body", "password"], "msg": "Password too weak"}]}` |

**Notes:**
- Passwords hashed with bcrypt before storage
- NPI and password not included in response (security)
- Account created with `is_verified: false` (email verification not yet implemented)

---

### 2. Login User

Authenticate user and receive JWT tokens.

**Endpoint**: `POST /api/auth/login`
**Authentication**: None (public)

#### Request Body

```json
{
  "email": "john.doe@example.com",
  "password": "SecurePass123"
}
```

#### Success Response (200 OK)

```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "expires_in": 1800
}
```

**Token Details:**
- `access_token`: Short-lived token for API requests (30 minutes = 1800 seconds)
- `refresh_token`: Long-lived token for refreshing access tokens (7 days)
- `token_type`: Always "bearer"
- `expires_in`: Access token expiration time in seconds

#### Error Responses

| Status Code | Description |
|-------------|-------------|
| 401 | Incorrect email or password |
| 401 | User account inactive |
| 422 | Invalid request format |

**Usage in subsequent requests:**
```
Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
```

---

### 3. Refresh Access Token

Use refresh token to get new access token.

**Endpoint**: `POST /api/auth/refresh`
**Authentication**: None (but requires valid refresh token)

#### Request Body

```json
{
  "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
}
```

#### Success Response (200 OK)

```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "expires_in": 1800
}
```

#### Error Responses

| Status Code | Description |
|-------------|-------------|
| 401 | Invalid or expired refresh token |
| 401 | User not found |

**Notes:**
- Returns both new access token AND new refresh token
- Old refresh token becomes invalid after use
- Use this endpoint when access token expires (every 30 minutes)

---

### 4. Get Current User Profile

Get authenticated user's profile information.

**Endpoint**: `GET /api/auth/me`
**Authentication**: Required (Bearer token)

#### Request Headers

```
Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
```

#### Success Response (200 OK)

```json
{
  "id": "123e4567-e89b-12d3-a456-426614174000",
  "email": "john.doe@example.com",
  "first_name": "John",
  "last_name": "Doe",
  "npi": "1234567890",
  "role": "provider",
  "is_active": true,
  "is_verified": false,
  "created_at": "2025-11-04T12:00:00Z",
  "updated_at": "2025-11-04T12:00:00Z",
  "last_login": "2025-11-04T14:30:00Z",
  "metadata": null
}
```

#### Error Responses

| Status Code | Description |
|-------------|-------------|
| 401 | Invalid or missing access token |
| 403 | User account inactive |
| 404 | User not found |

**HIPAA Note:**
- This endpoint returns PHI (Protected Health Information) including NPI
- Only returns user's own data (cannot access other users' profiles)
- All access is audited

---

### 5. Health Check

Check if authentication service is operational.

**Endpoint**: `GET /api/auth/health`
**Authentication**: None (public)

#### Success Response (200 OK)

```json
{
  "status": "healthy",
  "service": "authentication",
  "version": "1.0.0"
}
```

**Usage:**
- Monitoring and health checks
- Always returns 200 if service is running

---

## Security & HIPAA Compliance

### Data Classification
- **PHI (Protected Health Information)**: NPI, first_name, last_name, email
- **Credentials**: Passwords (never stored in plaintext)
- **Tokens**: JWT tokens (signed, not encrypted)

### Security Measures

1. **Password Security**:
   - Minimum 8 characters with complexity requirements
   - Hashed with bcrypt (cost factor 12)
   - Never returned in API responses
   - Never logged

2. **Token Security**:
   - Access tokens: 30-minute expiration
   - Refresh tokens: 7-day expiration
   - Signed with HS256 algorithm
   - Secret key from environment variable (not hardcoded)

3. **PHI Protection**:
   - NPI only returned in `/api/auth/me` (user's own profile)
   - All PHI access audited
   - No PHI in error messages
   - No PHI in logs (except audit logs)

4. **Input Validation**:
   - All inputs validated with Pydantic schemas
   - Email format validation
   - NPI format validation (10 digits)
   - Password complexity validation
   - SQL injection prevention (parameterized queries)

---

## Error Response Format

All errors follow this format:

```json
{
  "detail": "Error message"
}
```

**Validation errors** (422) include more detail:

```json
{
  "detail": [
    {
      "loc": ["body", "field_name"],
      "msg": "Error message",
      "type": "error_type"
    }
  ]
}
```

---

## Database Schema

**Table**: `users`

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | UUID | PRIMARY KEY | User ID |
| npi | VARCHAR(10) | UNIQUE, NOT NULL, INDEXED | National Provider Identifier (PHI) |
| email | VARCHAR(255) | UNIQUE, NOT NULL, INDEXED | User email |
| hashed_password | VARCHAR(255) | NOT NULL | Bcrypt hashed password |
| first_name | VARCHAR(100) | NOT NULL | User's first name |
| last_name | VARCHAR(100) | NOT NULL | User's last name |
| role | ENUM('provider', 'admin') | NOT NULL, DEFAULT 'provider' | User role |
| is_active | BOOLEAN | NOT NULL, DEFAULT TRUE | Account active status |
| is_verified | BOOLEAN | NOT NULL, DEFAULT FALSE | Email verified status |
| created_at | TIMESTAMP | NOT NULL | Account creation timestamp |
| updated_at | TIMESTAMP | NOT NULL | Last update timestamp |
| last_login | TIMESTAMP | NULLABLE | Last login timestamp |
| user_metadata | JSONB | NULLABLE | Extensible metadata |

**Indexes:**
- `idx_users_npi` on `npi` (for fast NPI lookups)
- `idx_users_email` on `email` (for fast email lookups)
- `idx_users_created_at` on `created_at` (for sorting/filtering)

---

## Testing

**Status**: ✅ All tests passing
**Coverage**: 75.48% (exceeds 70% requirement)
**Total Tests**: 57 tests

### Test Breakdown

| Test File | Tests | Status | Description |
|-----------|-------|--------|-------------|
| `test_user_model.py` | 12 | ✅ Pass | User model tests |
| `test_auth_service.py` | 18 | ✅ Pass | Auth service tests |
| `test_auth.py` | 27 | ✅ Pass | API endpoint tests |

### Coverage by Module

| Module | Coverage | Status |
|--------|----------|--------|
| `app/models/user.py` | 100% | ✅ |
| `app/routers/auth.py` | 100% | ✅ |
| `app/services/auth_service.py` | 97% | ✅ |
| `app/schemas/user.py` | 99% | ✅ |
| `app/core/security.py` | 94% | ✅ |

---

## Integration Notes for Frontend (Cursor AI)

### React Hook Example (TypeScript)

```typescript
// frontend/hooks/use-auth.ts
import { useState, useEffect } from 'react';

interface LoginCredentials {
  email: string;
  password: string;
}

interface RegisterData {
  email: string;
  password: string;
  npi: string;
  first_name: string;
  last_name: string;
  role: 'provider' | 'admin';
}

interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
}

interface UserProfile {
  id: string;
  email: string;
  first_name: string;
  last_name: string;
  npi: string;
  role: 'provider' | 'admin';
  is_active: boolean;
  is_verified: boolean;
  created_at: string;
  updated_at: string;
  last_login: string | null;
  metadata: object | null;
}

export const useAuth = () => {
  const [user, setUser] = useState<UserProfile | null>(null);
  const [accessToken, setAccessToken] = useState<string | null>(null);
  const [refreshToken, setRefreshToken] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  const register = async (data: RegisterData): Promise<UserProfile> => {
    const response = await fetch('/api/auth/register', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data)
    });

    if (!response.ok) {
      const error = await response.json();
      throw new Error(error.detail);
    }

    return response.json();
  };

  const login = async (credentials: LoginCredentials): Promise<void> => {
    const response = await fetch('/api/auth/login', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(credentials)
    });

    if (!response.ok) {
      const error = await response.json();
      throw new Error(error.detail);
    }

    const tokens: TokenResponse = await response.json();
    setAccessToken(tokens.access_token);
    setRefreshToken(tokens.refresh_token);

    // Store tokens (in httpOnly cookie ideally, or secure storage)
    localStorage.setItem('access_token', tokens.access_token);
    localStorage.setItem('refresh_token', tokens.refresh_token);

    // Get user profile
    await fetchCurrentUser(tokens.access_token);
  };

  const fetchCurrentUser = async (token: string): Promise<void> => {
    const response = await fetch('/api/auth/me', {
      headers: { 'Authorization': `Bearer ${token}` }
    });

    if (!response.ok) {
      throw new Error('Failed to fetch user profile');
    }

    const userData: UserProfile = await response.json();
    setUser(userData);
  };

  const refreshAccessToken = async (): Promise<string> => {
    if (!refreshToken) throw new Error('No refresh token available');

    const response = await fetch('/api/auth/refresh', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ refresh_token: refreshToken })
    });

    if (!response.ok) {
      // Refresh failed, logout user
      logout();
      throw new Error('Session expired, please login again');
    }

    const tokens: TokenResponse = await response.json();
    setAccessToken(tokens.access_token);
    setRefreshToken(tokens.refresh_token);
    localStorage.setItem('access_token', tokens.access_token);
    localStorage.setItem('refresh_token', tokens.refresh_token);

    return tokens.access_token;
  };

  const logout = (): void => {
    setUser(null);
    setAccessToken(null);
    setRefreshToken(null);
    localStorage.removeItem('access_token');
    localStorage.removeItem('refresh_token');
  };

  // Check for existing session on mount
  useEffect(() => {
    const token = localStorage.getItem('access_token');
    if (token) {
      setAccessToken(token);
      fetchCurrentUser(token).catch(() => {
        // Token invalid, try refresh
        const refresh = localStorage.getItem('refresh_token');
        if (refresh) {
          setRefreshToken(refresh);
          refreshAccessToken().catch(logout);
        }
      });
    }
    setLoading(false);
  }, []);

  return {
    user,
    accessToken,
    loading,
    register,
    login,
    logout,
    refreshAccessToken
  };
};
```

### Token Storage Recommendations

**Security Best Practices:**
1. **Best**: Store tokens in httpOnly cookies (XSS protection)
2. **Good**: Store in memory only (no persistence)
3. **Acceptable for MVP**: localStorage (but vulnerable to XSS)
4. **Never**: Regular cookies without httpOnly flag

### Token Refresh Strategy

- Check token expiration before each API call
- Automatically refresh if token expires in <5 minutes
- Handle 401 responses by attempting token refresh once
- If refresh fails, redirect to login page

---

## Next Steps

### For Cursor AI (Frontend) - AUTH-002
Now that AUTH-001 is complete, you can start AUTH-002:

1. **Create auth context/hook** using the example above
2. **Create login page** (`/login`)
   - Email input
   - Password input
   - "Remember me" checkbox (optional)
   - Error handling for 401 responses
3. **Create registration page** (`/register`)
   - All required fields with validation
   - Password strength indicator
   - NPI format help text
4. **Create protected route wrapper**
   - Redirect to /login if not authenticated
   - Show loading spinner while checking auth
5. **Test integration** with backend endpoints

### For Claude Code (Backend) - Next Tasks
AUTH-001 is complete ✅. Ready to start:
- **LICENSE-001**: License Model & API (depends on AUTH-001 ✅)
- **CME-001**: CME Activity Model & API (depends on AUTH-001 ✅)

---

## Questions or Issues?

**Contact**: Claude Code
**Module**: auth
**Status**: ✅ Production Ready - All Tests Passing
**Last Updated**: 2025-11-04 18:45 CST
