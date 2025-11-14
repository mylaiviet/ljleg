# Knowledge Base

Critical patterns, best practices, and lessons learned from CredentialMate development.

---

## KB-001: EC2 Docker Deployment Pattern

**Category**: DevOps / Docker / AWS EC2
**Added**: 2025-11-11 (Session: 20251111-125643)
**Status**: Active / Production-Ready

### Summary
Complete pattern for deploying prebuilt Docker images to AWS EC2 with RDS database.

### Key Pattern Components

1. **Image Preparation (Local Machine)**
   - Build Docker images locally: `docker build -t image-name:latest .`
   - Export as tar: `docker save image-name:latest -o image-name-latest.tar`
   - Compress if needed for transfer: `gzip image-name-latest.tar`

2. **Transfer to EC2**
   ```bash
   scp -i key.pem image-backend-latest.tar ubuntu@IP:/opt/app/
   scp -i key.pem image-frontend-latest.tar ubuntu@IP:/opt/app/
   ```
   - Always use `-o StrictHostKeyChecking=no` for automation

3. **Load Images on EC2**
   ```bash
   ssh -i key.pem ubuntu@IP "cd /opt/app && sudo docker load -i *.tar"
   ```
   - EC2 user may need docker group permissions: `sudo usermod -aG docker ubuntu`

4. **Configuration from Secrets Manager**
   - Never hardcode credentials in env files
   - Retrieve from AWS Secrets Manager: `aws secretsmanager get-secret-value --secret-id name`
   - Generate .env files locally, copy to EC2
   - Ensure .env files are gitignored

5. **Docker Compose Setup**
   - Use `image:` directive instead of `build:` for prebuilt images
   - Enable `restart: always` for auto-recovery
   - Define custom network for inter-container communication
   - Configure proper port mappings (production vs development ports)

6. **Container Startup & Migration**
   ```bash
   docker-compose -f docker-compose.prod.yml up -d
   docker-compose -f docker-compose.prod.yml exec -T backend alembic upgrade head
   ```
   - `-T` flag skips TTY allocation for non-interactive commands

7. **Security Group Rules**
   - Default terraform only opens ports 22, 80, 443
   - Application ports (3001, 8001) must be added manually or via Terraform
   - Always verify external connectivity after deployment

### Anti-Patterns to Avoid

❌ **DO NOT** build images on EC2 (causes memory exhaustion on small instances)
❌ **DO NOT** copy entire node_modules (use prebuilt Docker images)
❌ **DO NOT** run concurrent builds on small EC2 instances
❌ **DO NOT** commit .env files with credentials to git
❌ **DO NOT** forget to add security group rules for application ports

### Metrics

**Deployment Time**: 45 minutes for full stack (transfer, load, migrate, seed)
**Image Sizes**: Backend ~320-335MB, Frontend ~394-412MB
**Transfer Speed**: ~150MB/min on typical AWS network (5 minutes for 714MB total)

### When to Use This Pattern

✅ Production deployments to AWS EC2
✅ Prebuilt Docker images ready for deployment
✅ Database already provisioned (RDS)
✅ Need quick deployment without on-server building
✅ Small EC2 instances (t3.micro, t3.small) with memory constraints

### Related Issues

- ISSUE-033: Docker permissions on EC2 ubuntu user
- ISSUE-034: Backend healthcheck endpoint missing
- ISSUE-035: Security group rules not in Terraform

---

## KB-002: AWS Secrets Manager Integration for Credentials

**Category**: AWS / Security / Credentials
**Added**: 2025-11-11 (Session: 20251111-125643)
**Status**: Active / Production-Ready

### Summary
Pattern for securely managing database credentials and secrets in production.

### Key Patterns

1. **Store Secrets in Secrets Manager**
   - Database credentials: `projectname/db-password` (JSON with username, password, host, port, dbname)
   - API secrets: `projectname/jwt-secret` (random string, 64+ characters)
   - Never store secrets in git or hardcoded config

2. **Retrieve Secrets for Deployment**
   ```bash
   aws secretsmanager get-secret-value --secret-id credentialmate/db-password \
     --region us-east-1 --query SecretString --output text
   ```
   - Parse JSON output to extract individual values
   - Use in script to generate environment files

3. **Environment File Generation**
   - Generate locally or on deployment machine
   - Use template files for structure, inject secrets at deploy time
   - Keep generated .env files local only (gitignore)
   - Transfer to EC2 via SCP (encrypted SSH)

4. **EC2 Instance Role Permissions**
   - Grant EC2 role access to Secrets Manager: `secretsmanager:GetSecretValue`
   - Allows containers to read secrets at runtime if needed
   - Principle of least privilege: only needed secrets

### Security Best Practices

✅ Use AWS Secrets Manager (not Systems Manager Parameter Store for secrets)
✅ Enable secret rotation if database supports it
✅ Restrict IAM access to specific secret ARNs
✅ Use VPC endpoints to Secrets Manager for private access
✅ Enable CloudTrail logging for secret access audits
✅ Rotate secrets regularly (quarterly minimum)

### Credentials Used in This Session

**Secrets Manager Resources**:
- `credentialmate/db-password`: RDS PostgreSQL credentials (JSON format)
- `credentialmate/jwt-secret`: JWT token signing key (64-char random string)

**Format Example** (credentialmate/db-password):
```json
{
    "username": "credentialmate",
    "password": "0J?e?s=TCV>WI(y0?IvU(W+)A_y*x9E$",
    "host": "[REDACTED-RDS-ENDPOINT]",
    "port": 5432,
    "dbname": "credentialmate"
}
```

---

## KB-003: Security Group Configuration for Web Applications

