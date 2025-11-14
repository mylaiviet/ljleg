# HIPAA Implementation - AI Agent Prompts

**Goal:** Complete HIPAA compliance in 3-4 weeks with 4 AI agents working in parallel

**Timeline:** Phase 1 (Week 1) - 5 CRITICAL + 3 HIGH priority tasks

---

## 🤖 AGENT 1: Security & Headers (20 hours)

**Your Mission:** Implement security infrastructure, headers, CORS, and PHI sanitization

**Files You Own (No other agent will touch these):**
```
backend/app/middleware/security_headers.py
backend/app/middleware/cors_middleware.py
backend/app/services/log_sanitizer.py
backend/app/core/logging.py
backend/tests/test_security_headers.py
backend/tests/test_log_sanitizer.py
```

---

### Task A1: Security Headers (2h) - HIPAA-006

**Your Prompt:**
```
Implement comprehensive security headers middleware for FastAPI.

CONTEXT:
- Backend FastAPI application in backend/app/main.py
- Need HIPAA-compliant security headers for all API responses
- OWASP A6:2017 Security Misconfiguration requires proper headers

REQUIREMENTS:
1. Create backend/app/middleware/security_headers.py
2. Implement SecurityHeadersMiddleware class extending BaseHTTPMiddleware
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

CODE EXAMPLE:
```python
from starlette.middleware.base import BaseHTTPMiddleware
from fastapi import Request

class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        response.headers["Content-Security-Policy"] = "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"
        return response
```

ACCEPTANCE CRITERIA:
- All 7 headers present in every response
- Test with: curl -I http://localhost:8000/api/health
- Should achieve A grade on securityheaders.com
- Tests pass: pytest backend/tests/test_security_headers.py

COMMIT MESSAGE: [HIPAA-006] Add comprehensive security headers middleware
```

---

### Task A2: PHI Log Sanitization (12h) - HIPAA-003

**Your Prompt:**
```
Implement PHI sanitization for application logs to prevent Protected Health Information from appearing in logs.

CONTEXT:
- Backend FastAPI application with Python logging
- Need to redact NPI, email, SSN, names from logs
- HIPAA 45 CFR 164.312 requires PHI protection in all non-essential contexts
- This is for APPLICATION logs only (NOT audit logs - Agent 3 handles those)

FILES TO CREATE:
- backend/app/services/log_sanitizer.py (LogSanitizer class)
- backend/app/core/logging.py (Custom formatter)
- backend/tests/test_log_sanitizer.py

REQUIREMENTS:

1. Create LogSanitizer class with methods:
   - sanitize_phi(message: str) -> str
   - sanitize_dict(data: dict) -> dict

2. Redaction patterns (use regex):
   - NPI: \b\d{10}\b -> [NPI_REDACTED]
   - Email: \b[\w\.-]+@[\w\.-]+\.\w+\b -> [EMAIL_REDACTED]
   - SSN: \d{3}-\d{2}-\d{4} -> [SSN_REDACTED]
   - Names: first_name, last_name dict keys -> [REDACTED]
   - DOB: date patterns -> [DOB_REDACTED]

3. Custom PHISanitizingFormatter(logging.Formatter):
   - Override format() method
   - Call sanitizer.sanitize_phi() before writing log

4. Preserve for debugging:
   - Request IDs (UUIDs)
   - Timestamps
   - Error codes
   - User IDs (UUIDs only, not emails)

5. Create comprehensive tests:
   - test_sanitize_npi()
   - test_sanitize_email()
   - test_sanitize_dict()
   - test_performance() (must be <1ms overhead per log entry)

CODE EXAMPLE:
```python
import re
import logging

class LogSanitizer:
    NPI_PATTERN = re.compile(r'\b\d{10}\b')
    EMAIL_PATTERN = re.compile(r'\b[\w\.-]+@[\w\.-]+\.\w+\b')
    SSN_PATTERN = re.compile(r'\d{3}-\d{2}-\d{4}')

    def sanitize_phi(self, message: str) -> str:
        message = self.NPI_PATTERN.sub('[NPI_REDACTED]', message)
        message = self.EMAIL_PATTERN.sub('[EMAIL_REDACTED]', message)
        message = self.SSN_PATTERN.sub('[SSN_REDACTED]', message)
        return message

    def sanitize_dict(self, data: dict) -> dict:
        sanitized = data.copy()
        for key in ['first_name', 'last_name', 'email', 'npi', 'ssn']:
            if key in sanitized:
                sanitized[key] = '[REDACTED]'
        return sanitized

class PHISanitizingFormatter(logging.Formatter):
    def __init__(self):
        super().__init__()
        self.sanitizer = LogSanitizer()

    def format(self, record):
        original = super().format(record)
        return self.sanitizer.sanitize_phi(original)
```

ACCEPTANCE CRITERIA:
- No NPI (10-digit numbers) appear in logs
- No email addresses in logs
- No names in logs (except sanitized user IDs)
- No SSN patterns in logs
- Logs still useful for debugging (include request IDs, timestamps, error codes)
- Performance: <1ms overhead per log entry
- All tests pass: pytest backend/tests/test_log_sanitizer.py
- Manual verification: grep CloudWatch logs for PHI patterns returns no matches

COMMIT MESSAGE: [HIPAA-003] Implement PHI sanitization in application logs

IMPORTANT: DO NOT MODIFY audit logging files (those are owned by Agent 3).
This is ONLY for application logs (debug, info, warning, error).
Audit logs MUST contain full PHI for HIPAA compliance.
```

---

### Task A3: CORS Hardening (4h) - HIPAA-014

**Your Prompt:**
```
Harden CORS configuration to remove wildcard methods and restrict origins.

CONTEXT:
- Backend FastAPI with CORSMiddleware in backend/app/main.py
- Current config too permissive (allow_methods=['*'])
- Need production-ready CORS for HIPAA compliance
- OWASP A6:2017 requires proper access controls

FILES TO MODIFY:
- backend/app/core/config.py (add CORS_ORIGINS setting)
- backend/app/main.py (update CORSMiddleware config)

REQUIREMENTS:

1. Remove allow_methods=['*'] wildcard
2. Explicit methods only: ['GET', 'POST', 'PUT', 'DELETE', 'PATCH']
3. Environment-specific origins:
   - Development: ['http://localhost:3000', 'http://127.0.0.1:3000']
   - Production: ['https://www.credentialmate.com', 'https://credentialmate.com']
4. Set allow_credentials=True (needed for httpOnly cookies)
5. Add expose_headers=['X-Total-Count', 'X-Page-Size', 'X-Request-ID']
6. Set max_age=3600 (cache preflight for 1 hour)

CODE EXAMPLE:
```python
# backend/app/core/config.py
class Settings(BaseSettings):
    # ... existing settings
    CORS_ORIGINS: str = "http://localhost:3000,http://127.0.0.1:3000"  # Comma-separated

# backend/app/main.py
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings

# Parse origins from comma-separated string
origins = settings.CORS_ORIGINS.split(',') if settings.CORS_ORIGINS else []

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=['GET', 'POST', 'PUT', 'DELETE', 'PATCH'],  # NO WILDCARD
    allow_headers=['*'],  # Headers can stay wildcard (less risky)
    expose_headers=['X-Total-Count', 'X-Request-ID', 'X-Page-Size'],
    max_age=3600  # Cache preflight 1 hour
)
```

ENVIRONMENT VARIABLES:
```bash
# Development (.env)
CORS_ORIGINS=http://localhost:3000,http://127.0.0.1:3000

# Production (EC2 .env)
CORS_ORIGINS=https://www.credentialmate.com,https://credentialmate.com
```

ACCEPTANCE CRITERIA:
- No wildcard methods (allow_methods is explicit list)
- Origins explicitly whitelisted (no wildcards)
- Development and production configs separated
- Preflight requests cached for 1 hour (reduces OPTIONS calls)
- Credentials allowed for cookie-based auth
- Test: Browser console shows no CORS errors
- Test: curl -X OPTIONS with Origin header returns proper Access-Control headers

COMMIT MESSAGE: [HIPAA-014] Harden CORS configuration and remove wildcard methods
```

---

**Agent 1 Summary:**
- Total time: 18 hours (2 + 12 + 4)
- Tasks: 3 (Security headers, PHI sanitization, CORS hardening)
- Commits: 3
- Dependencies: None (can start immediately)

---

## 🤖 AGENT 2: Secrets & Encryption (36 hours)

**Your Mission:** Implement AWS Secrets Manager integration and field-level encryption

**Files You Own (No other agent will touch these):**
```
backend/app/services/secrets_manager.py
backend/app/services/encryption_service.py
backend/alembic/versions/TIMESTAMP_encrypt_phi_fields.py
backend/tests/test_secrets_manager.py
backend/tests/test_encryption.py
scripts/rotate_encryption_key.py
```

---

### Task B1: AWS Secrets Manager (16h) - HIPAA-004

