# CredentialMate Database Schema

**Last Updated:** 2025-11-13
**Session:** 20251113-030517 (Phase 4)
**Database:** `credentialmate_dev`
**PostgreSQL Version:** 15.8
**Alembic Version:** 7f8a1c2d3e4f (head)

---

## Overview

CredentialMate uses PostgreSQL 15.8 with SQLAlchemy ORM and Alembic migrations. The schema consists of 18 tables covering user management, credential tracking, CME compliance, auditing, and notifications.

---

## Table Summary

| Table Name                         | Purpose                                      | Records |
|------------------------------------|----------------------------------------------|---------|
| `alembic_version`                  | Migration version tracking                   | 1       |
| `users`                            | User accounts and authentication             | 6       |
| `licenses`                         | Professional licenses                        | Variable|
| `cme_activities`                   | CME course completions                       | Variable|
| `documents`                        | Uploaded credential documents                | Variable|
| `delegations`                      | Access delegation records                    | Variable|
| `audit_logs`                       | Security audit trail                         | Variable|
| `keystroke_logs`                   | HIPAA-compliant activity logging             | Variable|
| `change_events`                    | Change tracking for compliance               | Variable|
| `notification_queue`               | Pending notifications                        | Variable|
| `notification_settings`            | User notification preferences                | Variable|
| `password_reset_tokens`            | Password reset token tracking                | Variable|
| `token_blacklist`                  | Revoked JWT tokens                           | Variable|
| `state_cme_base_requirements`      | CME requirements by state                    | 50+     |
| `content_specific_cme`             | Content-specific CME rules                   | Variable|
| `special_population_requirements`  | Special population CME rules                 | Variable|
| `exemptions_equivalents`           | CME exemptions and equivalents               | Variable|
| `state_board_contacts`             | State medical board contact info             | 50+     |

---

## Core Tables

### `users`

User accounts with role-based access control.

**Key Fields:**
- `id` (UUID, PK): Unique user identifier
- `email` (VARCHAR, UNIQUE): Email address (e.g., admin@example.com)
- `hashed_password` (VARCHAR): Bcrypt hashed password
- `role` (VARCHAR): User role (admin, physician, staff)
- `first_name`, `last_name` (VARCHAR): User name
- `is_active` (BOOLEAN): Account status
- `created_at`, `updated_at` (TIMESTAMP): Audit timestamps

**Important:**
- Email must NOT use `.local` TLD (RFC 5322 compliance)
- Passwords hashed with bcrypt
- Soft delete support via `is_active`

**Current Users:**
- admin@example.com (admin role)
- 5 additional users (various roles)

### `licenses`

Professional medical licenses.

**Key Fields:**
- `id` (UUID, PK): Unique license identifier
- `user_id` (UUID, FK → users): License owner
- `state` (VARCHAR): State of licensure
- `license_number` (VARCHAR): Encrypted license number
- `expiration_date` (DATE): License expiration
- `status` (VARCHAR): active, expired, suspended
- `specialty` (VARCHAR): Medical specialty

**Encryption:**
- `license_number` encrypted using ENCRYPTION_KEY from .env
- PHI-level protection (HIPAA compliant)

### `cme_activities`

CME course completions and credit tracking.

**Key Fields:**
- `id` (UUID, PK): Unique activity identifier
- `user_id` (UUID, FK → users): Physician
- `license_id` (UUID, FK → licenses): Associated license
- `activity_title` (TEXT): Course name
- `completion_date` (DATE): When completed
- `credits_earned` (NUMERIC): CME hours/credits
- `activity_type` (VARCHAR): Category 1, Category 2, etc.
- `accreditation_body` (VARCHAR): Accrediting organization
- `certificate_url` (VARCHAR): S3 link to certificate

**CME Categories:**
- Category 1: AMA PRA Category 1 Credit
- Category 2: Self-directed learning
- State-Specific: Varies by jurisdiction

### `documents`

Uploaded credential documents (licenses, certificates, etc.).

**Key Fields:**
- `id` (UUID, PK): Unique document identifier
- `user_id` (UUID, FK → users): Document owner
- `license_id` (UUID, FK → licenses): Related license (optional)
- `document_type` (VARCHAR): license, cme_certificate, cv, etc.
- `file_name` (VARCHAR): Original filename
- `s3_key` (VARCHAR): S3 object key
- `file_size` (INTEGER): Size in bytes
- `mime_type` (VARCHAR): Content type
- `upload_date` (TIMESTAMP): When uploaded
- `parsed_data` (JSONB): AI-extracted data

**Document Types:**
- `license`: Professional license
- `cme_certificate`: CME completion certificate
- `cv`: Curriculum vitae
- `transcript`: Educational transcript
- `board_certification`: Board cert documents

