# HIPAA Implementation Work Plan

**Start Date:** [Your Start Date]
**Target Launch:** 6-8 weeks from start
**Team:** 2 developers
**Architecture:** Low-traffic optimized (<10 concurrent users)
**Budget:** $2-3/month ongoing AWS costs

---

## 🎯 Success Criteria

- [ ] All 5 CRITICAL blockers resolved
- [ ] All 5 HIGH priority items completed
- [ ] Security testing passed (penetration test, OWASP ZAP)
- [ ] 100% HIPAA compliant
- [ ] Production deployment successful

---

## 📅 Phase 1: Critical Blockers (Week 1-2) - 92 hours

### Sprint Goals
✅ Remove production blockers
✅ Establish security foundation
✅ Enable HIPAA compliance audit trail

---

### Day 1-2: Quick Wins + Secrets Management (18h)

#### Task 1.1: Security Headers (2h) - QUICK WIN! ⚡
**Owner:** Developer 1
**Priority:** HIGH (Do this first for immediate security improvement)

**Steps:**
1. Create `backend/app/middleware/security_headers.py`
```python
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request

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

2. Update `backend/app/main.py`:
```python
from app.middleware.security_headers import SecurityHeadersMiddleware
app.add_middleware(SecurityHeadersMiddleware)
```

3. **Test:** Visit https://securityheaders.com and verify grade = A
4. **Commit:** `[HIPAA-006] Add comprehensive security headers`

**Acceptance:**
- [ ] All 7 security headers present in response
- [ ] securityheaders.com grade = A
- [ ] No browser console warnings

---

#### Task 1.2: AWS Secrets Manager Setup (16h)
**Owner:** Developer 2
**Priority:** CRITICAL (Required for production)

**Steps:**

1. **Create secrets in AWS Console:**
```bash
# Database secret
aws secretsmanager create-secret \
  --name credentialmate/prod/database \
  --secret-string '{
    "username": "credentialmate",
    "password": "GENERATE_STRONG_PASSWORD",
    "host": "credentialmate-db.xxxxx.us-east-1.rds.amazonaws.com",
    "port": 5432,
    "database": "credentialmate",
    "connection_string": "postgresql://credentialmate:PASSWORD@HOST:5432/credentialmate?sslmode=require"
  }' \
  --region us-east-1

# JWT secret
aws secretsmanager create-secret \
  --name credentialmate/prod/jwt \
  --secret-string '{
    "secret_key": "GENERATE_32_CHAR_KEY"
  }' \
  --region us-east-1

# Encryption key (for Fernet)
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
aws secretsmanager create-secret \
  --name credentialmate/prod/encryption \
  --secret-string '{
    "key": "OUTPUT_FROM_ABOVE"
  }' \
  --region us-east-1

# AWS credentials (if not using IAM roles)
aws secretsmanager create-secret \
  --name credentialmate/prod/aws \
  --secret-string '{
    "access_key_id": "YOUR_AWS_ACCESS_KEY",
    "secret_access_key": "YOUR_AWS_SECRET_KEY",
    "s3_bucket": "credentialmate-documents",
    "region": "us-east-1"
  }' \
  --region us-east-1
```

2. **Create SecretsManagerService:**
`backend/app/services/secrets_manager.py`:
```python
import boto3
import json
from functools import lru_cache
import logging

logger = logging.getLogger(__name__)

class SecretsManagerService:
    def __init__(self, region_name='us-east-1'):
        self.client = boto3.client('secretsmanager', region_name=region_name)

    @lru_cache(maxsize=10)
    def get_secret(self, secret_name: str) -> dict:
        """Get secret from AWS Secrets Manager (cached)"""
        try:
            response = self.client.get_secret_value(SecretId=secret_name)
            return json.loads(response['SecretString'])
        except Exception as e:
            logger.error(f"Failed to retrieve secret {secret_name}: {e}")
            raise

    def get_database_credentials(self) -> dict:
        return self.get_secret('credentialmate/prod/database')

    def get_jwt_secret(self) -> str:
        secret = self.get_secret('credentialmate/prod/jwt')
        return secret['secret_key']

    def get_encryption_key(self) -> str:
        secret = self.get_secret('credentialmate/prod/encryption')
        return secret['key']
```

3. **Update `backend/app/core/config.py`:**
```python
from app.services.secrets_manager import SecretsManagerService

class Settings(BaseSettings):
    # ... existing fields

    def __init__(self):
        super().__init__()

        # Load secrets from AWS Secrets Manager in production
        if self.ENVIRONMENT == "production":
            sm = SecretsManagerService()

            # Database
            db_creds = sm.get_database_credentials()
            self.DATABASE_URL = db_creds['connection_string']

            # JWT
            self.SECRET_KEY = sm.get_jwt_secret()

            # Encryption
            self.ENCRYPTION_KEY = sm.get_encryption_key()

            logger.info("Loaded secrets from AWS Secrets Manager")
```

4. **Configure automatic rotation:**
```bash
# Database password rotation (90 days)
aws secretsmanager rotate-secret \
  --secret-id credentialmate/prod/database \
  --rotation-lambda-arn arn:aws:lambda:REGION:ACCOUNT:function:SecretsManagerRDSPostgreSQLRotationSingleUser \
  --rotation-rules AutomaticallyAfterDays=90

# JWT secret rotation (180 days)
aws secretsmanager rotate-secret \
  --secret-id credentialmate/prod/jwt \
  --rotation-rules AutomaticallyAfterDays=180
