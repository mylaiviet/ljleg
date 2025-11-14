# CredentialMate AWS Deployment Plan

**Created:** 2025-11-13
**Status:** Ready for Execution
**Target Environment:** AWS Production
**Estimated Time:** 2-3 hours

---

## 📋 Executive Summary

This plan outlines the complete deployment of CredentialMate to AWS infrastructure using a TDD (Test-Driven Deployment) approach with full governance tracking.

**Architecture:**
- **EC2** - Application servers (Backend + Frontend)
- **RDS PostgreSQL 15.8** - HIPAA-compliant database
- **S3** - Document storage with encryption
- **AWS Bedrock** - AI document parsing
- **Route 53** - DNS management
- **CloudWatch** - Monitoring and logging
- **Secrets Manager** - Secure credential storage

---

## 🎯 Prerequisites

### AWS Account Requirements
- [ ] AWS Account with admin access
- [ ] HIPAA Business Associate Agreement (BAA) signed
- [ ] Billing alerts configured
- [ ] IAM user with deployment permissions

### Local Requirements
- [ ] AWS CLI installed and configured
- [ ] SSH key pair created
- [ ] Docker running locally (for testing)
- [ ] All validation scripts passing locally

### Pre-Deployment Checklist
```bash
# Verify local environment is working
bash scripts/verify-integration.sh

# Verify all tests pass
docker exec credentialmate-backend pytest

# Verify database migrations are up to date
docker exec credentialmate-backend alembic current
# Should show: 7f8a1c2d3e4f (head)

# Verify no uncommitted changes
git status
```

---

## 📐 Architecture Overview

```
                                    ┌─────────────────┐
                                    │   Route 53      │
                                    │  (DNS/Domain)   │
                                    └────────┬────────┘
                                             │
                                    ┌────────▼────────┐
                                    │  Application    │
                                    │  Load Balancer  │
                                    │    (ALB)        │
                                    └────────┬────────┘
                                             │
                          ┌──────────────────┴──────────────────┐
                          │                                     │
                    ┌─────▼──────┐                    ┌────────▼─────┐
                    │   EC2      │                    │    EC2       │
                    │  Instance  │                    │  Instance    │
                    │  (Primary) │                    │  (Standby)   │
                    │            │                    │              │
                    │ - Backend  │                    │  - Backend   │
                    │ - Frontend │                    │  - Frontend  │
                    └─────┬──────┘                    └──────┬───────┘
                          │                                  │
                          └──────────────┬───────────────────┘
                                         │
                          ┌──────────────▼───────────────┐
                          │     RDS PostgreSQL 15.8      │
                          │   (Multi-AZ, Encrypted)      │
                          │                              │
                          │  - credentialmate_prod       │
                          │  - Automated backups         │
                          │  - Read replica (optional)   │
                          └──────────────┬───────────────┘
                                         │
                ┌────────────────────────┼────────────────────────┐
                │                        │                        │
        ┌───────▼────────┐    ┌─────────▼────────┐    ┌─────────▼────────┐
        │   S3 Bucket    │    │ AWS Bedrock      │    │ Secrets Manager  │
        │  (Documents)   │    │  (AI Parsing)    │    │  (Credentials)   │
        │  - Encrypted   │    │  - Claude 3.5    │    │  - DB Password   │
        │  - Versioned   │    │  - Textract      │    │  - API Keys      │
        └────────────────┘    └──────────────────┘    └──────────────────┘
                                         │
                          ┌──────────────▼───────────────┐
                          │      CloudWatch              │
                          │  - Logs                      │
                          │  - Metrics                   │
                          │  - Alarms                    │
                          └──────────────────────────────┘
```

---

## 🚀 Deployment Phases

### Phase 1: AWS Infrastructure Setup (30 min)

**Goal:** Set up core AWS infrastructure with proper security and networking.

#### Tasks:
1. **Create VPC and Networking**
   ```bash
   # VPC with public/private subnets across 2 AZs
   # NAT Gateways for private subnet internet access
   # Security groups for EC2, RDS, ALB
   ```