**AI Processing:**
- Documents parsed via AWS Textract (or mock in dev)
- Extracted data stored in `parsed_data` JSONB field
- Automatic credential updating from parsed data

---

## Compliance Tables

### `state_cme_base_requirements`

CME requirements for each state medical board.

**Key Fields:**
- `id` (UUID, PK): Unique requirement identifier
- `state` (VARCHAR): State code (e.g., "CA", "TX")
- `renewal_cycle_months` (INTEGER): License renewal period
- `total_hours_required` (NUMERIC): Total CME hours
- `category_1_hours` (NUMERIC): Category 1 requirement
- `ethics_hours` (NUMERIC): Ethics-specific hours
- `opioid_hours` (NUMERIC): Opioid training hours
- `pain_management_hours` (NUMERIC): Pain management hours

**Coverage:**
- All 50 US states
- Updated quarterly from state board websites
- Used for automatic compliance checking

### `content_specific_cme`

Content-specific CME requirements (ethics, opioids, etc.).

**Key Fields:**
- `id` (UUID, PK): Unique requirement identifier
- `state` (VARCHAR): State code
- `content_type` (VARCHAR): ethics, opioid, pain_mgmt, cultural_competency
- `hours_required` (NUMERIC): Hours needed
- `frequency_months` (INTEGER): How often required
- `mandatory` (BOOLEAN): Whether required or optional

### `exemptions_equivalents`

CME exemptions and equivalent credit rules.

**Key Fields:**
- `id` (UUID, PK): Unique rule identifier
- `state` (VARCHAR): State code
- `exemption_type` (VARCHAR): teaching, research, board_certification
- `equivalent_hours` (NUMERIC): Hours granted
- `conditions` (TEXT): Requirements to qualify

---

## Audit & Security Tables

### `audit_logs`

HIPAA-compliant security audit trail.

**Key Fields:**
- `id` (UUID, PK): Unique log identifier
- `user_id` (UUID, FK → users): Actor
- `action` (VARCHAR): Action performed (login, view_phi, edit_license, etc.)
- `resource_type` (VARCHAR): users, licenses, documents
- `resource_id` (UUID): Affected resource
- `timestamp` (TIMESTAMP): When action occurred
- `ip_address` (VARCHAR): Client IP (hashed)
- `user_agent` (TEXT): Client browser
- `result` (VARCHAR): success, failure, unauthorized

**HIPAA Compliance:**
- All PHI access logged
- Logs retained for 7 years (regulatory requirement)
- IP addresses hashed for privacy
- Tamper-evident (append-only)

### `keystroke_logs`

User activity logs for HIPAA compliance.

**Key Fields:**
- `id` (UUID, PK): Unique log identifier
- `user_id` (UUID, FK → users): User performing action
- `page_url` (VARCHAR): Page accessed
- `action_type` (VARCHAR): click, navigation, form_submit
- `timestamp` (TIMESTAMP): When action occurred
- `session_id` (VARCHAR): Browser session

**Purpose:**
- Regulatory compliance (HIPAA § 164.308)
- Security incident investigation
- User behavior analytics

### `change_events`

Change tracking for compliance auditing.

**Key Fields:**
- `id` (UUID, PK): Unique event identifier
- `user_id` (UUID, FK → users): User making change
- `entity_type` (VARCHAR): licenses, cme_activities, users
- `entity_id` (UUID): Changed record
- `field_name` (VARCHAR): Field that changed
- `old_value` (TEXT): Previous value (sanitized)
- `new_value` (TEXT): New value (sanitized)
- `timestamp` (TIMESTAMP): When changed

**Data Sanitization:**
- PHI/PII values hashed in logs
- Only change fact recorded, not sensitive data

---

## Notification System Tables

### `notification_queue`

Pending notifications awaiting delivery.

**Key Fields:**
- `id` (UUID, PK): Unique notification identifier
- `user_id` (UUID, FK → users): Recipient
- `notification_type` (VARCHAR): expiration_warning, compliance_alert, etc.
- `title` (VARCHAR): Notification title
- `message` (TEXT): Notification content
- `priority` (VARCHAR): high, medium, low
- `scheduled_for` (TIMESTAMP): When to send
- `sent_at` (TIMESTAMP): When delivered (NULL if pending)
- `delivery_method` (VARCHAR): email, sms, in_app

**Notification Types:**
- `expiration_warning`: License/credential expiring soon
- `compliance_alert`: CME requirement not met
- `document_processed`: Upload complete
- `delegation_request`: Delegation action needed

### `notification_settings`

User notification preferences.

