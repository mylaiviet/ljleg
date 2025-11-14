# HIPAA Implementation - Parallel AI Agent Workplan

**Goal:** Complete HIPAA compliance in 3-4 weeks instead of 6-8 weeks
**Strategy:** 4 AI agents working in parallel on independent modules
**No Overlaps:** Each agent owns specific files/modules with zero conflicts

---

## 🤖 Agent Assignment Strategy

### Agent Isolation Principles
1. **File Ownership:** Each agent owns specific files (no shared editing)
2. **Database Isolation:** Separate migration files per agent
3. **API Endpoints:** Each agent owns specific router files
4. **Testing Isolation:** Separate test files per agent
5. **Integration Points:** Defined interfaces between agents

---

## 🎯 Agent 1: Security & Headers (Week 1) - 20 hours

**Focus:** Security infrastructure, headers, CORS, PHI sanitization

### Owned Files (No other agent touches these)
```
backend/app/middleware/security_headers.py
backend/app/middleware/cors_middleware.py
backend/app/services/log_sanitizer.py
backend/app/core/logging.py
backend/tests/test_security_headers.py
backend/tests/test_log_sanitizer.py
```

### Tasks (Can complete independently)

#### Task A1: Security Headers (2h) - HIPAA-006
**Prompt for Agent 1:**
```
Implement comprehensive security headers middleware for FastAPI.

CONTEXT:
- Backend FastAPI application in backend/app/main.py
- Need HIPAA-compliant security headers

REQUIREMENTS:
1. Create backend/app/middleware/security_headers.py
2. Implement SecurityHeadersMiddleware class
3. Add these headers to ALL responses:
   - X-Content-Type-Options: nosniff
   - X-Frame-Options: DENY
   - X-XSS-Protection: 1; mode=block
   - Strict-Transport-Security: max-age=31536000; includeSubDomains
   - Content-Security-Policy: default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'
   - Referrer-Policy: strict-origin-when-cross-origin
   - Permissions-Policy: geolocation=(), microphone=(), camera=()

4. Register middleware in backend/app/main.py
5. Create test file backend/tests/test_security_headers.py

ACCEPTANCE CRITERIA:
- All headers present in response
- Test with: curl -I http://localhost:8000/api/health
- Should achieve A grade on securityheaders.com

COMMIT MESSAGE: [HIPAA-006] Add comprehensive security headers
```

#### Task A2: PHI Log Sanitization (12h) - HIPAA-003
**Prompt for Agent 1:**
```
Implement PHI sanitization for application logs to prevent Protected Health Information from appearing in logs.

CONTEXT:
- Backend FastAPI application with Python logging
- Need to redact NPI, email, SSN, names from logs
- HIPAA 45 CFR 164.312 requires PHI protection

FILES TO CREATE:
- backend/app/services/log_sanitizer.py (LogSanitizer class)
- backend/app/core/logging.py (Custom formatter)
- backend/tests/test_log_sanitizer.py

REQUIREMENTS:

1. LogSanitizer class with methods:
   - sanitize_phi(message: str) -> str
   - sanitize_dict(data: dict) -> dict

2. Redaction patterns:
   - NPI: \b\d{10}\b -> [NPI_REDACTED]
   - Email: pattern -> [EMAIL_REDACTED]
   - SSN: \d{3}-\d{2}-\d{4} -> [SSN_REDACTED]
   - Names: first_name, last_name fields -> [REDACTED]
   - DOB: date patterns -> [DOB_REDACTED]

3. Custom PHISanitizingFormatter(logging.Formatter):
   - Override format() method
   - Call sanitizer before writing log

4. Preserve for debugging:
   - Request IDs
   - Timestamps
   - Error codes
   - User IDs (UUIDs only, not emails)

5. Create tests:
   - test_sanitize_npi()
   - test_sanitize_email()
   - test_sanitize_dict()
   - test_performance() (must be <1ms overhead)

ACCEPTANCE CRITERIA:
- No NPI, email, names, SSN in logs
- Logs still useful for debugging
- Performance <1ms per log entry
- All tests pass

COMMIT MESSAGE: [HIPAA-003] Implement PHI sanitization in application logs

DO NOT MODIFY: Any audit logging files (those are owned by Agent 3)
```

#### Task A3: CORS Hardening (4h) - HIPAA-014
**Prompt for Agent 1:**
```
Harden CORS configuration to remove wildcard methods and restrict origins.

CONTEXT:
- Backend FastAPI with CORSMiddleware
- Current config too permissive (allow_methods=['*'])
- Need production-ready CORS

FILES TO MODIFY:
- backend/app/core/config.py (add CORS_ORIGINS setting)
- backend/app/main.py (update CORSMiddleware config)

REQUIREMENTS:

1. Remove allow_methods=['*']
2. Explicit methods only: ['GET', 'POST', 'PUT', 'DELETE', 'PATCH']
3. Environment-specific origins:
   - Development: ['http://localhost:3000', 'http://127.0.0.1:3000']
   - Production: ['https://www.credentialmate.com', 'https://credentialmate.com']
4. Set allow_credentials=True
5. Add expose_headers=['X-Total-Count', 'X-Page-Size', 'X-Request-ID']
6. Set max_age=3600 (cache preflight 1 hour)

EXAMPLE CODE:
```python
from fastapi.middleware.cors import CORSMiddleware