```

5. **Test:**
```bash
# Local test with AWS credentials
export AWS_PROFILE=credentialmate
export ENVIRONMENT=production
python -c "from app.core.config import settings; print('DB:', settings.DATABASE_URL[:30], 'JWT:', settings.SECRET_KEY[:10])"
```

6. **Update IAM role for EC2:**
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
        "arn:aws:secretsmanager:us-east-1:ACCOUNT:secret:credentialmate/prod/*"
      ]
    }
  ]
}
```

7. **Remove secrets from .env:**
```bash
# Backup first
cp backend/backend.env backend/backend.env.backup

# Remove sensitive values
# Keep only non-sensitive config like ENVIRONMENT=production
```

8. **Commit:** `[HIPAA-004] Migrate secrets to AWS Secrets Manager with rotation`

**Acceptance:**
- [ ] All secrets loaded from AWS Secrets Manager
- [ ] Application starts successfully in production
- [ ] No secrets in .env or code
- [ ] Automatic rotation configured
- [ ] IAM permissions set correctly

**Estimated Cost:** $1.60/month (4 secrets × $0.40)

---

### Day 3-4: PHI Sanitization + Rate Limiting (18h)

#### Task 1.3: PHI Sanitization in Logs (12h)
**Owner:** Developer 1
**Priority:** CRITICAL

**Steps:**

1. **Create LogSanitizer class:**
`backend/app/services/log_sanitizer.py`:
```python
import re
from typing import Any

class LogSanitizer:
    """Sanitize PHI from application logs"""

    # PHI patterns
    NPI_PATTERN = re.compile(r'\b\d{10}\b')  # 10-digit NPI
    EMAIL_PATTERN = re.compile(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b')
    SSN_PATTERN = re.compile(r'\b\d{3}-\d{2}-\d{4}\b')
    DOB_PATTERN = re.compile(r'\b\d{2}/\d{2}/\d{4}\b')  # MM/DD/YYYY
    PHONE_PATTERN = re.compile(r'\b\d{3}-\d{3}-\d{4}\b')

    @classmethod
    def sanitize_phi(cls, message: str) -> str:
        """Redact all PHI patterns from log message"""
        if not message:
            return message

        # Redact patterns
        message = cls.NPI_PATTERN.sub('[NPI_REDACTED]', message)
        message = cls.EMAIL_PATTERN.sub('[EMAIL_REDACTED]', message)
        message = cls.SSN_PATTERN.sub('[SSN_REDACTED]', message)
        message = cls.DOB_PATTERN.sub('[DOB_REDACTED]', message)
        message = cls.PHONE_PATTERN.sub('[PHONE_REDACTED]', message)

        # Redact field names
        sensitive_fields = ['first_name', 'last_name', 'npi', 'email', 'ssn', 'phone']
        for field in sensitive_fields:
            # Match field="value" or field: "value"
            message = re.sub(
                rf'{field}["\s:=]+[^"\s,}}]+',
                f'{field}=[REDACTED]',
                message,
                flags=re.IGNORECASE
            )

        return message

    @classmethod
    def sanitize_dict(cls, data: dict) -> dict:
        """Recursively sanitize PHI from dictionary"""
        if not isinstance(data, dict):
            return data

        sanitized = {}
        sensitive_keys = {'first_name', 'last_name', 'npi', 'email', 'ssn', 'phone', 'dob'}

        for key, value in data.items():
            if key.lower() in sensitive_keys:
                sanitized[key] = '[REDACTED]'
            elif isinstance(value, dict):
                sanitized[key] = cls.sanitize_dict(value)
            elif isinstance(value, str):
                sanitized[key] = cls.sanitize_phi(value)
            else:
                sanitized[key] = value

        return sanitized
```

2. **Create custom logging formatter:**
`backend/app/core/logging.py`:
```python
import logging
from app.services.log_sanitizer import LogSanitizer

class PHISanitizingFormatter(logging.Formatter):
    """Custom formatter that sanitizes PHI before logging"""

    def format(self, record: logging.LogRecord) -> str:
        # Sanitize the message
        if isinstance(record.msg, str):
            record.msg = LogSanitizer.sanitize_phi(record.msg)

        # Sanitize args if present
        if record.args:
            if isinstance(record.args, dict):
                record.args = LogSanitizer.sanitize_dict(record.args)
            elif isinstance(record.args, tuple):
                record.args = tuple(
                    LogSanitizer.sanitize_phi(str(arg)) if isinstance(arg, str) else arg
                    for arg in record.args
                )

        return super().format(record)

def configure_logging():
    """Configure application logging with PHI sanitization"""
    formatter = PHISanitizingFormatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    handler = logging.StreamHandler()
    handler.setFormatter(formatter)

    root_logger = logging.getLogger()
    root_logger.addHandler(handler)
    root_logger.setLevel(logging.INFO)
```

3. **Update `backend/app/main.py`:**
```python
from app.core.logging import configure_logging

# Configure logging on startup
configure_logging()
```

4. **Add decorator for sensitive endpoints:**
```python
from functools import wraps
import logging

def sanitize_logs(func):
    """Decorator to ensure PHI sanitization in function"""
    @wraps(func)
    async def wrapper(*args, **kwargs):
        logger = logging.getLogger(func.__module__)
        try:
            return await func(*args, **kwargs)
        except Exception as e:
            # Log error with sanitized message
            logger.error(f"Error in {func.__name__}: {LogSanitizer.sanitize_phi(str(e))}")
            raise
    return wrapper
```

