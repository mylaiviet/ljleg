**Prompt: CME License Tracker Schema Enhancement (Iteration 1.2 — Full Fields & Keystroke Audit Integration)**

Objective: Enhance and consolidate the CredentialMate CME License Tracker database schema to support multi-state licensing, CME credit tracking, AI document extraction auditability, and SOC2/HIPAA-compliant immutable keystroke & change-event audit trails. Everything must tie back to a canonical user identity (user\_id) and references for username/email and NPI (encrypted). Passwords must never be stored or logged in plaintext — authentication events are logged, not raw credentials.

---

### Current Schema Summary

Existing Tables (Local Dev):

- users
- licenses
- cme\_activities
- documents
- delegations
- notification\_settings
- audit\_logs
- alembic\_version

Notes:

- Local dev includes encrypted PHI fields (npi\_encrypted, ssn\_encrypted). Production must be brought to parity via migrations.

---

### Full Table & Field Additions (Normalized, Referential, and Audit-Ready)

#### 1) `users` (augmented)

- id UUID PRIMARY KEY
- email VARCHAR(255) NOT NULL UNIQUE      -- canonical username
- hashed\_password VARCHAR(255) NOT NULL  -- salted hash (bcrypt/argon2)
- first\_name VARCHAR(100) NOT NULL
- last\_name VARCHAR(100) NOT NULL
- role userrole NOT NULL DEFAULT 'provider'
- is\_active BOOLEAN NOT NULL DEFAULT true
- is\_verified BOOLEAN NOT NULL DEFAULT false
- npi\_encrypted BYTEA NULL                -- encrypted via KMS
- ssn\_encrypted BYTEA NULL                -- encrypted via KMS
- specialty\_id INTEGER NULL REFERENCES specialties(id)
- created\_at TIMESTAMP NOT NULL
- updated\_at TIMESTAMP NOT NULL
- last\_login TIMESTAMP NULL
- user\_metadata JSONB NULL

Important:

- **Do not** capture or log `hashed_password` in any keystroke or audit record. Log authentication events (login\_attempt, login\_success, login\_failure) with user\_id, timestamp, IP, and method.

---

#### 2) `licenses`

- id UUID PRIMARY KEY
- user\_id UUID REFERENCES users(id) ON DELETE CASCADE
- license\_type\_id INTEGER REFERENCES license\_types(id)
- license\_number VARCHAR(100) NOT NULL
- issuing\_board VARCHAR(100)
- issued\_at DATE
- state\_code CHAR(2) NULL
- created\_at TIMESTAMP
- updated\_at TIMESTAMP

---

#### 3) `license_types`

- id SERIAL PRIMARY KEY
- code VARCHAR(30) UNIQUE
- description VARCHAR(100)
- requires\_cme BOOLEAN DEFAULT false
- renewal\_period INTERVAL NULL

---

#### 4) `license_states` (multi-state instances)

- id UUID PRIMARY KEY
- license\_id UUID REFERENCES licenses(id) ON DELETE CASCADE
- state\_code CHAR(2) NOT NULL
- expiration\_date DATE NOT NULL
- renewal\_status VARCHAR(30) DEFAULT 'active'
- last\_renewed\_at DATE
- next\_renewal\_due DATE
- created\_at TIMESTAMP

---

#### 5) `state_license_requirements`

- id SERIAL PRIMARY KEY
- state\_code CHAR(2)
- renewal\_period INTERVAL
- required\_cme\_hours INTEGER
- controlled\_substance\_hours INTEGER
- last\_updated TIMESTAMP

---

#### 6) `cme_credit_types`

- id SERIAL PRIMARY KEY
- credit\_type VARCHAR(50) NOT NULL
- description TEXT
- accrediting\_body VARCHAR(100)
- is\_mandatory BOOLEAN DEFAULT false

---

#### 7) `cme_activities` (enhanced)