**Your Prompt:**
```
Implement AWS Secrets Manager integration for production secrets with automatic rotation.

CONTEXT:
- Currently using .env files for secrets (INSECURE - plain text on server)
- Need HIPAA-compliant secrets management with rotation
- HIPAA 45 CFR 164.312(a)(2)(iv) requires encryption and key management
- Must support automatic rotation for database password and JWT secret

SECRETS TO CREATE IN AWS:
1. credentialmate/prod/database (PostgreSQL password, connection string)
2. credentialmate/prod/jwt (SECRET_KEY for JWT signing)
3. credentialmate/prod/encryption (Fernet key for field encryption - used by Task B2)
4. credentialmate/prod/aws (S3 bucket name, region)

FILES TO CREATE:
- backend/app/services/secrets_manager.py
- backend/tests/test_secrets_manager.py

FILES TO MODIFY:
- backend/app/core/config.py (load from Secrets Manager in production)

---

STEP 1: Create AWS Secrets (Run these AWS CLI commands)

```bash
# 1. Database credentials
aws secretsmanager create-secret \
  --name credentialmate/prod/database \
  --secret-string '{
    "username":"credentialmate",
    "password":"GENERATE_STRONG_32_CHAR_PASSWORD_HERE",
    "host":"credentialmate-db.xxxxx.us-east-1.rds.amazonaws.com",
    "port":5432,
    "database":"credentialmate",
    "connection_string":"postgresql://credentialmate:PASSWORD@HOST:5432/credentialmate"
  }' \
  --region us-east-1

# 2. JWT secret
aws secretsmanager create-secret \
  --name credentialmate/prod/jwt \
  --secret-string '{"secret_key":"GENERATE_STRONG_32_CHAR_SECRET_HERE"}' \
  --region us-east-1

# 3. Encryption key (for field-level encryption)
# Generate Fernet key first:
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
# Use output in next command:
aws secretsmanager create-secret \
  --name credentialmate/prod/encryption \
  --secret-string '{"key":"FERNET_KEY_FROM_ABOVE"}' \
  --region us-east-1

# 4. AWS S3 config
aws secretsmanager create-secret \
  --name credentialmate/prod/aws \
  --secret-string '{
    "s3_bucket":"credentialmate-documents",
    "region":"us-east-1"
  }' \
  --region us-east-1
```

---

STEP 2: Implement SecretsManagerService

```python
# backend/app/services/secrets_manager.py
import boto3
import json
from functools import lru_cache
from typing import Dict

class SecretsManagerService:
    def __init__(self, region_name: str = 'us-east-1'):
        self.client = boto3.client('secretsmanager', region_name=region_name)

    @lru_cache(maxsize=10)
    def get_secret(self, secret_name: str) -> Dict:
        """Get secret from AWS Secrets Manager (cached)."""
        try:
            response = self.client.get_secret_value(SecretId=secret_name)
            return json.loads(response['SecretString'])
        except Exception as e:
            raise Exception(f"Failed to retrieve secret {secret_name}: {str(e)}")

    def get_database_credentials(self) -> Dict:
        """Get database credentials."""
        return self.get_secret('credentialmate/prod/database')

    def get_jwt_secret(self) -> str:
        """Get JWT signing secret."""
        return self.get_secret('credentialmate/prod/jwt')['secret_key']

    def get_encryption_key(self) -> str:
        """Get field encryption key (Fernet)."""
        return self.get_secret('credentialmate/prod/encryption')['key']

    def get_aws_config(self) -> Dict:
        """Get AWS S3 configuration."""
        return self.get_secret('credentialmate/prod/aws')
```

---

STEP 3: Update Settings to use Secrets Manager

```python
# backend/app/core/config.py
from pydantic_settings import BaseSettings
import os

class Settings(BaseSettings):
    ENVIRONMENT: str = "development"
    DATABASE_URL: str = ""
    SECRET_KEY: str = ""
    ENCRYPTION_KEY: str = ""
    AWS_S3_BUCKET: str = ""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        # Load from Secrets Manager in production
        if self.ENVIRONMENT == "production":
            from app.services.secrets_manager import SecretsManagerService
            sm = SecretsManagerService()

            # Database
            db_creds = sm.get_database_credentials()
            self.DATABASE_URL = db_creds['connection_string']

            # JWT
            self.SECRET_KEY = sm.get_jwt_secret()

            # Encryption
            self.ENCRYPTION_KEY = sm.get_encryption_key()

            # AWS
            aws_config = sm.get_aws_config()
            self.AWS_S3_BUCKET = aws_config['s3_bucket']

settings = Settings()
```

---

STEP 4: Configure Automatic Rotation

```bash
# Database password rotation (every 90 days)
aws secretsmanager rotate-secret \
  --secret-id credentialmate/prod/database \
  --rotation-rules AutomaticallyAfterDays=90 \
  --region us-east-1

# JWT secret rotation (every 180 days)
aws secretsmanager rotate-secret \
  --secret-id credentialmate/prod/jwt \
  --rotation-rules AutomaticallyAfterDays=180 \
  --region us-east-1
```

---

STEP 5: IAM Permissions

Ensure EC2 instance role has:
```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "secretsmanager:GetSecretValue",
        "secretsmanager:DescribeSecret"
      ],
      "Resource": [
        "arn:aws:secretsmanager:us-east-1:ACCOUNT_ID:secret:credentialmate/prod/*"
      ]
    }
  ]
}
```

---

ACCEPTANCE CRITERIA:
- ✅ No secrets in .env files or source code
- ✅ Application loads secrets from AWS Secrets Manager at startup
- ✅ Automatic rotation configured (database 90 days, JWT 180 days)
- ✅ Application restarts gracefully when secrets rotated
- ✅ IAM permissions documented and configured
- ✅ Secrets versioned in AWS (can rollback if needed)
- ✅ Integration test: Application starts successfully with secrets from AWS
- ✅ Rotation test: Manually trigger rotation, verify app reconnects without downtime
- ✅ Security audit: git log shows no secrets in commit history
- ✅ Cost: $1.60/month (4 secrets × $0.40/month per secret)

COMMIT MESSAGE: [HIPAA-004] Migrate secrets to AWS Secrets Manager with automatic rotation

COMPLIANCE: HIPAA 45 CFR 164.312(a)(2)(iv) Encryption, NIST 800-53 SC-12 Cryptographic Key Management
```

---

### Task B2: Field-Level Encryption with Fernet (20h) - HIPAA-007

**Your Prompt:**
```
Implement field-level encryption for NPI and SSN using Fernet (NOT AWS KMS for cost savings).

CONTEXT:
- NPIs and SSNs currently stored as plain text in database
- Database administrators (DBAs) can read PHI directly from database
- Need field-level encryption for HIPAA compliance
- Use Fernet (free, AES-128 CBC + HMAC) instead of AWS KMS ($1.50/month)
- Encryption key stored in AWS Secrets Manager (from Task B1)

FILES TO CREATE:
- backend/app/services/encryption_service.py
- backend/alembic/versions/TIMESTAMP_encrypt_phi_fields.py
- backend/tests/test_encryption.py
- scripts/rotate_encryption_key.py

FILES TO MODIFY:
- backend/app/models/user.py (add encrypted fields with property decorators)

REQUIREMENTS:
- Encrypt NPI (National Provider Identifier - 10 digits)
- Encrypt SSN (Social Security Number - if collected)
- Store as encrypted bytes (LargeBinary) in database
- DBAs see only encrypted binary data when viewing database
- Decryption only on explicit property access in code
- Manual key rotation script (run every 180 days)

---

STEP 1: Create EncryptionService

```python
# backend/app/services/encryption_service.py
from cryptography.fernet import Fernet
import os
from typing import Optional

class EncryptionService:
    def __init__(self):
        # Load encryption key from environment (set by Secrets Manager)
        key = os.environ.get('ENCRYPTION_KEY')
        if not key:
            # Fallback: Load from Secrets Manager directly
            from app.services.secrets_manager import SecretsManagerService
            sm = SecretsManagerService()
            key = sm.get_encryption_key()

        self.cipher = Fernet(key.encode())

    def encrypt_field(self, plaintext: Optional[str]) -> Optional[bytes]:
        """Encrypt a string field to bytes."""
        if not plaintext:
            return None
        return self.cipher.encrypt(plaintext.encode())

    def decrypt_field(self, ciphertext: Optional[bytes]) -> Optional[str]:
        """Decrypt bytes back to string."""
        if not ciphertext:
            return None
        return self.cipher.decrypt(ciphertext).decode()

# Singleton instance
encryption_service = EncryptionService()
```

---

STEP 2: Update User Model with Encrypted Fields

```python
# backend/app/models/user.py
from sqlalchemy import Column, String, LargeBinary, UUID
from app.services.encryption_service import encryption_service

