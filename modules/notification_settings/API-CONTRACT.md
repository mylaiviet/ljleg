# Notification Settings API Contract

**Version**: 1.0.0
**Module**: Notification Settings
**Owner**: Claude Code
**Last Updated**: 2025-11-05

---

## Overview

The Notification Settings module allows users to configure their email notification preferences for compliance alerts, license expiration warnings, and CME deadline reminders.

**HIPAA Compliance**: Notification settings are user-specific and do not contain PHI. Settings control when compliance notifications are sent.

---

## Base URL

```
/api/settings/notifications
```

---

## Authentication

All endpoints require JWT authentication via `Authorization: Bearer {token}` header.

---

## Endpoints

### 1. Get Notification Settings (GET /api/settings/notifications)

**Purpose**: Retrieve the authenticated user's notification settings

**Auth Required**: Yes

**Request**:
```typescript
GET /api/settings/notifications

Headers:
  Authorization: Bearer {jwt_token}
```

**Response** (200 OK):
```typescript
{
  "user_id": "123e4567-e89b-12d3-a456-426614174000",
  "email_enabled": true,
  "license_expiration_days": 30,
  "cme_deadline_days": 60,
  "compliance_status_changes": true,
  "weekly_summary": false,
  "created_at": "2025-11-05T14:30:00Z",
  "updated_at": "2025-11-05T14:30:00Z"
}
```

**Response Schema** (TypeScript):
```typescript
interface NotificationSettings {
  user_id: string
  email_enabled: boolean           // Master toggle for all email notifications
  license_expiration_days: number  // Days before license expiration to send alert (0-365)
  cme_deadline_days: number        // Days before CME deadline to send alert (0-365)
  compliance_status_changes: boolean  // Notify on compliance status changes
  weekly_summary: boolean          // Send weekly compliance summary email
  created_at: string
  updated_at: string
}
```

**Default Settings** (if user has no settings record):
```typescript
{
  "email_enabled": true,
  "license_expiration_days": 30,
  "cme_deadline_days": 60,
  "compliance_status_changes": true,
  "weekly_summary": false
}
```

**Error Responses**:
- `401 Unauthorized`: Not authenticated

---

### 2. Update Notification Settings (PUT /api/settings/notifications)

**Purpose**: Update the authenticated user's notification settings

**Auth Required**: Yes

**Request**:
```typescript
PUT /api/settings/notifications

Headers:
  Authorization: Bearer {jwt_token}
  Content-Type: application/json

Body:
{
  "email_enabled": true,
  "license_expiration_days": 45,
  "cme_deadline_days": 90,
  "compliance_status_changes": false,
  "weekly_summary": true
}
```

**Request Schema** (TypeScript):
```typescript
interface UpdateNotificationSettingsRequest {
  email_enabled?: boolean
  license_expiration_days?: number  // Must be 0-365
  cme_deadline_days?: number        // Must be 0-365
  compliance_status_changes?: boolean
  weekly_summary?: boolean
}
```

**Validation Rules**:
- `license_expiration_days`: Must be between 0 and 365
- `cme_deadline_days`: Must be between 0 and 365
- All fields are optional (partial updates allowed)

**Response** (200 OK):
```typescript
{
  "user_id": "123e4567-e89b-12d3-a456-426614174000",
  "email_enabled": true,
  "license_expiration_days": 45,
  "cme_deadline_days": 90,
  "compliance_status_changes": false,
  "weekly_summary": true,
  "created_at": "2025-11-05T14:30:00Z",
  "updated_at": "2025-11-05T16:15:00Z"
}
```

**Error Responses**:
- `400 Bad Request`: Validation error (e.g., days > 365)
- `401 Unauthorized`: Not authenticated
- `422 Unprocessable Entity`: Invalid field values

---

## Data Models

### NotificationSettings Model (Database)

```python
class NotificationSettings(Base):
    __tablename__ = "notification_settings"

    id: UUID
    user_id: UUID  # FK to users table, UNIQUE
    email_enabled: bool
    license_expiration_days: int  # 0-365
    cme_deadline_days: int        # 0-365
    compliance_status_changes: bool
    weekly_summary: bool
    created_at: datetime
    updated_at: datetime

    # Relationships
    user: User  # One-to-one relationship
```

---

## Business Rules

