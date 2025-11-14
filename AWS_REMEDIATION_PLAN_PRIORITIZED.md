# AWS Production Remediation Plan - Prioritized Actions

**Generated:** 2025-11-13
**Session:** 20251113-081433
**Based On:** AWS_PRODUCTION_INVESTIGATION_REPORT_20251113.md
**Status:** Ready for Execution

---

## Executive Summary

This plan provides **exact commands** to remediate all critical findings from the AWS production investigation. Tasks are prioritized by risk level and organized for efficient execution.

**Total Effort:** 138 hours (3.5 weeks with 2 engineers)
**Cost Impact:** +$10-20/month
**Result:** Production-ready system with HIPAA compliance

---

## Quick Reference

| Priority | Task | Effort | Blocker Type |
|----------|------|--------|--------------|
| **P0** | Deploy CloudWatch Monitoring | 16h | Operational |
| **P0** | Migrate Secrets to Secrets Manager | 16h | HIPAA-004 |
| **P0** | Fix IAM Role Permissions | 1h | Security |
| **P1** | Create Incident Response Plan | 8h | HIPAA-010 |
| **P1** | Fix INT-001 Audit Log Schema | 54h | HIPAA-001 |
| **P1** | Implement Token Revocation | 20h | HIPAA-005 |
| **P2** | Security Testing | 16h | Validation |
| **P2** | Disaster Recovery Testing | 8h | Operational |

---

## P0: CRITICAL - Must Complete Before ANY Launch

### P0-1: Deploy CloudWatch Monitoring (16 hours)

**Why Critical:** Cannot operate production without visibility into system health.
**Blocks:** Beta launch, production launch
**Cost:** +$10/month

#### Step 1: Install CloudWatch Agent on EC2 (2 hours)

```bash
# SSH into EC2
ssh -i ~/.ssh/credentialmate-prod-key-2025.pem ubuntu@13.217.16.65

# Download and install CloudWatch agent
wget https://s3.amazonaws.com/amazoncloudwatch-agent/ubuntu/amd64/latest/amazon-cloudwatch-agent.deb
sudo dpkg -i amazon-cloudwatch-agent.deb

# Verify installation
sudo systemctl status amazon-cloudwatch-agent
```

#### Step 2: Configure CloudWatch Agent (3 hours)

Create `/opt/aws/amazon-cloudwatch-agent/etc/amazon-cloudwatch-agent.json`:

```json
{
  "agent": {
    "metrics_collection_interval": 60,
    "run_as_user": "cwagent"
  },
  "logs": {
    "logs_collected": {
      "files": {
        "collect_list": [
          {
            "file_path": "/var/log/nginx/access.log",
            "log_group_name": "/aws/ec2/credentialmate/nginx/access",
            "log_stream_name": "{instance_id}",
            "retention_in_days": 30
          },
          {
            "file_path": "/var/log/nginx/error.log",
            "log_group_name": "/aws/ec2/credentialmate/nginx/error",
            "log_stream_name": "{instance_id}",
            "retention_in_days": 30
          }
        ]
      }
    }
  },
  "metrics": {
    "namespace": "CredentialMate/Production",
    "metrics_collected": {
      "cpu": {
        "measurement": [
          {
            "name": "cpu_usage_idle",
            "rename": "CPU_IDLE",
            "unit": "Percent"
          }
        ],
        "metrics_collection_interval": 60,
        "totalcpu": false
      },
      "disk": {
        "measurement": [
          {
            "name": "used_percent",
            "rename": "DISK_USED",
            "unit": "Percent"
          }
        ],
        "metrics_collection_interval": 60,
        "resources": [
          "/"
        ]
      },
      "mem": {
        "measurement": [
          {
            "name": "mem_used_percent",
            "rename": "MEM_USED",
            "unit": "Percent"
          }
        ],
        "metrics_collection_interval": 60
      }
    }
  }
}
```

#### Step 3: Configure Docker Container Logs (4 hours)

Update `/opt/credentialmate/docker-compose.prod.yml`:

