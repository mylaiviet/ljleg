# License Management API Contract

**Module**: licenses
**Owner**: Claude Code (Backend)
**Consumer**: Cursor AI (Frontend)
**Version**: 1.0.0
**Last Updated**: 2025-11-04
**Status**: ✅ Complete - Ready for Integration

---

## Overview

The License Management API provides CRUD operations for managing medical licenses across multiple US states. Each user can have one license per state, with full tracking of license details, expiration dates, and state-specific metadata.

**Base URL**: `http://localhost:8000/api/licenses`

---

## Key Features

- ✅ Multi-state license management (one license per user per state)
- ✅ Full CRUD operations (Create, Read, Update, Delete)
- ✅ User isolation (users only see their own licenses)
- ✅ Date validation (expiration must be after issue date)
- ✅ State code validation (50 US states)
- ✅ HIPAA-compliant (all license data is PHI)
- ✅ JWT authentication required for all endpoints

---

## Authentication

All endpoints require JWT authentication. Include the access token in the Authorization header:

```
Authorization: Bearer <access_token>
```

---

## Endpoints

### 1. Create License

Create a new medical license for the authenticated user.

**Endpoint**: `POST /api/licenses`
**Authentication**: Required (Bearer token)

#### Request Body

```json
{
  "state": "CA",
  "license_number": "A123456",
  "license_type": "MD",
  "issue_date": "2020-01-15",
  "expiration_date": "2026-01-15",
  "status": "active",
  "renewal_cycle_months": 24,
  "metadata": {
    "board": "Medical Board of California",
    "specialty": "Internal Medicine"
  }
}
```

**Field Validation**:
- `state`: Two-letter US state code (uppercase), must be valid
- `license_number`: 1-100 characters, required
- `license_type`: 1-20 characters (e.g., "MD", "DO", "NP", "PA")
- `issue_date`: ISO 8601 date format (YYYY-MM-DD)
- `expiration_date`: ISO 8601 date, must be after issue_date
- `status`: One of: "active", "expired", "inactive", "suspended"
- `renewal_cycle_months`: 1-120 months
- `metadata`: Optional JSON object for state-specific data

#### Response (201 Created)

```json
{
  "id": "123e4567-e89b-12d3-a456-426614174000",
  "user_id": "789e4567-e89b-12d3-a456-426614174111",
  "state": "CA",
  "license_number": "A123456",
  "license_type": "MD",
  "issue_date": "2020-01-15",
  "expiration_date": "2026-01-15",
  "status": "active",
  "renewal_cycle_months": 24,
  "metadata": {
    "board": "Medical Board of California",
    "specialty": "Internal Medicine"
  },
  "created_at": "2025-11-04T12:00:00Z",
  "updated_at": "2025-11-04T12:00:00Z"
}
```

#### Error Responses

**400 Bad Request** - Duplicate license for state
```json
{
  "detail": "You already have a license for state CA. Only one license per state is allowed."
}
```

**422 Unprocessable Entity** - Validation error
```json
{
  "detail": [
    {
      "loc": ["body", "state"],
      "msg": "Invalid state code: ZZ. Must be a valid US state code.",
      "type": "value_error"
    }
  ]
}
```

---

### 2. List Licenses

Get all licenses for the authenticated user.

**Endpoint**: `GET /api/licenses`
**Authentication**: Required (Bearer token)

#### Response (200 OK)

```json
[
  {
    "id": "123e4567-e89b-12d3-a456-426614174000",
    "user_id": "789e4567-e89b-12d3-a456-426614174111",
    "state": "CA",
    "license_number": "A123456",
    "license_type": "MD",
    "issue_date": "2020-01-15",
    "expiration_date": "2026-01-15",
    "status": "active",
    "renewal_cycle_months": 24,
    "metadata": null,
    "created_at": "2025-11-04T12:00:00Z",
    "updated_at": "2025-11-04T12:00:00Z"
  },
  {
    "id": "456e4567-e89b-12d3-a456-426614174222",
    "user_id": "789e4567-e89b-12d3-a456-426614174111",
    "state": "TX",
    "license_number": "TX789012",
    "license_type": "MD",
    "issue_date": "2021-03-20",
    "expiration_date": "2027-03-20",
    "status": "active",
    "renewal_cycle_months": 24,
    "metadata": null,
    "created_at": "2025-11-04T13:00:00Z",
    "updated_at": "2025-11-04T13:00:00Z"
  }
]
```

**Note**: Returns empty array `[]` if user has no licenses. Results ordered by state.

---

### 3. Get License by ID

Get a specific license by its UUID.

**Endpoint**: `GET /api/licenses/{license_id}`
**Authentication**: Required (Bearer token)

#### Path Parameters