2. **Create RDS PostgreSQL Instance**
   ```bash
   # Engine: PostgreSQL 15.8
   # Instance: db.t3.medium (production: db.r6g.xlarge)
   # Storage: 100GB GP3 with autoscaling
   # Multi-AZ: Yes
   # Encryption: Yes (KMS)
   # Backup retention: 30 days
   # Database name: credentialmate_prod
   ```

3. **Create S3 Bucket**
   ```bash
   # Bucket name: credentialmate-documents-prod
   # Encryption: AES-256 (or KMS)
   # Versioning: Enabled
   # Lifecycle: Archive to Glacier after 90 days
   # Block public access: Yes
   ```

4. **Setup Secrets Manager**
   ```bash
   # Store secrets:
   # - credentialmate/db-password
   # - credentialmate/jwt-secret
   # - credentialmate/encryption-key
   # - credentialmate/aws-access-key
   ```

5. **Create IAM Roles**
   ```bash
   # EC2 Instance Role with policies:
   # - SecretsManagerReadWrite
   # - S3FullAccess (scoped to bucket)
   # - CloudWatchLogsFullAccess
   # - BedrockFullAccess
   ```

**Validation:**
```bash
# Create TRK-DEPLOY-001: AWS Infrastructure Setup
python scripts/credctl.py tracker create --type Infrastructure

# Record completion
python scripts/credctl.py tracker update --status Complete
```

---

### Phase 2: EC2 Instance Setup (30 min)

**Goal:** Launch and configure EC2 instances with Docker.

#### Tasks:
1. **Launch EC2 Instance**
   ```bash
   # AMI: Ubuntu 22.04 LTS
   # Instance type: t3.medium (production: t3.large or c6i.xlarge)
   # Storage: 50GB GP3
   # IAM role: EC2-CredentialMate-Role
   # Security group: credentialmate-app-sg
   # Key pair: credentialmate-prod-key
   # User data script: install Docker, Docker Compose
   ```

2. **SSH to Instance and Install Dependencies**
   ```bash
   ssh -i credentialmate-prod-key.pem ubuntu@<EC2-IP>

   # Update system
   sudo apt-get update && sudo apt-get upgrade -y

   # Install Docker
   curl -fsSL https://get.docker.com -o get-docker.sh
   sudo sh get-docker.sh
   sudo usermod -aG docker ubuntu

   # Install Docker Compose
   sudo curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
   sudo chmod +x /usr/local/bin/docker-compose

   # Install AWS CLI
   sudo apt-get install awscli -y

   # Verify installations
   docker --version
   docker-compose --version
   aws --version
   ```

3. **Clone Repository**
   ```bash
   # Setup deployment directory
   sudo mkdir -p /opt/credentialmate
   sudo chown ubuntu:ubuntu /opt/credentialmate
   cd /opt/credentialmate

   # Clone from GitHub (or transfer files)
   git clone <repository-url> .

   # Or use SCP to transfer
   # scp -i credentialmate-prod-key.pem -r ./credentialmate ubuntu@<EC2-IP>:/opt/
   ```

**Validation:**
```bash
# Create TRK-DEPLOY-002: EC2 Instance Setup
python scripts/credctl.py tracker create --type Infrastructure

# SSH test
ssh -i credentialmate-prod-key.pem ubuntu@<EC2-IP> "docker --version"
```

---

### Phase 3: Environment Configuration (20 min)

**Goal:** Configure production environment variables and secrets.

#### Tasks:
1. **Fetch Secrets from AWS Secrets Manager**
   ```bash
   # On EC2 instance
   aws secretsmanager get-secret-value --secret-id credentialmate/db-password --query SecretString --output text
   aws secretsmanager get-secret-value --secret-id credentialmate/jwt-secret --query SecretString --output text
   ```