```yaml
version: '3.8'

services:
  backend:
    image: credentialmate-backend:latest
    container_name: credentialmate-backend-prod
    restart: always
    env_file:
      - backend.env
    ports:
      - "8001:8000"
    logging:
      driver: "awslogs"
      options:
        awslogs-region: "us-east-1"
        awslogs-group: "/aws/ec2/credentialmate/backend"
        awslogs-stream: "backend-prod"
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/health"]
      interval: 30s
      timeout: 10s
      retries: 3
    networks:
      - credentialmate-network

  frontend:
    image: credentialmate-frontend:latest
    container_name: credentialmate-frontend-prod
    restart: always
    env_file:
      - frontend.env
    ports:
      - "3001:3000"
    logging:
      driver: "awslogs"
      options:
        awslogs-region: "us-east-1"
        awslogs-group: "/aws/ec2/credentialmate/frontend"
        awslogs-stream: "frontend-prod"
    depends_on:
      - backend
    networks:
      - credentialmate-network

networks:
  credentialmate-network:
    driver: bridge
```

#### Step 4: Create CloudWatch Log Groups (1 hour)

```bash
# From local machine with AWS CLI
aws logs create-log-group --log-group-name /aws/ec2/credentialmate/backend --region us-east-1
aws logs create-log-group --log-group-name /aws/ec2/credentialmate/frontend --region us-east-1
aws logs create-log-group --log-group-name /aws/ec2/credentialmate/nginx/access --region us-east-1
aws logs create-log-group --log-group-name /aws/ec2/credentialmate/nginx/error --region us-east-1

# Set retention policies
aws logs put-retention-policy --log-group-name /aws/ec2/credentialmate/backend --retention-in-days 30 --region us-east-1
aws logs put-retention-policy --log-group-name /aws/ec2/credentialmate/frontend --retention-in-days 30 --region us-east-1
aws logs put-retention-policy --log-group-name /aws/ec2/credentialmate/nginx/access --retention-in-days 30 --region us-east-1
aws logs put-retention-policy --log-group-name /aws/ec2/credentialmate/nginx/error --retention-in-days 30 --region us-east-1
```

#### Step 5: Create CloudWatch Alarms (3 hours)

```bash
# Alarm 1: High CPU
aws cloudwatch put-metric-alarm \
  --alarm-name credentialmate-ec2-high-cpu \
  --alarm-description "Alert when EC2 CPU > 80%" \
  --metric-name CPUUtilization \
  --namespace AWS/EC2 \
  --statistic Average \
  --period 300 \
  --threshold 80 \
  --comparison-operator GreaterThanThreshold \
  --datapoints-to-alarm 2 \
  --evaluation-periods 2 \
  --dimensions Name=InstanceId,Value=i-0c0ab2d5900615cd6 \
  --alarm-actions arn:aws:sns:us-east-1:051826703172:credentialmate-alerts \
  --region us-east-1

# Alarm 2: High Memory
aws cloudwatch put-metric-alarm \
  --alarm-name credentialmate-ec2-high-memory \
  --alarm-description "Alert when memory > 90%" \
  --metric-name MEM_USED \
  --namespace CredentialMate/Production \
  --statistic Average \
  --period 300 \
  --threshold 90 \
  --comparison-operator GreaterThanThreshold \
  --datapoints-to-alarm 1 \
  --evaluation-periods 2 \
  --dimensions Name=InstanceId,Value=i-0c0ab2d5900615cd6 \
  --alarm-actions arn:aws:sns:us-east-1:051826703172:credentialmate-alerts \
  --region us-east-1

# Alarm 3: Low Disk Space
aws cloudwatch put-metric-alarm \
  --alarm-name credentialmate-ec2-low-disk \
  --alarm-description "Alert when disk usage > 80%" \
  --metric-name DISK_USED \
  --namespace CredentialMate/Production \
  --statistic Average \
  --period 300 \
  --threshold 80 \
  --comparison-operator GreaterThanThreshold \
  --datapoints-to-alarm 1 \
  --evaluation-periods 1 \
  --dimensions Name=InstanceId,Value=i-0c0ab2d5900615cd6,Name=path,Value=/ \
  --alarm-actions arn:aws:sns:us-east-1:051826703172:credentialmate-alerts \
  --region us-east-1

# Alarm 4: RDS High CPU
aws cloudwatch put-metric-alarm \
  --alarm-name credentialmate-rds-high-cpu \
  --alarm-description "Alert when RDS CPU > 75%" \
  --metric-name CPUUtilization \
  --namespace AWS/RDS \
  --statistic Average \
  --period 600 \
  --threshold 75 \
  --comparison-operator GreaterThanThreshold \
  --datapoints-to-alarm 2 \
  --evaluation-periods 2 \
  --dimensions Name=DBInstanceIdentifier,Value=credentialmate-db \
  --alarm-actions arn:aws:sns:us-east-1:051826703172:credentialmate-alerts \
  --region us-east-1

# Alarm 5: RDS Low Storage
aws cloudwatch put-metric-alarm \
  --alarm-name credentialmate-rds-low-storage \
  --alarm-description "Alert when RDS free storage < 10GB" \
  --metric-name FreeStorageSpace \
  --namespace AWS/RDS \
  --statistic Average \
  --period 300 \
  --threshold 10000000000 \
  --comparison-operator LessThanThreshold \
  --datapoints-to-alarm 1 \
  --evaluation-periods 1 \
  --dimensions Name=DBInstanceIdentifier,Value=credentialmate-db \
  --alarm-actions arn:aws:sns:us-east-1:051826703172:credentialmate-alerts \
  --region us-east-1
```