- `license_id`: License UUID (e.g., `123e4567-e89b-12d3-a456-426614174000`)

#### Response (200 OK)

```json
{
  "id": "123e4567-e89b-12d3-a456-426614174000",
  "user_id": "789e4567-e89b-12d3-a456-426614174111",
  "state": "CA",
  "license_number": "A123456",
  "license_type": "MD",
  "issue_date": "2020-01-15",
  "expiration_date": "2026-01-15",
  "status": "active",
  "renewal_cycle_months": 24,
  "metadata": null,
  "created_at": "2025-11-04T12:00:00Z",
  "updated_at": "2025-11-04T12:00:00Z"
}
```

#### Error Responses

**400 Bad Request** - Invalid UUID format
```json
{
  "detail": "Invalid license ID format. Must be a valid UUID."
}
```

**404 Not Found** - License doesn't exist or user doesn't own it
```json
{
  "detail": "License with ID 123e4567-e89b-12d3-a456-426614174000 not found or you don't have access to it."
}
```

---

### 4. Update License

Update an existing license.

**Endpoint**: `PUT /api/licenses/{license_id}`
**Authentication**: Required (Bearer token)

#### Path Parameters

- `license_id`: License UUID

#### Request Body

Same as Create License (all fields required)

```json
{
  "state": "CA",
  "license_number": "A123456-RENEWED",
  "license_type": "MD",
  "issue_date": "2020-01-15",
  "expiration_date": "2028-01-15",
  "status": "active",
  "renewal_cycle_months": 24,
  "metadata": {
    "renewal_date": "2026-12-15"
  }
}
```

#### Response (200 OK)

Returns updated license object (same format as GET response)

#### Error Responses

**400 Bad Request** - Changing state creates duplicate
```json
{
  "detail": "You already have a license for state TX. Only one license per state is allowed."
}
```

**404 Not Found** - License not found
```json
{
  "detail": "License with ID 123e4567-e89b-12d3-a456-426614174000 not found or you don't have access to it."
}
```

---

### 5. Delete License

Permanently delete a license.

**Endpoint**: `DELETE /api/licenses/{license_id}`
**Authentication**: Required (Bearer token)

#### Path Parameters

- `license_id`: License UUID

#### Response (204 No Content)

No response body on success

#### Error Responses

**400 Bad Request** - Invalid UUID format
```json
{
  "detail": "Invalid license ID format. Must be a valid UUID."
}
```

**404 Not Found** - License not found
```json
{
  "detail": "License with ID 123e4567-e89b-12d3-a456-426614174000 not found or you don't have access to it."
}
```

---

## Frontend Integration Guide

### 1. TypeScript Types

```typescript
// License status enum
type LicenseStatus = 'active' | 'expired' | 'inactive' | 'suspended';

// License creation request
interface LicenseCreate {
  state: string;  // 2-letter US state code
  license_number: string;
  license_type: string;  // MD, DO, NP, PA, etc.
  issue_date: string;  // ISO 8601 date (YYYY-MM-DD)
  expiration_date: string;  // ISO 8601 date
  status: LicenseStatus;
  renewal_cycle_months: number;  // 1-120
  metadata?: Record<string, any> | null;
}

// License response (same for GET, POST, PUT)
interface LicenseResponse {
  id: string;  // UUID
  user_id: string;  // UUID
  state: string;
  license_number: string;
  license_type: string;
  issue_date: string;
  expiration_date: string;
  status: LicenseStatus;
  renewal_cycle_months: number;
  metadata: Record<string, any> | null;
  created_at: string;  // ISO 8601 datetime
  updated_at: string;  // ISO 8601 datetime
}
```

### 2. API Client Example

```typescript
class LicenseAPI {
  private baseURL = 'http://localhost:8000/api/licenses';

  private async request(
    endpoint: string,
    options: RequestInit = {}
  ): Promise<Response> {
    const token = localStorage.getItem('access_token');

    const response = await fetch(`${this.baseURL}${endpoint}`, {
      ...options,
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${token}`,
        ...options.headers,
      },
    });

    if (!response.ok && response.status === 401) {
      // Refresh token logic here
    }

    return response;
  }

  async listLicenses(): Promise<LicenseResponse[]> {
    const response = await this.request('');
    return response.json();
  }

  async getLicense(id: string): Promise<LicenseResponse> {
    const response = await this.request(`/${id}`);
    return response.json();
  }

  async createLicense(data: LicenseCreate): Promise<LicenseResponse> {
    const response = await this.request('', {
      method: 'POST',
      body: JSON.stringify(data),
    });
    return response.json();
  }

  async updateLicense(
    id: string,
    data: LicenseCreate
  ): Promise<LicenseResponse> {
    const response = await this.request(`/${id}`, {
      method: 'PUT',
      body: JSON.stringify(data),
    });
    return response.json();
  }

  async deleteLicense(id: string): Promise<void> {
    await this.request(`/${id}`, { method: 'DELETE' });
  }
}
```

### 3. React Hook Example

```typescript
import { useState, useEffect } from 'react';