2. **Create Production .env Files**

   **backend/.env:**
   ```bash
   # Server Configuration
   PORT=8000
   HOST=0.0.0.0

   # Database Configuration (RDS endpoint)
   DATABASE_URL=postgresql://credentialmate:<PASSWORD>@<RDS-ENDPOINT>:5432/credentialmate_prod

   # Security
   SECRET_KEY=<SECRET-FROM-SECRETS-MANAGER>
   ENCRYPTION_KEY=<ENCRYPTION-KEY-FROM-SECRETS-MANAGER>

   # Environment
   ENVIRONMENT=production
   DEBUG=false
   RELOAD=false

   # CORS (production domain)
   CORS_ORIGINS=https://credentialmate.com,https://www.credentialmate.com

   # AWS Configuration
   AWS_REGION=us-east-1
   AWS_S3_BUCKET=credentialmate-documents-prod
   USE_MOCK_DOCUMENT_PARSER=false

   # Logging
   LOG_LEVEL=INFO
   ```

   **frontend/.env.local:**
   ```bash
   # Server Configuration
   PORT=3000

   # API Configuration (production backend)
   NEXT_PUBLIC_API_URL=https://api.credentialmate.com

   # Feature Flags
   NEXT_PUBLIC_USE_MOCK_DATA=false
   NEXT_PUBLIC_USE_MOCK_UPLOAD=false
   ```

3. **Update docker-compose.yml for Production**
   ```yaml
   version: '3.8'
   services:
     backend:
       container_name: credentialmate-backend
       build: ./backend
       ports:
         - "8000:8000"
       env_file:
         - ./backend/.env
       restart: unless-stopped
       healthcheck:
         test: ["CMD", "curl", "-f", "http://localhost:8000/health"]
         interval: 30s
         timeout: 10s
         retries: 3

     frontend:
       container_name: credentialmate-frontend
       build: ./frontend
       ports:
         - "3000:3000"
       env_file:
         - ./frontend/.env.local
       restart: unless-stopped
       depends_on:
         - backend
   ```

**Validation:**
```bash
# Create TRK-DEPLOY-003: Environment Configuration
python scripts/credctl.py tracker create --type Configuration

# Test database connection
docker exec credentialmate-backend python -c "from app.database import engine; conn = engine.connect(); print('OK')"
```

---

### Phase 4: Database Migration (20 min)

**Goal:** Initialize production database schema and seed initial data.

#### Tasks:
1. **Run Alembic Migrations**
   ```bash
   # On EC2 instance
   cd /opt/credentialmate
   docker-compose up -d backend

   # Wait for backend to start
   sleep 10

   # Run migrations
   docker exec credentialmate-backend alembic upgrade head

   # Verify
   docker exec credentialmate-backend alembic current
   # Should show: 7f8a1c2d3e4f (head)
   ```

2. **Verify Database Schema**
   ```bash
   # Check table count
   docker exec credentialmate-backend python -c "
   from app.database import SessionLocal
   db = SessionLocal()
   result = db.execute('SELECT COUNT(*) FROM information_schema.tables WHERE table_schema = \'public\' AND table_type = \'BASE TABLE\'')
   print(f'Tables: {result.scalar()}')
   "
   # Expected: 18 tables
   ```

3. **Seed Production Data**
   ```bash
   # Create admin users
   docker exec credentialmate-backend python app/scripts/seed_users_admins.py

   # Verify admin exists
   docker exec credentialmate-backend python -c "
   from app.database import SessionLocal
   from app.models.user import User
   db = SessionLocal()
   admin = db.query(User).filter_by(role='admin').first()
   print(f'Admin: {admin.email}')
   "
   ```

**Validation:**
```bash
# Create TRK-DEPLOY-004: Database Migration
python scripts/credctl.py tracker create --type Database

# Run validation script (adapt for production)
bash scripts/validate-database.sh
```

---

### Phase 5: Application Deployment (30 min)

**Goal:** Deploy and start all application containers.