**Category**: AWS / Networking / Security
**Added**: 2025-11-11 (Session: 20251111-125643)
**Status**: Active / Production-Ready

### Summary
Security group setup patterns for EC2-hosted web applications.

### Minimum Required Rules

```
Inbound:
- Port 22 (SSH): 0.0.0.0/0 (restrict to your IP in production)
- Port 80 (HTTP): 0.0.0.0/0
- Port 443 (HTTPS): 0.0.0.0/0
- Port 3000-3001 (Frontend): 0.0.0.0/0 (if not proxied)
- Port 8000-8001 (Backend API): 0.0.0.0/0 (if not proxied)

Outbound:
- All traffic (0.0.0.0/0, protocol -1)
```

### Production Recommendations

⚠️ **SSH Access**: Restrict to your IP (e.g., 203.0.113.0/32) instead of 0.0.0.0/0
⚠️ **Application Ports**: If using Nginx proxy, only expose 80/443, not 3001/8001
⚠️ **Database**: Use separate security group for RDS, allow only from EC2 SG on port 5432

### Common Mistakes

❌ Forgetting to add security group rules (deployment fails with connection timeouts)
❌ Using 0.0.0.0/0 for SSH in production (security risk)
❌ Opening all ports 0-65535 instead of specific ports
❌ Not updating security groups when changing application ports

### Pattern: Terraform Configuration

Include in `aws_security_group.ec2` resource:

```hcl
ingress {
  from_port   = 3001
  to_port     = 3001
  protocol    = "tcp"
  cidr_blocks = ["0.0.0.0/0"]
  description = "Frontend access"
}

ingress {
  from_port   = 8001
  to_port     = 8001
  protocol    = "tcp"
  cidr_blocks = ["0.0.0.0/0"]
  description = "Backend API access"
}
```

**Always keep Terraform in sync with AWS console changes.**

---

## KB-004: Docker Compose Port Mapping for Production

**Category**: Docker / Docker-Compose / Networking
**Added**: 2025-11-11 (Session: 20251111-125643)
**Status**: Active / Production-Ready

### Summary
Port mapping strategies for development vs production environments.

### Development Configuration

```yaml
backend:
  ports:
    - "8000:8000"  # Container port 8000 → Host port 8000

frontend:
  ports:
    - "3000:3000"  # Container port 3000 → Host port 3000
```

**Why**: Matches CORS configuration in code, easier debugging

### Production Configuration

```yaml
backend:
  ports:
    - "8001:8000"  # Container port 8000 → Host port 8001

frontend:
  ports:
    - "3001:3000"  # Container port 3000 → Host port 3001
```

**Why**:
- Avoids conflicts with other applications
- Container ports stay consistent
- Host ports isolate applications
- Allows running dev and prod simultaneously

### Nginx Reverse Proxy Pattern (Recommended for Production)

Instead of exposing 8001/3001 directly:

```yaml
backend:
  ports:
    - "127.0.0.1:8001:8000"  # Internal only

frontend:
  ports:
    - "127.0.0.1:3001:3000"  # Internal only

# Nginx reverse proxy:
# 80 → http://localhost:3001 (frontend)
# 8000 → http://localhost:8001 (backend API)
```

Benefits:
- Single public port (80/443) exposed
- Cleaner SSL/TLS termination
- Better security (app ports not directly accessible)
- Load balancing capability

---

## KB-005: Production Environment Variables vs Development

**Category**: Configuration / Environment Setup
**Added**: 2025-11-11 (Session: 20251111-125643)
**Status**: Active / Production-Ready

### Backend Environment Differences

| Variable | Development | Production |
|----------|------------|-----------|
| `ENVIRONMENT` | development | production |
| `DEBUG` | true | false |
| `RELOAD` | true | false |
| `DATABASE_URL` | Local/Docker postgres:5434 | RDS endpoint |
| `CORS_ORIGINS` | localhost:3000,3001 | Domain,IP |
| `SECRET_KEY` | Any random string | Secrets Manager generated |

### Frontend Environment Differences

| Variable | Development | Production |
|----------|------------|-----------|
| `NEXT_PUBLIC_API_URL` | http://localhost:8000 | http://13.217.16.65:8001 |
| `NEXT_PUBLIC_USE_MOCK_DATA` | true | false |
| `PORT` | 3000 | 3000 (container port) |

### Critical Gotchas

⚠️ **CORS Origins**: Frontend must be in CORS_ORIGINS list or requests will fail
⚠️ **API URL**: Must match actual backend URL, including port
⚠️ **DEBUG Mode**: Must be false in production (security risk, performance impact)
⚠️ **Secret Key**: Must be strong random string (64+ chars), Secrets Manager preferred

---

## Quick Reference

### Deployment Checklist

- [ ] Docker images built locally
- [ ] Images exported as tar files
- [ ] Credentials retrieved from AWS Secrets Manager
- [ ] Environment files generated (.env, gitignored)
- [ ] Files transferred to EC2 via SCP
- [ ] Docker images loaded on EC2
- [ ] docker-compose.prod.yml ready
- [ ] Security group rules added (ports 3001, 8001)
- [ ] Containers started: `docker-compose up -d`
- [ ] Database migrations run: `alembic upgrade head`
- [ ] Demo data seeded
- [ ] Frontend accessible: http://IP:3001
- [ ] API accessible: http://IP:8001/api/
- [ ] Login tested with valid credentials
- [ ] DNS configured (optional for IP access)
- [ ] SSL/TLS configured (optional for initial access)

---

## Recent Updates

**2025-11-11**: Added KB-001 through KB-005 from production deployment session
**Next Update**: When implementing /healthz endpoint (ISSUE-034)
**Next Update**: When updating Terraform for security groups (ISSUE-035)
