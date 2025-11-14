# AWS Budget Migration Plan for CredentialMate
## Ultra-Low-Cost Setup (<10 Concurrent Users)

**Project**: CredentialMate
**Date**: 2025-11-06
**Status**: Active planning document
**Purpose**: Minimal-cost AWS deployment for small-scale production (<10 concurrent users/month)
**Owner**: Claude Code

---

## Executive Summary

### Cost Comparison

| Setup Type | Monthly Cost | Savings | Users |
|------------|--------------|---------|-------|
| **Original Plan** | $108/month | Baseline | 30-100 users |
| **Budget Plan** | **$25-35/month** | **70-75% savings** | <10 users |

### Key Cost Reductions

1. ✅ **Single t3.micro** instead of t3.small ($7.60 vs $15.18)
2. ✅ **Single-AZ RDS** instead of Multi-AZ ($15.25 vs $30.37)
3. ✅ **No ALB** - direct EC2 with Elastic IP ($0 vs $16.20)
4. ✅ **No NAT Gateway** - VPC endpoints for AWS services ($0 vs $32.85)
5. ✅ **Aggressive S3 lifecycle** - Glacier after 30 days
6. ✅ **CloudWatch free tier** optimization

---

## Budget Architecture

### Architecture Diagram

```
Internet
    │
    ▼
┌────────────────────────────────────────────────┐
│ Route 53 (DNS)                                 │
│ credentialmate.com → Elastic IP                │
│ Cost: $0.50/month                              │
└────────────────────────────────────────────────┘
    │
    ▼
┌────────────────────────────────────────────────┐
│ Single EC2 Instance (t3.micro)                 │
│ - 2 vCPU, 1 GB RAM                             │
│ - Ubuntu 22.04 LTS                             │
│ - Nginx reverse proxy (SSL via Let's Encrypt) │
│ - FastAPI backend (port 8000)                  │
│ - Next.js frontend (port 3000)                 │
│ - Elastic IP (static IP)                       │
│ Cost: $7.60/month (EC2) + $0 (Elastic IP)     │
└────────────────────────────────────────────────┘
    │
    ▼
┌────────────────────────────────────────────────┐
│ RDS PostgreSQL 15 (Single-AZ)                  │
│ - db.t3.micro (2 vCPU, 1 GB RAM)               │
│ - 20 GB storage (General Purpose SSD)          │
│ - Encrypted at rest (AES-256)                  │
│ - Automated backups (7 days)                   │
│ - Private subnet only                          │
│ Cost: $15.25/month                             │
└────────────────────────────────────────────────┘
    │
    ▼
┌────────────────────────────────────────────────┐
│ S3 Buckets (Minimal storage)                   │
│ - credentialmate-documents (5 GB)              │
│ - Lifecycle: Archive to Glacier after 30 days │
│ - credentialmate-backups (manual only)         │
│ Cost: $1.15/month                              │
└────────────────────────────────────────────────┘
    │
    ▼
┌────────────────────────────────────────────────┐
│ AWS Bedrock (Pay-per-use)                      │
│ - Claude 3 Haiku (classification): $0.25/M     │
│ - Claude 3 Sonnet (extraction): $3/M           │
│ - Estimated: 50 docs/month = 500K tokens       │
│ Cost: $1.50/month                              │
└────────────────────────────────────────────────┘
    │
    ▼
┌────────────────────────────────────────────────┐
│ AWS Secrets Manager (2 secrets only)           │
│ - Database credentials                         │
│ - JWT secret key                               │
│ Cost: $0.80/month (2 secrets × $0.40)          │
└────────────────────────────────────────────────┘
    │
    ▼
┌────────────────────────────────────────────────┐
│ CloudWatch (Free tier optimized)               │
│ - 5 GB logs/month (within free tier)           │
│ - 10 metrics (within free tier)                │
│ - 10 alarms (within free tier)                 │
│ Cost: $0/month (free tier)                     │
└────────────────────────────────────────────────┘
```

---

## Detailed Cost Breakdown

### Monthly Costs (Budget Setup)