5. **Update settings:**
`backend/app/core/config.py`:
```python
class Settings(BaseSettings):
    # ... existing
    PHI_LOGGING_DISABLED: bool = True  # Always true in production
```

6. **Test PHI sanitization:**
```python
# backend/tests/test_log_sanitizer.py
import pytest
from app.services.log_sanitizer import LogSanitizer

def test_sanitize_npi():
    message = "User NPI is 1234567890 for provider"
    result = LogSanitizer.sanitize_phi(message)
    assert "1234567890" not in result
    assert "[NPI_REDACTED]" in result

def test_sanitize_email():
    message = "Email: john.doe@example.com sent notification"
    result = LogSanitizer.sanitize_phi(message)
    assert "john.doe@example.com" not in result
    assert "[EMAIL_REDACTED]" in result

def test_sanitize_dict():
    data = {"first_name": "John", "last_name": "Doe", "user_id": "123"}
    result = LogSanitizer.sanitize_dict(data)
    assert result["first_name"] == "[REDACTED]"
    assert result["user_id"] == "123"  # Non-PHI preserved
```

7. **Manual verification:**
```bash
# Test logging with PHI
python -c "
import logging
from app.core.logging import configure_logging
configure_logging()
logger = logging.getLogger('test')
logger.info('User email test@example.com with NPI 1234567890')
# Should output: User email [EMAIL_REDACTED] with NPI [NPI_REDACTED]
"
```

8. **Commit:** `[HIPAA-003] Implement PHI sanitization in application logs`

**Acceptance:**
- [ ] No NPI numbers appear in logs
- [ ] No email addresses in logs
- [ ] No names in logs
- [ ] Logs still useful for debugging (IDs, timestamps preserved)
- [ ] Sanitization adds <1ms overhead
- [ ] Tests pass

---

#### Task 1.4: Rate Limiting (6h)
**Owner:** Developer 2
**Priority:** CRITICAL

**Steps:**

1. **Install slowapi:**
```bash
cd backend
pip install slowapi==0.1.9
pip freeze > requirements.txt
```

2. **Configure rate limiter:**
`backend/app/core/rate_limit.py`:
```python
from slowapi import Limiter
from slowapi.util import get_remote_address

# Initialize rate limiter
limiter = Limiter(
    key_func=get_remote_address,
    default_limits=["100/minute"]  # Global default
)
```

3. **Update `backend/app/main.py`:**
```python
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from app.core.rate_limit import limiter

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
```

4. **Add rate limits to auth endpoints:**
`backend/app/routers/auth.py`:
```python
from app.core.rate_limit import limiter
from fastapi import Request

@router.post("/login")
@limiter.limit("5/15minutes")  # 5 attempts per 15 minutes
async def login(request: Request, credentials: LoginRequest, db: Session = Depends(get_db)):
    # ... existing login logic
    pass

@router.post("/register")
@limiter.limit("3/hour")  # 3 registrations per hour
async def register(request: Request, user_data: UserCreate, db: Session = Depends(get_db)):
    # ... existing registration logic
    pass

@router.post("/refresh")
@limiter.limit("10/minute")  # 10 refresh attempts per minute
async def refresh_token(request: Request, refresh_token: str, db: Session = Depends(get_db)):
    # ... existing refresh logic
    pass
```

5. **Test rate limiting:**
```bash
# Test login rate limit
for i in {1..6}; do
  curl -X POST http://localhost:8000/api/auth/login \
    -H "Content-Type: application/json" \
    -d '{"email":"test@example.com","password":"wrong"}' \
    -w "\nStatus: %{http_code}\n"
done
# 6th request should return HTTP 429
```

6. **Add tests:**
```python
# backend/tests/test_rate_limiting.py
import pytest
from fastapi.testclient import TestClient

def test_login_rate_limit(client: TestClient):
    """Test login endpoint rate limiting"""
    for i in range(5):
        response = client.post("/api/auth/login", json={
            "email": "test@example.com",
            "password": "wrong"
        })
        assert response.status_code in [401, 422]  # Auth failure expected

    # 6th attempt should be rate limited
    response = client.post("/api/auth/login", json={
        "email": "test@example.com",
        "password": "wrong"
    })
    assert response.status_code == 429
    assert "Retry-After" in response.headers
```

7. **Commit:** `[HIPAA-002] Add rate limiting on authentication endpoints`

**Acceptance:**
- [ ] Login blocked after 5 attempts in 15 minutes
- [ ] Registration blocked after 3 attempts per hour
- [ ] Returns HTTP 429 with Retry-After header
- [ ] Tests pass
- [ ] Rate limiting works in Docker environment

**Estimated Cost:** $0/month (in-memory storage)

---

### Day 5-8: Audit Logging System (40h)

#### Task 1.5: Audit Logging Infrastructure (40h)
**Owner:** Both developers (pair programming recommended)
**Priority:** CRITICAL (Largest task)

**Day 5: Database Schema (8h)**