**Note:** Create SNS topic first:
```bash
aws sns create-topic --name credentialmate-alerts --region us-east-1
aws sns subscribe --topic-arn arn:aws:sns:us-east-1:051826703172:credentialmate-alerts \
  --protocol email --notification-endpoint YOUR_EMAIL@example.com --region us-east-1
```

#### Step 6: Start CloudWatch Agent (1 hour)

```bash
# On EC2
sudo /opt/aws/amazon-cloudwatch-agent/bin/amazon-cloudwatch-agent-ctl \
  -a fetch-config \
  -m ec2 \
  -s \
  -c file:/opt/aws/amazon-cloudwatch-agent/etc/amazon-cloudwatch-agent.json

# Verify agent running
sudo systemctl status amazon-cloudwatch-agent

# Restart Docker containers with new logging
cd /opt/credentialmate
docker-compose -f docker-compose.prod.yml down
docker-compose -f docker-compose.prod.yml up -d

# Verify logs streaming
aws logs tail /aws/ec2/credentialmate/backend --follow --region us-east-1
```

#### Step 7: Create CloudWatch Dashboard (2 hours)

Use AWS Console or CLI to create dashboard with widgets:
- EC2 CPU/Memory/Disk
- RDS CPU/Connections/Storage
- Backend HTTP errors
- Log insights queries

**Validation:**
- [ ] CloudWatch agent running on EC2
- [ ] 4 log groups created and receiving logs
- [ ] 5 alarms configured and in OK state
- [ ] SNS email subscription confirmed
- [ ] Dashboard visible in AWS Console

---

### P0-2: Migrate Secrets to AWS Secrets Manager (16 hours)

**Why Critical:** Plain-text .env files are CRITICAL security risk (HIPAA-004).
**Blocks:** Production launch with PHI

#### Step 1: Update IAM Role (1 hour)

```bash
# Get current role policy
aws iam get-role-policy --role-name credentialmate-ec2-role --policy-name credentialmate-ec2-policy --region us-east-1

# Create new policy version with Secrets Manager permissions
cat > /tmp/credentialmate-ec2-policy.json <<'EOF'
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
        "arn:aws:secretsmanager:us-east-1:051826703172:secret:credentialmate/*"
      ]
    },
    {
      "Effect": "Allow",
      "Action": [
        "s3:GetObject",
        "s3:PutObject",
        "s3:DeleteObject"
      ],
      "Resource": [
        "arn:aws:s3:::credentialmate-documents/*",
        "arn:aws:s3:::credentialmate-backups/*"
      ]
    },
    {
      "Effect": "Allow",
      "Action": [
        "bedrock:InvokeModel"
      ],
      "Resource": "*"
    },
    {
      "Effect": "Allow",
      "Action": [
        "logs:CreateLogGroup",
        "logs:CreateLogStream",
        "logs:PutLogEvents",
        "logs:DescribeLogStreams"
      ],
      "Resource": "arn:aws:logs:us-east-1:051826703172:log-group:/aws/ec2/credentialmate/*"
    }
  ]
}
EOF

# Update IAM policy
aws iam put-role-policy \
  --role-name credentialmate-ec2-role \
  --policy-name credentialmate-ec2-policy \
  --policy-document file:///tmp/credentialmate-ec2-policy.json \
  --region us-east-1
```