1. **One Settings Record Per User**: Each user has exactly one notification settings record
2. **Default on First Access**: If user has no settings, return defaults (don't create DB record yet)
3. **Create on First Update**: First PUT request creates the settings record
4. **Partial Updates**: Users can update individual fields without sending all fields
5. **Range Validation**: Days fields must be 0-365
6. **Master Toggle**: If `email_enabled` is false, no emails are sent (regardless of other settings)

---

## Notification Logic (Reference)

### When Notifications Are Sent

**License Expiration Alerts**:
- Triggered daily by background job
- Sent if: `days_until_expiration <= license_expiration_days` AND `email_enabled == true`
- Email: "Your [STATE] [LICENSE_TYPE] license expires in [N] days"

**CME Deadline Alerts**:
- Triggered daily by background job
- Sent if: `days_until_license_expiration <= cme_deadline_days` AND `cme_required > cme_earned` AND `email_enabled == true`
- Email: "You need [N] more CME credits for [STATE] by [DATE]"

**Compliance Status Changes**:
- Triggered when compliance status changes (compliant → at-risk, at-risk → non-compliant)
- Sent if: `compliance_status_changes == true` AND `email_enabled == true`
- Email: "Your compliance status for [STATE] changed to [STATUS]"

**Weekly Summary**:
- Triggered every Monday at 9 AM (user's timezone)
- Sent if: `weekly_summary == true` AND `email_enabled == true`
- Email: "Your weekly compliance summary: [N] licenses, [N] compliant, [N] at-risk"

---

## Security & HIPAA Compliance

### Authentication
- ✅ All endpoints require JWT token
- ✅ Users can only access/modify their own settings

### Authorization
- ✅ User ID extracted from JWT token (no user_id in request body)
- ✅ Settings are user-scoped automatically

### Data Protection
- ✅ No PHI in notification settings
- ✅ Email addresses already stored in users table
- ✅ Settings only control notification frequency, not content

### Audit Trail
- ⚠️ Changes to notification settings are NOT audit-logged (not PHI-related)
- ℹ️ Actual notification sends ARE logged for HIPAA compliance

---

## Frontend Integration

### React Hook Example

```typescript
// hooks/use-notification-settings.ts
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { fetchApi } from '@/lib/api'

export interface NotificationSettings {
  user_id?: string
  email_enabled: boolean
  license_expiration_days: number
  cme_deadline_days: number
  compliance_status_changes: boolean
  weekly_summary: boolean
  created_at?: string
  updated_at?: string
}

const DEFAULT_SETTINGS: NotificationSettings = {
  email_enabled: true,
  license_expiration_days: 30,
  cme_deadline_days: 60,
  compliance_status_changes: true,
  weekly_summary: false
}

export function useNotificationSettings() {
  const queryClient = useQueryClient()

  // Fetch settings
  const { data: settings, isLoading, error } = useQuery({
    queryKey: ['notification-settings'],
    queryFn: async () => {
      try {
        return await fetchApi<NotificationSettings>('/api/settings/notifications')
      } catch (err) {
        // If 404, user has no settings yet - return defaults
        if (err.status === 404) {
          return DEFAULT_SETTINGS
        }
        throw err
      }
    }
  })

  // Update settings
  const updateMutation = useMutation({
    mutationFn: (data: Partial<NotificationSettings>) =>
      fetchApi<NotificationSettings>('/api/settings/notifications', {
        method: 'PUT',
        body: JSON.stringify(data)
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['notification-settings'] })
    }
  })

  return {
    settings: settings || DEFAULT_SETTINGS,
    isLoading,
    error,
    updateSettings: updateMutation.mutate,
    updateSettingsAsync: updateMutation.mutateAsync,
    isUpdating: updateMutation.isPending
  }
}
```

### Usage in Component

```typescript
function SettingsPage() {
  const { settings, isLoading, updateSettings } = useNotificationSettings()
  const [formData, setFormData] = useState(settings)

  useEffect(() => {
    if (settings) {
      setFormData(settings)
    }
  }, [settings])

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    updateSettings(formData)
  }

  return (
    <form onSubmit={handleSubmit}>
      <label>
        <input
          type="checkbox"
          checked={formData.email_enabled}
          onChange={(e) => setFormData({ ...formData, email_enabled: e.target.checked })}
        />
        Enable Email Notifications
      </label>

      {formData.email_enabled && (
        <>
          <label>
            Alert me
            <input
              type="number"
              min="0"
              max="365"
              value={formData.license_expiration_days}
              onChange={(e) => setFormData({ ...formData, license_expiration_days: parseInt(e.target.value) })}
            />
            days before license expiration
          </label>

          {/* More fields... */}
        </>
      )}

      <button type="submit">Save Settings</button>
    </form>
  )
}
```

---

## Testing Checklist

### Backend Tests
- [ ] GET /notifications - Returns default settings for new user
- [ ] GET /notifications - Returns saved settings for existing user
- [ ] GET /notifications - Requires authentication
- [ ] PUT /notifications - Creates settings on first update
- [ ] PUT /notifications - Updates existing settings
- [ ] PUT /notifications - Partial update works (only changed fields)
- [ ] PUT /notifications - Validates license_expiration_days (0-365)
- [ ] PUT /notifications - Validates cme_deadline_days (0-365)
- [ ] PUT /notifications - Rejects negative days values
- [ ] PUT /notifications - Rejects days > 365
- [ ] PUT /notifications - Requires authentication
- [ ] Authorization: Users cannot access other users' settings

### Frontend Tests
- [ ] Settings page renders form
- [ ] Form fields populate with current settings
- [ ] Toggles work (email_enabled, compliance_status_changes, weekly_summary)
- [ ] Number inputs validate range (0-365)
- [ ] Save button triggers API call
- [ ] Success message shows after save
- [ ] Loading state shows during fetch
- [ ] Error state shows on API failure

---

## Database Migration Notes

```sql
CREATE TABLE notification_settings (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,
    email_enabled BOOLEAN NOT NULL DEFAULT true,
    license_expiration_days INTEGER NOT NULL DEFAULT 30 CHECK (license_expiration_days >= 0 AND license_expiration_days <= 365),
    cme_deadline_days INTEGER NOT NULL DEFAULT 60 CHECK (cme_deadline_days >= 0 AND cme_deadline_days <= 365),
    compliance_status_changes BOOLEAN NOT NULL DEFAULT true,
    weekly_summary BOOLEAN NOT NULL DEFAULT false,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX idx_notification_settings_user ON notification_settings(user_id);
```

---

## Version History

### v1.0.0 (2025-11-05)
- Initial API design
- Two endpoints: GET and PUT
- Five configurable settings
- Default values for new users
- Range validation for days fields