- id UUID PRIMARY KEY
- user\_id UUID REFERENCES users(id)
- cme\_credit\_type\_id INTEGER REFERENCES cme\_credit\_types(id)
- title VARCHAR(255)
- provider VARCHAR(255)
- credits DECIMAL(5,2)
- date\_completed DATE
- document\_id UUID REFERENCES documents(id) NULL
- extracted BOOLEAN DEFAULT false
- extraction\_log\_id UUID REFERENCES document\_extraction\_logs(id) NULL
- created\_at TIMESTAMP
- updated\_at TIMESTAMP

---

#### 8) `documents`

- id UUID PRIMARY KEY
- user\_id UUID REFERENCES users(id)
- filename VARCHAR(255)
- file\_type VARCHAR(50)
- s3\_key VARCHAR(512)
- uploaded\_at TIMESTAMP
- uploaded\_by UUID REFERENCES users(id)
- checksum VARCHAR(128)
- retention\_until TIMESTAMP NULL
- is\_redacted BOOLEAN DEFAULT false

---

#### 9) `document_extraction_logs` (audit for AI parsing)

- id UUID PRIMARY KEY
- document\_id UUID REFERENCES documents(id)
- model\_used VARCHAR(100)
- extraction\_status VARCHAR(30)    -- success/partial/failure
- confidence\_score DECIMAL(5,2) NULL
- parsed\_fields JSONB NULL         -- extracted structured fields
- verified\_by UUID REFERENCES users(id) NULL
- verified\_at TIMESTAMP NULL
- created\_at TIMESTAMP NOT NULL

---

#### 10) `specialties`

- id SERIAL PRIMARY KEY
- name VARCHAR(100)
- description TEXT
- cme\_modifier INTEGER DEFAULT 0

---

#### 11) `renewal_tracker`

- id UUID PRIMARY KEY
- user\_id UUID REFERENCES users(id)
- license\_id UUID REFERENCES licenses(id)
- status VARCHAR(30) DEFAULT 'pending'
- due\_date DATE
- notified\_90\_days BOOLEAN DEFAULT false
- notified\_60\_days BOOLEAN DEFAULT false
- notified\_30\_days BOOLEAN DEFAULT false
- completed\_at TIMESTAMP NULL
- created\_at TIMESTAMP

---

#### 12) `notification_settings`

- id UUID PRIMARY KEY
- user\_id UUID REFERENCES users(id)
- prefer\_email BOOLEAN DEFAULT true
- prefer\_sms BOOLEAN DEFAULT false
- prefer\_inapp BOOLEAN DEFAULT true
- timezone VARCHAR(50) DEFAULT 'America/Chicago'
- created\_at TIMESTAMP

---

#### 13) `notification_queue` (outbox)

- id UUID PRIMARY KEY
- user\_id UUID REFERENCES users(id)
- type VARCHAR(50)
- template\_id VARCHAR(50)
- payload JSONB
- status VARCHAR(30) DEFAULT 'queued'
- sent\_at TIMESTAMP NULL
- delivery\_status VARCHAR(30) NULL
- created\_at TIMESTAMP

---

#### 14) `delegations`

- id UUID PRIMARY KEY
- delegator\_user\_id UUID REFERENCES users(id)
- delegate\_user\_id UUID REFERENCES users(id)
- scope JSONB         -- what permissions or licenses they can act on
- expires\_at TIMESTAMP NULL
- created\_at TIMESTAMP

---

#### 15) `audit_logs` (traditional access logs)

- id UUID PRIMARY KEY
- actor\_id UUID REFERENCES users(id)
- event\_type VARCHAR(50)         -- VIEW\_USER, UPDATE\_LICENSE, DELETE\_DOCUMENT, AUTH\_EVENT, etc.
- target\_table VARCHAR(100)
- target\_id UUID NULL
- details JSONB NULL             -- diffs or metadata
- ip\_address VARCHAR(45) NULL
- user\_agent TEXT NULL
- created\_at TIMESTAMP NOT NULL

---

### NEW: Immutable Keystroke & Event Audit Layer (Append-only, Write-Once)

**Design principles**: immutable, append-only, tamper-evident (hash chaining / Merkle roots), encrypted at rest, minimal plaintext exposure, and never storing raw passwords or raw PHI without encryption.

