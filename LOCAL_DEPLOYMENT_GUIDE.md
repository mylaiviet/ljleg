# Local Development Deployment Guide

**Date**: 2025-11-12
**Status**: Ready to deploy
**Environment**: Local dev (credentialmate-dev database)

---

## 🚀 What You Can Deploy Right Now

### Infrastructure Ready ✅
- **PostgreSQL 15.8**: Running in Docker (credentialmate-postgres)
- **Database**: credentialmate_dev initialized and ready
- **Python 3.10**: Installed with all dependencies
  - FastAPI 0.104.1
  - SQLAlchemy 2.0.23
  - Uvicorn 0.24.0
- **Docker Compose**: Set up with hot reload (watch mode)
- **Monitoring Stack**: Prometheus, Grafana, Loki running

### Services Ready to Deploy ✅
1. **Email Service** (email_service.py) - Ready
2. **Notification Queue System** (queue_processor.py) - Ready
3. **APScheduler Integration** (notification_scheduler.py) - Ready
4. **SNS Webhooks** (webhooks.py) - Ready
5. **Admin APIs** (notifications.py) - Ready
6. **All 17 API Contracts** - Ready

---

## 📋 Option 1: Quick Start (5 minutes)

### Deploy Backend with Docker Compose

```bash
cd /c/credentialmate

# Start all services (PostgreSQL + Backend + Monitoring)
docker-compose up -d

# Verify all services are running
docker-compose ps

# Watch logs
docker-compose logs -f backend
```

**Expected Output**:
```
✓ credentialmate-postgres: Running (healthy)
✓ credentialmate-backend: Running (listening on :8000)
✓ karematch-prometheus: Running (on :9090)
✓ karematch-grafana: Running (on :3001)
✓ karematch-loki: Running (on :3100)
```

**Access Points**:
- API: http://localhost:8000
- API Docs: http://localhost:8000/docs
- Prometheus: http://localhost:9090
- Grafana: http://localhost:3001
- Loki: http://localhost:3100

---

## 📋 Option 2: Run Backend Locally (Better for Development)

### Run FastAPI directly with hot reload

```bash
cd /c/credentialmate/backend

# Set environment variables
export DATABASE_URL="postgresql://credentialmate:dev_password_123@localhost:5434/credentialmate_dev"
export ENVIRONMENT="development"
export DEBUG="true"

# Install dependencies if needed
pip install -r requirements.txt

# Run with auto-reload
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

**Advantages**:
- ✅ Hot reload on code changes (no Docker rebuild needed)
- ✅ Better debugging with IDE
- ✅ Faster development cycle
- ✅ Database still in Docker (reliable)

**Access**:
- API: http://localhost:8000
- Docs: http://localhost:8000/docs
- Swagger: http://localhost:8000/redoc

---

## 🔧 What to Deploy Now

### Step 1: Start PostgreSQL (Keep Running)

```bash
docker-compose up -d postgres

# Verify it's healthy
docker-compose ps postgres
# Should show: Up ... (healthy)
```

### Step 2: Run Database Migrations

```bash
cd /c/credentialmate/backend

export DATABASE_URL="postgresql://credentialmate:dev_password_123@localhost:5434/credentialmate_dev"

# Apply all migrations
alembic upgrade head

# Verify tables created
docker exec credentialmate-postgres psql -U credentialmate -d credentialmate_dev -c "\dt"
```

### Step 3: Start Backend API

**Option A: Docker** (Simplest)
```bash
docker-compose up -d backend
docker-compose logs -f backend
```

**Option B: Local Python** (Best for development)
```bash
cd /c/credentialmate/backend

# Set environment
export DATABASE_URL="postgresql://credentialmate:dev_password_123@localhost:5434/credentialmate_dev"

# Run with reload
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### Step 4: Verify Deployment

```bash
# Test API health
curl http://localhost:8000/api/healthz

# View API documentation
# Open in browser: http://localhost:8000/docs

# Check notification queue endpoint
curl http://localhost:8000/api/notifications/queue
# Expected: 200 OK or 401 Unauthorized (need JWT token)

# Check system info
curl http://localhost:8000/api/system/version
```