class User(Base):
    __tablename__ = "users"

    id = Column(UUID, primary_key=True)
    email = Column(String(255), unique=True, nullable=False)

    # Encrypted fields (stored as binary)
    npi_encrypted = Column(LargeBinary, nullable=True)
    ssn_encrypted = Column(LargeBinary, nullable=True)

    # Properties for transparent encryption/decryption
    @property
    def npi(self) -> Optional[str]:
        """Decrypt NPI on access."""
        return encryption_service.decrypt_field(self.npi_encrypted)

    @npi.setter
    def npi(self, value: Optional[str]):
        """Encrypt NPI on write."""
        self.npi_encrypted = encryption_service.encrypt_field(value)

    @property
    def ssn(self) -> Optional[str]:
        """Decrypt SSN on access."""
        return encryption_service.decrypt_field(self.ssn_encrypted)

    @ssn.setter
    def ssn(self, value: Optional[str]):
        """Encrypt SSN on write."""
        self.ssn_encrypted = encryption_service.encrypt_field(value)
```

---

STEP 3: Create Alembic Migration to Encrypt Existing Data

```python
# backend/alembic/versions/TIMESTAMP_encrypt_phi_fields.py
"""Encrypt existing NPI and SSN fields

Revision ID: encrypt_phi_fields
Revises: previous_revision
Create Date: 2025-11-11
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.orm import Session
from app.services.encryption_service import encryption_service

def upgrade():
    # Add new encrypted columns
    op.add_column('users', sa.Column('npi_encrypted', sa.LargeBinary(), nullable=True))
    op.add_column('users', sa.Column('ssn_encrypted', sa.LargeBinary(), nullable=True))

    # Encrypt existing data
    bind = op.get_bind()
    session = Session(bind=bind)

    # Read existing users with plain text NPI/SSN
    result = session.execute(sa.text("SELECT id, npi, ssn FROM users WHERE npi IS NOT NULL OR ssn IS NOT NULL"))

    for row in result:
        user_id = row.id

        # Encrypt NPI if exists
        if row.npi:
            encrypted_npi = encryption_service.encrypt_field(row.npi)
            session.execute(
                sa.text("UPDATE users SET npi_encrypted = :encrypted WHERE id = :id"),
                {"encrypted": encrypted_npi, "id": user_id}
            )

        # Encrypt SSN if exists
        if row.ssn:
            encrypted_ssn = encryption_service.encrypt_field(row.ssn)
            session.execute(
                sa.text("UPDATE users SET ssn_encrypted = :encrypted WHERE id = :id"),
                {"encrypted": encrypted_ssn, "id": user_id}
            )

    session.commit()

    # IMPORTANT: Only drop old columns after verifying encryption worked
    # Uncomment these lines after manual verification:
    # op.drop_column('users', 'npi')
    # op.drop_column('users', 'ssn')

def downgrade():
    # Decrypt data back to plain text
    op.add_column('users', sa.Column('npi', sa.String(10), nullable=True))
    op.add_column('users', sa.Column('ssn', sa.String(11), nullable=True))

    # ... decryption logic ...

    op.drop_column('users', 'npi_encrypted')
    op.drop_column('users', 'ssn_encrypted')
```

---

STEP 4: Create Key Rotation Script

```python
# scripts/rotate_encryption_key.py
"""
Manual encryption key rotation script.
Run every 180 days to rotate field encryption key.

PROCESS:
1. Generate new Fernet key
2. Update AWS Secrets Manager with new key
3. Re-encrypt all PHI fields with new key using MultiFernet
4. Verify all records re-encrypted successfully
"""
from cryptography.fernet import Fernet, MultiFernet
from app.services.secrets_manager import SecretsManagerService
from app.models.user import User
from app.core.database import SessionLocal

def rotate_encryption_key():
    print("🔐 Starting encryption key rotation...")

    # 1. Generate new key
    new_key = Fernet.generate_key()
    print(f"✅ Generated new key: {new_key.decode()[:20]}...")

    # 2. Get old key from Secrets Manager
    sm = SecretsManagerService()
    old_key = sm.get_encryption_key()

    # 3. Create MultiFernet (supports old + new key)
    old_cipher = Fernet(old_key.encode())
    new_cipher = Fernet(new_key)
    multi_cipher = MultiFernet([new_cipher, old_cipher])

    # 4. Re-encrypt all PHI fields
    db = SessionLocal()
    users = db.query(User).filter(
        (User.npi_encrypted.isnot(None)) | (User.ssn_encrypted.isnot(None))
    ).all()

    print(f"🔄 Re-encrypting {len(users)} user records...")

    for user in users:
        if user.npi_encrypted:
            # Decrypt with old key, encrypt with new key
            plaintext = old_cipher.decrypt(user.npi_encrypted).decode()
            user.npi_encrypted = new_cipher.encrypt(plaintext.encode())

        if user.ssn_encrypted:
            plaintext = old_cipher.decrypt(user.ssn_encrypted).decode()
            user.ssn_encrypted = new_cipher.encrypt(plaintext.encode())

    db.commit()
    print(f"✅ Re-encrypted {len(users)} records")

    # 5. Update Secrets Manager with new key
    import boto3
    client = boto3.client('secretsmanager', region_name='us-east-1')
    client.update_secret(
        SecretId='credentialmate/prod/encryption',
        SecretString=f'{{"key":"{new_key.decode()}"}}'
    )
    print("✅ Updated AWS Secrets Manager with new key")

    print("🎉 Key rotation complete! Restart application to use new key.")

if __name__ == "__main__":
    rotate_encryption_key()
```

---

ACCEPTANCE CRITERIA:
- ✅ NPI stored as encrypted bytes in database (not plain text)
- ✅ SSN stored as encrypted bytes in database
- ✅ DBA viewing database sees only encrypted binary data (gibberish)
- ✅ Decryption only occurs when explicitly accessing user.npi or user.ssn property
- ✅ Encryption key stored in AWS Secrets Manager (from Task B1)
- ✅ Performance: Encryption/decryption adds <10ms per operation
- ✅ Manual rotation script documented and tested
- ✅ Integration test: Create user with NPI, verify database shows encrypted bytes
- ✅ Query test: Can still search/filter by NPI (may need hash index)
- ✅ Migration test: Existing plaintext data successfully encrypted
- ✅ Security audit: Database dump shows only encrypted data for NPI/SSN

COMMIT MESSAGE: [HIPAA-007] Implement field-level encryption for NPI/SSN using Fernet

COMPLIANCE: HIPAA 45 CFR 164.312(a)(2)(iv) Encryption, NIST 800-171 3.13.11

COST: $0/month (Fernet is free, key stored in Secrets Manager from Task B1)

DEPENDENCY: Requires Task B1 (Secrets Manager) to be completed first for encryption key storage
```

---

**Agent 2 Summary:**
- Total time: 36 hours (16 + 20)
- Tasks: 2 (Secrets Manager, Field encryption)
- Commits: 2
- Dependencies: Task B2 depends on Task B1 (encryption key from Secrets Manager)

---

## 🤖 AGENT 3: Audit Logging & Session Management (58 hours)

**Your Mission:** Implement comprehensive audit logging and token revocation system

**Files You Own (No other agent will touch these):**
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

---

### Task C1: Comprehensive Audit Logging (40h) - HIPAA-001

**Your Prompt:**
```
Implement comprehensive audit logging system with 10-year retention for HIPAA compliance.

CONTEXT:
- HIPAA 45 CFR 164.312(b) requires audit controls to record and examine activity in systems containing PHI
- Must log ALL PHI access events (create, read, update, delete)
- 10-year retention required by HIPAA
- Logs must be immutable (append-only, cannot be modified or deleted)
- This is a LARGE 40-hour task - break into 5 phases

THIS IS THE MOST CRITICAL HIPAA REQUIREMENT - TAKE YOUR TIME AND DO IT RIGHT.

---

PHASE 1: Database Schema (Day 1, 8h)

FILES TO CREATE:
- backend/app/models/audit_log.py
- backend/alembic/versions/TIMESTAMP_add_audit_logs.py

Create comprehensive audit_logs table:

```python
# backend/app/models/audit_log.py
from sqlalchemy import Column, String, DateTime, UUID, Boolean, Text, Index, func
from sqlalchemy.dialects.postgresql import JSONB
import uuid

class AuditLog(Base):
    __tablename__ = "audit_logs"

    # Primary key
    id = Column(UUID, primary_key=True, default=uuid.uuid4)
    timestamp = Column(DateTime(timezone=True), server_default=func.now(), nullable=False, index=True)

    # User context (who did it)
    user_id = Column(UUID, nullable=True, index=True)
    user_email = Column(String(255), nullable=True)
    user_role = Column(String(50), nullable=True)  # admin, provider, delegate

    # Action details (what happened)
    action_type = Column(String(50), nullable=False, index=True)  # CREATE, READ, UPDATE, DELETE
    resource_type = Column(String(50), nullable=False)  # Document, License, User, CME
    resource_id = Column(UUID, nullable=True)

    # PHI tracking (CRITICAL FOR HIPAA)
    phi_accessed = Column(Boolean, default=False, nullable=False, index=True)
    phi_fields = Column(JSONB, nullable=True)  # List of PHI fields accessed: ["npi", "ssn", "name"]

    # Request context (how it happened)
    ip_address = Column(String(45), nullable=True)  # IPv4 or IPv6
    user_agent = Column(Text, nullable=True)
    endpoint = Column(String(255), nullable=True)  # /api/documents/123
    http_method = Column(String(10), nullable=True)  # GET, POST, PUT, DELETE
    request_id = Column(String(100), nullable=True, index=True)  # For tracing

    # Change tracking (before/after values)
    changes_made = Column(JSONB, nullable=True)  # {"field": {"old": "value1", "new": "value2"}}

    # Status
    status = Column(String(20), default="success")  # success, failure, denied
    error_message = Column(Text, nullable=True)

    # Performance indexes
    __table_args__ = (
        Index('idx_audit_timestamp_phi', 'timestamp', 'phi_accessed'),
        Index('idx_audit_user_action', 'user_id', 'action_type'),
        Index('idx_audit_resource', 'resource_type', 'resource_id'),
    )
```

Create Alembic migration:

```python
# backend/alembic/versions/TIMESTAMP_add_audit_logs.py
"""Add audit_logs table