origins = settings.CORS_ORIGINS.split(',') if settings.ENVIRONMENT == 'production' else ['http://localhost:3000']

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=['GET', 'POST', 'PUT', 'DELETE', 'PATCH'],
    allow_headers=['*'],
    expose_headers=['X-Total-Count', 'X-Request-ID'],
    max_age=3600
)
```

ACCEPTANCE CRITERIA:
- No wildcard methods
- Origins explicitly whitelisted
- Development vs production configs
- Preflight cached 1 hour

COMMIT MESSAGE: [HIPAA-014] Harden CORS configuration and remove wildcard methods
```

**Agent 1 Deliverables:**
- [ ] Security headers middleware (2h)
- [ ] PHI log sanitization (12h)
- [ ] CORS hardening (4h)
- [ ] All tests passing
- [ ] 3 commits

---

## 🤖 Agent 2: Secrets & Encryption (Week 1) - 36 hours

**Focus:** AWS Secrets Manager, field-level encryption, rate limiting

### Owned Files
```
backend/app/services/secrets_manager.py
backend/app/services/encryption_service.py
backend/app/core/rate_limit.py
backend/alembic/versions/TIMESTAMP_encrypt_phi_fields.py
backend/tests/test_secrets_manager.py
backend/tests/test_encryption.py
backend/tests/test_rate_limiting.py
scripts/rotate_encryption_key.py
```

### Tasks (Can complete independently)

#### Task B1: AWS Secrets Manager (16h) - HIPAA-004
**Prompt for Agent 2:**
```
Implement AWS Secrets Manager integration for production secrets with automatic rotation.

CONTEXT:
- Currently using .env files for secrets (INSECURE)
- Need HIPAA-compliant secrets management
- Must support automatic rotation

SECRETS TO CREATE IN AWS:
1. credentialmate/prod/database (connection string, password)
2. credentialmate/prod/jwt (SECRET_KEY)
3. credentialmate/prod/encryption (Fernet key for field encryption)
4. credentialmate/prod/aws (access keys, S3 bucket)

FILES TO CREATE:
- backend/app/services/secrets_manager.py
- backend/tests/test_secrets_manager.py

FILES TO MODIFY:
- backend/app/core/config.py (load from Secrets Manager in production)

STEP 1: Create AWS secrets (run these commands):
```bash
# Database
aws secretsmanager create-secret \
  --name credentialmate/prod/database \
  --secret-string '{"username":"credentialmate","password":"GENERATE_STRONG_32_CHAR","host":"HOST","port":5432,"database":"credentialmate","connection_string":"postgresql://..."}' \
  --region us-east-1

# JWT
aws secretsmanager create-secret \
  --name credentialmate/prod/jwt \
  --secret-string '{"secret_key":"GENERATE_STRONG_32_CHAR"}' \
  --region us-east-1

# Encryption key
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
aws secretsmanager create-secret \
  --name credentialmate/prod/encryption \
  --secret-string '{"key":"OUTPUT_FROM_ABOVE"}' \
  --region us-east-1
```

STEP 2: Implement SecretsManagerService:
```python
import boto3
import json
from functools import lru_cache

class SecretsManagerService:
    def __init__(self, region_name='us-east-1'):
        self.client = boto3.client('secretsmanager', region_name=region_name)

    @lru_cache(maxsize=10)
    def get_secret(self, secret_name: str) -> dict:
        response = self.client.get_secret_value(SecretId=secret_name)
        return json.loads(response['SecretString'])

    def get_database_credentials(self) -> dict:
        return self.get_secret('credentialmate/prod/database')

    def get_jwt_secret(self) -> str:
        return self.get_secret('credentialmate/prod/jwt')['secret_key']

    def get_encryption_key(self) -> str:
        return self.get_secret('credentialmate/prod/encryption')['key']
```

STEP 3: Update Settings to use Secrets Manager:
```python
class Settings(BaseSettings):
    def __init__(self):
        super().__init__()
        if self.ENVIRONMENT == "production":
            sm = SecretsManagerService()
            db_creds = sm.get_database_credentials()
            self.DATABASE_URL = db_creds['connection_string']
            self.SECRET_KEY = sm.get_jwt_secret()
            self.ENCRYPTION_KEY = sm.get_encryption_key()
```

STEP 4: Configure rotation (90-day database, 180-day JWT):
```bash
aws secretsmanager rotate-secret \
  --secret-id credentialmate/prod/database \
  --rotation-rules AutomaticallyAfterDays=90

aws secretsmanager rotate-secret \
  --secret-id credentialmate/prod/jwt \
  --rotation-rules AutomaticallyAfterDays=180