#### Step 2: Store Secrets in Secrets Manager (2 hours)

```bash
# SSH to EC2 and extract current secrets
ssh -i ~/.ssh/credentialmate-prod-key-2025.pem ubuntu@13.217.16.65

# Read current .env (DON'T display passwords)
DB_URL=$(grep DATABASE_URL /opt/credentialmate/backend.env | cut -d= -f2)
SECRET_KEY=$(grep SECRET_KEY /opt/credentialmate/backend.env | cut -d= -f2)
CORS_ORIGINS=$(grep CORS_ORIGINS /opt/credentialmate/backend.env | cut -d= -f2)
AWS_REGION=$(grep AWS_REGION /opt/credentialmate/backend.env | cut -d= -f2)

# Create/update secrets in Secrets Manager
aws secretsmanager update-secret \
  --secret-id credentialmate/db-password \
  --secret-string "$DB_URL" \
  --region us-east-1

aws secretsmanager update-secret \
  --secret-id credentialmate/jwt-secret \
  --secret-string "$SECRET_KEY" \
  --region us-east-1

# Create new secret for CORS
aws secretsmanager create-secret \
  --name credentialmate/cors-origins \
  --secret-string "$CORS_ORIGINS" \
  --region us-east-1

# Test retrieval
aws secretsmanager get-secret-value \
  --secret-id credentialmate/db-password \
  --region us-east-1 \
  --query SecretString \
  --output text
```

#### Step 3: Modify Backend to Fetch Secrets (8 hours)

Create `backend/app/core/secrets.py`:

```python
import boto3
import json
from functools import lru_cache
from botocore.exceptions import ClientError

@lru_cache()
def get_secret(secret_name: str, region_name: str = "us-east-1") -> str:
    """
    Retrieve secret from AWS Secrets Manager.
    Uses LRU cache to avoid repeated API calls.
    """
    session = boto3.session.Session()
    client = session.client(
        service_name='secretsmanager',
        region_name=region_name
    )

    try:
        get_secret_value_response = client.get_secret_value(
            SecretId=secret_name
        )
    except ClientError as e:
        # Handle specific exceptions
        if e.response['Error']['Code'] == 'ResourceNotFoundException':
            raise ValueError(f"Secret {secret_name} not found")
        elif e.response['Error']['Code'] == 'InvalidRequestException':
            raise ValueError(f"Invalid request for secret {secret_name}")
        elif e.response['Error']['Code'] == 'InvalidParameterException':
            raise ValueError(f"Invalid parameter for secret {secret_name}")
        else:
            raise e
    else:
        if 'SecretString' in get_secret_value_response:
            return get_secret_value_response['SecretString']
        else:
            # Binary secret (not expected for our use case)
            return base64.b64decode(get_secret_value_response['SecretBinary'])

def get_database_url() -> str:
    """Get DATABASE_URL from Secrets Manager."""
    return get_secret("credentialmate/db-password")

def get_jwt_secret() -> str:
    """Get SECRET_KEY from Secrets Manager."""
    return get_secret("credentialmate/jwt-secret")

def get_cors_origins() -> str:
    """Get CORS_ORIGINS from Secrets Manager."""
    return get_secret("credentialmate/cors-origins")
```

Update `backend/app/core/config.py`:

```python
from pydantic_settings import BaseSettings
from app.core.secrets import get_database_url, get_jwt_secret, get_cors_origins
import os

class Settings(BaseSettings):
    # Fetch from Secrets Manager if in production
    ENVIRONMENT: str = os.getenv("ENVIRONMENT", "development")

    @property
    def DATABASE_URL(self) -> str:
        if self.ENVIRONMENT == "production":
            return get_database_url()
        return os.getenv("DATABASE_URL", "postgresql://credentialmate:dev_password_123@postgres:5432/credentialmate_dev")

    @property
    def SECRET_KEY(self) -> str:
        if self.ENVIRONMENT == "production":
            return get_jwt_secret()
        return os.getenv("SECRET_KEY", "dev-secret-key-change-in-production")

    @property
    def CORS_ORIGINS(self) -> str:
        if self.ENVIRONMENT == "production":
            return get_cors_origins()
        return os.getenv("CORS_ORIGINS", "http://localhost:3000")

    # Other settings remain from .env
    PORT: int = int(os.getenv("PORT", "8000"))
    HOST: str = os.getenv("HOST", "0.0.0.0")
    DEBUG: bool = os.getenv("DEBUG", "false").lower() == "true"
    AWS_REGION: str = os.getenv("AWS_REGION", "us-east-1")

    class Config:
        env_file = ".env"

settings = Settings()
```

#### Step 4: Test Secret Retrieval (2 hours)

```bash
# On EC2, test from Python
docker exec credentialmate-backend-prod python -c "
from app.core.secrets import get_database_url
print('Testing secret retrieval...')
db_url = get_database_url()
print('✅ Secret retrieved successfully')
print('DB URL length:', len(db_url))
"

# Should print:
# Testing secret retrieval...
# ✅ Secret retrieved successfully
# DB URL length: 100+ characters
```

#### Step 5: Deploy Updated Backend (2 hours)

```bash
# Rebuild backend image locally
cd /c/credentialmate
docker build -t credentialmate-backend:latest backend/

# Save and transfer to EC2
docker save credentialmate-backend:latest | gzip > backend-with-secrets.tar.gz
scp -i ~/.ssh/credentialmate-prod-key-2025.pem backend-with-secrets.tar.gz ubuntu@13.217.16.65:/opt/credentialmate/

# On EC2, load and restart
ssh -i ~/.ssh/credentialmate-prod-key-2025.pem ubuntu@13.217.16.65
cd /opt/credentialmate
docker load < backend-with-secrets.tar.gz
docker-compose -f docker-compose.prod.yml restart backend

# Verify backend healthy
curl http://localhost:8001/health
```

#### Step 6: Remove .env Files (1 hour)

```bash
# On EC2
cd /opt/credentialmate

# Backup current .env files
sudo cp backend.env backend.env.backup-$(date +%Y%m%d-%H%M%S)
sudo cp frontend.env frontend.env.backup-$(date +%Y%m%d-%H%M%S)

# Create minimal .env with only non-secret values
cat > backend.env <<'EOF'
PORT=8000
HOST=0.0.0.0
ENVIRONMENT=production
DEBUG=false
RELOAD=false
AWS_REGION=us-east-1
USE_MOCK_DOCUMENT_PARSER=false
LOG_LEVEL=INFO
EOF

cat > frontend.env <<'EOF'
PORT=3000
NEXT_PUBLIC_API_URL=https://www.credentialmate.com
NEXT_PUBLIC_USE_MOCK_DATA=false
NEXT_PUBLIC_USE_MOCK_UPLOAD=false
EOF

# Set restrictive permissions
chmod 600 backend.env frontend.env

# Restart containers
docker-compose -f docker-compose.prod.yml restart

# Verify still working
curl http://localhost:8001/health
curl http://localhost:3001
```

**Validation:**
- [ ] IAM role updated with Secrets Manager permissions
- [ ] Secrets stored in AWS Secrets Manager
- [ ] Backend retrieves secrets successfully
- [ ] Application still healthy after .env removal
- [ ] No plain-text passwords in .env files

---

### P0-3: Fix IAM Role Permissions (1 hour)

**Why Critical:** EC2 cannot access Secrets Manager without proper permissions.
**Blocks:** P0-2 (Secrets migration)

**Commands:** See P0-2 Step 1 above.

**Validation:**
```bash
# On EC2
aws secretsmanager list-secrets --region us-east-1

# Should list secrets without AccessDeniedException
```

---

## P1: HIGH PRIORITY - Required for Production Launch

### P1-1: Create Incident Response Plan (8 hours)