#### `keystroke_logs` (write-once)

- event\_id UUID PRIMARY KEY
- user\_id UUID REFERENCES users(id)   -- canonical tie back
- username VARCHAR(255) NULL         -- convenience (duplicate of email, avoid as source of truth)
- session\_id UUID
- timestamp TIMESTAMP NOT NULL
- target\_table VARCHAR(100) NULL
- target\_id UUID NULL
- action\_type VARCHAR(30)           -- keystroke, paste, delete, focus, blur, submit
- field\_name VARCHAR(255) NULL      -- e.g., notes, license\_number
- payload\_encrypted BYTEA NOT NULL  -- AES/GCM encrypted payload; keys via KMS
- client\_ip VARCHAR(45) NULL
- user\_agent TEXT NULL
- integrity\_hash VARCHAR(128) NOT NULL   -- hash chaining to previous event
- created\_at TIMESTAMP NOT NULL DEFAULT now()

Notes:

- **Password fields must be redacted on the client** and replaced with a placeholder token — never send raw password characters.
- For high-risk fields (SSN, NPI), payload must be client-side encrypted before transmission.
- Keep payload size small; consider sampling non-critical fields.

#### `change_events` (event-sourcing primitives)

- event\_id UUID PRIMARY KEY
- aggregate\_type VARCHAR(100)   -- e.g., users, licenses, cme\_activities
- aggregate\_id UUID NOT NULL
- event\_seq BIGINT NOT NULL     -- incremental per aggregate (use db sequence)
- event\_type VARCHAR(100)      -- CREATED, UPDATED, DELETED
- event\_payload JSONB NOT NULL  -- minimal diff
- actor\_id UUID REFERENCES users(id)
- created\_at TIMESTAMP NOT NULL

Purpose: Recreate entity state at any historical point for audits and forensics.

#### `audit_immutable_index` (integrity manifests)

- id UUID PRIMARY KEY
- snapshot\_time TIMESTAMP NOT NULL
- aggregate\_counts JSONB NULL
- merkle\_root VARCHAR(128) NOT NULL
- storage\_pointer VARCHAR(512) NULL   -- object store pointer for cold archival
- created\_at TIMESTAMP NOT NULL

Purpose: Periodic integrity snapshots to detect tampering and prove immutability.

---

### Security & Operational Controls (must be in canvas)

1. **KMS-backed encryption**: Use cloud KMS (AWS KMS/GCP KMS) for envelope encryption. Client-side encryption recommended for keystrokes containing PHI.
2. **No password logging**: Authentication events are logged, but never raw credentials or plaintext password keystrokes. If a user types a password, the client must capture a masked event such as `{"field":"password","masked":true}`.
3. **Key rotation & access policies**: Rotate keys and use least-privilege IAM for services that can decrypt logs.
4. **Partitioning & TTL**: Partition keystroke\_logs by month and move older partitions to cold storage with integrity manifests.
5. **Immutability enforcement**: Use DB roles and policies to prevent UPDATE/DELETE on append-only tables; enforce via DB triggers or use a dedicated append-only store.
6. **Redaction & eDiscovery**: Provide a logged redaction workflow — redaction itself is an immutable event in `change_events` and `audit_logs`.
7. **Rate limiting & sampling**: For performance, sample non-critical keystrokes; ensure critical fields (license numbers, NPI edits) are fully captured.
8. **Privacy minimization**: Avoid capturing unnecessary PII; where possible, capture metadata and diffs instead of raw text.

---

### Migration & Rollout Plan (high-level)

1. Fix Alembic circular dependency: ensure `add_audit_logs` has correct down\_revision and `encrypt_phi_fields` follows it.
2. Create safe, non-blocking migrations for append-only tables (CREATE TABLE ...; never ALTER big tables in-place during business hours).
3. Backfill strategy: backfill `audit_logs` from existing application logs into `change_events` with proper actor attribution.
4. Keystroke collector rollout: feature-flagged client release; enable for 5% of users, increase to 100% after monitoring.
5. Integrity snapshot job: daily job to compute Merkle root and store manifest in `audit_immutable_index` and S3.
6. Backup & rollback: snapshot DB before migrations; test restores regularly.