export function useLicenses() {
  const [licenses, setLicenses] = useState<LicenseResponse[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const api = new LicenseAPI();

  const fetchLicenses = async () => {
    try {
      setLoading(true);
      const data = await api.listLicenses();
      setLicenses(data);
      setError(null);
    } catch (err) {
      setError('Failed to fetch licenses');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchLicenses();
  }, []);

  const createLicense = async (data: LicenseCreate) => {
    const newLicense = await api.createLicense(data);
    setLicenses([...licenses, newLicense]);
    return newLicense;
  };

  const updateLicense = async (id: string, data: LicenseCreate) => {
    const updated = await api.updateLicense(id, data);
    setLicenses(licenses.map(lic => lic.id === id ? updated : lic));
    return updated;
  };

  const deleteLicense = async (id: string) => {
    await api.deleteLicense(id);
    setLicenses(licenses.filter(lic => lic.id !== id));
  };

  return {
    licenses,
    loading,
    error,
    createLicense,
    updateLicense,
    deleteLicense,
    refresh: fetchLicenses,
  };
}
```

---

## Testing the API

### Using curl

**Create License**:
```bash
curl -X POST http://localhost:8000/api/licenses \
  -H "Authorization: Bearer <access_token>" \
  -H "Content-Type: application/json" \
  -d '{
    "state": "CA",
    "license_number": "A123456",
    "license_type": "MD",
    "issue_date": "2020-01-15",
    "expiration_date": "2026-01-15",
    "status": "active",
    "renewal_cycle_months": 24
  }'
```

**List Licenses**:
```bash
curl http://localhost:8000/api/licenses \
  -H "Authorization: Bearer <access_token>"
```

**Get License by ID**:
```bash
curl http://localhost:8000/api/licenses/123e4567-e89b-12d3-a456-426614174000 \
  -H "Authorization: Bearer <access_token>"
```

**Update License**:
```bash
curl -X PUT http://localhost:8000/api/licenses/123e4567-e89b-12d3-a456-426614174000 \
  -H "Authorization: Bearer <access_token>" \
  -H "Content-Type: application/json" \
  -d '{
    "state": "CA",
    "license_number": "A123456-RENEWED",
    "license_type": "MD",
    "issue_date": "2020-01-15",
    "expiration_date": "2028-01-15",
    "status": "active",
    "renewal_cycle_months": 24
  }'
```

**Delete License**:
```bash
curl -X DELETE http://localhost:8000/api/licenses/123e4567-e89b-12d3-a456-426614174000 \
  -H "Authorization: Bearer <access_token>"
```

---

## HIPAA Compliance Notes

### PHI Data Points
All license data is Protected Health Information (PHI):
- `license_number` - Medical license number
- `state` - Practice location
- `license_type` - Provider type
- All dates and metadata

### Security Measures
- ✅ JWT authentication required for all endpoints
- ✅ User isolation enforced (users only see their own licenses)
- ✅ All access is audited for compliance
- ✅ Input validation prevents injection attacks
- ✅ No PHI in error messages (generic error responses)
- ✅ Database constraints prevent data integrity issues

### Audit Logging
All license operations (create, read, update, delete) are audited with:
- User ID
- Timestamp
- Action performed
- IP address (future enhancement)

---

## Business Rules

1. **One License Per State**: Users can only have one active license per state
2. **Date Validation**: Expiration date must be after issue date
3. **State Validation**: Only valid US state codes are accepted (50 states)
4. **Ownership**: Users can only access their own licenses
5. **Status Values**: Only predefined status values are allowed
6. **Renewal Cycle**: Must be between 1-120 months

---

## Breaking Changes Log

**Version 1.0.0** (2025-11-04)
- Initial release
- No breaking changes

---

## Support

**Questions?**
- Backend issues: Ask Claude Code
- Frontend integration: Ask Cursor AI
- Contract changes: Coordinate between agents

**Documentation**:
- OpenAPI Spec: `http://localhost:8000/api/docs`
- ReDoc: `http://localhost:8000/api/redoc`
- This contract: `modules/licenses/API-CONTRACT.md`

---

## Next Steps for Frontend Integration

1. **Implement TypeScript types** from this contract
2. **Create API client** using the provided examples
3. **Build license management UI**:
   - License list view (table with state, type, expiration)
   - Add license form
   - Edit license form
   - Delete confirmation dialog
4. **Add expiration warnings** (licenses expiring soon)
5. **Implement state-based filtering/sorting**
6. **Test with mock data** then connect to real API
