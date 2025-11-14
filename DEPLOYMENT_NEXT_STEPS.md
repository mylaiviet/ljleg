# CredentialMate Production Deployment - Next Steps

## Current Status
- **Session Date:** 2025-11-11
- **EC2 Instance:** i-0c0ab2d5900615cd6 (t3.small)
- **Public IP:** 13.217.16.65
- **Private IP:** 10.1.1.43

## Docker Images (Built & Ready)
- **Backend Image:** credentialmate-backend:latest (320MB tar at `/tmp/credentialmate-backend-latest.tar`)
- **Frontend Image:** credentialmate-frontend:latest (394MB tar at `/tmp/credentialmate-frontend-latest.tar`)
- **Total Size:** 714MB

## Immediate Next Steps (In Order)

### 1. Copy Docker Images to EC2
```bash
scp -i ~/.ssh/credentialmate-prod-key-2025.pem \
  /tmp/credentialmate-backend-latest.tar \
  /tmp/credentialmate-frontend-latest.tar \
  ubuntu@13.217.16.65:/opt/credentialmate/
```

### 2. Load Docker Images on EC2
```bash
ssh -i ~/.ssh/credentialmate-prod-key-2025.pem ubuntu@13.217.16.65 << 'EOF'
cd /opt/credentialmate
docker load -i credentialmate-backend-latest.tar
docker load -i credentialmate-frontend-latest.tar
docker images | grep credentialmate
EOF
```

### 3. Start Services with Docker Compose
```bash
ssh -i ~/.ssh/credentialmate-prod-key-2025.pem ubuntu@13.217.16.65 << 'EOF'
cd /opt/credentialmate
docker-compose -f docker-compose.prod.yml down 2>/dev/null || true
docker-compose -f docker-compose.prod.yml up -d
sleep 10
docker-compose -f docker-compose.prod.yml ps
EOF
```

### 4. Run Database Migrations
```bash
ssh -i ~/.ssh/credentialmate-prod-key-2025.pem ubuntu@13.217.16.65 << 'EOF'
cd /opt/credentialmate
docker-compose -f docker-compose.prod.yml exec -T backend \
  alembic upgrade head
EOF
```

### 5. Seed Test Data
```bash
ssh -i ~/.ssh/credentialmate-prod-key-2025.pem ubuntu@13.217.16.65 << 'EOF'
cd /opt/credentialmate
docker-compose -f docker-compose.prod.yml exec -T backend \
  python scripts/seed_all.py
EOF
```

### 6. Verify Health
```bash
# Backend health check
curl -I http://13.217.16.65:8000/healthz

# Frontend accessibility
curl -I http://13.217.16.65:3000

# Docker container status
ssh -i ~/.ssh/credentialmate-prod-key-2025.pem ubuntu@13.217.16.65 \
  "docker-compose -f /opt/credentialmate/docker-compose.prod.yml ps"
```

## Key Files Location
- **EC2 Backend env:** `/opt/credentialmate/backend.env`
- **EC2 Frontend env:** `/opt/credentialmate/frontend.env`
- **Docker Compose:** `/opt/credentialmate/docker-compose.prod.yml`
- **Nginx Config:** `/etc/nginx/sites-available/credentialmate`

## Infrastructure Details
- **VPC:** vpc-0c51f49e5d49966ba
- **Subnet:** subnet-05f42203b7a60bfc0 (10.1.1.0/24)
- **Security Group:** sg-04cdf2653ea2d9a22 (credentialmate-ec2-sg)
- **Region:** us-east-1

## Important Notes
- ✅ Docker and Docker-Compose are pre-installed via user-data
- ✅ Database credentials fetched from AWS Secrets Manager
- ✅ Environment variables already configured on EC2
- ✅ Nginx basic setup complete, ready for app deployment
- ⚠️ Only load tar files if they successfully copied (check with `ls -lh /opt/credentialmate/*.tar`)

## Known Issues & Resolutions
- **t3.micro insufficient memory:** RESOLVED - upgraded to t3.small (2GB RAM)
- **Frontend build failures on server:** RESOLVED - implemented local build + prebuilt .next approach
- **Docker image sizes:** OPTIMIZED - frontend reduced from 1.4GB to 394MB using prebuilt strategy

## Previous Issues to Avoid
- ❌ DO NOT attempt `docker-compose build` on EC2 - causes memory exhaustion
- ❌ DO NOT copy full node_modules directory - use prebuilt images only
- ❌ DO NOT run concurrent builds - they'll cause system hang

---

**Next Session Objective:** Complete deployment by copying files, starting services, running migrations, and verifying application health.