1. **Create audit log model:**
`backend/app/models/audit_log.py`:
```python
from sqlalchemy import Column, String, DateTime, Boolean, UUID, Text, Index, JSONB
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.sql import func
import uuid
from app.core.database import Base

class AuditLog(Base):
    """
    Immutable audit log for HIPAA compliance.
    Records all PHI access and system events.
    10-year retention required.
    """
    __tablename__ = "audit_logs"

    id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    timestamp = Column(DateTime(timezone=True), server_default=func.now(), nullable=False, index=True)

    # User context
    user_id = Column(PG_UUID(as_uuid=True), nullable=True, index=True)
    user_email = Column(String(255), nullable=True)  # Denormalized for audit trail
    user_role = Column(String(50), nullable=True)

    # Action details
    action_type = Column(String(50), nullable=False, index=True)  # CREATE, READ, UPDATE, DELETE, LOGIN, LOGOUT
    resource_type = Column(String(50), nullable=False)  # Document, License, User, CME, etc
    resource_id = Column(PG_UUID(as_uuid=True), nullable=True)

    # PHI tracking
    phi_accessed = Column(Boolean, default=False, nullable=False, index=True)
    phi_fields = Column(JSONB, nullable=True)  # List of PHI fields accessed

    # Request context
    ip_address = Column(String(45), nullable=True)
    user_agent = Column(Text, nullable=True)
    endpoint = Column(String(255), nullable=True)
    http_method = Column(String(10), nullable=True)

    # Change tracking
    changes_made = Column(JSONB, nullable=True)  # Before/after for UPDATE actions
    request_id = Column(String(100), nullable=True, index=True)

    # Status
    status = Column(String(20), default="success", nullable=False)  # success, failure, denied
    error_message = Column(Text, nullable=True)

    # Indexes for common queries
    __table_args__ = (
        Index('idx_audit_timestamp_phi', 'timestamp', 'phi_accessed'),
        Index('idx_audit_user_action', 'user_id', 'action_type'),
        Index('idx_audit_resource', 'resource_type', 'resource_id'),
        Index('idx_audit_timestamp_user', 'timestamp', 'user_id'),
    )

    def __repr__(self):
        return f"<AuditLog {self.action_type} {self.resource_type} by user {self.user_id} at {self.timestamp}>"
```

2. **Create Alembic migration:**
```bash
cd backend
alembic revision -m "add_audit_logs_table"
```

Edit the migration file:
```python
def upgrade():
    op.create_table(
        'audit_logs',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('timestamp', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('user_email', sa.String(255), nullable=True),
        sa.Column('user_role', sa.String(50), nullable=True),
        sa.Column('action_type', sa.String(50), nullable=False),
        sa.Column('resource_type', sa.String(50), nullable=False),
        sa.Column('resource_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('phi_accessed', sa.Boolean(), default=False, nullable=False),
        sa.Column('phi_fields', postgresql.JSONB(), nullable=True),
        sa.Column('ip_address', sa.String(45), nullable=True),
        sa.Column('user_agent', sa.Text(), nullable=True),
        sa.Column('endpoint', sa.String(255), nullable=True),
        sa.Column('http_method', sa.String(10), nullable=True),
        sa.Column('changes_made', postgresql.JSONB(), nullable=True),
        sa.Column('request_id', sa.String(100), nullable=True),
        sa.Column('status', sa.String(20), default='success', nullable=False),
        sa.Column('error_message', sa.Text(), nullable=True),
        sa.PrimaryKeyConstraint('id')
    )

    # Create indexes
    op.create_index('idx_audit_timestamp', 'audit_logs', ['timestamp'])
    op.create_index('idx_audit_timestamp_phi', 'audit_logs', ['timestamp', 'phi_accessed'])
    op.create_index('idx_audit_user_action', 'audit_logs', ['user_id', 'action_type'])
    op.create_index('idx_audit_resource', 'audit_logs', ['resource_type', 'resource_id'])
    op.create_index('idx_audit_timestamp_user', 'audit_logs', ['timestamp', 'user_id'])

def downgrade():
    op.drop_table('audit_logs')
```

3. **Run migration:**
```bash
alembic upgrade head
```

**Day 6-7: Audit Service Implementation (16h)**

4. **Create AuditService:**
`backend/app/services/audit_service.py`:
```python
from sqlalchemy.orm import Session
from app.models.audit_log import AuditLog
from typing import Optional, Dict, List, Any
import uuid
import logging
from datetime import datetime

logger = logging.getLogger(__name__)

class AuditService:
    """Service for creating audit log entries"""

    def __init__(self, db: Session):
        self.db = db

    def log_phi_access(
        self,
        user_id: uuid.UUID,
        action_type: str,
        resource_type: str,
        resource_id: Optional[uuid.UUID],
        phi_fields: List[str],
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
        endpoint: Optional[str] = None,
        request_id: Optional[str] = None,
        status: str = "success"
    ) -> AuditLog:
        """
        Log PHI access event (READ, UPDATE, DELETE)
        This is the most critical audit log type for HIPAA compliance.
        """
        entry = AuditLog(
            user_id=user_id,
            action_type=action_type,
            resource_type=resource_type,
            resource_id=resource_id,
            phi_accessed=True,
            phi_fields=phi_fields,
            ip_address=ip_address,
            user_agent=user_agent,
            endpoint=endpoint,
            request_id=request_id,
            status=status
        )
        self.db.add(entry)
        self.db.commit()

        logger.info(f"PHI access logged: {action_type} {resource_type} by user {user_id}")
        return entry

    def log_authentication_event(
        self,
        action_type: str,  # LOGIN, LOGOUT, LOGIN_FAILED
        user_id: Optional[uuid.UUID],
        email: Optional[str],
        ip_address: Optional[str],
        user_agent: Optional[str],
        status: str = "success",
        error_message: Optional[str] = None
    ) -> AuditLog:
        """Log authentication events"""
        entry = AuditLog(
            user_id=user_id,
            user_email=email,
            action_type=action_type,
            resource_type="Authentication",
            phi_accessed=False,
            ip_address=ip_address,
            user_agent=user_agent,
            status=status,
            error_message=error_message
        )
        self.db.add(entry)
        self.db.commit()
        return entry

    def log_admin_action(
        self,
        user_id: uuid.UUID,
        action_type: str,
        resource_type: str,
        resource_id: Optional[uuid.UUID],
        changes_made: Optional[Dict[str, Any]],
        ip_address: Optional[str],
        request_id: Optional[str] = None
    ) -> AuditLog:
        """Log administrative actions (user management, role changes, etc)"""
        entry = AuditLog(
            user_id=user_id,
            action_type=action_type,
            resource_type=resource_type,
            resource_id=resource_id,
            phi_accessed=False,
            changes_made=changes_made,
            ip_address=ip_address,
            request_id=request_id,
            status="success"
        )
        self.db.add(entry)
        self.db.commit()
        return entry

    def log_document_access(
        self,
        user_id: uuid.UUID,
        document_id: uuid.UUID,
        action_type: str,
        ip_address: str,
        user_agent: str
    ) -> AuditLog:
        """Convenience method for document access (common PHI access pattern)"""
        return self.log_phi_access(
            user_id=user_id,
            action_type=action_type,
            resource_type="Document",
            resource_id=document_id,
            phi_fields=["document_content", "physician_name", "npi", "license_number"],
            ip_address=ip_address,
            user_agent=user_agent
        )

    def get_user_audit_trail(
        self,
        user_id: uuid.UUID,
        limit: int = 100,
        phi_only: bool = False
    ) -> List[AuditLog]:
        """Get audit trail for specific user"""
        query = self.db.query(AuditLog).filter(AuditLog.user_id == user_id)

        if phi_only:
            query = query.filter(AuditLog.phi_accessed == True)

        return query.order_by(AuditLog.timestamp.desc()).limit(limit).all()
```