#### Tasks:
1. **Build Docker Images**
   ```bash
   # On EC2 instance
   cd /opt/credentialmate
   docker-compose build --no-cache
   ```

2. **Start All Services**
   ```bash
   docker-compose up -d

   # Verify containers are running
   docker ps

   # Expected output:
   # credentialmate-backend    Up    0.0.0.0:8000->8000/tcp
   # credentialmate-frontend   Up    0.0.0.0:3000->3000/tcp
   ```

3. **Check Container Logs**
   ```bash
   # Backend logs
   docker logs credentialmate-backend --tail 50

   # Frontend logs
   docker logs credentialmate-frontend --tail 50

   # Look for:
   # Backend: "Application startup complete"
   # Frontend: "Ready in X.Xs"
   ```

4. **Test Health Endpoints**
   ```bash
   # Backend health
   curl http://localhost:8000/health
   # Expected: {"status":"healthy","version":"0.1.0"}

   # Frontend (from EC2)
   curl http://localhost:3000
   # Expected: HTML response
   ```

**Validation:**
```bash
# Create TRK-DEPLOY-005: Application Deployment
python scripts/credctl.py tracker create --type Deployment

# Create integration test script for production
bash scripts/verify-integration-prod.sh
```

---

### Phase 6: Load Balancer & DNS Setup (20 min)

**Goal:** Configure ALB and domain routing.

#### Tasks:
1. **Create Application Load Balancer**
   ```bash
   # ALB Configuration:
   # - Name: credentialmate-alb
   # - Scheme: internet-facing
   # - Listeners: HTTP (80), HTTPS (443)
   # - Target groups:
   #   - backend-tg: Port 8000
   #   - frontend-tg: Port 3000
   ```

2. **Configure Target Groups**
   ```bash
   # Backend Target Group
   # - Protocol: HTTP
   # - Port: 8000
   # - Health check: /health
   # - Targets: EC2 instance

   # Frontend Target Group
   # - Protocol: HTTP
   # - Port: 3000
   # - Health check: /
   # - Targets: EC2 instance
   ```

3. **Setup SSL Certificate (ACM)**
   ```bash
   # Request certificate for:
   # - credentialmate.com
   # - *.credentialmate.com
   # - api.credentialmate.com
   ```

4. **Configure Route 53**
   ```bash
   # Create hosted zone: credentialmate.com
   # Create A records:
   # - credentialmate.com → ALB
   # - www.credentialmate.com → ALB
   # - api.credentialmate.com → ALB (backend target)
   ```

5. **Configure ALB Routing Rules**
   ```bash
   # Rule 1: api.credentialmate.com → backend-tg
   # Rule 2: credentialmate.com → frontend-tg
   # Rule 3: www.credentialmate.com → frontend-tg
   ```

**Validation:**
```bash
# Create TRK-DEPLOY-006: Load Balancer Setup
python scripts/credctl.py tracker create --type Infrastructure

# Test endpoints
curl https://api.credentialmate.com/health
curl https://credentialmate.com
```

---

### Phase 7: Monitoring & Logging (15 min)

**Goal:** Setup CloudWatch monitoring and alerts.

#### Tasks:
1. **Configure CloudWatch Logs**
   ```bash
   # Create log groups:
   # - /aws/ec2/credentialmate-backend
   # - /aws/ec2/credentialmate-frontend
   # - /aws/rds/credentialmate-prod

   # Install CloudWatch agent on EC2
   sudo wget https://s3.amazonaws.com/amazoncloudwatch-agent/ubuntu/amd64/latest/amazon-cloudwatch-agent.deb
   sudo dpkg -i amazon-cloudwatch-agent.deb

   # Configure agent to ship Docker logs
   ```

2. **Create CloudWatch Alarms**
   ```bash
   # Alarm 1: High CPU Usage (>80% for 5 minutes)
   # Alarm 2: High Memory Usage (>90%)
   # Alarm 3: Database Connection Errors
   # Alarm 4: HTTP 5xx Errors (>10 in 5 minutes)
   # Alarm 5: Disk Space Low (<20% free)
   ```