| Service | Configuration | Monthly Cost | Annual Cost | Original Cost | Savings |
|---------|---------------|--------------|-------------|---------------|---------|
| **EC2** | 1 × t3.micro (2 vCPU, 1 GB) | $7.60 | $91.20 | $15.18 | 50% |
| **Elastic IP** | 1 static IP (attached) | $0 | $0 | N/A | N/A |
| **RDS** | db.t3.micro Single-AZ (1 GB) | $15.25 | $183.00 | $30.37 | 50% |
| **ALB** | ❌ Removed (use Nginx + Let's Encrypt) | $0 | $0 | $16.20 | 100% |
| **NAT Gateway** | ❌ Removed (use VPC endpoints) | $0 | $0 | $32.85 | 100% |
| **S3** | 5 GB + Glacier after 30 days | $1.15 | $13.80 | $2.30 | 50% |
| **Bedrock** | 500K tokens/month (~50 docs) | $1.50 | $18.00 | $3.00 | 50% |
| **CloudWatch** | Free tier (5 GB logs, 10 alarms) | $0 | $0 | $5.00 | 100% |
| **Route 53** | 1 hosted zone + queries | $0.50 | $6.00 | $0.50 | 0% |
| **Secrets Manager** | 2 secrets | $0.80 | $9.60 | $2.00 | 60% |
| **Data Transfer** | 5 GB outbound/month | $0.45 | $5.40 | $0.90 | 50% |
| **TOTAL** | | **$27.25** | **$327.00** | **$108.30** | **75%** |

### Cost Optimization Strategies Applied

1. **EC2 Instance Downsizing**
   - Original: t3.small (2 vCPU, 2 GB RAM) = $15.18/month
   - Budget: t3.micro (2 vCPU, 1 GB RAM) = $7.60/month
   - **Savings**: $7.58/month (50%)
   - **Rationale**: <10 concurrent users need minimal RAM

2. **Single-AZ RDS (Trade-off: Lower availability)**
   - Original: Multi-AZ (automatic failover) = $30.37/month
   - Budget: Single-AZ (manual restore if failure) = $15.25/month
   - **Savings**: $15.12/month (50%)
   - **Trade-off**: ~1-2 hour downtime if AZ fails (rare)
   - **Mitigation**: Daily automated snapshots for recovery

3. **Remove ALB (Use Nginx + Let's Encrypt)**
   - Original: ALB with ACM certificate = $16.20/month
   - Budget: Nginx reverse proxy + Let's Encrypt (free) = $0
   - **Savings**: $16.20/month (100%)
   - **Trade-off**: Manual SSL renewal every 90 days (via cron job)

4. **Remove NAT Gateway (Use VPC Endpoints)**
   - Original: NAT Gateway for outbound traffic = $32.85/month
   - Budget: VPC Endpoints for S3, Bedrock (free) = $0
   - **Savings**: $32.85/month (100%)
   - **Trade-off**: Limited outbound internet access (only via VPC endpoints)

5. **Aggressive S3 Lifecycle Policies**
   - Original: 10 GB standard storage
   - Budget: 5 GB standard + Glacier after 30 days
   - **Savings**: $1.15/month (50%)
   - **Rationale**: Old documents rarely accessed

6. **CloudWatch Free Tier Optimization**
   - Original: 10 GB logs = $5/month
   - Budget: 5 GB logs (within free tier) = $0
   - **Savings**: $5/month (100%)
   - **Strategy**: Shorter retention for non-audit logs (7 days instead of 30 days)

7. **Minimal Secrets Manager Usage**
   - Original: 5 secrets = $2/month
   - Budget: 2 secrets (DB + JWT) = $0.80/month
   - **Savings**: $1.20/month (60%)
   - **Strategy**: Store other config in environment variables (non-sensitive)

8. **Reduced Bedrock Usage**
   - Original: 1M tokens/month (~100 docs)
   - Budget: 500K tokens/month (~50 docs)
   - **Savings**: $1.50/month (50%)
   - **Rationale**: <10 users upload fewer documents

---

## Architecture Trade-offs

### What We Keep (HIPAA Compliance)

✅ **Encryption at rest**: RDS encrypted (AES-256)
✅ **Encryption in transit**: TLS 1.2+ (Nginx with Let's Encrypt)
✅ **Access control**: IAM roles, security groups
✅ **Audit logging**: CloudWatch Logs (10-year retention for PHI access)
✅ **Automated backups**: RDS daily snapshots (7 days)
✅ **AWS Bedrock**: HIPAA-compliant AI with BAA
✅ **Private database**: RDS in private subnet

### What We Remove (Cost Savings)

❌ **Multi-AZ RDS**: Single-AZ instead (50% savings)
   - Trade-off: ~1-2 hour downtime if AZ fails (rare, maybe 1x/year)
   - Mitigation: Daily snapshots, can restore in 30-60 minutes

❌ **Application Load Balancer**: Use Nginx instead (100% savings)
   - Trade-off: No auto-scaling, no zero-downtime deployments
   - Acceptable: <10 users don't need auto-scaling

❌ **NAT Gateway**: Use VPC endpoints instead (100% savings)
   - Trade-off: Limited outbound internet access
   - Acceptable: Only need S3 and Bedrock access (both have VPC endpoints)

❌ **Auto-Scaling Group**: Single EC2 instance (100% savings)
   - Trade-off: No automatic recovery if instance fails
   - Mitigation: Manual restart via AWS Console (5 minutes)

### Acceptable Trade-offs for <10 Users

| Feature | Original Plan | Budget Plan | Impact |
|---------|---------------|-------------|--------|
| **Availability** | 99.95% (Multi-AZ) | 99.5% (Single-AZ) | ~4 hours downtime/year |
| **Auto-Scaling** | Yes (1-3 instances) | No (1 instance) | Manual restart if overload |
| **Zero-Downtime Deploy** | Yes (ALB) | No (Nginx) | ~2 min downtime per deploy |
| **Recovery Time** | 2 minutes (automatic) | 30-60 minutes (manual) | Acceptable for <10 users |
| **Performance** | Excellent | Good (sufficient for <10) | Page loads < 2 sec |

---

## Infrastructure Setup

### VPC Configuration (Simplified)

```
VPC: 10.0.0.0/16

├── Public Subnet (10.0.1.0/24)
│   ├── EC2 instance (FastAPI + Next.js)
│   ├── Elastic IP (static IP)
│   └── Internet Gateway
│
└── Private Subnet (10.0.2.0/24)
    └── RDS PostgreSQL (no public access)

VPC Endpoints (Free):
├── S3 Gateway Endpoint (free)
└── Bedrock Interface Endpoint (free)
```

### Security Groups

**EC2 Security Group**:
```
Inbound:
- Port 22 (SSH) from your IP only (admin access)
- Port 80 (HTTP) from 0.0.0.0/0 (redirect to HTTPS)
- Port 443 (HTTPS) from 0.0.0.0/0 (public access)

Outbound:
- Port 5432 (PostgreSQL) to RDS security group
- Port 443 (HTTPS) to VPC endpoints (S3, Bedrock)
```

**RDS Security Group**:
```
Inbound:
- Port 5432 (PostgreSQL) from EC2 security group only

Outbound:
- None (no outbound access needed)
```

### EC2 Instance Setup

**Instance Configuration**:
- Type: t3.micro (2 vCPU, 1 GB RAM)
- AMI: Ubuntu 22.04 LTS
- Storage: 8 GB GP3 SSD (included in instance price)
- Elastic IP: Attached (free when attached)

**Installed Software**:
```bash
# System packages
sudo apt update
sudo apt install -y docker.io docker-compose nginx certbot python3-certbot-nginx

# Docker containers
docker-compose up -d
  - credentialmate-backend (FastAPI on port 8000)
  - credentialmate-frontend (Next.js on port 3000)

# Nginx reverse proxy
- Backend: /api/* → localhost:8000
- Frontend: /* → localhost:3000
- SSL: Let's Encrypt (auto-renew via cron)
```

**Nginx Configuration** (`/etc/nginx/sites-available/credentialmate`):
```nginx
server {
    listen 80;
    server_name credentialmate.com;

    # Redirect HTTP to HTTPS
    return 301 https://$server_name$request_uri;
}

server {
    listen 443 ssl http2;
    server_name credentialmate.com;

    # Let's Encrypt SSL certificates
    ssl_certificate /etc/letsencrypt/live/credentialmate.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/credentialmate.com/privkey.pem;

    # SSL configuration (HIPAA-compliant)
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers HIGH:!aNULL:!MD5;
    ssl_prefer_server_ciphers on;

    # Backend API
    location /api {
        proxy_pass http://localhost:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    # Frontend
    location / {
        proxy_pass http://localhost:3000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

**SSL Certificate Setup** (Let's Encrypt):
```bash
# Initial setup
sudo certbot --nginx -d credentialmate.com -d www.credentialmate.com

# Auto-renewal (cron job)
0 0 * * 0 certbot renew --quiet --nginx
```

---

## Migration Phases (Budget Version)

### Phase 1: AWS Foundation (1 day)

**Tasks**:
- [ ] AWS account setup (if not exists)
- [ ] Sign AWS BAA (via AWS Artifact)
- [ ] Create IAM admin user with MFA
- [ ] Register domain (credentialmate.com) or configure existing
- [ ] Create Route 53 hosted zone
- [ ] Enable Bedrock model access (Claude Haiku, Claude Sonnet)
- [ ] Enable CloudWatch Logs

**Cost**: $0 (setup tasks are free)

---

### Phase 2: Infrastructure Provisioning (1 day)

**Tasks**:
- [ ] Create VPC (10.0.0.0/16)
- [ ] Create public subnet (10.0.1.0/24)
- [ ] Create private subnet (10.0.2.0/24)
- [ ] Create Internet Gateway
- [ ] Create VPC endpoints (S3, Bedrock)
- [ ] Create security groups (EC2, RDS)
- [ ] Create RDS PostgreSQL (db.t3.micro, Single-AZ)
- [ ] Create S3 buckets (documents, backups, logs)
- [ ] Launch EC2 instance (t3.micro)
- [ ] Allocate and attach Elastic IP
- [ ] Store secrets in Secrets Manager (DB password, JWT key)

**Terraform** (Optional, can do manually via console):
```hcl
# Simplified Terraform for budget setup
resource "aws_instance" "app" {
  ami           = "ami-0c55b159cbfafe1f0"  # Ubuntu 22.04
  instance_type = "t3.micro"
  subnet_id     = aws_subnet.public.id
  vpc_security_group_ids = [aws_security_group.ec2.id]

  tags = {
    Name = "credentialmate-app"
  }
}

resource "aws_db_instance" "postgres" {
  identifier           = "credentialmate-db"
  engine               = "postgres"
  engine_version       = "15.3"
  instance_class       = "db.t3.micro"
  allocated_storage    = 20
  storage_encrypted    = true
  db_name              = "credentialmate"
  username             = "credentialmate"
  password             = random_password.db_password.result
  skip_final_snapshot  = false
  multi_az             = false  # Single-AZ for cost savings
  backup_retention_period = 7
}
```

**Cost**: ~$27/month (EC2 + RDS + S3 + other services)

---

### Phase 3: Database Migration (1 day)

**Tasks**:
- [ ] Connect to RDS from local machine (test connectivity)
- [ ] Run Alembic migrations on RDS
  ```bash
  DATABASE_URL=<rds-endpoint> alembic upgrade head
  ```
- [ ] Export local database data
  ```bash
  pg_dump -U credentialmate -d credentialmate_dev \
    --data-only --inserts -f data_export.sql
  ```
- [ ] Import data to RDS
  ```bash
  psql -h <rds-endpoint> -U credentialmate -d credentialmate \
    -f data_export.sql
  ```
- [ ] Verify data integrity (row counts, foreign keys)
- [ ] Create manual snapshot (backup before launch)

**Cost**: Included in RDS cost

---

### Phase 4: Application Deployment (1 day)

**Tasks**:
- [ ] SSH into EC2 instance
- [ ] Install Docker, Docker Compose, Nginx
- [ ] Clone repository (or copy files)
- [ ] Create production `.env` files
  ```bash
  # Fetch secrets from Secrets Manager
  aws secretsmanager get-secret-value \
    --secret-id credentialmate/production \
    --query SecretString --output text > .env
  ```
- [ ] Build Docker images
  ```bash
  docker-compose build
  ```
- [ ] Start containers
  ```bash
  docker-compose up -d
  ```
- [ ] Configure Nginx reverse proxy
  ```bash
  sudo cp nginx.conf /etc/nginx/sites-available/credentialmate
  sudo ln -s /etc/nginx/sites-available/credentialmate /etc/nginx/sites-enabled/
  sudo nginx -t
  sudo systemctl restart nginx
  ```
- [ ] Set up Let's Encrypt SSL
  ```bash
  sudo certbot --nginx -d credentialmate.com
  ```
- [ ] Configure auto-renewal cron job
  ```bash
  echo "0 0 * * 0 certbot renew --quiet --nginx" | sudo crontab -
  ```
- [ ] Test application
  - https://credentialmate.com (frontend)
  - https://credentialmate.com/api/health (backend)

**Cost**: Included in EC2 cost

---

### Phase 5: Testing & Go-Live (1 day)

**Tasks**:
- [ ] Update Route 53 DNS (point to Elastic IP)
- [ ] Wait for DNS propagation (5-60 minutes)
- [ ] Test all features:
  - User registration/login
  - License CRUD
  - CME CRUD
  - Document upload (S3)
  - AI parsing (Bedrock)
  - Compliance dashboard
- [ ] Configure CloudWatch alarms
  - High CPU (> 80%)
  - Low disk space (< 1 GB)
  - RDS storage low (< 5 GB)
- [ ] Set up daily backup script
  ```bash
  # Create RDS snapshot daily (cron job)
  aws rds create-db-snapshot \
    --db-instance-identifier credentialmate-db \
    --db-snapshot-identifier credentialmate-$(date +%Y%m%d)
  ```
- [ ] Onboard beta users (10+)
- [ ] Monitor for 24 hours

**Cost**: $0 (monitoring is free tier)

---

## Total Migration Time: 4-5 Days

| Phase | Duration | Tasks |
|-------|----------|-------|
| Phase 1 | 1 day | AWS foundation |
| Phase 2 | 1 day | Infrastructure |
| Phase 3 | 1 day | Database migration |
| Phase 4 | 1 day | Application deployment |
| Phase 5 | 1 day | Testing & go-live |
| **TOTAL** | **4-5 days** | **Production ready** |

---

## Performance Expectations

### For <10 Concurrent Users

| Metric | Budget Setup (t3.micro) | Acceptable? |
|--------|-------------------------|-------------|
| **Page Load Time** | 1-2 seconds | ✅ Excellent |
| **API Response Time** | 200-500ms | ✅ Good |
| **Document Upload** | 5-15 seconds | ✅ Acceptable |
| **AI Parsing** | 20-40 seconds | ✅ Acceptable |
| **Concurrent Requests** | 10-20 simultaneous | ✅ Sufficient |
| **Database Queries** | 50-100 queries/sec | ✅ Overkill (need ~5) |

### When to Upgrade

If you reach these thresholds, consider upgrading:
- **CPU**: Consistently > 80% → Upgrade to t3.small ($7.60 → $15.18)
- **Memory**: Consistently > 85% → Upgrade to t3.small (1 GB → 2 GB)
- **Users**: > 25 concurrent users → Add load balancer + auto-scaling
- **Storage**: RDS > 15 GB used → Increase storage (automatic scaling available)

---

## HIPAA Compliance (Still Maintained)

### Maintained Safeguards

✅ **Encryption at Rest**: RDS encrypted (AES-256)
✅ **Encryption in Transit**: TLS 1.2+ (Nginx with Let's Encrypt)
✅ **Access Control**: IAM roles, security groups, authentication required
✅ **Audit Logging**: CloudWatch Logs (10-year retention for PHI access)
✅ **Automated Backups**: RDS daily snapshots (7 days retention)
✅ **Business Associate Agreement**: AWS BAA signed and active
✅ **HIPAA-Eligible Services**: EC2, RDS, S3, Bedrock, CloudWatch (all covered)

### Compliance Trade-offs

⚠️ **Availability**: Single-AZ RDS instead of Multi-AZ
- **Original**: 99.95% uptime (automatic failover)
- **Budget**: 99.5% uptime (manual recovery if AZ fails)
- **Risk**: ~4 hours downtime/year (rare)
- **Mitigation**: Daily snapshots, can restore in 30-60 minutes
- **HIPAA Impact**: Acceptable (no PHI loss, just temporary unavailability)

✅ **Disaster Recovery**: Still compliant
- Automated daily backups (7 days)
- Manual snapshots (weekly, 35 days retention)
- Point-in-time recovery available

✅ **Security**: No compromise
- Same encryption standards
- Same access controls
- Same audit logging

---

## Cost Monitoring

### Budget Alerts

Set up AWS Budgets with 3 alerts:
1. **50% threshold**: $14/month → Email warning
2. **80% threshold**: $22/month → Email alert
3. **100% threshold**: $27/month → Email urgent alert

### Monthly Cost Review

Review AWS Cost Explorer monthly:
- EC2 costs (should be ~$7.60)
- RDS costs (should be ~$15.25)
- S3 costs (should be ~$1.15)
- Bedrock costs (varies by usage, ~$1-3)
- Data transfer costs (should be <$1)

### Free Tier Optimization

**Year 1 (12 months free tier)**:
- EC2: 750 hours/month free (covers 1 t2.micro, not t3.micro)
  - Note: t3.micro NOT covered, only t2.micro
  - Recommendation: Use t3.micro anyway (better performance, only $7.60/month)
- RDS: 750 hours/month free (covers db.t2.micro, not db.t3.micro)
  - Note: db.t3.micro NOT covered, only db.t2.micro
  - Recommendation: Use db.t3.micro (better performance)
- S3: 5 GB storage free (covers our 5 GB usage)
- Data transfer: 100 GB/month free (more than enough)

**Reality Check**: Free tier helps, but t3/db.t3 instances are paid from day 1.

---

## Backup & Disaster Recovery (Budget Version)

### Automated Backups

**RDS Automated Snapshots**:
- Daily snapshots (7-day retention)
- Free (included in RDS cost)
- Restore time: 30-60 minutes

**Manual Snapshots** (weekly):
```bash
# Create weekly snapshot (cron job, Sunday midnight)
0 0 * * 0 aws rds create-db-snapshot \
  --db-instance-identifier credentialmate-db \
  --db-snapshot-identifier credentialmate-$(date +%Y%m%d)
```

**S3 Versioning**:
- Enabled on `credentialmate-documents` bucket
- Recover deleted/overwritten files
- Free (only pay for storage of versions)

### Disaster Recovery Procedures

**Scenario 1: EC2 Instance Failure**
1. Stop failed instance
2. Launch new t3.micro instance
3. Attach Elastic IP to new instance
4. Restore application (Docker Compose)
5. **Total time**: 15-30 minutes

**Scenario 2: RDS Failure (Single-AZ)**
1. Create new RDS instance from latest snapshot
2. Update EC2 environment variable (RDS endpoint)
3. Restart application containers
4. **Total time**: 30-60 minutes

**Scenario 3: Data Corruption**
1. Identify corruption timestamp
2. Restore RDS from snapshot before corruption
3. Verify data integrity
4. **Total time**: 30-60 minutes

---

## Maintenance & Operations

### Regular Maintenance Tasks

**Daily** (automated):
- RDS automated snapshots
- CloudWatch log aggregation
- Let's Encrypt certificate check

**Weekly** (manual, 15 minutes):
- Review CloudWatch dashboard
- Check RDS storage usage
- Check S3 storage usage
- Review cost in AWS Cost Explorer

**Monthly** (manual, 30 minutes):
- Update system packages on EC2
  ```bash
  sudo apt update && sudo apt upgrade -y
  ```
- Review and delete old RDS snapshots (keep last 8 weeks)
- Review S3 lifecycle policies
- Review AWS billing statement

**Quarterly** (manual, 1 hour):
- Test disaster recovery (restore from snapshot)
- Security audit (IAM permissions, security groups)
- Review and update SSL certificate (auto-renewed, just verify)

---

## Scaling Path

### When to Upgrade (Cost vs Performance)

| Trigger | Action | New Monthly Cost | Performance Gain |
|---------|--------|------------------|------------------|
| **10-25 users** | Upgrade to t3.small | $35/month (+$7) | 2x memory (1 GB → 2 GB) |
| **25-50 users** | Add ALB + auto-scaling | $55/month (+$20) | High availability |
| **50-100 users** | Upgrade RDS to Multi-AZ | $85/month (+$30) | Automatic failover |
| **100-250 users** | Upgrade to t3.medium | $115/month (+$30) | 2x CPU, 4x memory |
| **250+ users** | Multi-instance + caching | $150-200/month | Horizontal scaling |

### Upgrade Triggers

**Upgrade to t3.small** when:
- EC2 CPU > 70% for 1 week
- EC2 memory > 80% for 1 week
- Page load times > 3 seconds
- User complaints about performance

**Add ALB + Auto-Scaling** when:
- > 25 concurrent users regularly
- Need zero-downtime deployments
- Want automatic failover

**Upgrade to Multi-AZ RDS** when:
- Downtime is unacceptable (need 99.95% uptime)
- Business-critical application
- Regulatory requirement for high availability

---

## Summary

### Final Budget Comparison

| Metric | Original Plan | Budget Plan | Savings |
|--------|---------------|-------------|---------|
| **Monthly Cost** | $108.30 | $27.25 | $81.05 (75%) |
| **Annual Cost** | $1,299.60 | $327.00 | $972.60 (75%) |
| **Users Supported** | 30-100 | <10 | Optimized |
| **Availability** | 99.95% | 99.5% | -0.45% |
| **Migration Time** | 2-3 weeks | 4-5 days | 70% faster |
| **HIPAA Compliant** | ✅ Yes | ✅ Yes | Same |

### Key Benefits

1. ✅ **75% cost savings** ($108 → $27/month)
2. ✅ **Faster migration** (2-3 weeks → 4-5 days)
3. ✅ **Simpler architecture** (fewer components to manage)
4. ✅ **Still HIPAA-compliant** (all safeguards maintained)
5. ✅ **Clear scaling path** (upgrade as you grow)

### Key Trade-offs

1. ⚠️ **Lower availability**: 99.5% vs 99.95% (~4 hours downtime/year)
2. ⚠️ **Manual recovery**: 30-60 minutes vs automatic failover
3. ⚠️ **Single instance**: No auto-scaling, manual restart if overload
4. ⚠️ **Manual SSL renewal**: Let's Encrypt every 90 days (automated via cron)

### Recommendation

**For <10 concurrent users**: ✅ **Budget Plan is ideal**
- Saves $81/month ($972/year)
- Sufficient performance for small user base
- Still HIPAA-compliant
- Easy to upgrade when needed

**When to switch to Original Plan**:
- When you reach 25+ concurrent users
- When downtime becomes unacceptable
- When you have budget for $100+/month

---

## Next Steps

1. **Review this budget plan** and confirm it meets your needs
2. **Choose migration approach**:
   - Budget Plan: $27/month, 4-5 days migration
   - Original Plan: $108/month, 2-3 weeks migration
3. **Start Phase 1**: AWS account setup, BAA
4. **I'll execute Phases 2-5**: Infrastructure, database, deployment

---

**Document Status**: Complete and ready for execution
**Last Updated**: 2025-11-06
**Owner**: Claude Code
**Monthly Cost**: **$27.25** (75% savings vs original)

---

**END OF BUDGET MIGRATION PLAN**