```

ACCEPTANCE CRITERIA:
- No secrets in .env or code
- Application loads secrets from AWS
- Automatic rotation configured
- IAM permissions documented
- Tests pass

COMMIT MESSAGE: [HIPAA-004] Migrate secrets to AWS Secrets Manager with rotation

COST: $1.60/month (4 secrets × $0.40)
```

#### Task B2: Field-Level Encryption with Fernet (20h) - HIPAA-007
**Prompt for Agent 2:**
```
Implement field-level encryption for NPI and SSN using Fernet (not AWS KMS for cost savings).

CONTEXT:
- NPIs and SSNs currently stored as plain text in database
- DBAs can read PHI directly from database
- Need field-level encryption for HIPAA compliance
- Use Fernet (free) instead of AWS KMS ($1.50/month)

FILES TO CREATE:
- backend/app/services/encryption_service.py
- backend/alembic/versions/TIMESTAMP_encrypt_phi_fields.py
- backend/tests/test_encryption.py
- scripts/rotate_encryption_key.py

FILES TO MODIFY:
- backend/app/models/user.py (add encrypted fields)

STEP 1: Create EncryptionService:
```python
from cryptography.fernet import Fernet
import os

class EncryptionService:
    def __init__(self):
        # Load key from Secrets Manager (set up by Task B1)
        key = os.environ.get('ENCRYPTION_KEY')
        if not key:
            from app.services.secrets_manager import SecretsManagerService
            sm = SecretsManagerService()
            key = sm.get_encryption_key()
        self.cipher = Fernet(key.encode())

    def encrypt_field(self, plaintext: str) -> bytes:
        if not plaintext:
            return None
        return self.cipher.encrypt(plaintext.encode())

    def decrypt_field(self, ciphertext: bytes) -> str:
        if not ciphertext:
            return None
        return self.cipher.decrypt(ciphertext).decode()
```

STEP 2: Update User model:
```python
from sqlalchemy import LargeBinary
from app.services.encryption_service import EncryptionService

encryption = EncryptionService()

class User(Base):
    # ... existing fields
    npi_encrypted = Column(LargeBinary, nullable=True)
    ssn_encrypted = Column(LargeBinary, nullable=True)

    @property
    def npi(self) -> str:
        return encryption.decrypt_field(self.npi_encrypted)

    @npi.setter
    def npi(self, value: str):
        self.npi_encrypted = encryption.encrypt_field(value)

    @property
    def ssn(self) -> str:
        return encryption.decrypt_field(self.ssn_encrypted)

    @ssn.setter
    def ssn(self, value: str):
        self.ssn_encrypted = encryption.encrypt_field(value)
```

STEP 3: Create Alembic migration to encrypt existing data:
```python
def upgrade():
    # Add new encrypted columns
    op.add_column('users', sa.Column('npi_encrypted', sa.LargeBinary(), nullable=True))
    op.add_column('users', sa.Column('ssn_encrypted', sa.LargeBinary(), nullable=True))

    # Encrypt existing data
    # (Provide migration code to read npi, encrypt, store in npi_encrypted)

    # Drop old plain text columns (after backup!)
    # op.drop_column('users', 'npi')
    # op.drop_column('users', 'ssn')
```

STEP 4: Create key rotation script:
```python
# scripts/rotate_encryption_key.py
# Manual rotation script (run every 180 days)
from cryptography.fernet import Fernet, MultiFernet

def rotate_encryption_key():
    # Use MultiFernet to support old + new key during migration
    # Re-encrypt all PHI with new key
    # Document process
```

ACCEPTANCE CRITERIA:
- NPI/SSN stored as encrypted bytes in database
- DBAs see only encrypted binary data
- Decryption only on explicit access
- Performance: <10ms per encryption/decryption
- Manual rotation script documented
- Tests pass

COMMIT MESSAGE: [HIPAA-007] Implement field-level encryption for NPI/SSN using Fernet

COST: $0/month (Fernet is free)

DEPENDENCY: Requires Task B1 (Secrets Manager) to be completed first
```

**Agent 2 Deliverables:**
- [ ] AWS Secrets Manager integration (16h)
- [ ] Field-level encryption with Fernet (20h)
- [ ] Key rotation script
- [ ] All tests passing
- [ ] 2 commits

---

## 🤖 Agent 3: Audit Logging & Session Management (Week 1-2) - 58 hours

**Focus:** Comprehensive audit logging, token revocation, session timeout

### Owned Files
```
backend/app/models/audit_log.py
backend/app/models/token_blacklist.py
backend/app/services/audit_service.py
backend/app/services/token_blacklist.py
backend/app/middleware/audit_middleware.py
backend/alembic/versions/TIMESTAMP_add_audit_logs.py
backend/alembic/versions/TIMESTAMP_add_token_blacklist.py
backend/tests/test_audit_logging.py
backend/tests/test_token_blacklist.py
scripts/archive-old-audit-logs.sh
```

### Tasks (Can complete independently)