3. **Setup CloudWatch Dashboard**
   ```bash
   # Dashboard: CredentialMate-Production
   # Widgets:
   # - EC2 CPU/Memory
   # - RDS connections/queries
   # - ALB request count/latency
   # - Application errors
   ```

**Validation:**
```bash
# Create TRK-DEPLOY-007: Monitoring Setup
python scripts/credctl.py tracker create --type Monitoring

# Verify logs are streaming
aws logs tail /aws/ec2/credentialmate-backend --follow
```

---

### Phase 8: Security Hardening (20 min)

**Goal:** Lock down security and enable HIPAA compliance.

#### Tasks:
1. **Enable Encryption Everywhere**
   ```bash
   # RDS: Encryption at rest (already done)
   # S3: Encryption at rest (already done)
   # ALB: HTTPS only (redirect HTTP to HTTPS)
   # Database connections: SSL/TLS required
   ```

2. **Configure Security Groups**
   ```bash
   # EC2 Security Group (credentialmate-app-sg):
   # - Inbound: 8000 (from ALB only)
   # - Inbound: 3000 (from ALB only)
   # - Inbound: 22 (from your IP only - for SSH)
   # - Outbound: All (for S3, Secrets Manager, etc.)

   # RDS Security Group (credentialmate-db-sg):
   # - Inbound: 5432 (from EC2 security group only)
   # - Outbound: None

   # ALB Security Group (credentialmate-alb-sg):
   # - Inbound: 80, 443 (from 0.0.0.0/0)
   # - Outbound: 8000, 3000 (to EC2 security group)
   ```

3. **Enable AWS WAF**
   ```bash
   # Attach WAF to ALB with rules:
   # - Rate limiting (1000 req/5min per IP)
   # - SQL injection protection
   # - XSS protection
   # - Known bad inputs blocking
   ```

4. **Enable GuardDuty**
   ```bash
   # Enable GuardDuty for threat detection
   # Configure SNS alerts for findings
   ```

5. **Enable AWS Config**
   ```bash
   # Enable AWS Config to track:
   # - Security group changes
   # - IAM policy changes
   # - S3 bucket policy changes
   ```

**Validation:**
```bash
# Create TRK-DEPLOY-008: Security Hardening
python scripts/credctl.py tracker create --type Security

# Run security audit
aws inspector create-assessment-target
aws inspector start-assessment-run
```

---

### Phase 9: Backup & Disaster Recovery (15 min)

**Goal:** Setup automated backups and recovery procedures.

#### Tasks:
1. **Configure RDS Automated Backups**
   ```bash
   # Already configured in Phase 1:
   # - Backup retention: 30 days
   # - Backup window: 03:00-04:00 UTC
   # - Snapshot copy to another region (optional)
   ```

2. **Setup EC2 AMI Snapshots**
   ```bash
   # Create initial AMI
   aws ec2 create-image --instance-id <INSTANCE-ID> --name "credentialmate-prod-baseline"

   # Setup automated AMI creation (weekly)
   # Using AWS Backup or Lambda function
   ```

3. **Configure S3 Versioning & Lifecycle**
   ```bash
   # Already enabled in Phase 1:
   # - Versioning: Enabled
   # - Lifecycle: Archive to Glacier after 90 days
   # - Cross-region replication (optional for DR)
   ```

4. **Document Recovery Procedures**
   ```bash
   # Create DISASTER_RECOVERY.md with:
   # - RDS restore procedure
   # - EC2 AMI launch procedure
   # - S3 restore procedure
   # - DNS failover procedure
   # - RTO/RPO targets
   ```

**Validation:**
```bash
# Create TRK-DEPLOY-009: Backup Configuration
python scripts/credctl.py tracker create --type Infrastructure

# Test RDS snapshot restore (to test database)
aws rds restore-db-instance-from-db-snapshot
```