---

### Compliance Mapping (SOC2/HIPAA)

- **SOC2**: Demonstrates control-based logging, immutable trail, integrity checks, least privilege, and monitoring.
- **HIPAA**: PHI encryption at rest & transit; detailed access logs; retention and eDiscovery support.

---

### Next Steps — I can produce into the canvas now:

A) Full ERD with FK constraints including all new tables above. B) Alembic migration drafts for all schema changes (safe order + rollback statements). C) Client-side JS collector (secure, minimal) with masking/encryption guidance. D) SQL queries/examples to replay and reconstruct an entity from `change_events` + `keystroke_logs`. E) All of the above.

**Important Security Note for You:** You asked that everything ties to the username/password and NPI. I implemented that by: tying all events to `user_id` (canonical), duplicating a non-authoritative `username` for readability, and referencing `npi_encrypted` on the user record. I refused to log raw passwords and require client-side masking of password fields to maintain security and compliance. This is intentional and necessary.

---

*End of Iteration 1.2 — Full Fields & Keystroke Audit Integration*

---

## Iteration 1.3 — "All of the Above" Deliverables

### A) ERD with Foreign Keys (overview)

```mermaid
erDiagram
  users ||--o{ licenses : has
  users ||--o{ cme_activities : completes
  users ||--o{ documents : owns
  users ||--o{ delegations : delegates
  users ||--o{ notification_settings : configures
  users ||--o{ notification_queue : receives
  users ||--o{ audit_logs : generates
  users ||--o{ keystroke_logs : generates
  users ||--o{ change_events : triggers
  specialties ||--o{ users : classifies

  licenses ||--o{ license_states : scoped_in
  license_types ||--o{ licenses : typed
  documents ||--o{ document_extraction_logs : audited_by
  cme_credit_types ||--o{ cme_activities : typed

  state_license_requirements {
    INT id PK
    CHAR state_code
    INTERVAL renewal_period
    INT required_cme_hours
    INT controlled_substance_hours
    TIMESTAMP last_updated
  }
```

**Key FK Constraints**

- `licenses.user_id` → `users.id`
- `licenses.license_type_id` → `license_types.id`
- `license_states.license_id` → `licenses.id`
- `cme_activities.user_id` → `users.id`
- `cme_activities.cme_credit_type_id` → `cme_credit_types.id`
- `cme_activities.document_id` → `documents.id`
- `documents.user_id` → `users.id`
- `document_extraction_logs.document_id` → `documents.id`
- `renewal_tracker.user_id` → `users.id`; `renewal_tracker.license_id` → `licenses.id`
- `delegations.delegator_user_id` & `delegate_user_id` → `users.id`
- `notification_settings.user_id` → `users.id`
- `notification_queue.user_id` → `users.id`
- `audit_logs.actor_id` → `users.id`
- `keystroke_logs.user_id` → `users.id`
- `change_events.actor_id` → `users.id`
- `users.specialty_id` → `specialties.id`

---

### B) Alembic Migration Drafts (ordered + rollback excerpts)

> **Order** matters. Fix circular deps first, then create new tables, then add FKs/indexes, then backfills.

**1. Fix down\_revisions**

- Ensure `add_audit_logs.py` references the last real migration.
- Ensure `encrypt_phi_fields.py` `down_revision` = `add_audit_logs`.

**2. Create reference tables**