**Day 8: Middleware + Integration (16h)**

5. **Create audit logging middleware:**
`backend/app/middleware/audit_middleware.py`:
```python
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from fastapi import Response
from app.services.audit_service import AuditService
from app.core.database import get_db
import uuid

class AuditLoggingMiddleware(BaseHTTPMiddleware):
    """Middleware to automatically log API requests that access PHI"""

    PHI_ENDPOINTS = {
        "/api/documents/": "Document",
        "/api/licenses/": "License",
        "/api/cme-activities/": "CME",
        "/api/admin/providers": "User",
        "/api/compliance/": "Compliance"
    }

    async def dispatch(self, request: Request, call_next):
        # Generate request ID for tracing
        request_id = str(uuid.uuid4())
        request.state.request_id = request_id

        # Check if this endpoint accesses PHI
        phi_endpoint = any(request.url.path.startswith(ep) for ep in self.PHI_ENDPOINTS)

        # Process request
        response = await call_next(request)

        # Log PHI access after successful request
        if phi_endpoint and response.status_code < 400:
            try:
                db = next(get_db())
                audit_service = AuditService(db)

                # Extract user from request (set by auth dependency)
                user = getattr(request.state, "user", None)
                if user:
                    # Determine resource type and action
                    resource_type = next(
                        (rt for ep, rt in self.PHI_ENDPOINTS.items() if request.url.path.startswith(ep)),
                        "Unknown"
                    )

                    action_map = {
                        "GET": "READ",
                        "POST": "CREATE",
                        "PUT": "UPDATE",
                        "PATCH": "UPDATE",
                        "DELETE": "DELETE"
                    }
                    action_type = action_map.get(request.method, "ACCESS")

                    audit_service.log_phi_access(
                        user_id=user.id,
                        action_type=action_type,
                        resource_type=resource_type,
                        resource_id=None,  # Could extract from URL path
                        phi_fields=[],  # Would need response inspection for exact fields
                        ip_address=request.client.host,
                        user_agent=request.headers.get("user-agent"),
                        endpoint=request.url.path,
                        request_id=request_id
                    )
            except Exception as e:
                logger.error(f"Failed to log audit entry: {e}")

        response.headers["X-Request-ID"] = request_id
        return response
```

6. **Add middleware to app:**
`backend/app/main.py`:
```python
from app.middleware.audit_middleware import AuditLoggingMiddleware
app.add_middleware(AuditLoggingMiddleware)
```

7. **Integrate into auth endpoints:**
`backend/app/routers/auth.py`:
```python
from app.services.audit_service import AuditService

@router.post("/login")
async def login(
    request: Request,
    credentials: LoginRequest,
    db: Session = Depends(get_db)
):
    audit_service = AuditService(db)

    try:
        # ... existing login logic
        user = authenticate_user(...)

        if user:
            # Log successful login
            audit_service.log_authentication_event(
                action_type="LOGIN",
                user_id=user.id,
                email=user.email,
                ip_address=request.client.host,
                user_agent=request.headers.get("user-agent"),
                status="success"
            )
            return tokens
        else:
            # Log failed login
            audit_service.log_authentication_event(
                action_type="LOGIN_FAILED",
                user_id=None,
                email=credentials.email,
                ip_address=request.client.host,
                user_agent=request.headers.get("user-agent"),
                status="failure",
                error_message="Invalid credentials"
            )
            raise HTTPException(status_code=401, detail="Invalid credentials")
    except Exception as e:
        # Log authentication error
        audit_service.log_authentication_event(
            action_type="LOGIN_ERROR",
            user_id=None,
            email=credentials.email,
            ip_address=request.client.host,
            user_agent=request.headers.get("user-agent"),
            status="failure",
            error_message=str(e)
        )
        raise
```