Revision ID: add_audit_logs
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB, UUID

def upgrade():
    op.create_table(
        'audit_logs',
        sa.Column('id', UUID(), nullable=False),
        sa.Column('timestamp', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('user_id', UUID(), nullable=True),
        sa.Column('user_email', sa.String(255), nullable=True),
        sa.Column('user_role', sa.String(50), nullable=True),
        sa.Column('action_type', sa.String(50), nullable=False),
        sa.Column('resource_type', sa.String(50), nullable=False),
        sa.Column('resource_id', UUID(), nullable=True),
        sa.Column('phi_accessed', sa.Boolean(), default=False, nullable=False),
        sa.Column('phi_fields', JSONB(), nullable=True),
        sa.Column('ip_address', sa.String(45), nullable=True),
        sa.Column('user_agent', sa.Text(), nullable=True),
        sa.Column('endpoint', sa.String(255), nullable=True),
        sa.Column('http_method', sa.String(10), nullable=True),
        sa.Column('request_id', sa.String(100), nullable=True),
        sa.Column('changes_made', JSONB(), nullable=True),
        sa.Column('status', sa.String(20), default='success'),
        sa.Column('error_message', sa.Text(), nullable=True),
        sa.PrimaryKeyConstraint('id')
    )

    # Create indexes
    op.create_index('idx_audit_timestamp', 'audit_logs', ['timestamp'])
    op.create_index('idx_audit_user_id', 'audit_logs', ['user_id'])
    op.create_index('idx_audit_action_type', 'audit_logs', ['action_type'])
    op.create_index('idx_audit_phi_accessed', 'audit_logs', ['phi_accessed'])
    op.create_index('idx_audit_timestamp_phi', 'audit_logs', ['timestamp', 'phi_accessed'])
    op.create_index('idx_audit_user_action', 'audit_logs', ['user_id', 'action_type'])
    op.create_index('idx_audit_resource', 'audit_logs', ['resource_type', 'resource_id'])
    op.create_index('idx_audit_request_id', 'audit_logs', ['request_id'])

    # Add trigger to prevent UPDATE/DELETE (immutable audit log)
    op.execute("""
        CREATE OR REPLACE FUNCTION prevent_audit_log_modification()
        RETURNS TRIGGER AS $$
        BEGIN
            IF (TG_OP = 'UPDATE' OR TG_OP = 'DELETE') THEN
                RAISE EXCEPTION 'Audit logs are immutable and cannot be modified or deleted';
            END IF;
            RETURN NEW;
        END;
        $$ LANGUAGE plpgsql;
    """)

    op.execute("""
        CREATE TRIGGER audit_log_immutable
        BEFORE UPDATE OR DELETE ON audit_logs
        FOR EACH ROW EXECUTE FUNCTION prevent_audit_log_modification();
    """)

def downgrade():
    op.drop_table('audit_logs')
```

Run migration: `alembic upgrade head`

---

PHASE 2: Audit Service (Day 2-3, 16h)

FILES TO CREATE:
- backend/app/services/audit_service.py
- backend/tests/test_audit_logging.py

Implement comprehensive AuditService:

```python
# backend/app/services/audit_service.py
from sqlalchemy.orm import Session
from app.models.audit_log import AuditLog
from typing import List, Optional, Dict
from uuid import UUID
from datetime import datetime

class AuditService:
    def __init__(self, db: Session):
        self.db = db

    def log_phi_access(
        self,
        user_id: UUID,
        user_email: str,
        user_role: str,
        action_type: str,  # READ, UPDATE, DELETE
        resource_type: str,  # Document, License, CME
        resource_id: UUID,
        phi_fields: List[str],  # ["npi", "ssn", "name", "dob"]
        ip_address: str,
        user_agent: str,
        endpoint: str = None,
        http_method: str = None,
        request_id: str = None,
        changes_made: Dict = None,
        status: str = "success",
        error_message: str = None
    ) -> AuditLog:
        """
        Log PHI access event (CRITICAL FOR HIPAA).
        This is called every time PHI is accessed.
        """
        audit_entry = AuditLog(
            user_id=user_id,
            user_email=user_email,
            user_role=user_role,
            action_type=action_type,
            resource_type=resource_type,
            resource_id=resource_id,
            phi_accessed=True,  # This is a PHI access event
            phi_fields=phi_fields,
            ip_address=ip_address,
            user_agent=user_agent,
            endpoint=endpoint,
            http_method=http_method,
            request_id=request_id,
            changes_made=changes_made,
            status=status,
            error_message=error_message
        )

        self.db.add(audit_entry)
        self.db.commit()  # Commit immediately (cannot be rolled back with other transactions)
        self.db.refresh(audit_entry)

        return audit_entry

    def log_authentication_event(
        self,
        action_type: str,  # LOGIN, LOGOUT, LOGIN_FAILED, MFA_FAILED
        user_id: Optional[UUID],
        email: str,
        ip_address: str,
        user_agent: str,
        status: str,  # success, failure
        error_message: str = None,
        request_id: str = None
    ) -> AuditLog:
        """Log authentication events (login, logout, failures)."""
        audit_entry = AuditLog(
            user_id=user_id,
            user_email=email,
            action_type=action_type,
            resource_type="Authentication",
            phi_accessed=False,
            ip_address=ip_address,
            user_agent=user_agent,
            status=status,
            error_message=error_message,
            request_id=request_id
        )

        self.db.add(audit_entry)
        self.db.commit()
        self.db.refresh(audit_entry)

        return audit_entry

    def log_admin_action(
        self,
        user_id: UUID,
        user_email: str,
        action_type: str,  # GRANT_ACCESS, REVOKE_ACCESS, DELETE_USER, EXPORT_DATA
        resource_type: str,
        resource_id: UUID,
        changes_made: Dict,
        ip_address: str,
        user_agent: str,
        request_id: str = None
    ) -> AuditLog:
        """Log administrative actions (high-privilege operations)."""
        audit_entry = AuditLog(
            user_id=user_id,
            user_email=user_email,
            user_role="admin",
            action_type=action_type,
            resource_type=resource_type,
            resource_id=resource_id,
            phi_accessed=False,  # Unless explicitly accessing PHI
            ip_address=ip_address,
            user_agent=user_agent,
            changes_made=changes_made,
            status="success",
            request_id=request_id
        )

        self.db.add(audit_entry)
        self.db.commit()
        self.db.refresh(audit_entry)

        return audit_entry

    def get_user_audit_trail(
        self,
        user_id: UUID,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        action_type: Optional[str] = None,
        limit: int = 100,
        phi_only: bool = False
    ) -> List[AuditLog]:
        """
        Get audit trail for a specific user.
        Used by admins to review user activity.
        """
        query = self.db.query(AuditLog).filter(AuditLog.user_id == user_id)

        if start_date:
            query = query.filter(AuditLog.timestamp >= start_date)
        if end_date:
            query = query.filter(AuditLog.timestamp <= end_date)
        if action_type:
            query = query.filter(AuditLog.action_type == action_type)
        if phi_only:
            query = query.filter(AuditLog.phi_accessed == True)

        query = query.order_by(AuditLog.timestamp.desc()).limit(limit)

        return query.all()

    def get_resource_audit_trail(
        self,
        resource_type: str,
        resource_id: UUID,
        limit: int = 100
    ) -> List[AuditLog]:
        """
        Get audit trail for a specific resource (e.g., a document).
        Shows who accessed/modified it.
        """
        return self.db.query(AuditLog)\
            .filter(AuditLog.resource_type == resource_type)\
            .filter(AuditLog.resource_id == resource_id)\
            .order_by(AuditLog.timestamp.desc())\
            .limit(limit)\
            .all()
```

---

PHASE 3: Middleware Integration (Day 4, 8h)

FILES TO CREATE:
- backend/app/middleware/audit_middleware.py

Auto-log PHI access for specific endpoints:

```python
# backend/app/middleware/audit_middleware.py
from starlette.middleware.base import BaseHTTPMiddleware
from fastapi import Request
from app.services.audit_service import AuditService
from app.core.database import SessionLocal
import uuid

class AuditLoggingMiddleware(BaseHTTPMiddleware):
    # Map endpoints to resource types
    PHI_ENDPOINTS = {
        "/api/documents/": "Document",
        "/api/licenses/": "License",
        "/api/cme-activities/": "CME",
        "/api/admin/providers": "User",
        "/api/compliance/": "ComplianceRecord"
    }

    async def dispatch(self, request: Request, call_next):
        # Generate unique request ID for tracing
        request_id = str(uuid.uuid4())
        request.state.request_id = request_id

        # Check if endpoint accesses PHI
        phi_endpoint = any(request.url.path.startswith(ep) for ep in self.PHI_ENDPOINTS)

        # Process request
        response = await call_next(request)

        # Log PHI access after successful request
        if phi_endpoint and response.status_code < 400:
            # Get authenticated user from request state
            user = getattr(request.state, "user", None)

            if user:
                db = SessionLocal()
                try:
                    audit_service = AuditService(db)

                    # Determine resource type
                    resource_type = "Unknown"
                    for endpoint, res_type in self.PHI_ENDPOINTS.items():
                        if request.url.path.startswith(endpoint):
                            resource_type = res_type
                            break

                    # Extract resource ID from path (if present)
                    path_parts = request.url.path.split('/')
                    resource_id = None
                    if len(path_parts) > 3:
                        try:
                            resource_id = uuid.UUID(path_parts[-1])
                        except ValueError:
                            pass

                    # Log the access
                    audit_service.log_phi_access(
                        user_id=user.id,
                        user_email=user.email,
                        user_role=user.role,
                        action_type=request.method,  # GET, POST, PUT, DELETE
                        resource_type=resource_type,
                        resource_id=resource_id,
                        phi_fields=["document_data"],  # Generalized - can be more specific per endpoint
                        ip_address=request.client.host,
                        user_agent=request.headers.get("user-agent"),
                        endpoint=request.url.path,
                        http_method=request.method,
                        request_id=request_id,
                        status="success"
                    )
                finally:
                    db.close()

        # Add request ID to response headers
        response.headers["X-Request-ID"] = request_id

        return response
```

Register in main.py:

```python
# backend/app/main.py
from app.middleware.audit_middleware import AuditLoggingMiddleware

app.add_middleware(AuditLoggingMiddleware)
```

---

PHASE 4: Archive Script (Day 5, 8h)

FILES TO CREATE:
- scripts/archive-old-audit-logs.sh

Monthly archive to S3 Glacier Deep Archive:

```bash
#!/bin/bash
# Archive audit logs older than 1 year to S3 Glacier Deep Archive
# Run monthly via cron: 0 2 1 * * /path/to/archive-old-audit-logs.sh

set -e

# Configuration
DATABASE_URL="${DATABASE_URL}"
S3_BUCKET="credentialmate-audit-archive"
ARCHIVE_DATE=$(date +%Y%m)
RETENTION_DAYS=365  # Keep 1 year in database

# Export old logs to CSV
echo "Exporting audit logs older than ${RETENTION_DAYS} days..."
psql "${DATABASE_URL}" -c "\COPY (SELECT * FROM audit_logs WHERE timestamp < NOW() - INTERVAL '${RETENTION_DAYS} days') TO STDOUT CSV HEADER" | gzip > "audit_logs_${ARCHIVE_DATE}.csv.gz"

FILE_SIZE=$(du -h "audit_logs_${ARCHIVE_DATE}.csv.gz" | cut -f1)
echo "Exported ${FILE_SIZE} of audit logs"

# Upload to S3 Glacier Deep Archive
echo "Uploading to S3 Glacier Deep Archive..."
aws s3 cp "audit_logs_${ARCHIVE_DATE}.csv.gz" \
    "s3://${S3_BUCKET}/$(date +%Y)/audit_logs_${ARCHIVE_DATE}.csv.gz" \
    --storage-class DEEP_ARCHIVE \
    --region us-east-1

# Verify upload succeeded
if [ $? -eq 0 ]; then
    echo "✅ Upload successful"

    # Delete from database (only after successful upload)
    echo "Deleting old logs from database..."
    psql "${DATABASE_URL}" -c "DELETE FROM audit_logs WHERE timestamp < NOW() - INTERVAL '${RETENTION_DAYS} days'"

    DELETED_COUNT=$(psql "${DATABASE_URL}" -t -c "SELECT COUNT(*) FROM audit_logs WHERE timestamp < NOW() - INTERVAL '${RETENTION_DAYS} days'")
    echo "Deleted ${DELETED_COUNT} old audit log entries"

    # Clean up local file
    rm "audit_logs_${ARCHIVE_DATE}.csv.gz"
    echo "✅ Archive complete"
else
    echo "❌ Upload failed - NOT deleting from database"
    exit 1
fi
```

Add to crontab (run monthly on 1st at 2 AM):
```bash
0 2 1 * * /path/to/scripts/archive-old-audit-logs.sh >> /var/log/audit-archive.log 2>&1
```

---

ACCEPTANCE CRITERIA:
- ✅ All PHI access logged automatically (middleware)
- ✅ Authentication events logged (login, logout, failures)
- ✅ Admin actions logged
- ✅ Audit logs immutable (PostgreSQL trigger prevents UPDATE/DELETE)
- ✅ Monthly archive script works (exports to S3 Glacier)
- ✅ Admin can query audit trail by user, resource, date range
- ✅ Performance: <50ms for queries on 1M+ records (thanks to indexes)
- ✅ Integration tests verify all CRUD operations create audit entries
- ✅ Manual test: Access document, verify audit log entry created
- ✅ Cost: $0.05/month (S3 Glacier storage, ~$0.00099/GB/month)

COMMIT MESSAGE: [HIPAA-001] Implement comprehensive audit logging system with 10-year retention

COMPLIANCE: HIPAA 45 CFR 164.312(b) Audit Controls

IMPORTANT: This is AUDIT logging (must contain full PHI for compliance).
Do NOT apply PHI sanitization to audit logs (that's Agent 1's job for APPLICATION logs).
```

---

### Task C2: Token Revocation & Session Timeout (18h) - HIPAA-005

**Your Prompt:**
```
Implement token blacklist and session timeout for HIPAA compliance.

CONTEXT:
- HIPAA 45 CFR 164.308(a)(5)(ii)(D) requires 15-minute inactivity timeout
- Need token revocation mechanism for logout
- Current system: tokens valid for 30 minutes, no revocation
- Must integrate with audit logging (Task C1) to log logout events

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

---

STEP 1: Create token_blacklist Table

```python
# backend/app/models/token_blacklist.py
from sqlalchemy import Column, String, DateTime, UUID, Index, func
import uuid

class TokenBlacklist(Base):
    __tablename__ = "token_blacklist"

    id = Column(UUID, primary_key=True, default=uuid.uuid4)
    token_jti = Column(String(255), unique=True, nullable=False, index=True)  # JWT ID
    user_id = Column(UUID, nullable=False, index=True)
    revoked_at = Column(DateTime(timezone=True), server_default=func.now())
    expires_at = Column(DateTime(timezone=True), nullable=False)  # When token would have expired
    reason = Column(String(100))  # logout, admin_revoke, inactivity, security_incident

    __table_args__ = (
        Index('idx_blacklist_expires', 'expires_at'),  # For cleanup job
    )
```

Create migration:

```python
# backend/alembic/versions/TIMESTAMP_add_token_blacklist.py
"""Add token_blacklist table

Revision ID: add_token_blacklist
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID

def upgrade():
    op.create_table(
        'token_blacklist',
        sa.Column('id', UUID(), nullable=False),
        sa.Column('token_jti', sa.String(255), nullable=False),
        sa.Column('user_id', UUID(), nullable=False),
        sa.Column('revoked_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('reason', sa.String(100)),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('token_jti')
    )

    op.create_index('idx_token_jti', 'token_blacklist', ['token_jti'])
    op.create_index('idx_user_id', 'token_blacklist', ['user_id'])
    op.create_index('idx_blacklist_expires', 'token_blacklist', ['expires_at'])

def downgrade():
    op.drop_table('token_blacklist')
```

---

STEP 2: Add jti (JWT ID) to JWT Tokens

```python
# backend/app/core/security.py
from datetime import datetime, timedelta
from jose import jwt
import uuid

def create_access_token(data: dict, expires_delta: timedelta = None) -> str:
    """Create JWT access token with unique jti claim."""
    to_encode = data.copy()

    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=30)

    to_encode.update({
        "exp": expire,
        "jti": str(uuid.uuid4())  # Add JWT ID for revocation tracking
    })

    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm="HS256")
    return encoded_jwt

def create_refresh_token(data: dict) -> str:
    """Create refresh token with jti."""
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(days=7)

    to_encode.update({
        "exp": expire,
        "jti": str(uuid.uuid4())
    })

    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm="HS256")
    return encoded_jwt
```

---

STEP 3: Implement TokenBlacklistService

```python
# backend/app/services/token_blacklist.py
from sqlalchemy.orm import Session
from app.models.token_blacklist import TokenBlacklist
from datetime import datetime
from uuid import UUID
from typing import Optional

class TokenBlacklistService:
    def __init__(self, db: Session):
        self.db = db

    def revoke_token(
        self,
        token_jti: str,
        user_id: UUID,
        expires_at: datetime,
        reason: str = "logout"
    ) -> TokenBlacklist:
        """Revoke a token by adding it to blacklist."""
        blacklist_entry = TokenBlacklist(
            token_jti=token_jti,
            user_id=user_id,
            expires_at=expires_at,
            reason=reason
        )

        self.db.add(blacklist_entry)
        self.db.commit()
        self.db.refresh(blacklist_entry)

        return blacklist_entry

    def is_token_revoked(self, token_jti: str) -> bool:
        """Check if token is blacklisted (revoked)."""
        entry = self.db.query(TokenBlacklist)\
            .filter(TokenBlacklist.token_jti == token_jti)\
            .first()

        return entry is not None

    def revoke_all_user_tokens(self, user_id: UUID):
        """Revoke all tokens for a user (e.g., password reset, security incident)."""
        # This is a simplified version - in production you'd track active tokens
        # For now, we'll just mark the user as requiring re-authentication
        pass

    def cleanup_expired_tokens(self) -> int:
        """Delete expired tokens from blacklist (daily cleanup job)."""
        deleted = self.db.query(TokenBlacklist)\
            .filter(TokenBlacklist.expires_at < datetime.utcnow())\
            .delete()

        self.db.commit()
        return deleted
```

---

STEP 4: Check Blacklist in Auth Dependency

```python
# backend/app/core/dependencies.py
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer
from jose import jwt, JWTError
from app.core.config import settings
from app.services.token_blacklist import TokenBlacklistService
from app.core.database import get_db

security = HTTPBearer()

async def get_current_user(
    token: str = Depends(security),
    db: Session = Depends(get_db)
) -> User:
    """Get current user from JWT token (with blacklist check)."""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        # Decode JWT
        payload = jwt.decode(
            token.credentials,
            settings.SECRET_KEY,
            algorithms=["HS256"]
        )
        user_id: str = payload.get("sub")
        token_jti: str = payload.get("jti")

        if user_id is None or token_jti is None:
            raise credentials_exception

        # Check if token is blacklisted
        blacklist_service = TokenBlacklistService(db)
        if blacklist_service.is_token_revoked(token_jti):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token has been revoked"
            )

        # Get user from database
        user = db.query(User).filter(User.id == user_id).first()
        if user is None:
            raise credentials_exception

        return user

    except JWTError:
        raise credentials_exception
```

---

STEP 5: Implement Logout Endpoint

```python
# backend/app/routers/auth.py
from fastapi import APIRouter, Depends, Request
from app.services.token_blacklist import TokenBlacklistService
from app.services.audit_service import AuditService  # From Task C1
from app.core.dependencies import get_current_user
from datetime import datetime
from jose import jwt

router = APIRouter()

@router.post("/logout")
async def logout(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Logout endpoint - revokes access and refresh tokens.
    Logs logout event to audit trail.
    """
    # Get token from Authorization header
    auth_header = request.headers.get("Authorization", "")
    token = auth_header.replace("Bearer ", "")

    if not token:
        raise HTTPException(status_code=400, detail="No token provided")

    # Decode token to get jti and expiration
    payload = jwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"])
    token_jti = payload.get("jti")
    token_exp = payload.get("exp")
    expires_at = datetime.fromtimestamp(token_exp)

    # Revoke token
    blacklist_service = TokenBlacklistService(db)
    blacklist_service.revoke_token(
        token_jti=token_jti,
        user_id=current_user.id,
        expires_at=expires_at,
        reason="logout"
    )

    # Log logout event to audit trail (uses AuditService from Task C1)
    audit_service = AuditService(db)
    audit_service.log_authentication_event(
        action_type="LOGOUT",
        user_id=current_user.id,
        email=current_user.email,
        ip_address=request.client.host,
        user_agent=request.headers.get("user-agent"),
        status="success",
        request_id=getattr(request.state, "request_id", None)
    )

    return {"message": "Successfully logged out"}
```

---

STEP 6: Daily Cleanup Job

```python
# backend/app/tasks/cleanup.py
from apscheduler.schedulers.background import BackgroundScheduler
from app.core.database import SessionLocal
from app.services.token_blacklist import TokenBlacklistService
import logging

logger = logging.getLogger(__name__)

def cleanup_expired_tokens():
    """Daily job to clean up expired tokens from blacklist."""
    db = SessionLocal()
    try:
        service = TokenBlacklistService(db)
        deleted_count = service.cleanup_expired_tokens()
        logger.info(f"Cleaned up {deleted_count} expired tokens from blacklist")
    except Exception as e:
        logger.error(f"Error cleaning up expired tokens: {str(e)}")
    finally:
        db.close()

# Start background scheduler
scheduler = BackgroundScheduler()
scheduler.add_job(
    cleanup_expired_tokens,
    'cron',
    hour=2,
    minute=0,  # Run daily at 2:00 AM
    id='cleanup_expired_tokens'
)
scheduler.start()
```

Register in main.py:

```python
# backend/app/main.py
from app.tasks.cleanup import scheduler

@app.on_event("startup")
async def startup_event():
    scheduler.start()

@app.on_event("shutdown")
async def shutdown_event():
    scheduler.shutdown()
```

---

ACCEPTANCE CRITERIA:
- ✅ Logout endpoint immediately revokes tokens
- ✅ Revoked tokens return HTTP 401 Unauthorized on any API call
- ✅ Daily cleanup job removes expired tokens from blacklist
- ✅ Performance: <5ms to check blacklist (fast index lookup)
- ✅ Logout events logged to audit trail (integrates with Task C1)
- ✅ Tests pass: pytest backend/tests/test_token_blacklist.py
- ✅ Manual test: Login, logout, try to use token → should get 401
- ✅ Load test: Blacklist check with 10,000 entries still <5ms

COMMIT MESSAGE: [HIPAA-005] Implement session timeout and token revocation system

COMPLIANCE: HIPAA 45 CFR 164.308(a)(5)(ii)(D) Automatic Logoff

COST: $0/month (PostgreSQL storage)

DEPENDENCY: Requires Task C1 (AuditService) for logout event logging
```

---

**Agent 3 Summary:**
- Total time: 58 hours (40 + 18)
- Tasks: 2 (Audit logging, Token revocation)
- Commits: 2
- Dependencies: Task C2 depends on Task C1 (AuditService for logging logout events)

---

## 🤖 AGENT 4: Frontend Security & Auth (30 hours)

**Your Mission:** Implement frontend authentication security, inactivity timeout, httpOnly cookies, and rate limiting

**Files You Own (No other agent will touch these):**
```
frontend/hooks/use-inactivity-timeout.ts
frontend/lib/auth.ts (update logout function)
backend/app/core/rate_limit.py
backend/tests/test_rate_limiting.py
```

**Files You'll Modify (coordination with other agents):**
```
frontend/components/dashboard/dashboard-layout.tsx (add timeout hook)
backend/app/routers/auth.py (add rate limits, modify login/register for cookies)
backend/app/main.py (register rate limiter)
```

---

### Task D1: Rate Limiting (6h) - HIPAA-002

**Your Prompt:**
```
Implement in-memory rate limiting for authentication endpoints using slowapi.

CONTEXT:
- Less than 10 concurrent users (in-memory sufficient, no Redis needed)
- Need brute force protection on login/register/refresh endpoints
- OWASP A7:2017 Broken Authentication requires rate limiting
- HIPAA 164.308(a)(5)(ii)(D) requires password safeguarding procedures

FILES TO CREATE:
- backend/app/core/rate_limit.py
- backend/tests/test_rate_limiting.py

FILES TO MODIFY:
- backend/app/main.py (register limiter)
- backend/app/routers/auth.py (add rate limits to endpoints)

---

STEP 1: Install slowapi

```bash
cd backend
pip install slowapi==0.1.9
pip freeze > requirements.txt
```

---

STEP 2: Configure Rate Limiter

```python
# backend/app/core/rate_limit.py
from slowapi import Limiter
from slowapi.util import get_remote_address

# Create global limiter instance
limiter = Limiter(
    key_func=get_remote_address,  # Rate limit by IP address
    default_limits=["100/minute"]  # Default: 100 requests per minute
)
```

---

STEP 3: Register in FastAPI App

```python
# backend/app/main.py
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from app.core.rate_limit import limiter

app = FastAPI()

# Register rate limiter
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
```

---

STEP 4: Add Rate Limits to Auth Endpoints

```python
# backend/app/routers/auth.py
from fastapi import APIRouter, Request
from app.core.rate_limit import limiter
from app.core.database import get_db

router = APIRouter()

@router.post("/login")
@limiter.limit("5/15minutes")  # 5 login attempts per 15 minutes per IP
async def login(
    request: Request,
    credentials: LoginRequest,
    db: Session = Depends(get_db)
):
    """
    Login endpoint with rate limiting.
    Prevents brute force password attacks.
    """
    # ... existing login logic
    pass

@router.post("/register")
@limiter.limit("3/hour")  # 3 registrations per hour per IP
async def register(
    request: Request,
    user_data: UserCreate,
    db: Session = Depends(get_db)
):
    """
    Registration endpoint with rate limiting.
    Prevents spam account creation.
    """
    # ... existing registration logic
    pass

@router.post("/refresh")
@limiter.limit("10/minute")  # 10 token refresh attempts per minute per IP
async def refresh_token(
    request: Request,
    refresh_token: str,
    db: Session = Depends(get_db)
):
    """
    Token refresh endpoint with rate limiting.
    Prevents token brute force attacks.
    """
    # ... existing refresh logic
    pass
```

---

STEP 5: Create Tests

```python
# backend/tests/test_rate_limiting.py
import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_login_rate_limit():
    """Test that login is blocked after 5 attempts in 15 minutes."""
    # Make 5 failed login attempts
    for i in range(5):
        response = client.post("/api/auth/login", json={
            "email": "test@example.com",
            "password": "wrong_password"
        })
        assert response.status_code in [401, 429]  # Unauthorized or rate limited

    # 6th attempt should be rate limited
    response = client.post("/api/auth/login", json={
        "email": "test@example.com",
        "password": "wrong_password"
    })
    assert response.status_code == 429
    assert "Retry-After" in response.headers

    # Error message should be clear
    assert "too many" in response.json()["detail"].lower()

def test_register_rate_limit():
    """Test that registration is blocked after 3 attempts in 1 hour."""
    for i in range(3):
        response = client.post("/api/auth/register", json={
            "email": f"test{i}@example.com",
            "password": "TestPassword123!",
            "first_name": "Test",
            "last_name": "User"
        })
        assert response.status_code in [200, 201, 429]

    # 4th attempt should be rate limited
    response = client.post("/api/auth/register", json={
        "email": "test4@example.com",
        "password": "TestPassword123!",
        "first_name": "Test",
        "last_name": "User"
    })
    assert response.status_code == 429

def test_rate_limit_per_ip():
    """Test that rate limiting is per IP address."""
    # This test would require mocking different IP addresses
    # In production, different IPs should have separate rate limit counters
    pass
```

---

ACCEPTANCE CRITERIA:
- ✅ Login blocked after 5 failed attempts in 15 minutes per IP
- ✅ Registration blocked after 3 attempts per hour per IP
- ✅ Token refresh blocked after 10 attempts per minute per IP
- ✅ Returns HTTP 429 (Too Many Requests) when rate limited
- ✅ Response includes Retry-After header with seconds to wait
- ✅ Error message clearly explains rate limit and retry time
- ✅ Tests pass: pytest backend/tests/test_rate_limiting.py
- ✅ Manual test: Try 6 failed logins → should get 429 on 6th attempt
- ✅ Rate limits per IP (different IPs have separate counters)

COMMIT MESSAGE: [HIPAA-002] Add rate limiting on authentication endpoints to prevent brute force attacks

COMPLIANCE: OWASP A7:2017 Broken Authentication, HIPAA 164.308(a)(5)(ii)(D)

COST: $0/month (in-memory, no Redis needed for <10 users)

NOTE: In-memory rate limiting resets on server restart. For production with high traffic, consider Redis.
```

---

### Task D2: Frontend Inactivity Timeout (12h) - HIPAA-005 Frontend

**Your Prompt:**
```
Implement 15-minute inactivity timeout on frontend for HIPAA compliance.

CONTEXT:
- HIPAA 45 CFR 164.308(a)(5)(ii)(D) requires automatic logout after predetermined inactivity period
- Standard is 15 minutes of inactivity
- Must track user activity (mouse, keyboard, touch, scroll)
- Must call backend logout endpoint (created by Agent 3 in Task C2)
- Redirect to login page with clear message

FILES TO CREATE:
- frontend/hooks/use-inactivity-timeout.ts

FILES TO MODIFY:
- frontend/lib/auth.ts (update logout function to call backend)
- frontend/components/dashboard/dashboard-layout.tsx (add timeout hook)

---

STEP 1: Create Inactivity Timeout Hook

```typescript
// frontend/hooks/use-inactivity-timeout.ts
import { useEffect, useRef } from 'react';
import { useRouter } from 'next/navigation';
import { logout } from '@/lib/auth';

const INACTIVITY_TIMEOUT = 15 * 60 * 1000; // 15 minutes in milliseconds

export function useInactivityTimeout() {
  const router = useRouter();
  const timeoutRef = useRef<NodeJS.Timeout | null>(null);

  const resetTimeout = () => {
    // Clear existing timeout
    if (timeoutRef.current) {
      clearTimeout(timeoutRef.current);
    }

    // Set new timeout
    timeoutRef.current = setTimeout(async () => {
      console.log('Session timeout due to inactivity (15 minutes)');

      // Call logout function (which calls backend)
      await logout();

      // Redirect to login with reason
      router.push('/login?reason=inactivity');
    }, INACTIVITY_TIMEOUT);
  };

  useEffect(() => {
    // Events that indicate user activity
    const events = [
      'mousedown',
      'keydown',
      'scroll',
      'touchstart',
      'click',
      'mousemove'
    ];

    const handleActivity = () => {
      resetTimeout();
    };

    // Add event listeners
    events.forEach(event => {
      document.addEventListener(event, handleActivity);
    });

    // Start initial timeout
    resetTimeout();

    // Cleanup on unmount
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

---

STEP 2: Update Logout Function to Call Backend

```typescript
// frontend/lib/auth.ts
const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

export async function logout(): Promise<void> {
  // Get token from storage (if exists)
  const token = localStorage.getItem('access_token');

  if (token) {
    try {
      // Call backend logout endpoint (created by Agent 3)
      const response = await fetch(`${API_BASE_URL}/api/auth/logout`, {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        }
      });

      if (!response.ok) {
        console.error('Logout API call failed:', response.statusText);
      }
    } catch (error) {
      console.error('Logout API call failed:', error);
      // Continue with local cleanup even if API call fails
    }
  }

  // Clear local storage (always do this, even if API fails)
  localStorage.removeItem('access_token');
  localStorage.removeItem('refresh_token');
  localStorage.removeItem('user');
}
```

---

STEP 3: Add Timeout Hook to Dashboard Layout

```typescript
// frontend/components/dashboard/dashboard-layout.tsx
'use client';

import { useInactivityTimeout } from '@/hooks/use-inactivity-timeout';
import { ReactNode } from 'react';

interface DashboardLayoutProps {
  children: ReactNode;
}

export default function DashboardLayout({ children }: DashboardLayoutProps) {
  // Enable inactivity timeout for entire dashboard
  useInactivityTimeout();

  return (
    <div className="dashboard-layout">
      {/* ... existing layout components ... */}
      {children}
    </div>
  );
}
```

---

STEP 4: Update Login Page to Show Inactivity Message

```typescript
// frontend/app/login/page.tsx
'use client';

import { useSearchParams } from 'next/navigation';
import { useEffect, useState } from 'react';

export default function LoginPage() {
  const searchParams = useSearchParams();
  const reason = searchParams.get('reason');
  const [message, setMessage] = useState<string | null>(null);

  useEffect(() => {
    if (reason === 'inactivity') {
      setMessage('Your session expired due to 15 minutes of inactivity. Please log in again.');
    }
  }, [reason]);

  return (
    <div className="login-page">
      {message && (
        <div className="alert alert-warning mb-4">
          {message}
        </div>
      )}

      {/* ... existing login form ... */}
    </div>
  );
}
```

---

ACCEPTANCE CRITERIA:
- ✅ Auto-logout after 15 minutes of inactivity (no mouse/keyboard/touch/scroll)
- ✅ Activity tracking works for all event types (mouse, keyboard, touch, scroll)
- ✅ Calls backend logout endpoint before clearing local storage
- ✅ Redirects to login page with clear "session expired" message
- ✅ Timeout resets on any user activity
- ✅ Manual test: Leave dashboard idle for 15 minutes → auto-logout
- ✅ Manual test: Move mouse every 10 minutes → stays logged in
- ✅ Integration test: Verify logout endpoint called on timeout

COMMIT MESSAGE: [HIPAA-005] Implement 15-minute inactivity timeout on frontend

COMPLIANCE: HIPAA 45 CFR 164.308(a)(5)(ii)(D) Automatic Logoff

DEPENDENCY: Requires Agent 3 Task C2 (backend logout endpoint) to be completed
```

---

### Task D3: Migrate to httpOnly Cookies (12h) - HIPAA-008

**Your Prompt:**
```
Migrate JWT token storage from localStorage to httpOnly cookies to prevent XSS token theft.

CONTEXT:
- Current: Tokens stored in localStorage (accessible to JavaScript, XSS vulnerable)
- Target: httpOnly cookies (JavaScript cannot access, XSS-resistant)
- OWASP A7:2017 identifies localStorage token storage as XSS vulnerability
- HIPAA 45 CFR 164.312(e)(1) requires transmission security

FILES TO MODIFY:
- backend/app/routers/auth.py (return Set-Cookie headers instead of JSON tokens)
- backend/app/core/dependencies.py (read tokens from cookies instead of Authorization header)
- frontend/lib/auth.ts (remove localStorage, use credentials: 'include')
- frontend/hooks/use-auth.ts (update to work without localStorage)

---

STEP 1: Update Backend Login to Set httpOnly Cookies

```python
# backend/app/routers/auth.py
from fastapi import APIRouter, Response, HTTPException
from fastapi.responses import JSONResponse

@router.post("/login")
async def login(
    response: Response,
    credentials: LoginRequest,
    db: Session = Depends(get_db)
):
    """
    Login endpoint - sets httpOnly cookies for tokens.
    Cookies are NOT accessible to JavaScript (XSS protection).
    """
    # ... existing authentication logic ...
    user = authenticate_user(db, credentials.email, credentials.password)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid credentials")

    # Generate tokens
    access_token = create_access_token(data={"sub": str(user.id)})
    refresh_token = create_refresh_token(data={"sub": str(user.id)})

    # Set access token cookie
    response.set_cookie(
        key="access_token",
        value=access_token,
        httponly=True,  # JavaScript cannot access (XSS protection)
        secure=True,  # HTTPS only (set False for local dev)
        samesite="strict",  # CSRF protection
        max_age=1800  # 30 minutes
    )

    # Set refresh token cookie
    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        httponly=True,
        secure=True,
        samesite="strict",
        max_age=604800  # 7 days
    )

    # Return user data (NOT tokens - they're in cookies now)
    return {
        "user": {
            "id": str(user.id),
            "email": user.email,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "role": user.role
        },
        "message": "Login successful"
    }
```

---

STEP 2: Update Auth Dependency to Read from Cookies

```python
# backend/app/core/dependencies.py
from fastapi import Cookie, Depends, HTTPException, status

async def get_current_user(
    access_token: str = Cookie(None),  # Read from cookie, not Authorization header
    db: Session = Depends(get_db)
) -> User:
    """Get current user from httpOnly cookie token."""
    if not access_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated - no access token cookie"
        )

    try:
        # Decode JWT
        payload = jwt.decode(
            access_token,
            settings.SECRET_KEY,
            algorithms=["HS256"]
        )
        user_id: str = payload.get("sub")
        token_jti: str = payload.get("jti")

        if user_id is None:
            raise HTTPException(status_code=401, detail="Invalid token")

        # Check blacklist (from Agent 3 Task C2)
        blacklist_service = TokenBlacklistService(db)
        if blacklist_service.is_token_revoked(token_jti):
            raise HTTPException(status_code=401, detail="Token has been revoked")

        # Get user
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            raise HTTPException(status_code=401, detail="User not found")

        return user

    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")
```

---

STEP 3: Update Logout to Clear Cookies

```python
# backend/app/routers/auth.py
@router.post("/logout")
async def logout(
    response: Response,
    request: Request,
    access_token: str = Cookie(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Logout - revokes token and clears cookies."""
    # ... existing token revocation logic (from Agent 3) ...

    # Clear cookies by setting Max-Age=0
    response.set_cookie(
        key="access_token",
        value="",
        httponly=True,
        secure=True,
        samesite="strict",
        max_age=0  # Expire immediately
    )

    response.set_cookie(
        key="refresh_token",
        value="",
        httponly=True,
        secure=True,
        samesite="strict",
        max_age=0
    )

    return {"message": "Successfully logged out"}
```

---

STEP 4: Update Frontend to Remove localStorage

```typescript
// frontend/lib/auth.ts
const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

export async function login(email: string, password: string): Promise<User> {
  const response = await fetch(`${API_BASE_URL}/api/auth/login`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json'
    },
    credentials: 'include',  // CRITICAL: Send cookies with request
    body: JSON.stringify({ email, password })
  });

  if (!response.ok) {
    throw new Error('Login failed');
  }

  const data = await response.json();

  // NO MORE localStorage.setItem for tokens!
  // Tokens are now in httpOnly cookies (managed by browser automatically)

  return data.user;
}

export async function logout(): Promise<void> {
  await fetch(`${API_BASE_URL}/api/auth/logout`, {
    method: 'POST',
    credentials: 'include'  // Send cookies (so backend can revoke)
  });

  // Cookies are cleared by backend Set-Cookie with Max-Age=0
  // No need to manually clear localStorage
}

export async function getCurrentUser(): Promise<User | null> {
  try {
    const response = await fetch(`${API_BASE_URL}/api/auth/me`, {
      credentials: 'include'  // Send cookies
    });

    if (!response.ok) {
      return null;
    }

    return await response.json();
  } catch {
    return null;
  }
}
```

---

STEP 5: Update All API Calls to Include Credentials

```typescript
// frontend/lib/api.ts
const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

export async function apiCall(
  endpoint: string,
  options: RequestInit = {}
): Promise<Response> {
  return fetch(`${API_BASE_URL}${endpoint}`, {
    ...options,
    credentials: 'include',  // ALWAYS send cookies
    headers: {
      'Content-Type': 'application/json',
      ...options.headers
    }
  });
}

// Usage example:
export async function getDocuments() {
  const response = await apiCall('/api/documents');
  return response.json();
}
```

---

STEP 6: Update CORS to Allow Credentials

```python
# backend/app/main.py
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=['http://localhost:3000', 'https://www.credentialmate.com'],
    allow_credentials=True,  # Required for cookies
    allow_methods=['GET', 'POST', 'PUT', 'DELETE', 'PATCH'],
    allow_headers=['*']
)
```

---

ACCEPTANCE CRITERIA:
- ✅ JWT tokens stored ONLY in httpOnly cookies (not localStorage)
- ✅ JavaScript cannot access tokens (document.cookie does not show access_token)
- ✅ Cookies have HttpOnly flag enabled
- ✅ Cookies have Secure flag (HTTPS only in production)
- ✅ Cookies have SameSite=Strict flag (CSRF protection)
- ✅ All API calls include credentials: 'include' option
- ✅ Login works without localStorage
- ✅ Logout clears cookies (Set-Cookie with Max-Age=0)
- ✅ Security test: Try accessing document.cookie in browser DevTools → should NOT see access_token
- ✅ XSS test: Inject malicious script → cannot steal tokens
- ✅ Browser compatibility: Works in Chrome, Firefox, Safari, Edge

COMMIT MESSAGE: [HIPAA-008] Migrate token storage from localStorage to httpOnly cookies for XSS protection

COMPLIANCE: OWASP A7:2017 XSS, HIPAA 45 CFR 164.312(e)(1) Transmission Security

SECURITY TEST: Open browser DevTools → Application → Cookies → verify access_token has HttpOnly flag ✅
```

---

**Agent 4 Summary:**
- Total time: 30 hours (6 + 12 + 12)
- Tasks: 3 (Rate limiting, Inactivity timeout, httpOnly cookies)
- Commits: 3
- Dependencies: Task D2 depends on Agent 3 Task C2 (logout endpoint)

---

## 📋 Summary: All 4 Agent Prompts Ready

**Total Implementation Time:** 144 hours (Agent 1: 20h, Agent 2: 36h, Agent 3: 58h, Agent 4: 30h)

**Parallel Timeline:** Complete in **1 week** instead of 3-4 weeks sequential

**Cost:** $2-3/month (just AWS Secrets Manager + S3 Glacier)

**Next Steps:**
1. Copy the prompt for your assigned agent from above
2. Start implementing (all agents can work simultaneously)
3. Run daily standup to verify no file conflicts
4. Week 1 End: Integration testing
5. Week 2: Phase 2 implementation (MFA, malware scanning, etc.)

Good luck! 🎉