---

## 📊 What's Running After Deployment

### Available Endpoints

**Notification System** (JUST DEPLOYED):
- `GET /api/notifications/queue` - List notifications
- `GET /api/notifications/history` - Notification history
- `POST /api/notifications/retry/{id}` - Retry failed notification
- `GET /api/notifications/stats` - Queue statistics

**Webhooks**:
- `POST /api/webhooks/sns/bounce` - SNS bounce handler
- `POST /api/webhooks/sns/complaint` - SNS complaint handler

**System**:
- `GET /api/healthz` - Health check
- `GET /api/system/version` - Version info
- `GET /api/admin/health` - Admin health (requires JWT)

**Monitoring**:
- `GET /metrics` - Prometheus metrics
- Prometheus UI: http://localhost:9090
- Grafana: http://localhost:3001
- Loki: http://localhost:3100

---

## 🗄️ Database State

### Tables Available After Migration

```sql
-- Run this to see all tables:
docker exec credentialmate-postgres psql -U credentialmate -d credentialmate_dev -c "\dt"
```

**Tables**:
1. alembic_version
2. users
3. licenses
4. cme_activities
5. documents
6. audit_logs
7. notification_queue (NEW - for notifications)
8. notification_settings
9. state_cme_base_requirements
10. delegations
11. keystroke_logs
12. token_blacklist
13. password_reset_tokens
14. state_board_contacts
15. exemptions_equivalents
16. special_population_requirements
17. content_specific_cme
18. change_events

---

## 🧪 Test the Deployment

### Test 1: API Health Check

```bash
# Should return 200 OK
curl -v http://localhost:8000/api/healthz
```

### Test 2: Check Notification Queue

```bash
# Create a test JWT token first
curl -X POST http://localhost:8000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "test@example.com",
    "password": "test_password"
  }'

# Then check queue with token
curl -H "Authorization: Bearer YOUR_TOKEN" \
  http://localhost:8000/api/notifications/queue
```

### Test 3: Prometheus Metrics

```bash
# Check if metrics are being collected
curl http://localhost:8000/metrics | grep notifications_

# Expected output (notification metrics):
# notifications_queue_depth{status="PENDING"} 0
# notifications_sent_total{type="EMAIL"} 0
# notifications_failed_total{type="EMAIL",reason="..."} 0
# notifications_processing_duration_seconds_bucket{...}
```

### Test 4: View API Documentation

```
Open in browser:
http://localhost:8000/docs

You should see:
- All endpoints listed
- Try it out buttons for each endpoint
- Request/response schemas
- Authentication examples
```

---

## 🔄 During Data Seeding

### While Waiting for Data Seed

**The API is ready to use** even without seeded data:

1. **Create test users manually**:
   ```bash
   curl -X POST http://localhost:8000/api/auth/register \
     -H "Content-Type: application/json" \
     -d '{
       "email": "admin@local.test",
       "password": "TestPassword123!",
       "first_name": "Admin",
       "last_name": "User"
     }'
   ```

2. **Test email service** (already implemented):
   ```bash
   curl -X POST http://localhost:8000/api/notifications/test-email \
     -H "Authorization: Bearer YOUR_TOKEN" \
     -H "Content-Type: application/json" \
     -d '{
       "recipient": "test@example.com",
       "template": "PASSWORD_RESET",
       "variables": {"reset_url": "http://localhost:3000/reset"}
     }'
   ```

3. **Monitor notification queue**:
   ```bash
   # Check queue status
   curl -H "Authorization: Bearer YOUR_TOKEN" \
     http://localhost:8000/api/notifications/queue

   # Should show PENDING emails being processed
   ```

4. **Watch APScheduler processing**:
   ```bash
   # Tail logs to see batch processing
   docker-compose logs -f backend | grep -i "scheduler\|notification"
   ```

---

## 🛑 Stop Deployment

### To Stop All Services

```bash
# Stop all services
docker-compose down

# Keep volumes (keep database data)
docker-compose down -v  # Warning: deletes all data

# Just stop without removing
docker-compose stop
```

### To Restart Backend Only