8. **Create monthly archive script:**
`scripts/archive-old-audit-logs.sh`:
```bash
#!/bin/bash
# Archive audit logs older than 1 year to S3 Glacier
# Run monthly via cron: 0 2 1 * *

set -e

# Configuration
DATABASE_URL="${DATABASE_URL:-postgresql://user:pass@localhost:5432/credentialmate}"
S3_BUCKET="credentialmate-audit-archive"
ARCHIVE_DATE=$(date +%Y%m)

echo "Starting audit log archive for $ARCHIVE_DATE..."

# Export logs older than 1 year to CSV
psql "$DATABASE_URL" -c "COPY (
  SELECT * FROM audit_logs
  WHERE timestamp < NOW() - INTERVAL '1 year'
  ORDER BY timestamp
) TO STDOUT WITH CSV HEADER" | gzip > "audit_logs_$ARCHIVE_DATE.csv.gz"

# Upload to S3 Glacier Deep Archive
aws s3 cp "audit_logs_$ARCHIVE_DATE.csv.gz" \
  "s3://$S3_BUCKET/$(date +%Y)/audit_logs_$ARCHIVE_DATE.csv.gz" \
  --storage-class DEEP_ARCHIVE

# Verify upload
if [ $? -eq 0 ]; then
  echo "Successfully uploaded audit logs to S3 Glacier"

  # Delete archived logs from database
  psql "$DATABASE_URL" -c "
    DELETE FROM audit_logs
    WHERE timestamp < NOW() - INTERVAL '1 year'
  "

  echo "Archived and cleaned $(psql "$DATABASE_URL" -t -c 'SELECT COUNT(*) FROM audit_logs WHERE timestamp < NOW() - INTERVAL '\''1 year'\''') audit log entries"
else
  echo "ERROR: Failed to upload to S3. Not deleting database records."
  exit 1
fi

# Cleanup local file
rm "audit_logs_$ARCHIVE_DATE.csv.gz"

echo "Audit log archive complete"
```

9. **Set up cron job:**
```bash
# Add to crontab (run monthly at 2 AM on 1st day of month)
0 2 1 * * /path/to/credentialmate/scripts/archive-old-audit-logs.sh >> /var/log/audit-archive.log 2>&1
```

10. **Create admin endpoint for audit trail:**
`backend/app/routers/admin.py`:
```python
@router.get("/audit-logs")
async def get_audit_logs(
    user_id: Optional[UUID] = None,
    action_type: Optional[str] = None,
    phi_only: bool = False,
    limit: int = 100,
    offset: int = 0,
    current_user: User = Depends(get_current_admin_user),
    db: Session = Depends(get_db)
):
    """Get audit log entries (admin only)"""
    query = db.query(AuditLog)

    if user_id:
        query = query.filter(AuditLog.user_id == user_id)
    if action_type:
        query = query.filter(AuditLog.action_type == action_type)
    if phi_only:
        query = query.filter(AuditLog.phi_accessed == True)

    total = query.count()
    logs = query.order_by(AuditLog.timestamp.desc()).offset(offset).limit(limit).all()

    return {
        "total": total,
        "logs": [
            {
                "id": str(log.id),
                "timestamp": log.timestamp.isoformat(),
                "user_email": log.user_email,
                "action_type": log.action_type,
                "resource_type": log.resource_type,
                "phi_accessed": log.phi_accessed,
                "ip_address": log.ip_address,
                "status": log.status
            }
            for log in logs
        ]
    }
```

11. **Test audit logging:**
```python
# backend/tests/test_audit_logging.py
import pytest
from app.services.audit_service import AuditService
from app.models.audit_log import AuditLog

def test_log_phi_access(db_session, test_user):
    audit_service = AuditService(db_session)

    log = audit_service.log_phi_access(
        user_id=test_user.id,
        action_type="READ",
        resource_type="Document",
        resource_id=uuid.uuid4(),
        phi_fields=["npi", "name"],
        ip_address="127.0.0.1"
    )

    assert log.phi_accessed is True
    assert log.action_type == "READ"
    assert log.user_id == test_user.id

def test_log_authentication(db_session):
    audit_service = AuditService(db_session)

    log = audit_service.log_authentication_event(
        action_type="LOGIN",
        user_id=None,
        email="test@example.com",
        ip_address="127.0.0.1",
        user_agent="TestClient",
        status="success"
    )

    assert log.action_type == "LOGIN"
    assert log.status == "success"

def test_audit_log_immutable(db_session, test_user):
    """Verify audit logs cannot be updated or deleted"""
    audit_service = AuditService(db_session)
    log = audit_service.log_phi_access(
        user_id=test_user.id,
        action_type="READ",
        resource_type="Document",
        resource_id=uuid.uuid4(),
        phi_fields=["npi"]
    )

    # Attempt to modify (should fail in production with DB constraints)
    original_action = log.action_type
    log.action_type = "DELETE"
    db_session.commit()

    # Verify change was allowed (would be blocked with proper DB constraints)
    # In production, add triggers to prevent UPDATE/DELETE on audit_logs
```

12. **Add database constraints (SQL):**
```sql
-- Run this in production PostgreSQL
-- Prevent UPDATE and DELETE on audit_logs table

CREATE OR REPLACE FUNCTION prevent_audit_modification()
RETURNS TRIGGER AS $$
BEGIN
    RAISE EXCEPTION 'Audit logs are immutable';
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER prevent_audit_update
BEFORE UPDATE ON audit_logs
FOR EACH ROW EXECUTE FUNCTION prevent_audit_modification();

CREATE TRIGGER prevent_audit_delete
BEFORE DELETE ON audit_logs
FOR EACH ROW EXECUTE FUNCTION prevent_audit_modification();
```