#### Task C1: Audit Logging System (40h) - HIPAA-001
**Prompt for Agent 3:**
```
Implement comprehensive audit logging system with 10-year retention for HIPAA compliance.

CONTEXT:
- HIPAA 45 CFR 164.312(b) requires audit controls
- Must log all PHI access events
- 10-year retention required
- Logs must be immutable (append-only)

THIS IS A LARGE TASK - BREAK INTO PHASES:

PHASE 1: Database Schema (Day 1, 8h)

FILES TO CREATE:
- backend/app/models/audit_log.py
- backend/alembic/versions/TIMESTAMP_add_audit_logs.py

Create audit_logs table:
```python
class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(UUID, primary_key=True, default=uuid.uuid4)
    timestamp = Column(DateTime(timezone=True), server_default=func.now(), nullable=False, index=True)

    # User context
    user_id = Column(UUID, nullable=True, index=True)
    user_email = Column(String(255), nullable=True)
    user_role = Column(String(50), nullable=True)

    # Action details
    action_type = Column(String(50), nullable=False, index=True)  # CREATE, READ, UPDATE, DELETE
    resource_type = Column(String(50), nullable=False)  # Document, License, User, CME
    resource_id = Column(UUID, nullable=True)

    # PHI tracking (CRITICAL FOR HIPAA)
    phi_accessed = Column(Boolean, default=False, nullable=False, index=True)
    phi_fields = Column(JSONB, nullable=True)  # List of PHI fields accessed

    # Request context
    ip_address = Column(String(45), nullable=True)
    user_agent = Column(Text, nullable=True)
    endpoint = Column(String(255), nullable=True)
    http_method = Column(String(10), nullable=True)
    request_id = Column(String(100), nullable=True, index=True)

    # Change tracking
    changes_made = Column(JSONB, nullable=True)  # Before/after values

    # Status
    status = Column(String(20), default="success")  # success, failure, denied
    error_message = Column(Text, nullable=True)

    # Critical indexes for performance
    __table_args__ = (
        Index('idx_audit_timestamp_phi', 'timestamp', 'phi_accessed'),
        Index('idx_audit_user_action', 'user_id', 'action_type'),
        Index('idx_audit_resource', 'resource_type', 'resource_id'),
    )
```

Create migration with proper indexes.

PHASE 2: Audit Service (Day 2-3, 16h)

FILES TO CREATE:
- backend/app/services/audit_service.py
- backend/tests/test_audit_logging.py

Implement AuditService class:
```python
class AuditService:
    def __init__(self, db: Session):
        self.db = db

    def log_phi_access(
        self,
        user_id: UUID,
        action_type: str,  # READ, UPDATE, DELETE
        resource_type: str,
        resource_id: UUID,
        phi_fields: List[str],
        ip_address: str,
        user_agent: str,
        endpoint: str = None,
        request_id: str = None
    ) -> AuditLog:
        # Create audit log entry
        # Commit immediately (cannot be rolled back)
        pass

    def log_authentication_event(
        self,
        action_type: str,  # LOGIN, LOGOUT, LOGIN_FAILED
        user_id: UUID,
        email: str,
        ip_address: str,
        status: str
    ) -> AuditLog:
        pass

    def log_admin_action(
        self,
        user_id: UUID,
        action_type: str,
        resource_type: str,
        changes_made: dict
    ) -> AuditLog:
        pass

    def get_user_audit_trail(
        self,
        user_id: UUID,
        limit: int = 100,
        phi_only: bool = False
    ) -> List[AuditLog]:
        pass
```

PHASE 3: Middleware Integration (Day 4, 8h)

FILES TO CREATE:
- backend/app/middleware/audit_middleware.py

Auto-log PHI access:
```python
class AuditLoggingMiddleware(BaseHTTPMiddleware):
    PHI_ENDPOINTS = {
        "/api/documents/": "Document",
        "/api/licenses/": "License",
        "/api/cme-activities/": "CME",
        "/api/admin/providers": "User"
    }

    async def dispatch(self, request: Request, call_next):
        request_id = str(uuid.uuid4())
        request.state.request_id = request_id

        # Check if endpoint accesses PHI
        phi_endpoint = any(request.url.path.startswith(ep) for ep in self.PHI_ENDPOINTS)

        response = await call_next(request)

        # Log PHI access after successful request
        if phi_endpoint and response.status_code < 400:
            # Log to audit trail
            pass

        response.headers["X-Request-ID"] = request_id
        return response
```

PHASE 4: Archive Script (Day 5, 8h)

FILES TO CREATE:
- scripts/archive-old-audit-logs.sh

Monthly archive to S3 Glacier:
```bash
#!/bin/bash
# Archive logs older than 1 year to S3 Glacier Deep Archive
# Run monthly via cron: 0 2 1 * *

# Export to CSV
psql $DATABASE_URL -c "COPY (SELECT * FROM audit_logs WHERE timestamp < NOW() - INTERVAL '1 year') TO STDOUT CSV HEADER" | gzip > audit_logs_$(date +%Y%m).csv.gz

# Upload to S3 Glacier
aws s3 cp audit_logs_$(date +%Y%m).csv.gz s3://credentialmate-audit-archive/$(date +%Y)/ --storage-class DEEP_ARCHIVE

