# Delegation Management API Contract

**Version**: 1.0.0
**Module**: Delegation
**Owner**: Claude Code
**Last Updated**: 2025-11-05

---

## Overview

The Delegation module allows providers (admins) to delegate access to their credentials to assistants, office managers, or other staff members. Delegates can view and manage licenses, CME activities, and compliance data on behalf of the provider.

**HIPAA Compliance**: All delegation operations are audit-logged. Delegates can only access data for providers who have explicitly granted them permission.

---

## Base URL

```
/api/delegation
```

---

## Authentication

All endpoints require JWT authentication via `Authorization: Bearer {token}` header.

---

## Endpoints

### 1. Assign Delegate (POST /api/delegation/assign)

**Purpose**: Allow a provider (admin) to assign a delegate to manage their credentials

**Auth Required**: Yes (provider/admin role only)

**Request**:
```typescript
POST /api/delegation/assign

Headers:
  Authorization: Bearer {jwt_token}
  Content-Type: application/json

Body:
{
  "delegate_email": "assistant@example.com",
  "delegate_name": "Mary Johnson",
  "permissions": ["view_licenses", "manage_cme", "view_compliance"]
}
```

**Request Schema** (TypeScript):
```typescript
interface AssignDelegateRequest {
  delegate_email: string       // Email of delegate user
  delegate_name: string         // Full name of delegate
  permissions: string[]         // Array of permission strings
}

// Available permissions:
// - "view_licenses": View license information
// - "manage_licenses": Add/edit/delete licenses
// - "view_cme": View CME activities
// - "manage_cme": Add/edit/delete CME activities
// - "view_compliance": View compliance dashboard
// - "export_reports": Export compliance reports
```

**Response** (201 Created):
```typescript
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "provider_id": "123e4567-e89b-12d3-a456-426614174000",
  "provider_name": "Dr. John Smith",
  "provider_npi": "1234567890",
  "delegate_email": "assistant@example.com",
  "delegate_name": "Mary Johnson",
  "permissions": ["view_licenses", "manage_cme", "view_compliance"],
  "created_at": "2025-11-05T14:30:00Z",
  "updated_at": "2025-11-05T14:30:00Z"
}
```

**Response Schema** (TypeScript):
```typescript
interface DelegationResponse {
  id: string
  provider_id: string
  provider_name: string
  provider_npi: string
  delegate_email: string
  delegate_name: string
  permissions: string[]
  created_at: string
  updated_at: string
}
```

**Error Responses**:
- `400 Bad Request`: Invalid email, missing permissions, or delegate already assigned
- `401 Unauthorized`: Not authenticated
- `403 Forbidden`: User is not a provider/admin
- `422 Unprocessable Entity`: Validation errors

---

### 2. Revoke Delegation (DELETE /api/delegation/revoke/{delegation_id})

**Purpose**: Remove a delegate's access to provider's credentials

**Auth Required**: Yes (provider/admin who created the delegation)

**Request**:
```typescript
DELETE /api/delegation/revoke/550e8400-e29b-41d4-a716-446655440000

Headers:
  Authorization: Bearer {jwt_token}
```

**Response** (200 OK):
```typescript
{
  "message": "Delegation revoked successfully",
  "delegation_id": "550e8400-e29b-41d4-a716-446655440000"
}
```

**Error Responses**:
- `401 Unauthorized`: Not authenticated
- `403 Forbidden`: Not the provider who created this delegation
- `404 Not Found`: Delegation ID does not exist

---

### 3. List Delegations (GET /api/delegation/delegations)

**Purpose**: Get all delegations created by the authenticated provider

**Auth Required**: Yes (provider/admin role)

**Request**:
```typescript
GET /api/delegation/delegations

Headers:
  Authorization: Bearer {jwt_token}
```

**Response** (200 OK):
```typescript
{
  "delegations": [
    {
      "id": "550e8400-e29b-41d4-a716-446655440000",
      "provider_id": "123e4567-e89b-12d3-a456-426614174000",
      "provider_name": "Dr. John Smith",
      "provider_npi": "1234567890",
      "delegate_email": "assistant@example.com",
      "delegate_name": "Mary Johnson",
      "permissions": ["view_licenses", "manage_cme", "view_compliance"],
      "created_at": "2025-11-05T14:30:00Z",
      "updated_at": "2025-11-05T14:30:00Z"
    }
  ],
  "total": 1
}
```

**Response Schema** (TypeScript):
```typescript
interface ListDelegationsResponse {
  delegations: DelegationResponse[]
  total: number
}
```

**Error Responses**:
- `401 Unauthorized`: Not authenticated
- `403 Forbidden`: User is not a provider/admin

---

### 4. Get Assigned Providers (GET /api/delegation/assigned-providers)

**Purpose**: Get list of providers the authenticated delegate has access to

**Auth Required**: Yes (delegate role)

**Request**:
```typescript
GET /api/delegation/assigned-providers

Headers:
  Authorization: Bearer {jwt_token}
```

**Response** (200 OK):
```typescript
{
  "providers": [
    {
      "id": "123e4567-e89b-12d3-a456-426614174000",
      "first_name": "John",
      "last_name": "Smith",
      "email": "dr.john.smith@example.com",
      "npi": "1234567890",
      "permissions": ["view_licenses", "manage_cme", "view_compliance"],
      "delegation_id": "550e8400-e29b-41d4-a716-446655440000",
      "delegated_at": "2025-11-05T14:30:00Z"
    }
  ],
  "total": 1
}
```