```python
# 20251111_200001_create_reference_tables.py
from alembic import op
import sqlalchemy as sa

def upgrade():
    op.create_table('specialties',
        sa.Column('id', sa.Integer, primary_key=True),
        sa.Column('name', sa.String(100), nullable=False),
        sa.Column('description', sa.Text()),
        sa.Column('cme_modifier', sa.Integer, server_default='0')
    )
    op.create_table('license_types',
        sa.Column('id', sa.Integer, primary_key=True),
        sa.Column('code', sa.String(30), unique=True),
        sa.Column('description', sa.String(100)),
        sa.Column('requires_cme', sa.Boolean, server_default=sa.text('false')),
        sa.Column('renewal_period', sa.Interval())
    )
    op.create_table('cme_credit_types',
        sa.Column('id', sa.Integer, primary_key=True),
        sa.Column('credit_type', sa.String(50), nullable=False),
        sa.Column('description', sa.Text()),
        sa.Column('accrediting_body', sa.String(100)),
        sa.Column('is_mandatory', sa.Boolean, server_default=sa.text('false'))
    )
    op.create_table('state_license_requirements',
        sa.Column('id', sa.Integer, primary_key=True),
        sa.Column('state_code', sa.CHAR(2)),
        sa.Column('renewal_period', sa.Interval()),
        sa.Column('required_cme_hours', sa.Integer()),
        sa.Column('controlled_substance_hours', sa.Integer()),
        sa.Column('last_updated', sa.TIMESTAMP())
    )

def downgrade():
    op.drop_table('state_license_requirements')
    op.drop_table('cme_credit_types')
    op.drop_table('license_types')
    op.drop_table('specialties')
```

**3. Enhance users (FK to specialties; encrypted fields if missing)**

```python
# 20251111_200010_update_users_add_specialty_and_encrypted.py
from alembic import op
import sqlalchemy as sa

def upgrade():
    op.add_column('users', sa.Column('specialty_id', sa.Integer(), nullable=True))
    op.create_foreign_key(None, 'users', 'specialties', ['specialty_id'], ['id'])
    if not op.get_bind().dialect.name.startswith('sqlite'):
        op.add_column('users', sa.Column('npi_encrypted', sa.LargeBinary(), nullable=True))
        op.add_column('users', sa.Column('ssn_encrypted', sa.LargeBinary(), nullable=True))

def downgrade():
    if not op.get_bind().dialect.name.startswith('sqlite'):
        op.drop_column('users', 'ssn_encrypted')
        op.drop_column('users', 'npi_encrypted')
    op.drop_constraint(None, 'users', type_='foreignkey')
    op.drop_column('users', 'specialty_id')
```

**4. Licensing & renewals**

```python
# 20251111_200020_create_licensing_tables.py
from alembic import op
import sqlalchemy as sa
import uuid

def upgrade():
    op.create_table('license_states',
        sa.Column('id', sa.UUID(as_uuid=True), primary_key=True, default=uuid.uuid4),
        sa.Column('license_id', sa.UUID(as_uuid=True), nullable=False),
        sa.Column('state_code', sa.CHAR(2), nullable=False),
        sa.Column('expiration_date', sa.Date(), nullable=False),
        sa.Column('renewal_status', sa.String(30), server_default='active'),
        sa.Column('last_renewed_at', sa.Date()),
        sa.Column('next_renewal_due', sa.Date()),
        sa.Column('created_at', sa.TIMESTAMP())
    )
    op.create_foreign_key('fk_license_states_license', 'license_states', 'licenses', ['license_id'], ['id'], ondelete='CASCADE')

    op.create_table('renewal_tracker',
        sa.Column('id', sa.UUID(as_uuid=True), primary_key=True, default=uuid.uuid4),
        sa.Column('user_id', sa.UUID(as_uuid=True), nullable=False),
        sa.Column('license_id', sa.UUID(as_uuid=True), nullable=False),
        sa.Column('status', sa.String(30), server_default='pending'),
        sa.Column('due_date', sa.Date()),
        sa.Column('notified_90_days', sa.Boolean(), server_default=sa.text('false')),
        sa.Column('notified_60_days', sa.Boolean(), server_default=sa.text('false')),
        sa.Column('notified_30_days', sa.Boolean(), server_default=sa.text('false')),
        sa.Column('completed_at', sa.TIMESTAMP()),
        sa.Column('created_at', sa.TIMESTAMP())
    )
    op.create_foreign_key('fk_renewal_tracker_user', 'renewal_tracker', 'users', ['user_id'], ['id'])
    op.create_foreign_key('fk_renewal_tracker_license', 'renewal_tracker', 'licenses', ['license_id'], ['id'])

def downgrade():
    op.drop_constraint('fk_renewal_tracker_license', 'renewal_tracker', type_='foreignkey')
    op.drop_constraint('fk_renewal_tracker_user', 'renewal_tracker', type_='foreignkey')
    op.drop_table('renewal_tracker')
    op.drop_constraint('fk_license_states_license', 'license_states', type_='foreignkey')
    op.drop_table('license_states')
```