# Delete from database (only after successful upload)
if [ $? -eq 0 ]; then
  psql $DATABASE_URL -c "DELETE FROM audit_logs WHERE timestamp < NOW() - INTERVAL '1 year'"
fi
```

ACCEPTANCE CRITERIA:
- All PHI access logged automatically
- Authentication events logged
- Audit logs immutable (add PostgreSQL triggers to prevent UPDATE/DELETE)
- Monthly archive script works
- Admin can query audit trail
- Performance: <50ms for queries on 1M+ records
- Tests pass

COMMIT MESSAGE: [HIPAA-001] Implement comprehensive audit logging system with 10-year retention

COST: $0.05/month (S3 Glacier storage)

IMPORTANT: This is audit logging - do NOT apply PHI sanitization (that's Agent 1's job for application logs, not audit logs)
```

#### Task C2: Token Revocation & Session Timeout (18h) - HIPAA-005
**Prompt for Agent 3:**
```
Implement token blacklist and session timeout for HIPAA compliance.

CONTEXT:
- HIPAA requires 15-minute inactivity timeout
- Need token revocation for logout
- Tokens stored in localStorage (will be fixed by Agent 4)

FILES TO CREATE:
- backend/app/models/token_blacklist.py
- backend/app/services/token_blacklist.py
- backend/alembic/versions/TIMESTAMP_add_token_blacklist.py
- backend/tests/test_token_blacklist.py
- backend/app/tasks/cleanup.py

FILES TO MODIFY:
- backend/app/core/security.py (add jti to JWT)
- backend/app/core/dependencies.py (check blacklist)
- backend/app/routers/auth.py (add logout endpoint)

STEP 1: Create token_blacklist table:
```python
class TokenBlacklist(Base):
    __tablename__ = "token_blacklist"

    id = Column(UUID, primary_key=True, default=uuid.uuid4)
    token_jti = Column(String(255), unique=True, nullable=False, index=True)
    user_id = Column(UUID, nullable=False, index=True)
    revoked_at = Column(DateTime(timezone=True), server_default=func.now())
    expires_at = Column(DateTime(timezone=True), nullable=False)
    reason = Column(String(100))  # logout, admin_revoke, inactivity

    __table_args__ = (
        Index('idx_blacklist_expires', 'expires_at'),
    )
```

STEP 2: Add jti to JWT tokens:
```python
def create_access_token(data: dict) -> str:
    to_encode = data.copy()
    to_encode.update({
        "exp": datetime.utcnow() + timedelta(minutes=30),
        "jti": str(uuid.uuid4())  # Add JWT ID
    })
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm="HS256")
```

STEP 3: Check blacklist in auth dependency:
```python
async def get_current_user(token: str, db: Session) -> User:
    payload = jwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"])
    token_jti = payload.get("jti")

    # Check if token is blacklisted
    blacklist_service = TokenBlacklistService(db)
    if await blacklist_service.is_token_revoked(token_jti):
        raise HTTPException(status_code=401, detail="Token has been revoked")

    # ... rest of auth logic
```

STEP 4: Implement logout endpoint:
```python
@router.post("/logout")
async def logout(
    request: Request,
    current_user: User,
    db: Session
):
    # Get token from Authorization header
    token = request.headers.get("Authorization", "").replace("Bearer ", "")
    payload = jwt.decode(token, settings.SECRET_KEY)
    token_jti = payload.get("jti")

    # Revoke token
    blacklist_service = TokenBlacklistService(db)
    await blacklist_service.revoke_token(
        token_jti=token_jti,
        user_id=current_user.id,
        expires_at=datetime.fromtimestamp(payload["exp"]),
        reason="logout"
    )

    # Log logout event (use AuditService from Task C1)
    audit_service = AuditService(db)
    audit_service.log_authentication_event(
        action_type="LOGOUT",
        user_id=current_user.id,
        email=current_user.email,
        ip_address=request.client.host,
        status="success"
    )

    return {"message": "Successfully logged out"}
```

STEP 5: Daily cleanup job:
```python
# backend/app/tasks/cleanup.py
from apscheduler.schedulers.background import BackgroundScheduler

def cleanup_expired_tokens():
    db = SessionLocal()
    try:
        service = TokenBlacklistService(db)
        deleted = service.cleanup_expired_tokens()  # DELETE WHERE expires_at < NOW()
        logger.info(f"Cleaned up {deleted} expired tokens")
    finally:
        db.close()

scheduler = BackgroundScheduler()
scheduler.add_job(cleanup_expired_tokens, 'cron', hour=2, minute=0)  # 2 AM daily
scheduler.start()
```

ACCEPTANCE CRITERIA:
- Logout endpoint revokes tokens
- Revoked tokens return 401
- Daily cleanup removes expired tokens
- Performance: <5ms to check blacklist
- Tests pass
- Integrates with audit logging (Task C1)

COMMIT MESSAGE: [HIPAA-005] Implement session timeout and token revocation system

COST: $0/month (PostgreSQL storage)

DEPENDENCY: Requires Task C1 (AuditService) for logout logging
```

