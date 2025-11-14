# CredentialMate Database Schema

**Project**: CredentialMate
**Database**: PostgreSQL 15+ (per ADR-002)
**ORM**: SQLAlchemy
**Author**: Claude Code
**Last Updated**: 2025-11-04

---

## Design Principles

### ADR-002: PostgreSQL Only
- No SQLite fallback
- Environment parity (dev = production)
- Use PostgreSQL-specific features (JSONB, pgvector)

### ADR-006: NPI-Centric Database Design
- NPI (National Provider Identifier) as primary key where appropriate
- User table uses NPI for physician identity
- Foreign keys reference NPI for data integrity

### ADR-007: JSONB Extensibility Strategy
- Use JSONB columns for flexible, extensible data
- State-specific requirements stored in JSONB
- Custom metadata in JSONB for future features

---

## Week 1 Models

### User Model

**Purpose**: User authentication and profile management

**Table**: `users`

**Fields**:
- `id` (UUID, PK): Primary key
- `npi` (String, Unique, Indexed): National Provider Identifier (10 digits)
- `email` (String, Unique, Indexed): User email (for login)
- `hashed_password` (String): Bcrypt hashed password
- `first_name` (String): User's first name
- `last_name` (String): User's last name
- `role` (Enum): User role (provider, admin)
- `is_active` (Boolean): Account active status
- `is_verified` (Boolean): Email verified status
- `created_at` (DateTime): Account creation timestamp
- `updated_at` (DateTime): Last update timestamp
- `last_login` (DateTime, Nullable): Last login timestamp
- `metadata` (JSONB, Nullable): Extensible metadata

**Indexes**:
- `idx_users_npi` on `npi`
- `idx_users_email` on `email`

**Constraints**:
- `npi` must be exactly 10 digits
- `email` must be valid email format
- `role` must be 'provider' or 'admin'

**Relationships**:
- One-to-Many with License
- One-to-Many with CMEActivity

**HIPAA Considerations**:
- NPI is PHI - audit all access
- Email is PHI - encrypt at rest
- Hash passwords with bcrypt (minimum 12 rounds)

---

### License Model

**Purpose**: Medical license tracking (multi-state support)

**Table**: `licenses`

**Fields**:
- `id` (UUID, PK): Primary key
- `user_id` (UUID, FK): Foreign key to users.id
- `state` (String): Two-letter state code (e.g., "TX", "CA")
- `license_number` (String): State-issued license number
- `license_type` (String): License type (MD, DO, NP, PA, etc.)
- `issue_date` (Date): Date license was issued
- `expiration_date` (Date): Date license expires
- `status` (Enum): License status (active, expired, inactive, suspended)
- `renewal_cycle_months` (Integer): Renewal cycle in months
- `created_at` (DateTime): Record creation timestamp
- `updated_at` (DateTime): Last update timestamp
- `metadata` (JSONB, Nullable): State-specific metadata

**Indexes**:
- `idx_licenses_user_id` on `user_id`
- `idx_licenses_state` on `state`
- `idx_licenses_expiration_date` on `expiration_date`
- `idx_licenses_user_state` on `(user_id, state)` (composite, unique)

**Constraints**:
- `state` must be valid US state code
- `license_type` must be valid medical license type
- `status` must be 'active', 'expired', 'inactive', or 'suspended'
- `expiration_date` must be after `issue_date`
- Unique constraint on `(user_id, state)` - one active license per state per user

**Relationships**:
- Many-to-One with User
- One-to-Many with CMEActivity (for state-specific tracking)

**HIPAA Considerations**:
- License numbers are PHI - audit all access
- State is PHI - aggregate statistics only in logs

---

### CMEActivity Model

**Purpose**: CME (Continuing Medical Education) activity tracking

**Table**: `cme_activities`

**Fields**:
- `id` (UUID, PK): Primary key
- `user_id` (UUID, FK): Foreign key to users.id
- `title` (String): Activity title
- `provider` (String): CME provider name
- `activity_type` (String): Type (Course, Conference, Self-Study, etc.)
- `category` (String): Category (Clinical, Ethics, Pain Management, etc.)
- `credits` (Float): Number of CME credits earned
- `completion_date` (Date): Date activity was completed
- `state` (String, Nullable): State this activity applies to (if state-specific)
- `certificate_url` (String, Nullable): S3 URL to certificate (future feature)
- `notes` (Text, Nullable): User notes
- `created_at` (DateTime): Record creation timestamp
- `updated_at` (DateTime): Last update timestamp
- `metadata` (JSONB, Nullable): Extensible metadata