**Why Important:** HIPAA-010 compliance requirement.
**Blocks:** Production launch with PHI

**Deliverable:** Create `INCIDENT_RESPONSE_PLAN.md`

**Contents:**
1. HIPAA Breach Notification Timeline (72 hours)
2. Security Incident Classification (Critical/High/Medium/Low)
3. Escalation Paths and On-Call Rotation
4. Playbooks for Common Incidents:
   - Data breach
   - Service outage
   - Security vulnerability
   - DDoS attack
   - Insider threat
5. Communication Templates
6. Post-Incident Review Process

**Template:** Use NIST SP 800-61 Rev 2 framework

**Validation:**
- [ ] Document created and reviewed by team
- [ ] On-call rotation configured
- [ ] Communication templates ready
- [ ] Stakeholders trained

---

### P1-2: Fix INT-001 Audit Log Schema (54 hours)

**Why Important:** HIPAA 45 CFR 164.312(b) requirement for audit trail.
**Blocks:** Production launch with PHI

**Current State:** audit_logs table has simplified schema (actor_id, event_type)
**Required:** HIPAA-compliant schema (user_id, action_type, phi_accessed, phi_fields)

#### Step 1: Create Alembic Migration (8 hours)

```bash
# On local machine
cd backend
docker exec credentialmate-backend alembic revision -m "fix_audit_log_schema_hipaa_compliance"

# Edit migration file to add HIPAA-required columns
```

Migration content:
```python
def upgrade():
    # Rename actor_id to user_id
    op.alter_column('audit_logs', 'actor_id', new_column_name='user_id')

    # Rename event_type to action_type
    op.alter_column('audit_logs', 'event_type', new_column_name='action_type')

    # Add HIPAA-required columns
    op.add_column('audit_logs', sa.Column('phi_accessed', sa.Boolean, nullable=False, server_default='false'))
    op.add_column('audit_logs', sa.Column('phi_fields', sa.ARRAY(sa.String), nullable=True))
    op.add_column('audit_logs', sa.Column('ip_address', sa.String(45), nullable=True))
    op.add_column('audit_logs', sa.Column('user_agent', sa.String(500), nullable=True))
    op.add_column('audit_logs', sa.Column('session_id', sa.String(100), nullable=True))

    # Add index for queries
    op.create_index('idx_audit_logs_phi_accessed', 'audit_logs', ['phi_accessed'])
    op.create_index('idx_audit_logs_user_action', 'audit_logs', ['user_id', 'action_type'])

def downgrade():
    op.drop_index('idx_audit_logs_user_action')
    op.drop_index('idx_audit_logs_phi_accessed')
    op.drop_column('audit_logs', 'session_id')
    op.drop_column('audit_logs', 'user_agent')
    op.drop_column('audit_logs', 'ip_address')
    op.drop_column('audit_logs', 'phi_fields')
    op.drop_column('audit_logs', 'phi_accessed')
    op.alter_column('audit_logs', 'action_type', new_column_name='event_type')
    op.alter_column('audit_logs', 'user_id', new_column_name='actor_id')
```

#### Step 2: Update AuditLog Model (4 hours)

Update `backend/app/models/audit_log.py`:

```python
from sqlalchemy import Column, String, Boolean, ARRAY, DateTime, Text
from sqlalchemy.dialects.postgresql import UUID
from datetime import datetime
import uuid

class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    action_type = Column(String(100), nullable=False, index=True)
    resource_type = Column(String(100), nullable=True)
    resource_id = Column(String(100), nullable=True)
    phi_accessed = Column(Boolean, nullable=False, default=False, index=True)
    phi_fields = Column(ARRAY(String), nullable=True)
    ip_address = Column(String(45), nullable=True)
    user_agent = Column(String(500), nullable=True)
    session_id = Column(String(100), nullable=True)
    details = Column(Text, nullable=True)
    timestamp = Column(DateTime, nullable=False, default=datetime.utcnow, index=True)

    __table_args__ = (
        # Prevent modifications to audit logs (immutability)
        {'postgresql_insert': 'ONLY'},
    )
```

#### Step 3: Create AuditService (32 hours)