**Agent 3 Deliverables:**
- [ ] Audit logging system (40h)
- [ ] Token blacklist + session management (18h)
- [ ] Archive script
- [ ] All tests passing
- [ ] 2 commits

---

## 🤖 Agent 4: Frontend Security & Auth (Week 1-2) - 30 hours

**Focus:** Frontend authentication, inactivity timeout, httpOnly cookies, rate limiting UI

### Owned Files
```
frontend/lib/auth.ts
frontend/hooks/use-auth.ts
frontend/hooks/use-inactivity-timeout.ts
frontend/components/auth/login-form.tsx
frontend/app/login/page.tsx
backend/app/core/rate_limit.py
backend/tests/test_rate_limiting.py
```

### Tasks (Can complete independently)

#### Task D1: Rate Limiting Implementation (6h) - HIPAA-002
**Prompt for Agent 4:**
```
Implement in-memory rate limiting for authentication endpoints using slowapi.

CONTEXT:
- Less than 10 concurrent users (in-memory sufficient)
- Need brute force protection
- OWASP A7:2017 Broken Authentication

FILES TO CREATE:
- backend/app/core/rate_limit.py
- backend/tests/test_rate_limiting.py

FILES TO MODIFY:
- backend/app/main.py (register limiter)
- backend/app/routers/auth.py (add rate limits)

STEP 1: Install slowapi:
```bash
pip install slowapi==0.1.9
pip freeze > requirements.txt
```

STEP 2: Configure limiter:
```python
# backend/app/core/rate_limit.py
from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(
    key_func=get_remote_address,
    default_limits=["100/minute"]
)
```

STEP 3: Register in main.py:
```python
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from app.core.rate_limit import limiter

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
```

STEP 4: Add rate limits to auth endpoints:
```python
# backend/app/routers/auth.py
from app.core.rate_limit import limiter
from fastapi import Request

@router.post("/login")
@limiter.limit("5/15minutes")  # 5 attempts per 15 minutes
async def login(request: Request, credentials: LoginRequest, db: Session):
    # ... existing logic
    pass

@router.post("/register")
@limiter.limit("3/hour")  # 3 registrations per hour
async def register(request: Request, user_data: UserCreate, db: Session):
    # ... existing logic
    pass

@router.post("/refresh")
@limiter.limit("10/minute")  # 10 refresh attempts per minute
async def refresh_token(request: Request, refresh_token: str, db: Session):
    # ... existing logic
    pass
```

STEP 5: Test rate limiting:
```python
# backend/tests/test_rate_limiting.py
def test_login_rate_limit(client):
    # Make 5 failed login attempts
    for i in range(5):
        response = client.post("/api/auth/login", json={"email": "test@example.com", "password": "wrong"})

    # 6th attempt should be rate limited
    response = client.post("/api/auth/login", json={"email": "test@example.com", "password": "wrong"})
    assert response.status_code == 429
    assert "Retry-After" in response.headers
```

ACCEPTANCE CRITERIA:
- Login blocked after 5 attempts in 15 minutes
- Registration blocked after 3 attempts per hour
- Returns HTTP 429 with Retry-After header
- Tests pass

COMMIT MESSAGE: [HIPAA-002] Add rate limiting on authentication endpoints

COST: $0/month (in-memory)
```

#### Task D2: Frontend Inactivity Timeout (12h) - HIPAA-005 Frontend
**Prompt for Agent 4:**
```
Implement 15-minute inactivity timeout on frontend for HIPAA compliance.

CONTEXT:
- HIPAA requires automatic logout after 15 minutes inactivity
- Must track user activity (mouse, keyboard, touch)
- Redirect to login page on timeout

FILES TO CREATE:
- frontend/hooks/use-inactivity-timeout.ts
- frontend/lib/auth.ts (update logout function)

FILES TO MODIFY:
- frontend/components/dashboard/dashboard-layout.tsx (add timeout hook)

STEP 1: Create inactivity timeout hook:
```typescript
// frontend/hooks/use-inactivity-timeout.ts
import { useEffect, useRef } from 'react';
import { useRouter } from 'next/navigation';
import { logout } from '@/lib/auth';

const INACTIVITY_TIMEOUT = 15 * 60 * 1000; // 15 minutes

export function useInactivityTimeout() {
  const router = useRouter();
  const timeoutRef = useRef<NodeJS.Timeout | null>(null);

  const resetTimeout = () => {
    if (timeoutRef.current) {
      clearTimeout(timeoutRef.current);
    }

    timeoutRef.current = setTimeout(async () => {
      console.log('Session timeout due to inactivity');
      await logout();
      router.push('/login?reason=inactivity');
    }, INACTIVITY_TIMEOUT);
  };

  useEffect(() => {
    const events = ['mousedown', 'keydown', 'scroll', 'touchstart', 'click'];

    const handleActivity = () => {
      resetTimeout();
    };

    events.forEach(event => {
      document.addEventListener(event, handleActivity);
    });

    resetTimeout();

    return () => {
      if (timeoutRef.current) {
        clearTimeout(timeoutRef.current);
      }
      events.forEach(event => {
        document.removeEventListener(event, handleActivity);
      });
    };
  }, []);
}
```

STEP 2: Update logout function:
```typescript
// frontend/lib/auth.ts
export async function logout(): Promise<void> {
  const token = localStorage.getItem(AUTH_TOKEN_KEY);

  if (token) {
    try {
      // Call backend logout endpoint (created by Agent 3)
      await fetch(`${API_BASE_URL}/api/auth/logout`, {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        }
      });
    } catch (error) {
      console.error('Logout API call failed:', error);
    }
  }

  // Clear local storage
  localStorage.removeItem(AUTH_TOKEN_KEY);
  localStorage.removeItem(REFRESH_TOKEN_KEY);
  localStorage.removeItem(USER_KEY);
}
```

STEP 3: Add to dashboard layout:
```typescript
// frontend/components/dashboard/dashboard-layout.tsx
'use client';