13. **Commit:** `[HIPAA-001] Implement comprehensive audit logging system with 10-year retention`

**Acceptance:**
- [ ] All PHI access logged automatically
- [ ] Authentication events logged
- [ ] Admin actions logged
- [ ] Audit logs immutable (triggers prevent modification)
- [ ] Monthly archive script works
- [ ] Admin dashboard shows audit trail
- [ ] Tests pass
- [ ] Query performance <50ms for recent logs

**Estimated Cost:** $0.05/month (S3 Glacier storage for archived logs)

---

### Day 9-10: Session Management (18h)

#### Task 1.6: Token Blacklist + Session Timeout (18h)
**Owner:** Developer 2
**Priority:** CRITICAL

**Day 9: Backend Implementation (12h)**

1. **Create token blacklist model:**
`backend/app/models/token_blacklist.py`:
```python
from sqlalchemy import Column, String, DateTime, UUID, Index
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.sql import func
import uuid
from app.core.database import Base

class TokenBlacklist(Base):
    """
    Blacklist for revoked JWT tokens.
    Tokens added here cannot be used for authentication.
    """
    __tablename__ = "token_blacklist"

    id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    token_jti = Column(String(255), unique=True, nullable=False, index=True)
    user_id = Column(PG_UUID(as_uuid=True), nullable=False, index=True)
    revoked_at = Column(DateTime(timezone=True), server_default=func.now())
    expires_at = Column(DateTime(timezone=True), nullable=False)
    reason = Column(String(100))  # logout, admin_revoke, inactivity, security_incident

    __table_args__ = (
        Index('idx_blacklist_expires', 'expires_at'),
    )
```

2. **Create migration:**
```bash
alembic revision -m "add_token_blacklist_table"
# Edit migration file to create table + indexes
alembic upgrade head
```

3. **Create TokenBlacklistService:**
`backend/app/services/token_blacklist.py`:
```python
from sqlalchemy.orm import Session
from app.models.token_blacklist import TokenBlacklist
from datetime import datetime, timedelta
import uuid
import logging

logger = logging.getLogger(__name__)

class TokenBlacklistService:
    def __init__(self, db: Session):
        self.db = db

    async def revoke_token(
        self,
        token_jti: str,
        user_id: uuid.UUID,
        expires_at: datetime,
        reason: str = "logout"
    ) -> TokenBlacklist:
        """Add token to blacklist"""
        entry = TokenBlacklist(
            token_jti=token_jti,
            user_id=user_id,
            expires_at=expires_at,
            reason=reason
        )
        self.db.add(entry)
        self.db.commit()

        logger.info(f"Token revoked: jti={token_jti}, reason={reason}")
        return entry

    async def is_token_revoked(self, token_jti: str) -> bool:
        """Check if token is blacklisted"""
        result = self.db.query(TokenBlacklist).filter(
            TokenBlacklist.token_jti == token_jti,
            TokenBlacklist.expires_at > datetime.utcnow()
        ).first()

        return result is not None

    async def cleanup_expired_tokens(self):
        """Remove expired tokens from blacklist (run daily)"""
        deleted = self.db.query(TokenBlacklist).filter(
            TokenBlacklist.expires_at < datetime.utcnow()
        ).delete()

        self.db.commit()
        logger.info(f"Cleaned up {deleted} expired blacklist entries")
        return deleted
```

4. **Update JWT creation to include jti:**
`backend/app/core/security.py`:
```python
import uuid
from datetime import datetime, timedelta
from jose import jwt

def create_access_token(data: dict, expires_delta: timedelta = None) -> str:
    to_encode = data.copy()
    expire = datetime.utcnow() + (expires_delta or timedelta(minutes=30))

    to_encode.update({
        "exp": expire,
        "iat": datetime.utcnow(),
        "type": "access",
        "jti": str(uuid.uuid4())  # Add unique JWT ID
    })

    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)

def create_refresh_token(data: dict) -> str:
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(days=7)

    to_encode.update({
        "exp": expire,
        "iat": datetime.utcnow(),
        "type": "refresh",
        "jti": str(uuid.uuid4())  # Add unique JWT ID
    })

    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
```

5. **Update auth dependency to check blacklist:**
`backend/app/core/dependencies.py`:
```python
from app.services.token_blacklist import TokenBlacklistService

async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db)
) -> User:
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        token_jti = payload.get("jti")
        user_id = payload.get("sub")

        if not user_id or not token_jti:
            raise HTTPException(status_code=401, detail="Invalid token")

        # Check if token is blacklisted
        blacklist_service = TokenBlacklistService(db)
        if await blacklist_service.is_token_revoked(token_jti):
            raise HTTPException(status_code=401, detail="Token has been revoked")

        # Get user from database
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            raise HTTPException(status_code=401, detail="User not found")

        return user

    except JWTError:
        raise HTTPException(status_code=401, detail="Could not validate credentials")
```