**Response Schema** (TypeScript):
```typescript
interface ProviderSummary {
  id: string
  first_name: string
  last_name: string
  email: string
  npi?: string
  permissions: string[]
  delegation_id: string
  delegated_at: string
}

interface AssignedProvidersResponse {
  providers: ProviderSummary[]
  total: number
}
```

**Error Responses**:
- `401 Unauthorized`: Not authenticated
- `403 Forbidden`: User is not a delegate

---

## Data Models

### Delegation Model (Database)

```python
class Delegation(Base):
    __tablename__ = "delegations"

    id: UUID
    provider_id: UUID  # FK to users table (role=provider)
    delegate_email: str
    delegate_name: str
    permissions: JSON  # Array of permission strings
    created_at: datetime
    updated_at: datetime

    # Relationships
    provider: User
```

### Permissions Enum

```python
DELEGATION_PERMISSIONS = [
    "view_licenses",
    "manage_licenses",
    "view_cme",
    "manage_cme",
    "view_compliance",
    "export_reports"
]
```

---

## Business Rules

1. **Provider-Only Creation**: Only users with role `provider` or `admin` can create delegations
2. **Email Validation**: Delegate email must be valid format
3. **Permission Validation**: All permissions must be from allowed list
4. **Unique Constraint**: One provider cannot assign the same delegate_email twice (prevent duplicates)
5. **Audit Logging**: All delegation operations (assign/revoke) are logged for HIPAA compliance
6. **Authorization**: Providers can only revoke their own delegations
7. **Delegate Access**: Delegates can only access data for providers who have assigned them

---

## Security & HIPAA Compliance

### Authentication
- ✅ All endpoints require JWT token
- ✅ Role-based access control (provider vs delegate)

### Authorization
- ✅ Providers can only manage their own delegations
- ✅ Delegates can only see providers who assigned them

### Audit Trail
- ✅ All delegation assignments logged (who assigned whom, when)
- ✅ All delegation revocations logged (who revoked, when)
- ✅ PHI access by delegates tracked in separate audit log

### Data Protection
- ✅ No PHI in delegation records (only metadata: names, emails)
- ✅ Permissions control what delegates can access

---

## Frontend Integration

### React Hook Example

```typescript
// hooks/use-delegations.ts
import { useQuery, useMutation } from '@tanstack/react-query'
import { fetchApi } from '@/lib/api'

export function useDelegations() {
  // List delegations (for providers)
  const { data: delegations, isLoading } = useQuery({
    queryKey: ['delegations'],
    queryFn: () => fetchApi<ListDelegationsResponse>('/api/delegation/delegations')
  })

  // Assign delegate
  const assignDelegate = useMutation({
    mutationFn: (data: AssignDelegateRequest) =>
      fetchApi<DelegationResponse>('/api/delegation/assign', {
        method: 'POST',
        body: JSON.stringify(data)
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['delegations'] })
    }
  })

  // Revoke delegation
  const revokeDelegate = useMutation({
    mutationFn: (delegationId: string) =>
      fetchApi(`/api/delegation/revoke/${delegationId}`, {
        method: 'DELETE'
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['delegations'] })
    }
  })

  return {
    delegations: delegations?.delegations || [],
    total: delegations?.total || 0,
    isLoading,
    assignDelegate: assignDelegate.mutate,
    revokeDelegate: revokeDelegate.mutate
  }
}

export function useAssignedProviders() {
  // Get assigned providers (for delegates)
  const { data, isLoading } = useQuery({
    queryKey: ['assigned-providers'],
    queryFn: () => fetchApi<AssignedProvidersResponse>('/api/delegation/assigned-providers')
  })

  return {
    providers: data?.providers || [],
    total: data?.total || 0,
    isLoading
  }
}
```

---

## Testing Checklist

### Backend Tests
- [ ] POST /assign - Create delegation successfully
- [ ] POST /assign - Reject duplicate delegate_email for same provider
- [ ] POST /assign - Reject invalid permissions
- [ ] POST /assign - Reject non-provider users
- [ ] DELETE /revoke - Revoke delegation successfully
- [ ] DELETE /revoke - Reject if not delegation owner
- [ ] DELETE /revoke - Return 404 for invalid delegation_id
- [ ] GET /delegations - List all provider's delegations
- [ ] GET /delegations - Empty list for provider with no delegations
- [ ] GET /assigned-providers - List providers for delegate
- [ ] GET /assigned-providers - Empty list for user with no delegations
- [ ] Authorization: Delegates cannot create delegations
- [ ] Authorization: Providers cannot see other providers' delegations

### Frontend Tests
- [ ] Delegation table renders delegations
- [ ] Add delegate form works
- [ ] Remove delegate confirmation works
- [ ] Provider switcher shows assigned providers
- [ ] Provider switcher persists selection to localStorage

---

## Migration Notes

Database migration required:
```sql
CREATE TABLE delegations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    provider_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    delegate_email VARCHAR(255) NOT NULL,
    delegate_name VARCHAR(255) NOT NULL,
    permissions JSONB NOT NULL,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    CONSTRAINT unique_provider_delegate UNIQUE(provider_id, delegate_email)
);

CREATE INDEX idx_delegations_provider ON delegations(provider_id);
CREATE INDEX idx_delegations_delegate_email ON delegations(delegate_email);
```

---

## Version History

### v1.0.0 (2025-11-05)
- Initial API design
- Four endpoints: assign, revoke, list delegations, assigned providers
- Permission-based access control
- HIPAA audit logging