import { useInactivityTimeout } from '@/hooks/use-inactivity-timeout';

export default function DashboardLayout({ children }) {
  useInactivityTimeout();

  return (
    <div className="dashboard-layout">
      {children}
    </div>
  );
}
```

ACCEPTANCE CRITERIA:
- Auto-logout after 15 minutes of inactivity
- Activity tracking works (mouse, keyboard, touch)
- Calls backend logout endpoint (Agent 3)
- Redirects to login with message
- Tests pass

COMMIT MESSAGE: [HIPAA-005] Implement 15-minute inactivity timeout on frontend

DEPENDENCY: Requires Agent 3 Task C2 (logout endpoint) to be completed
```

#### Task D3: Migrate to httpOnly Cookies (12h) - HIPAA-008
**Prompt for Agent 4:**
```
Migrate JWT token storage from localStorage to httpOnly cookies to prevent XSS token theft.

CONTEXT:
- Current: Tokens in localStorage (XSS vulnerable)
- Target: httpOnly cookies (JavaScript cannot access)
- OWASP A7:2017 XSS vulnerability

FILES TO MODIFY:
- backend/app/routers/auth.py (return Set-Cookie headers)
- backend/app/core/security.py (cookie utilities)
- frontend/lib/auth.ts (remove localStorage, use cookies)
- frontend/hooks/use-auth.ts (update to use cookies)

STEP 1: Update login endpoint to set cookies:
```python
# backend/app/routers/auth.py
from fastapi.responses import Response

@router.post("/login")
async def login(
    response: Response,
    credentials: LoginRequest,
    db: Session
):
    # ... existing authentication logic
    access_token = create_access_token(data={"sub": str(user.id)})
    refresh_token = create_refresh_token(data={"sub": str(user.id)})

    # Set httpOnly cookies instead of returning JSON
    response.set_cookie(
        key="access_token",
        value=access_token,
        httponly=True,
        secure=True,  # HTTPS only
        samesite="strict",  # CSRF protection
        max_age=1800  # 30 minutes
    )

    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        httponly=True,
        secure=True,
        samesite="strict",
        max_age=604800  # 7 days
    )

    # Still return user data in JSON (not sensitive)
    return {
        "user": user.to_dict(),
        "message": "Login successful"
    }
```

STEP 2: Update auth dependency to read from cookies:
```python
# backend/app/core/dependencies.py
from fastapi import Cookie

async def get_current_user(
    access_token: str = Cookie(None),
    db: Session = Depends(get_db)
) -> User:
    if not access_token:
        raise HTTPException(status_code=401, detail="Not authenticated")

    # ... rest of JWT validation logic
```

STEP 3: Update frontend to remove localStorage:
```typescript
// frontend/lib/auth.ts
export async function login(email: string, password: string): Promise<User> {
  const response = await fetch(`${API_BASE_URL}/api/auth/login`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    credentials: 'include',  // IMPORTANT: Send cookies
    body: JSON.stringify({ email, password })
  });

  if (!response.ok) {
    throw new Error('Login failed');
  }

  const data = await response.json();

  // NO MORE: localStorage.setItem(AUTH_TOKEN_KEY, data.access_token)
  // Tokens are now in httpOnly cookies!

  return data.user;
}

export async function logout(): Promise<void> {
  await fetch(`${API_BASE_URL}/api/auth/logout`, {
    method: 'POST',
    credentials: 'include'
  });

  // Cookies cleared by backend Set-Cookie with Max-Age=0
}
```

STEP 4: Update all API calls to include credentials:
```typescript
// frontend/lib/api.ts
export async function apiCall(endpoint: string, options: RequestInit = {}) {
  return fetch(`${API_BASE_URL}${endpoint}`, {
    ...options,
    credentials: 'include',  // Always send cookies
    headers: {
      'Content-Type': 'application/json',
      ...options.headers
    }
  });
}
```

ACCEPTANCE CRITERIA:
- Tokens stored in httpOnly cookies only
- JavaScript cannot access tokens (XSS protection)
- Cookies have Secure and SameSite=Strict flags
- All API calls include credentials: 'include'
- Logout clears cookies (Set-Cookie with Max-Age=0)
- Tests pass (XSS script cannot steal tokens)

COMMIT MESSAGE: [HIPAA-008] Migrate token storage from localStorage to httpOnly cookies

SECURITY TEST: Try document.cookie in browser DevTools - should NOT see access_token
```