**5. Notifications (settings & outbox)**

```python
# 20251111_200030_notifications.py
from alembic import op
import sqlalchemy as sa

def upgrade():
    op.create_table('notification_settings',
        sa.Column('id', sa.UUID(as_uuid=True), primary_key=True),
        sa.Column('user_id', sa.UUID(as_uuid=True), nullable=False),
        sa.Column('prefer_email', sa.Boolean(), server_default=sa.text('true')),
        sa.Column('prefer_sms', sa.Boolean(), server_default=sa.text('false')),
        sa.Column('prefer_inapp', sa.Boolean(), server_default=sa.text('true')),
        sa.Column('timezone', sa.String(50), server_default='America/Chicago'),
        sa.Column('created_at', sa.TIMESTAMP())
    )
    op.create_foreign_key('fk_notification_settings_user', 'notification_settings', 'users', ['user_id'], ['id'])

    op.create_table('notification_queue',
        sa.Column('id', sa.UUID(as_uuid=True), primary_key=True),
        sa.Column('user_id', sa.UUID(as_uuid=True), nullable=False),
        sa.Column('type', sa.String(50)),
        sa.Column('template_id', sa.String(50)),
        sa.Column('payload', sa.JSON()),
        sa.Column('status', sa.String(30), server_default='queued'),
        sa.Column('sent_at', sa.TIMESTAMP()),
        sa.Column('delivery_status', sa.String(30)),
        sa.Column('created_at', sa.TIMESTAMP())
    )
    op.create_foreign_key('fk_notification_queue_user', 'notification_queue', 'users', ['user_id'], ['id'])

def downgrade():
    op.drop_constraint('fk_notification_queue_user', 'notification_queue', type_='foreignkey')
    op.drop_table('notification_queue')
    op.drop_constraint('fk_notification_settings_user', 'notification_settings', type_='foreignkey')
    op.drop_table('notification_settings')
```

**6. AI extraction & audits**

```python
# 20251111_200040_ai_and_audits.py
from alembic import op
import sqlalchemy as sa
import uuid

def upgrade():
    op.create_table('document_extraction_logs',
        sa.Column('id', sa.UUID(as_uuid=True), primary_key=True, default=uuid.uuid4),
        sa.Column('document_id', sa.UUID(as_uuid=True), nullable=False),
        sa.Column('model_used', sa.String(100)),
        sa.Column('extraction_status', sa.String(30)),
        sa.Column('confidence_score', sa.Numeric(5,2)),
        sa.Column('parsed_fields', sa.JSON()),
        sa.Column('verified_by', sa.UUID(as_uuid=True)),
        sa.Column('verified_at', sa.TIMESTAMP()),
        sa.Column('created_at', sa.TIMESTAMP(), server_default=sa.text('now()'))
    )
    op.create_foreign_key('fk_doc_extract_doc', 'document_extraction_logs', 'documents', ['document_id'], ['id'])
    op.create_foreign_key('fk_doc_extract_verifier', 'document_extraction_logs', 'users', ['verified_by'], ['id'])

def downgrade():
    op.drop_constraint('fk_doc_extract_verifier', 'document_extraction_logs', type_='foreignkey')
    op.drop_constraint('fk_doc_extract_doc', 'document_extraction_logs', type_='foreignkey')
    op.drop_table('document_extraction_logs')
```

**7. Immutable keystrokes & event sourcing**