---

### Phase 10: Final Testing & Go-Live (30 min)

**Goal:** Comprehensive testing and production launch.

#### Tasks:
1. **Run End-to-End Tests**
   ```bash
   # Test admin login
   curl -X POST https://api.credentialmate.com/auth/login \
     -H "Content-Type: application/json" \
     -d '{"email":"admin@blueshift.com","password":"BlueShift2024!"}'

   # Test provider registration
   # Test document upload
   # Test CME tracking
   # Test compliance dashboard
   ```

2. **Performance Testing**
   ```bash
   # Load testing with Apache Bench or Locust
   ab -n 1000 -c 10 https://api.credentialmate.com/health

   # Expected: <100ms response time, 0 failures
   ```

3. **Security Testing**
   ```bash
   # OWASP ZAP scan
   # SSL Labs test (A+ rating)
   # HIPAA compliance checklist verification
   ```

4. **Create Production Admin Users**
   ```bash
   # SSH to EC2
   docker exec credentialmate-backend python -c "
   from app.database import SessionLocal
   from app.models.user import User, UserRole
   from app.core.security import hash_password
   import uuid

   db = SessionLocal()
   admin = User(
       id=uuid.uuid4(),
       email='admin@credentialmate.com',
       hashed_password=hash_password('SECURE-PASSWORD-HERE'),
       first_name='Production',
       last_name='Admin',
       role=UserRole.ADMIN,
       is_active=True,
       is_verified=True
   )
   db.add(admin)
   db.commit()
   print(f'Created: {admin.email}')
   "
   ```

5. **Go-Live Checklist**
   - [ ] All services running
   - [ ] Health checks passing
   - [ ] SSL certificates valid
   - [ ] DNS resolving correctly
   - [ ] Admin can login
   - [ ] Logs streaming to CloudWatch
   - [ ] Alarms configured
   - [ ] Backups enabled
   - [ ] Security hardening complete
   - [ ] Documentation updated

**Validation:**
```bash
# Create TRK-DEPLOY-010: Production Launch
python scripts/credctl.py tracker create --type Deployment

# Final verification
bash scripts/verify-production.sh
```

---

## 📊 Post-Deployment

### Immediate (First 24 Hours)
- [ ] Monitor CloudWatch dashboards continuously
- [ ] Watch for any alarms or errors
- [ ] Test all critical user flows
- [ ] Verify backup jobs complete successfully
- [ ] Check SSL certificate expiration dates

### First Week
- [ ] Review CloudWatch logs daily
- [ ] Monitor database performance
- [ ] Track user registration/login metrics
- [ ] Test disaster recovery procedures
- [ ] Conduct security audit

### Ongoing
- [ ] Weekly security patches
- [ ] Monthly AMI updates
- [ ] Quarterly disaster recovery drills
- [ ] Continuous monitoring and optimization

---

## 💰 Cost Estimate

### Monthly AWS Costs (Estimated)

| Service | Configuration | Monthly Cost |
|---------|--------------|--------------|
| EC2 (t3.large) | 2 instances, 24/7 | $130 |
| RDS (db.t3.medium) | Single-AZ, 100GB | $80 |
| S3 (100GB storage) | Standard + Glacier | $5 |
| ALB | 1 load balancer | $20 |
| Route 53 | 1 hosted zone | $0.50 |
| CloudWatch | Logs + Metrics | $10 |
| Secrets Manager | 5 secrets | $2 |
| Data Transfer | 1TB/month | $90 |
| **Total** | | **~$337/month** |

**Production (scaled up):**
- EC2: c6i.xlarge instances = $280/month
- RDS: db.r6g.xlarge Multi-AZ = $450/month
- **Total:** ~$800-1000/month

---

## 🔒 Security Checklist