```bash
docker-compose restart backend

# Or if running locally:
# Kill the uvicorn process (Ctrl+C) and restart
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

---

## 🐛 Troubleshooting

### Issue: "Connection refused" when connecting to PostgreSQL

**Solution**:
```bash
# Verify PostgreSQL is running
docker-compose ps postgres

# Check if port 5434 is open
netstat -an | grep 5434

# Restart PostgreSQL
docker-compose restart postgres
```

### Issue: "ModuleNotFoundError" when running backend

**Solution**:
```bash
# Install requirements
cd /c/credentialmate/backend
pip install -r requirements.txt

# Verify imports work
python -c "from app.main import app"
```

### Issue: Database migrations not applied

**Solution**:
```bash
# Check current version
alembic current

# Apply all pending migrations
alembic upgrade head

# Verify tables exist
docker exec credentialmate-postgres psql -U credentialmate -d credentialmate_dev -c "\dt"
```

### Issue: Port 8000 already in use

**Solution**:
```bash
# Find process using port 8000
netstat -ano | findstr :8000

# Kill the process (Windows)
taskkill /PID <PID> /F

# Or use different port
uvicorn app.main:app --host 0.0.0.0 --port 8001 --reload
```

---

## 📈 Monitoring

### View Logs

```bash
# All services
docker-compose logs -f

# Just backend
docker-compose logs -f backend

# Just database
docker-compose logs -f postgres

# With timestamps
docker-compose logs -f --timestamps
```

### Access Monitoring Dashboards

- **Prometheus**: http://localhost:9090
  - Query metrics: `notifications_queue_depth`
  - Query: `notifications_sent_total`

- **Grafana**: http://localhost:3001
  - Default: admin/admin
  - Create dashboards for notification metrics

- **Loki**: http://localhost:3100
  - View logs via Grafana

### Check Metrics

```bash
# Get all metrics
curl http://localhost:8000/metrics | grep notifications_

# Or specific metric
curl http://localhost:9090/api/v1/query?query=notifications_queue_depth
```

---

## ✅ Checklist: Local Deployment Complete

- [ ] PostgreSQL running (`docker-compose ps postgres` shows healthy)
- [ ] Database migrated (`alembic upgrade head` successful)
- [ ] Backend running (API responds to health check)
- [ ] API docs accessible (http://localhost:8000/docs)
- [ ] Notification endpoints available
- [ ] APScheduler initialized and running
- [ ] Prometheus collecting metrics
- [ ] Grafana accessible
- [ ] Logs viewable (`docker-compose logs -f`)

---

## 🎯 Next Steps

### Once Deployment is Verified

1. **Wait for data seeding** (parallel process)
   - Monitor: `docker-compose logs -f backend`
   - Watch for seed script output

2. **Test with seeded data**:
   - Login with seeded users
   - Send test notifications
   - Verify email templates render
   - Check APScheduler processing

3. **Run integration tests**:
   ```bash
   export DATABASE_URL="postgresql://credentialmate:dev_password_123@localhost:5434/credentialmate_dev"
   python -m pytest backend/tests/ -v -k "notification"
   ```

4. **When satisfied, prepare for production**:
   - Follow [PRODUCTION_DEPLOYMENT_PROCEDURE.md](PRODUCTION_DEPLOYMENT_PROCEDURE.md)
   - Get stakeholder approvals
   - Schedule production window

---

## 📞 Command Reference

### Quick Commands

```bash
# Start everything
docker-compose up -d

# Check status
docker-compose ps

# View logs
docker-compose logs -f backend

# Stop everything
docker-compose down

# Restart backend
docker-compose restart backend

# Run local (from backend dir)
uvicorn app.main:app --reload

# View API docs
# Browser: http://localhost:8000/docs

# Health check
curl http://localhost:8000/api/healthz

# Metrics
curl http://localhost:8000/metrics | grep notifications_
```

---

**Deployment Ready**: ✅ All systems go for local deployment

For questions, refer to [DEPLOYMENT_DOCUMENTATION_INDEX.md](DEPLOYMENT_DOCUMENTATION_INDEX.md)