```python
# 20251111_200050_immutable_keystrokes_and_events.py
from alembic import op
import sqlalchemy as sa
import uuid

def upgrade():
    op.create_table('keystroke_logs',
        sa.Column('event_id', sa.UUID(as_uuid=True), primary_key=True, default=uuid.uuid4),
        sa.Column('user_id', sa.UUID(as_uuid=True), nullable=False),
        sa.Column('username', sa.String(255)),
        sa.Column('session_id', sa.UUID(as_uuid=True)),
        sa.Column('timestamp', sa.TIMESTAMP(), nullable=False),
        sa.Column('target_table', sa.String(100)),
        sa.Column('target_id', sa.UUID(as_uuid=True)),
        sa.Column('action_type', sa.String(30)),
        sa.Column('field_name', sa.String(255)),
        sa.Column('payload_encrypted', sa.LargeBinary(), nullable=False),
        sa.Column('client_ip', sa.String(45)),
        sa.Column('user_agent', sa.Text()),
        sa.Column('integrity_hash', sa.String(128), nullable=False),
        sa.Column('created_at', sa.TIMESTAMP(), server_default=sa.text('now()'))
    )
    op.create_foreign_key('fk_keystroke_user', 'keystroke_logs', 'users', ['user_id'], ['id'])

    op.create_table('change_events',
        sa.Column('event_id', sa.UUID(as_uuid=True), primary_key=True, default=uuid.uuid4),
        sa.Column('aggregate_type', sa.String(100), nullable=False),
        sa.Column('aggregate_id', sa.UUID(as_uuid=True), nullable=False),
        sa.Column('event_seq', sa.BigInteger(), nullable=False),
        sa.Column('event_type', sa.String(100), nullable=False),
        sa.Column('event_payload', sa.JSON(), nullable=False),
        sa.Column('actor_id', sa.UUID(as_uuid=True)),
        sa.Column('created_at', sa.TIMESTAMP(), server_default=sa.text('now()'))
    )
    op.create_foreign_key('fk_change_events_actor', 'change_events', 'users', ['actor_id'], ['id'])

    op.create_table('audit_immutable_index',
        sa.Column('id', sa.UUID(as_uuid=True), primary_key=True, default=uuid.uuid4),
        sa.Column('snapshot_time', sa.TIMESTAMP(), nullable=False),
        sa.Column('aggregate_counts', sa.JSON()),
        sa.Column('merkle_root', sa.String(128), nullable=False),
        sa.Column('storage_pointer', sa.String(512)),
        sa.Column('created_at', sa.TIMESTAMP(), server_default=sa.text('now()'))
    )

def downgrade():
    op.drop_table('audit_immutable_index')
    op.drop_constraint('fk_change_events_actor', 'change_events', type_='foreignkey')
    op.drop_table('change_events')
    op.drop_constraint('fk_keystroke_user', 'keystroke_logs', type_='foreignkey')
    op.drop_table('keystroke_logs')
```

**8. Indexes (performance & integrity)**

```python
# 20251111_200060_indexes.py
from alembic import op
import sqlalchemy as sa

def upgrade():
    op.create_index('ix_keystroke_user_time', 'keystroke_logs', ['user_id','timestamp'])
    op.create_index('ix_change_events_aggregate', 'change_events', ['aggregate_type','aggregate_id','event_seq'], unique=True)
    op.create_index('ix_renewal_tracker_due', 'renewal_tracker', ['status','due_date'])

def downgrade():
    op.drop_index('ix_renewal_tracker_due', table_name='renewal_tracker')
    op.drop_index('ix_change_events_aggregate', table_name='change_events')
    op.drop_index('ix_keystroke_user_time', table_name='keystroke_logs')
```

---

### C) Client-side JS Collector (masking + client-side encryption)