**Agent 4 Deliverables:**
- [ ] Rate limiting (6h)
- [ ] Inactivity timeout (12h)
- [ ] httpOnly cookies (12h)
- [ ] All tests passing
- [ ] 3 commits

---

## 📅 Parallel Execution Timeline

### Week 1 Schedule

**Day 1-2 (Parallel - No Conflicts):**
- Agent 1: Security headers (2h) + Start PHI sanitization
- Agent 2: AWS Secrets Manager setup (16h)
- Agent 3: Audit log database schema (8h)
- Agent 4: Rate limiting (6h)

**Day 3-4 (Parallel - No Conflicts):**
- Agent 1: Finish PHI sanitization (10h) + CORS (4h)
- Agent 2: Field-level encryption (20h)
- Agent 3: Audit service implementation (16h)
- Agent 4: Inactivity timeout (12h)

**Day 5 (Parallel - No Conflicts):**
- Agent 1: Testing and documentation
- Agent 2: Testing and encryption key rotation script
- Agent 3: Audit middleware + archive script (16h)
- Agent 4: httpOnly cookies (12h)

**End of Week 1 Status:**
- ✅ All 5 critical tasks complete (HIPAA-001 through HIPAA-006)
- ✅ httpOnly cookies (HIPAA-008)
- ✅ Field encryption (HIPAA-007)
- ✅ Phase 1 done in 1 week instead of 2!

---

## 🔄 Integration Points (No Conflicts)

### Agent Dependencies (Clearly Defined)

```
Agent 2 (Secrets) → Agent 2 (Encryption)
  └─ Encryption needs encryption key from Secrets Manager

Agent 3 (Audit) → Agent 3 (Sessions)
  └─ Session logout logs to AuditService

Agent 3 (Sessions) → Agent 4 (Frontend)
  └─ Frontend inactivity calls backend logout endpoint

Agent 4 (Cookies) → Agent 3 (Auth Dependency)
  └─ Backend reads tokens from cookies instead of headers
```

### Integration Testing (Week 2, Day 1)

**Prompt for All Agents (After Week 1 Complete):**
```
Integration testing for all HIPAA security components.

RUN THESE TESTS:
1. Security headers present (Agent 1)
2. PHI sanitized in logs (Agent 1)
3. Secrets loaded from AWS (Agent 2)
4. NPI encrypted in database (Agent 2)
5. Audit log entry created on document access (Agent 3)
6. Logout revokes token (Agent 3)
7. Rate limiting blocks 6th login (Agent 4)
8. Inactivity timeout works (Agent 4)
9. Tokens in httpOnly cookies (Agent 4)

INTEGRATION CHECKS:
- Agent 4 logout → Agent 3 token blacklist → Agent 3 audit log ✅
- Agent 4 inactivity → Agent 3 logout endpoint → Agent 3 audit log ✅
- Agent 2 encryption → Agent 3 audit log (decrypt events) ✅

VERIFY NO CONFLICTS:
- Check no duplicate middleware registrations
- Check all imports resolve
- Check no circular dependencies
```

---

## 📊 Progress Tracking

### Week 1 Daily Standup Format

**Each agent reports:**
1. Yesterday: What I completed
2. Today: What I'm working on
3. Blockers: None (we designed no overlaps!)
4. Files touched: [list to verify no conflicts]

**Example Day 3 Standup:**
- Agent 1: "Completed PHI sanitization (12h). Today: CORS hardening (4h). Files: log_sanitizer.py, logging.py"
- Agent 2: "Completed Secrets Manager (16h). Today: Field encryption (20h). Files: encryption_service.py"
- Agent 3: "Completed audit schema (8h). Today: AuditService (16h). Files: audit_service.py"
- Agent 4: "Completed rate limiting (6h). Today: Inactivity timeout (12h). Files: use-inactivity-timeout.ts"

**Conflict Check:** ✅ No file overlaps!

---

## 🎯 Success Metrics

### Week 1 End Goals

- [ ] All 5 critical blockers complete (HIPAA-001 through HIPAA-005)
- [ ] Security headers (HIPAA-006) complete
- [ ] Field encryption (HIPAA-007) complete
- [ ] httpOnly cookies (HIPAA-008) complete
- [ ] Zero merge conflicts
- [ ] All tests passing
- [ ] Integration tests pass
- [ ] Ready for Phase 2 (Week 2)

**Time Saved:** 1 week → Complete Phase 1 in 5 days instead of 10 days!

---

## 🚀 Ready to Execute?

**To Start:**
1. Assign 4 AI agents (Claude instances, GitHub Copilot, Cursor, etc.)
2. Give each agent their section of this document
3. Each agent works independently on their owned files
4. Daily standup to verify no conflicts
5. End of week: Integration testing

**Cost: Still $2-3/month** (4x agents working in parallel changes nothing!)

Let's get it done! 🎉