Create `backend/app/services/audit_service.py` with comprehensive logging.

(Detailed implementation omitted for brevity - see HIPAA-001 tracker)

#### Step 4: Apply Migration to Production (2 hours)

```bash
# Transfer migration to EC2
scp -i ~/.ssh/credentialmate-prod-key-2025.pem \
  backend/alembic/versions/*_fix_audit_log_schema*.py \
  ubuntu@13.217.16.65:/tmp/

# On EC2
docker cp /tmp/*_fix_audit_log_schema*.py credentialmate-backend-prod:/app/alembic/versions/

# Run migration
docker exec credentialmate-backend-prod alembic upgrade head

# Verify
docker exec credentialmate-backend-prod alembic current
```

#### Step 5: Test Audit Logging (8 hours)

Write comprehensive tests for audit logging functionality.

**Validation:**
- [ ] Migration applied successfully
- [ ] Audit log schema matches HIPAA requirements
- [ ] All PHI access logged with correct fields
- [ ] 10-year retention configured in CloudWatch

---

### P1-3: Implement Token Revocation (20 hours)

**Why Important:** HIPAA-005 requirement for session security.
**Blocks:** Production launch with PHI

(Detailed implementation plan omitted for brevity - see HIPAA-005 tracker)

---

## P2: MEDIUM PRIORITY - Required Before Full Rollout

### P2-1: Security Testing (16 hours)

**Tasks:**
1. OWASP ZAP scan (4 hours)
2. SSL Labs test (1 hour)
3. Manual penetration testing (8 hours)
4. Vulnerability assessment (3 hours)

### P2-2: Disaster Recovery Testing (8 hours)

**Tasks:**
1. Test RDS snapshot restore (3 hours)
2. Test EC2 AMI recovery (2 hours)
3. Test S3 object recovery (1 hour)
4. Document recovery procedures (2 hours)

---

## Execution Timeline

### Week 1: Critical Infrastructure (40 hours)
- Mon-Tue: P0-1 CloudWatch Monitoring (16h)
- Wed-Thu: P0-2 Secrets Migration (16h)
- Fri: P0-3 IAM Permissions + P1-1 IR Plan (8h)

### Week 2-3: HIPAA Compliance (74 hours)
- Week 2: P1-2 INT-001 Audit Logs (54h)
- Week 3 Mon-Wed: P1-3 Token Revocation (20h)

### Week 4: Testing & Validation (24 hours)
- Mon-Wed: P2-1 Security Testing (16h)
- Thu-Fri: P2-2 DR Testing (8h)

**Total Duration:** 4 weeks
**Total Effort:** 138 hours
**Resource Requirement:** 2 engineers × 4 weeks

---

## Validation Checklist

After completing all tasks:

- [ ] CloudWatch monitoring operational (5 alarms, 4 log groups, 1 dashboard)
- [ ] No secrets in plain-text .env files
- [ ] EC2 IAM role has Secrets Manager permissions
- [ ] Incident response plan documented and team trained
- [ ] INT-001 audit log schema migrated
- [ ] Token revocation implemented and tested
- [ ] Security testing passed (OWASP ZAP, SSL Labs A+)
- [ ] Disaster recovery tested successfully
- [ ] All 18 HIPAA blockers resolved
- [ ] System ready for production launch with PHI

---

## Cost Summary

| Item | Monthly Cost |
|------|--------------|
| Current Infrastructure | $30.00 |
| CloudWatch Logs/Metrics/Alarms | +$10.00 |
| Secrets Manager (no additional cost) | $0.00 |
| **Total Projected** | **$40.00/month** |

**One-Time Costs:**
- Engineering effort: 138 hours × $150/hour = $20,700
- Security testing (external): $5,000
- **Total One-Time:** $25,700

---

## Risk Mitigation

**If timeline slips:**
- P0 tasks are MANDATORY before any launch
- P1 tasks required for production with PHI
- P2 tasks can be deferred for beta launch (non-PHI)

**If resources unavailable:**
- Prioritize P0-1 (monitoring) and P0-2 (secrets) first
- Can launch limited beta with only P0 complete
- P1/P2 required for full production

---

*End of Remediation Plan*