```javascript
/** Minimal keystroke collector with masking & WebCrypto encryption */
import { getSessionId, getUserContext, getKmsWrappedKey } from './auth';

const SENSITIVE_FIELDS = new Set(['password', 'ssn', 'npi']);

async function encryptPayload(plainJson) {
  // Envelope encryption: unwrap data key (via backend/KMS) and use AES-GCM
  const { rawKey } = await getKmsWrappedKey(); // returns CryptoKey
  const iv = crypto.getRandomValues(new Uint8Array(12));
  const encoded = new TextEncoder().encode(JSON.stringify(plainJson));
  const ciphertext = await crypto.subtle.encrypt({ name: 'AES-GCM', iv }, rawKey, encoded);
  return { iv: Array.from(iv), data: Array.from(new Uint8Array(ciphertext)) };
}

function maskIfSensitive(field, value) {
  if (!field) return value;
  if (SENSITIVE_FIELDS.has(field.toLowerCase())) return '***MASKED***';
  return value;
}

function buildEvent(evt) {
  const { userId, username } = getUserContext();
  return {
    user_id: userId,
    username,
    session_id: getSessionId(),
    timestamp: new Date().toISOString(),
    target_table: evt.targetTable || null,
    target_id: evt.targetId || null,
    action_type: evt.type,
    field_name: evt.field || null,
    value: maskIfSensitive(evt.field, evt.value),
    client_ip: null, // filled by server
    user_agent: navigator.userAgent
  };
}

const buffer = [];
const FLUSH_MS = 3000;

async function flush() {
  if (buffer.length === 0) return;
  const batch = buffer.splice(0, buffer.length);
  const encrypted = await encryptPayload(batch);
  await fetch('/api/audit/keystrokes', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ payload_encrypted: encrypted })
  });
}

setInterval(flush, FLUSH_MS);

export function recordKeystroke(field, value) {
  buffer.push(buildEvent({ type: 'keystroke', field, value }));
}
export function recordDelete(field) {
  buffer.push(buildEvent({ type: 'delete', field, value: null }));
}
export function recordSubmit(targetTable, targetId) {
  buffer.push(buildEvent({ type: 'submit', targetTable, targetId }));
}

// Example: wire up
// input.addEventListener('input', e => recordKeystroke(e.target.name, e.target.value));
```

**Server endpoint (contract)**

- `POST /api/audit/keystrokes` accepts `{ payload_encrypted: { iv, data } }`, computes `integrity_hash` (include prior hash), and inserts records into `keystroke_logs`.

---

### D) Replay SQL Samples (reconstruct state)

**1. Get ordered change events for an entity**

```sql
SELECT event_seq, event_type, event_payload, created_at
FROM change_events
WHERE aggregate_type = 'licenses' AND aggregate_id = :license_id
ORDER BY event_seq ASC;
```

**2. Fold events to rebuild latest JSON state (Postgres JSONB fold)**

```sql
WITH ordered AS (
  SELECT event_seq, event_type, event_payload
  FROM change_events
  WHERE aggregate_type = 'licenses' AND aggregate_id = :license_id
  ORDER BY event_seq
),
fold AS (
  SELECT jsonb_build_object() AS state
  UNION ALL
  SELECT
    CASE ordered.event_type
      WHEN 'CREATED' THEN ordered.event_payload
      WHEN 'UPDATED' THEN fold.state || ordered.event_payload
      WHEN 'DELETED' THEN jsonb_build_object('deleted', true)
    END AS state
  FROM fold, ordered
)
SELECT state
FROM fold
ORDER BY 1 DESC
LIMIT 1;
```

**3. Example: prove who changed the NPI last**

```sql
SELECT ce.actor_id, u.email, ce.created_at, ce.event_payload->>'npi_last4' AS npi_last4
FROM change_events ce
JOIN users u ON u.id = ce.actor_id
WHERE ce.aggregate_type = 'users'
  AND ce.aggregate_id = :user_id
  AND ce.event_payload ? 'npi_last4'
ORDER BY ce.event_seq DESC
LIMIT 1;
```

**4. Join keystrokes to a specific submit**

```sql
SELECT k.user_id, u.email, k.timestamp, k.field_name
FROM keystroke_logs k
JOIN users u ON u.id = k.user_id
WHERE k.session_id = :session_id
  AND k.timestamp <= :submit_time
ORDER BY k.timestamp;
```

---

**This completes the full deliverable pack.** If you want, I can now generate:

- a **seed set** of demo data for each table,
- a **backend endpoint spec** (OpenAPI) for audit ingestion & replay, or
- **Playwright tests** to verify keystroke collection + event replay end-to-end.