- [ ] All data encrypted at rest (RDS, S3)
- [ ] All data encrypted in transit (HTTPS, SSL/TLS)
- [ ] Security groups follow least privilege
- [ ] IAM roles follow least privilege
- [ ] Secrets stored in Secrets Manager (not in code)
- [ ] WAF enabled on ALB
- [ ] GuardDuty enabled
- [ ] CloudTrail logging enabled
- [ ] VPC Flow Logs enabled
- [ ] Multi-factor authentication on AWS console
- [ ] SSH key pairs secured (not committed to git)
- [ ] Database uses strong password (20+ characters)
- [ ] Regular security patches applied
- [ ] Penetration testing completed
- [ ] HIPAA BAA signed with AWS

---

## 📝 Success Criteria

### Phase 1-5 Complete When:
- [ ] All AWS resources created
- [ ] Application running on EC2
- [ ] Database migrated and seeded
- [ ] Health checks passing
- [ ] Integration tests passing

### Phase 6-10 Complete When:
- [ ] Domain resolving to application
- [ ] HTTPS working with valid certificate
- [ ] Monitoring and alerts configured
- [ ] Backups enabled and tested
- [ ] Production ready for users

### Production Ready When:
- [ ] All 10 phases complete
- [ ] All trackers marked Complete
- [ ] Go-live checklist 100% done
- [ ] Load testing successful
- [ ] Security audit passed
- [ ] Disaster recovery tested

---

## 🚨 Rollback Plan

If deployment fails, execute rollback:

1. **Stop new deployment**
   ```bash
   docker-compose down
   ```

2. **Restore previous AMI**
   ```bash
   aws ec2 run-instances --image-id <PREVIOUS-AMI>
   ```

3. **Restore database snapshot**
   ```bash
   aws rds restore-db-instance-from-db-snapshot \
     --db-instance-identifier credentialmate-prod \
     --db-snapshot-identifier <SNAPSHOT-ID>
   ```

4. **Update DNS (if changed)**
   ```bash
   # Point Route 53 back to previous ALB/EC2
   ```

5. **Notify stakeholders**

---

## 📚 Documentation to Create

Before deployment, create these documents:

1. **DEPLOYMENT_RUNBOOK.md** - Step-by-step commands
2. **DISASTER_RECOVERY.md** - Recovery procedures
3. **SECURITY_CONFIGURATION.md** - Security settings
4. **MONITORING_GUIDE.md** - CloudWatch dashboards
5. **BACKUP_PROCEDURES.md** - Backup/restore process
6. **TROUBLESHOOTING_PRODUCTION.md** - Common production issues

---

## 🎯 Next Session Commands

To start deployment in next session:

```bash
# 1. Start governance tracking
python scripts/credctl.py session start --session-id "$(date +%Y%m%d)-AWS-DEPLOY"

# 2. Create deployment tracker
python scripts/credctl.py tracker create \
  --tracker-id TRK-DEPLOY-MASTER \
  --type Deployment \
  --title "AWS Production Deployment" \
  --priority Critical

# 3. Begin Phase 1
# Follow AWS_DEPLOYMENT_PLAN.md Phase 1 tasks...

# 4. Use TDD approach - test each phase before proceeding
```

---

## ✅ Pre-Flight Checklist

Before starting deployment session:

- [ ] Read entire deployment plan
- [ ] AWS account ready with billing alerts
- [ ] HIPAA BAA signed
- [ ] SSH keys generated and secured
- [ ] Local environment validated
- [ ] Database backup created
- [ ] Domain name purchased (credentialmate.com)
- [ ] 2-3 hours available for deployment
- [ ] Team member available for support
- [ ] Rollback plan understood

---

**Ready to Deploy?** Start new session with:
```bash
/start AWS Production Deployment - TDD approach with governance tracking
```

**Estimated Duration:** 2-3 hours for Phases 1-10

**Risk Level:** Medium (mitigated by TDD approach and rollback plan)

**Success Rate:** High (with proper testing at each phase)

---

**Document Version:** 1.0
**Created:** 2025-11-13
**Author:** Claude Code
**Session:** 20251113-030517