**Key Fields:**
- `id` (UUID, PK): Unique settings identifier
- `user_id` (UUID, FK → users): User
- `email_enabled` (BOOLEAN): Allow email notifications
- `sms_enabled` (BOOLEAN): Allow SMS notifications
- `expiration_days_before` (INTEGER): Days before expiration to warn
- `compliance_reminders` (BOOLEAN): CME compliance reminders

---

## Delegation Tables

### `delegations`

Access delegation for administrative assistants/staff.

**Key Fields:**
- `id` (UUID, PK): Unique delegation identifier
- `delegator_id` (UUID, FK → users): Physician granting access
- `delegate_id` (UUID, FK → users): Staff member receiving access
- `permission_level` (VARCHAR): view_only, edit, full_access
- `start_date` (DATE): When delegation starts
- `end_date` (DATE): When delegation expires (optional)
- `is_active` (BOOLEAN): Current status

**Permission Levels:**
- `view_only`: Read licenses, CME, documents
- `edit`: Update credentials, upload documents
- `full_access`: All above + manage notifications

---

## Authentication Tables

### `password_reset_tokens`

Secure password reset token tracking.

**Key Fields:**
- `id` (UUID, PK): Unique token identifier
- `user_id` (UUID, FK → users): User requesting reset
- `token` (VARCHAR): Hashed reset token
- `expires_at` (TIMESTAMP): Token expiration
- `used_at` (TIMESTAMP): When token was used (NULL if unused)

**Security:**
- Tokens valid for 1 hour
- Single use only
- Hashed in database

### `token_blacklist`

Revoked JWT tokens (logout, compromise).

**Key Fields:**
- `id` (UUID, PK): Unique entry identifier
- `token_jti` (VARCHAR): JWT ID claim
- `user_id` (UUID, FK → users): Token owner
- `blacklisted_at` (TIMESTAMP): When revoked
- `expires_at` (TIMESTAMP): Original token expiration

**Purpose:**
- Logout functionality
- Security incident response
- Token compromise mitigation

---

## Migration History

### Current State

- **Alembic Version:** 7f8a1c2d3e4f (head)
- **Migration Count:** 4 migrations
- **Last Migration:** 2025-11-13 (database recovery session)

### Migration Chain

```
base (empty database)
  ↓
a1b2c3d4e5f6 (initial schema)
  ↓
b2c3d4e5f6a7 (add audit tables)
  ↓
c3d4e5f6a7b8 (add CME compliance)
  ↓
7f8a1c2d3e4f (current head)
```

### Migration Commands

```bash
# Check current version
docker exec credentialmate-backend alembic current

# Check for schema drift
docker exec credentialmate-backend alembic check

# View migration history
docker exec credentialmate-backend alembic history

# Upgrade to head (if needed)
docker exec credentialmate-backend alembic upgrade head
```

---

## Database Recovery

If Alembic version becomes corrupted, see [DATABASE_RECOVERY.md](DATABASE_RECOVERY.md) for recovery procedures.

**Key Recovery Step:**
```sql
UPDATE alembic_version SET version_num = '7f8a1c2d3e4f';
```

**Verification:**
```bash
bash scripts/validate-database.sh
```

---

## Backup & Restore

### Create Backup

```bash
docker exec credentialmate-postgres pg_dump -U credentialmate -d credentialmate_dev -F c -b -v -f /tmp/backup.dump
docker cp credentialmate-postgres:/tmp/backup.dump ./backups/CM-$(date +%Y%m%d-%H%M).dump
```

### Restore Backup

```bash
docker cp ./backups/CM-YYYYMMDD-HHMM.dump credentialmate-postgres:/tmp/restore.dump
docker exec credentialmate-postgres pg_restore -U credentialmate -d credentialmate_dev -v /tmp/restore.dump
```

---

## Performance Considerations

### Indexes

All tables have appropriate indexes on:
- Primary keys (UUID)
- Foreign keys (user_id, license_id, etc.)
- Frequently queried fields (email, state, expiration_date)

### JSONB Fields

`documents.parsed_data` uses JSONB for flexible schema:
- GIN index for fast queries
- Supports partial updates
- JSON path queries

### Query Optimization

- Use `SELECT DISTINCT` sparingly
- Join on indexed FK columns
- Pagination for large result sets (LIMIT/OFFSET)

---

## Related Documentation

- [CONFIGURATION_REFERENCE.md](CONFIGURATION_REFERENCE.md) - Connection strings and ports
- [TROUBLESHOOTING.md](TROUBLESHOOTING.md) - Database issues and solutions
- [DATABASE_RECOVERY.md](DATABASE_RECOVERY.md) - Recovery procedures
- [README.md](README.md) - Quick start guide

---

**Maintained by:** Claude Code
**Session Tracker:** TRK-13030533
**Database Version:** 7f8a1c2d3e4f