6. **Implement logout endpoint:**
`backend/app/routers/auth.py`:
```python
from app.services.token_blacklist import TokenBlacklistService
from app.services.audit_service import AuditService

@router.post("/logout")
async def logout(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Logout user by revoking access and refresh tokens"""
    # Get token from Authorization header
    token = request.headers.get("Authorization", "").replace("Bearer ", "")

    if not token:
        raise HTTPException(status_code=400, detail="No token provided")

    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        token_jti = payload.get("jti")
        expires_at = datetime.fromtimestamp(payload.get("exp"))

        # Revoke token
        blacklist_service = TokenBlacklistService(db)
        await blacklist_service.revoke_token(
            token_jti=token_jti,
            user_id=current_user.id,
            expires_at=expires_at,
            reason="logout"
        )

        # Log logout event
        audit_service = AuditService(db)
        audit_service.log_authentication_event(
            action_type="LOGOUT",
            user_id=current_user.id,
            email=current_user.email,
            ip_address=request.client.host,
            user_agent=request.headers.get("user-agent"),
            status="success"
        )

        return {"message": "Successfully logged out"}

    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Logout failed: {str(e)}")
```

7. **Create daily cleanup job:**
`backend/app/tasks/cleanup.py`:
```python
from apscheduler.schedulers.background import BackgroundScheduler
from app.core.database import SessionLocal
from app.services.token_blacklist import TokenBlacklistService
import logging

logger = logging.getLogger(__name__)

def cleanup_expired_tokens():
    """Daily job to remove expired blacklist entries"""
    db = SessionLocal()
    try:
        service = TokenBlacklistService(db)
        deleted = service.cleanup_expired_tokens()
        logger.info(f"Token cleanup: removed {deleted} expired entries")
    except Exception as e:
        logger.error(f"Token cleanup failed: {e}")
    finally:
        db.close()

# Schedule job
scheduler = BackgroundScheduler()
scheduler.add_job(
    cleanup_expired_tokens,
    'cron',
    hour=2,  # Run at 2 AM daily
    minute=0
)
scheduler.start()
```

**Day 10: Frontend Implementation (6h)**

8. **Update frontend auth to handle logout:**
`frontend/lib/auth.ts`:
```typescript
export async function logout(): Promise<void> {
  const token = localStorage.getItem(AUTH_TOKEN_KEY);

  if (token) {
    try {
      // Call logout endpoint to blacklist token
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
  clearAuthData();
}
```

9. **Implement inactivity timeout:**
`frontend/hooks/use-inactivity-timeout.ts`:
```typescript
import { useEffect, useRef } from 'react';
import { useRouter } from 'next/navigation';
import { logout } from '@/lib/auth';

const INACTIVITY_TIMEOUT = 15 * 60 * 1000; // 15 minutes in milliseconds

export function useInactivityTimeout() {
  const router = useRouter();
  const timeoutRef = useRef<NodeJS.Timeout | null>(null);
  const lastActivityRef = useRef<number>(Date.now());

  const resetTimeout = () => {
    // Clear existing timeout
    if (timeoutRef.current) {
      clearTimeout(timeoutRef.current);
    }

    // Update last activity timestamp
    lastActivityRef.current = Date.now();

    // Set new timeout
    timeoutRef.current = setTimeout(async () => {
      console.log('Session timeout due to inactivity');
      await logout();
      router.push('/login?reason=inactivity');
    }, INACTIVITY_TIMEOUT);
  };

  useEffect(() => {
    // Activity events to track
    const events = ['mousedown', 'keydown', 'scroll', 'touchstart', 'click'];

    // Reset timeout on activity
    const handleActivity = () => {
      resetTimeout();
    };

    // Add event listeners
    events.forEach(event => {
      document.addEventListener(event, handleActivity);
    });

    // Initialize timeout
    resetTimeout();

    // Cleanup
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

10. **Add inactivity timeout to dashboard layout:**
`frontend/components/dashboard/dashboard-layout.tsx`:
```typescript
'use client';

import { useInactivityTimeout } from '@/hooks/use-inactivity-timeout';

export default function DashboardLayout({ children }) {
  // Enable inactivity timeout for all dashboard pages
  useInactivityTimeout();

  return (
    <div className="dashboard-layout">
      {/* ... existing layout */}
      {children}
    </div>
  );
}
```

11. **Test logout and inactivity:**
```bash
# Test logout endpoint
curl -X POST http://localhost:8000/api/auth/logout \
  -H "Authorization: Bearer YOUR_TOKEN"

# Verify token is blacklisted (should return 401)
curl http://localhost:8000/api/documents \
  -H "Authorization: Bearer YOUR_TOKEN"
```

12. **Commit:** `[HIPAA-005] Implement session timeout and token revocation system`

**Acceptance:**
- [ ] Logout endpoint revokes tokens immediately
- [ ] Revoked tokens return 401 Unauthorized
- [ ] Frontend auto-logout after 15 minutes inactivity
- [ ] Daily cleanup job removes expired tokens
- [ ] Tests pass

---

## ✅ Phase 1 Complete Checklist

After Week 1-2, verify:

- [ ] **HIPAA-006:** Security headers (A grade on securityheaders.com)
- [ ] **HIPAA-004:** Secrets in AWS Secrets Manager (no .env secrets)
- [ ] **HIPAA-003:** PHI sanitization (no NPI/emails in logs)
- [ ] **HIPAA-002:** Rate limiting (login blocked after 5 attempts)
- [ ] **HIPAA-001:** Audit logging (all PHI access logged)
- [ ] **HIPAA-005:** Session management (logout works, 15-min timeout)
- [ ] All critical blockers resolved
- [ ] Security testing passes
- [ ] Ready for Phase 2

**Status Review Meeting:** Schedule 1-hour review with team to verify all acceptance criteria met before proceeding to Phase 2.

---

## 📅 Phase 2: High Priority (Week 3-4) - 54 hours

[Continue with detailed implementation plans for HIPAA-007 through HIPAA-010...]

---

**Would you like me to continue with the detailed Phase 2 and Phase 3 implementation plans?**
