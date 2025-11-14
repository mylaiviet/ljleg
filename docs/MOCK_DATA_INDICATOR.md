# Mock Data Indicator Feature

## Overview

The Mock Data Indicator feature automatically detects and displays warnings when test/mock user data exists in the database. This helps developers and administrators identify environments that contain non-production data.

## Features

### 1. Automatic Detection
- Scans database for users with `@test.com` or `@example.com` email domains
- Runs on page load for both dashboard and login pages
- No manual configuration required for detection

### 2. Visual Warning Banner
- **Prominent yellow/amber alert** with dismissible close button
- Shows:
  - Current environment (DEVELOPMENT, STAGING, PRODUCTION)
  - Count of mock users
  - Email domains found (`@test.com`, `@example.com`)
  - **Special warning for production environments**

### 3. Configurable Display
- Can be disabled via environment variable: `SHOW_MOCK_DATA_WARNING=false`
- Default: enabled in all environments

## Implementation Details

### Backend Components

#### 1. System Router (`backend/app/routers/system.py`)
New endpoint: `GET /api/system/info`

**Response:**
```json
{
  "environment": "development",
  "app_name": "CredentialMate",
  "app_version": "0.1.0",
  "has_mock_data": true,
  "show_mock_data_warning": true,
  "mock_data_details": {
    "user_count": 17,
    "domains": ["@test.com", "@example.com"]
  }
}
```

#### 2. Configuration (`backend/app/core/config.py`)
New setting:
```python
SHOW_MOCK_DATA_WARNING: bool = True
```

### Frontend Components

#### 1. MockDataBanner Component (`frontend/components/system/mock-data-banner.tsx`)
- Client-side React component
- Fetches system info on mount
- Displays dismissible alert banner
- Color-coded by environment:
  - **Red badge** for production
  - **Yellow badge** for development/staging

#### 2. Integration Points
- **Dashboard Layout**: Banner appears at top of all dashboard pages
- **Login Page**: Banner appears above login form

## Usage

### For Development

Mock data warnings are displayed by default. To disable:

**Backend (.env):**
```bash
SHOW_MOCK_DATA_WARNING=false
```

### For Production

⚠️ **IMPORTANT**: Mock data should NEVER exist in production!

If mock data is detected in production:
1. Banner shows critical red warning
2. Message explicitly states mock data should not be in production
3. Administrators should immediately remove test users

### Removing Mock Data

To remove all mock/test users from database:

```sql
-- Remove @test.com users
DELETE FROM users WHERE email LIKE '%@test.com';

-- Remove @example.com users
DELETE FROM users WHERE email LIKE '%@example.com';
```

Or programmatically:
```python
from app.models.user import User
from app.core.database import SessionLocal

db = SessionLocal()
try:
    # Delete test users
    db.query(User).filter(
        User.email.like('%@test.com') |
        User.email.like('%@example.com')
    ).delete(synchronize_session=False)
    db.commit()
finally:
    db.close()
```

## Mock Data Sources

Mock data can be seeded via:

1. **seed_production_users.py** - Creates basic test accounts:
   - `admin@test.com`
   - `provider@test.com`
   - `blueshift@test.com`

2. **seed_all.py** - Creates comprehensive dataset:
   - 14 mock users (`@example.com`)
   - 42 licenses
   - 126 CME activities

3. **default_payloads.py** - Defines mock user profiles with deterministic UUIDs

## API Endpoints

### Get System Information
```
GET /api/system/info
```

Returns environment details and mock data status.

**Authentication**: Not required (public endpoint)

**Response Fields**:
- `environment`: Current environment name
- `app_name`: Application name
- `app_version`: Application version
- `has_mock_data`: Boolean indicating mock data presence
- `show_mock_data_warning`: Boolean indicating if warnings should display
- `mock_data_details`: Object with user count and domains (if mock data exists)

### Health Check
```
GET /api/system/health
```

Basic health check with database connectivity test.

## Testing

### Manual Testing

1. **Start with mock data**:
   ```bash
   cd backend
   python scripts/seed_all.py --database-url postgresql://...
   ```

2. **Start application**:
   ```bash
   # Backend
   cd backend && python -m uvicorn app.main:app --reload

   # Frontend
   cd frontend && npm run dev
   ```

3. **Verify banner appears**:
   - Visit `/login` - banner should appear
   - Login and visit `/dashboard` - banner should appear
   - Click X to dismiss banner
   - Refresh page - banner reappears (not persisted)

4. **Test configuration**:
   ```bash
   # Disable warning
   echo "SHOW_MOCK_DATA_WARNING=false" >> backend/.env
   # Restart backend
   # Banner should not appear
   ```

### Automated Testing

TODO: Add Jest/Playwright tests for:
- Banner visibility with mock data
- Banner hidden without mock data
- Banner respects SHOW_MOCK_DATA_WARNING config
- Dismiss functionality

## Security Considerations

1. **Public Endpoint**: `/api/system/info` is public and does not require authentication
   - Only exposes aggregate counts and domains
   - Does not expose individual user emails or sensitive data

2. **Production Safety**: This feature helps prevent accidental production contamination with test data

3. **Performance**: Database query is lightweight (COUNT with LIKE)

## Future Enhancements

1. **Persistent Dismissal**: Store dismissed state in localStorage
2. **Admin Actions**: Add "Remove All Mock Data" button for admins
3. **Detailed View**: Link to admin page listing all mock users
4. **Environment-Specific Styling**: More prominent warnings in production
5. **Email Notifications**: Alert admins when mock data detected in production

## Related Files

### Backend
- `backend/app/routers/system.py` - System endpoints
- `backend/app/core/config.py` - Configuration
- `backend/app/main.py` - Router registration

### Frontend
- `frontend/components/system/mock-data-banner.tsx` - Banner component
- `frontend/components/dashboard/dashboard-layout.tsx` - Dashboard integration
- `frontend/app/login/page.tsx` - Login page integration

### Scripts
- `scripts/seed_production_users.py` - Test user seeding
- `scripts/seed_all.py` - Comprehensive data seeding
- `scripts/data_generators/default_payloads.py` - Mock data definitions

## Changelog

### 2025-11-11 - Initial Implementation
- Added `/api/system/info` endpoint
- Created MockDataBanner component
- Integrated into dashboard and login pages
- Added SHOW_MOCK_DATA_WARNING configuration flag
- Documentation created