**Indexes**:
- `idx_cme_user_id` on `user_id`
- `idx_cme_completion_date` on `completion_date`
- `idx_cme_category` on `category`
- `idx_cme_user_state` on `(user_id, state)`

**Constraints**:
- `credits` must be positive
- `completion_date` cannot be in the future
- `activity_type` must be valid type
- `category` must be valid category

**Relationships**:
- Many-to-One with User

**HIPAA Considerations**:
- Activity titles may contain PHI - be careful in logs
- Certificates contain PHI - encrypt S3 bucket
- Aggregate statistics only (no individual data in logs)

---

## Relationships Diagram

```
User (NPI-centric)
├── id (UUID, PK)
├── npi (String, Unique)
├── email (String, Unique)
└── ...

     │
     ├─── One-to-Many ───> License
     │                      ├── id (UUID, PK)
     │                      ├── user_id (FK)
     │                      ├── state (String)
     │                      └── ...
     │
     └─── One-to-Many ───> CMEActivity
                            ├── id (UUID, PK)
                            ├── user_id (FK)
                            ├── state (String, Nullable)
                            └── ...
```

---

## Week 2+ Models (Planned)

### AccessGrant Model
**Purpose**: Delegation system (admins manage providers)
- `id` (UUID, PK)
- `admin_user_id` (UUID, FK to users)
- `provider_user_id` (UUID, FK to users)
- `access_level` (Enum): read_only, full_access
- `granted_at` (DateTime)
- `expires_at` (DateTime, Nullable)

### AuditLog Model
**Purpose**: HIPAA-compliant audit logging
- `id` (UUID, PK)
- `user_id` (UUID, FK)
- `action` (String): login, view, create, update, delete
- `resource_type` (String): user, license, cme_activity
- `resource_id` (UUID)
- `ip_address` (String)
- `user_agent` (String)
- `timestamp` (DateTime)
- `metadata` (JSONB)

### StateRequirement Model
**Purpose**: State CME requirements (populated from seed data)
- `id` (UUID, PK)
- `state` (String, Unique)
- `renewal_cycle_months` (Integer)
- `total_hours_required` (Integer)
- `requirements` (JSONB): Category-specific requirements
- `special_requirements` (JSONB)
- `last_updated` (Date)
- `source_url` (String)

---

## Migration Strategy

### Alembic Setup
```bash
# Initialize Alembic
alembic init alembic

# Create migration
alembic revision --autogenerate -m "Create users, licenses, cme_activities tables"

# Apply migration
alembic upgrade head

# Rollback migration
alembic downgrade -1
```

### Migration Order (Week 1)
1. `001_create_users_table.py` - Users table
2. `002_create_licenses_table.py` - Licenses table
3. `003_create_cme_activities_table.py` - CME activities table

---

## Data Seeding

### Using Seed Data (from Phase 3)
```python
# Load state requirements into StateRequirement table
python scripts/data/load_state_requirements.py

# Generate test data
python scripts/test_fixtures/generate_users.py --count 100
python scripts/test_fixtures/generate_licenses.py --count 200
python scripts/test_fixtures/generate_activities.py --count 500
```

---

## HIPAA Compliance Checklist

### Encryption at Rest
- [x] DATABASE_URL uses SSL (`sslmode=require`)
- [x] RDS encryption enabled
- [x] S3 bucket encryption enabled (for certificates)

### Encryption in Transit
- [x] PostgreSQL SSL enforced
- [x] HTTPS only in production
- [x] Backend API uses TLS 1.2+

### Audit Logging
- [ ] AuditLog model created (Week 2)
- [ ] All PHI access logged
- [ ] Logs retained for 6 years (HIPAA requirement)

### Access Control
- [ ] JWT authentication enforced
- [ ] Row-level security (users can only see their own data)
- [ ] Admin role for delegation

### Data Minimization
- [x] Only collect necessary PHI
- [x] No PHI in application logs
- [x] Aggregate statistics only

---

**Maintained By**: Claude Code
**Related**: ADR-002, ADR-006, ADR-007
**Next Review**: When Week 1 models are implemented
