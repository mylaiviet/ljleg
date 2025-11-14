# ChatGPT Codex - Deployment & Production Prep Prompt

**Date**: 2025-11-05
**Agent**: ChatGPT Codex (Utility Builder & Script Generator)
**Current Status**: Week 1-2 MVP Complete (85%)
**Next Phase**: Week 4 Deployment Preparation

---

## Context

You are ChatGPT Codex, the utility builder and script generator for CredentialMate. Week 1-2 core features are complete:

✅ **Your Completed Work**:
- Seed data scripts (users, licenses, CME activities)
- 50-state CME requirements JSON database
- Test data generation (14 users, 42 licenses, 126 CME activities)
- Master seed runner (`scripts/seed_all.py`)

**Your Mission**: Prepare CredentialMate for production deployment by creating deployment scripts, CI/CD pipelines, monitoring tools, and production utilities.

---

## Priority Tasks

### **Task 1: Production Database Seed Script (2 hours) - HIGH PRIORITY**

**Goal**: Create production-safe seed script for initial deployment

**Problem**: Current seed scripts are for development/testing. Need production version that:
- Doesn't create fake test data
- Creates only essential records (admin user, state requirements)
- Idempotent (safe to run multiple times)
- Logs all actions for audit

#### **Create `scripts/prod_seed.py`**:

```python
"""
Production database initialization script.

Safe to run multiple times (idempotent).
Creates only essential data:
- Admin user (if doesn't exist)
- State CME requirements
- System configuration

NO test data, NO fake users.
"""

import os
import sys
import logging
from datetime import datetime
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(f'prod_seed_{datetime.now().strftime("%Y%m%d_%H%M%S")}.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

def create_admin_user(session):
    """Create admin user if doesn't exist."""
    # Check if admin exists
    # If not, prompt for email/password
    # Create with admin role
    # Log creation
    pass

def load_state_requirements(session):
    """Load 50-state CME requirements."""
    # Load from seed_data/state_requirements/cme_requirements.json
    # Check if already loaded (by state count)
    # If not, insert all 50 states
    # Log each state loaded
    pass

def verify_database_schema(session):
    """Verify all tables exist."""
    # Check critical tables: users, licenses, cme_activities, etc.
    # Log table counts
    # Warn if any tables missing
    pass

def main():
    # Parse args: --database-url, --admin-email, --admin-password
    # Connect to database
    # Run verification
    # Create admin user
    # Load state requirements
    # Log summary
    # Exit with code 0 on success, 1 on failure
    pass

if __name__ == "__main__":
    main()
```

**Features**:
- **Idempotent**: Safe to run multiple times, checks before inserting
- **Logging**: Detailed logs for audit trail
- **Verification**: Checks database schema before seeding
- **Interactive**: Prompts for admin credentials (or accepts via args)
- **Rollback**: Transaction safety, rollback on any error
- **Dry Run**: `--dry-run` flag to preview changes

**Deliverables**:
- [ ] `scripts/prod_seed.py` created (200-300 lines)
- [ ] Comprehensive logging
- [ ] CLI arguments for flexibility
- [ ] README section for production deployment
- [ ] Tested against empty database
- [ ] Tested for idempotency (run twice, same result)

---

### **Task 2: Database Backup & Restore Scripts (2 hours) - HIGH PRIORITY**

**Goal**: Production-grade backup and restore utilities

#### **Create `scripts/backup_db.py`**:

```python
"""
Database backup script.

Features:
- Full PostgreSQL dump using pg_dump
- Compression (gzip)
- Upload to S3 (optional)
- Retention policy (keep last 30 days)
- Email notification on failure
"""

import subprocess
import os
from datetime import datetime
import boto3
import logging

def backup_database(database_url: str, output_dir: str):
    """
    Backup PostgreSQL database.

    Args:
        database_url: PostgreSQL connection string
        output_dir: Directory to save backup file

    Returns:
        Path to backup file
    """
    # Parse database_url for host, port, database, user
    # Generate filename: credentialmate_backup_YYYYMMDD_HHMMSS.sql.gz
    # Run pg_dump with compression
    # Verify backup file created and non-zero size
    # Log backup size and duration
    # Return backup file path
    pass

def upload_to_s3(backup_file: str, bucket_name: str):
    """Upload backup to S3 for off-site storage."""
    # Upload to s3://bucket/backups/YYYY/MM/DD/filename
    # Set lifecycle policy (delete after 30 days)
    # Log S3 URL
    pass

def cleanup_old_backups(backup_dir: str, keep_days: int = 30):
    """Delete backups older than keep_days."""
    # Find files older than keep_days
    # Delete and log each file
    pass

def main():
    # Parse args: --database-url, --output-dir, --s3-bucket
    # Run backup
    # Upload to S3 (if bucket provided)
    # Cleanup old backups
    # Exit with code 0 on success
    pass
```

#### **Create `scripts/restore_db.py`**:

```python
"""
Database restore script.

DANGER: This will DROP and recreate the database.
Use with extreme caution.
"""

def restore_database(backup_file: str, database_url: str, confirm: bool = False):
    """
    Restore PostgreSQL database from backup.

    DANGEROUS: Drops existing database!

    Args:
        backup_file: Path to .sql or .sql.gz backup file
        database_url: Target database connection string
        confirm: Must be True to proceed (safety check)
    """
    # Prompt for confirmation (unless --force flag)
    # Drop database (if exists)
    # Create database
    # Run psql < backup_file
    # Verify table counts
    # Log restoration summary
    pass
```

**Deliverables**:
- [ ] `scripts/backup_db.py` created
- [ ] `scripts/restore_db.py` created
- [ ] S3 integration (optional but recommended)
- [ ] Compression working (gzip)
- [ ] Logging and error handling
- [ ] README section on backup/restore procedures
- [ ] Tested with real database

---

### **Task 3: CI/CD Pipeline Configuration (3 hours) - HIGH PRIORITY**

**Goal**: Automated testing and deployment pipeline

#### **Create `.github/workflows/ci.yml`**:

```yaml
name: CI/CD Pipeline

on:
  push:
    branches: [master, develop]
  pull_request:
    branches: [master]

jobs:
  backend-tests:
    runs-on: ubuntu-latest
    services:
      postgres:
        image: postgres:15
        env:
          POSTGRES_DB: credentialmate_test
          POSTGRES_USER: postgres
          POSTGRES_PASSWORD: postgres
        ports:
          - 5432:5432
    steps:
      - uses: actions/checkout@v3
      - name: Set up Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.11'
      - name: Install dependencies
        run: |
          cd backend
          pip install -r requirements.txt
      - name: Run migrations
        run: |
          cd backend
          alembic upgrade head
        env:
          DATABASE_URL: postgresql://postgres:postgres@localhost:5432/credentialmate_test
      - name: Run tests
        run: |
          cd backend
          pytest --cov=app --cov-report=xml
        env:
          DATABASE_URL: postgresql://postgres:postgres@localhost:5432/credentialmate_test
      - name: Upload coverage
        uses: codecov/codecov-action@v3

  frontend-tests:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - name: Set up Node.js
        uses: actions/setup-node@v3
        with:
          node-version: '18'
      - name: Install dependencies
        run: |
          cd frontend
          npm ci
      - name: Run tests
        run: |
          cd frontend
          npm test -- --run
      - name: Build
        run: |
          cd frontend
          npm run build

  security-scan:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - name: Run Trivy vulnerability scanner
        uses: aquasecurity/trivy-action@master
        with:
          scan-type: 'fs'
          scan-ref: '.'
          format: 'sarif'
          output: 'trivy-results.sarif'
      - name: Upload results to GitHub Security
        uses: github/codeql-action/upload-sarif@v2
        with:
          sarif_file: 'trivy-results.sarif'

  deploy-staging:
    needs: [backend-tests, frontend-tests]
    if: github.ref == 'refs/heads/develop'
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - name: Deploy to staging
        run: |
          # Deploy to staging environment
          echo "Deploy to staging"

  deploy-production:
    needs: [backend-tests, frontend-tests, security-scan]
    if: github.ref == 'refs/heads/master'
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - name: Deploy to production
        run: |
          # Deploy to production environment
          echo "Deploy to production"
```

**Features**:
- Run tests on every push
- PostgreSQL test database
- Code coverage reporting
- Security vulnerability scanning
- Automated staging deployment
- Manual production deployment approval

**Deliverables**:
- [ ] `.github/workflows/ci.yml` created
- [ ] Backend tests run in CI
- [ ] Frontend tests run in CI
- [ ] Security scanning configured
- [ ] Staging deployment automated
- [ ] Production deployment configured (manual trigger)
- [ ] README section on CI/CD

---

### **Task 4: Health Check & Monitoring Scripts (2 hours) - MEDIUM PRIORITY**

**Goal**: Monitor application health in production

#### **Create `scripts/health_check.py`**:

```python
"""
Application health check script.

Checks:
- Database connectivity
- API endpoints responding
- Disk space available
- Memory usage
- Response times

Exit code 0 = healthy, 1 = unhealthy
"""

import requests
import psycopg2
import os
from datetime import datetime
import logging

def check_database(database_url: str) -> bool:
    """Check PostgreSQL connection."""
    try:
        conn = psycopg2.connect(database_url)
        cursor = conn.cursor()
        cursor.execute("SELECT 1")
        result = cursor.fetchone()
        conn.close()
        return result[0] == 1
    except Exception as e:
        logger.error(f"Database check failed: {e}")
        return False

def check_api_endpoints(base_url: str) -> dict:
    """Check critical API endpoints."""
    endpoints = [
        '/health',
        '/api/auth/health',
    ]
    results = {}
    for endpoint in endpoints:
        try:
            response = requests.get(f"{base_url}{endpoint}", timeout=5)
            results[endpoint] = {
                'status': response.status_code,
                'response_time': response.elapsed.total_seconds()
            }
        except Exception as e:
            results[endpoint] = {'status': 'error', 'error': str(e)}
    return results

def check_disk_space() -> dict:
    """Check available disk space."""
    # Check /var, /tmp, database volume
    # Warn if < 20% free
    pass

def check_memory_usage() -> dict:
    """Check system memory usage."""
    # Check RAM usage
    # Warn if > 80%
    pass

def send_alert(message: str):
    """Send alert via email/Slack/PagerDuty."""
    # Integration with alerting service
    pass

def main():
    # Run all health checks
    # Log results
    # Send alert if any check fails
    # Exit with appropriate code
    pass
```

#### **Create `scripts/monitor.sh`**:

```bash
#!/bin/bash
# Continuous monitoring script (run via cron or systemd)

LOG_FILE="/var/log/credentialmate/monitor.log"
ALERT_EMAIL="admin@example.com"

while true; do
    echo "$(date): Running health check..." >> $LOG_FILE

    python3 scripts/health_check.py
    if [ $? -ne 0 ]; then
        echo "$(date): Health check FAILED!" >> $LOG_FILE
        # Send email alert
        echo "CredentialMate health check failed" | mail -s "ALERT: CredentialMate Down" $ALERT_EMAIL
    fi

    # Run every 5 minutes
    sleep 300
done
```

**Deliverables**:
- [ ] `scripts/health_check.py` created (150-200 lines)
- [ ] `scripts/monitor.sh` created
- [ ] Database connectivity check
- [ ] API endpoint checks
- [ ] System resource checks
- [ ] Alerting integration (email or Slack)
- [ ] Cron job example in README

---

### **Task 5: Log Analysis & Audit Scripts (2 hours) - MEDIUM PRIORITY**

**Goal**: Tools for analyzing logs and HIPAA audit trails

#### **Create `scripts/analyze_logs.py`**:

```python
"""
Log analysis and reporting tool.

Analyzes:
- Error rates
- Slow API requests
- Failed authentication attempts
- PHI access patterns (HIPAA audit)
- Database query performance
"""

import re
import json
from collections import defaultdict
from datetime import datetime, timedelta

def parse_log_file(log_file: str) -> list:
    """Parse application log file."""
    # Parse structured logs (JSON format)
    # Extract timestamp, level, message, context
    pass

def analyze_errors(logs: list) -> dict:
    """Analyze error patterns."""
    # Count errors by type
    # Find most common error messages
    # Identify error spikes (time-based)
    pass

def analyze_api_performance(logs: list) -> dict:
    """Analyze API request performance."""
    # Calculate average response time per endpoint
    # Identify slow endpoints (> 1 second)
    # Calculate requests per minute
    pass

def analyze_authentication(logs: list) -> dict:
    """Analyze authentication attempts."""
    # Count successful vs failed logins
    # Identify brute force attempts (same IP, multiple failures)
    # Alert on suspicious patterns
    pass

def analyze_phi_access(logs: list) -> dict:
    """HIPAA audit: Analyze PHI access patterns."""
    # Extract all PHI access events
    # Group by user, action, resource
    # Flag unusual access patterns
    # Generate audit report
    pass

def generate_report(analysis: dict, output_file: str):
    """Generate HTML report."""
    # Create HTML report with charts
    # Include recommendations
    # Save to file
    pass

def main():
    # Parse args: --log-file, --start-date, --end-date, --output
    # Parse logs
    # Run all analyses
    # Generate report
    # Print summary
    pass
```

#### **Create `scripts/hipaa_audit_report.py`**:

```python
"""
HIPAA compliance audit report generator.

Generates reports on:
- PHI access logs (who accessed what, when)
- Failed access attempts
- Security incidents
- User activity summary
- Compliance status
"""

def generate_phi_access_report(db_connection, start_date, end_date):
    """
    Generate PHI access audit log.

    Required by HIPAA: Who accessed what PHI, when, and why.
    """
    # Query audit_logs table
    # Filter by date range
    # Include: user, action, resource, timestamp, IP address
    # Export as CSV and PDF
    pass

def generate_security_incident_report(db_connection, start_date, end_date):
    """Generate security incident report."""
    # Query for failed auth attempts
    # Query for unauthorized access attempts
    # Query for data breaches
    # Export as PDF
    pass

def generate_user_activity_report(db_connection, user_id: str):
    """Generate activity report for specific user."""
    # All actions by user
    # All PHI accessed
    # All changes made
    # Export as PDF
    pass
```

**Deliverables**:
- [ ] `scripts/analyze_logs.py` created (200-300 lines)
- [ ] `scripts/hipaa_audit_report.py` created (150-200 lines)
- [ ] Error analysis working
- [ ] API performance analysis
- [ ] PHI access audit reporting
- [ ] HTML report generation
- [ ] README section on log analysis

---

### **Task 6: Development Environment Setup Script (1 hour) - LOW PRIORITY**

**Goal**: One-command setup for new developers

#### **Create `scripts/dev_setup.sh`**:

```bash
#!/bin/bash
# Development environment setup script

set -e  # Exit on any error

echo "🚀 CredentialMate Development Environment Setup"
echo "==============================================="

# Check prerequisites
echo "📋 Checking prerequisites..."
command -v python3 >/dev/null 2>&1 || { echo "❌ Python 3.11+ required"; exit 1; }
command -v node >/dev/null 2>&1 || { echo "❌ Node.js 18+ required"; exit 1; }
command -v psql >/dev/null 2>&1 || { echo "❌ PostgreSQL 15+ required"; exit 1; }

# Backend setup
echo "🐍 Setting up backend..."
cd backend
python3 -m venv venv
source venv/bin/activate || source venv/Scripts/activate  # Windows compat
pip install -r requirements.txt

# Create .env if doesn't exist
if [ ! -f .env ]; then
    echo "📝 Creating backend/.env..."
    cp .env.example .env
    echo "⚠️  Please edit backend/.env with your PostgreSQL credentials"
fi

# Run migrations
echo "🗄️  Running database migrations..."
alembic upgrade head

# Frontend setup
echo "⚛️  Setting up frontend..."
cd ../frontend
npm install

# Create .env.local if doesn't exist
if [ ! -f .env.local ]; then
    echo "📝 Creating frontend/.env.local..."
    cp .env.example .env.local
fi

# Run tests
echo "🧪 Running tests..."
cd ../backend
pytest
cd ../frontend
npm test -- --run

echo ""
echo "✅ Development environment ready!"
echo ""
echo "To start development servers:"
echo "  Backend:  cd backend && uvicorn app.main:app --reload"
echo "  Frontend: cd frontend && npm run dev"
echo ""
echo "Access application at: http://localhost:3000"
echo "Access API docs at: http://localhost:8000/docs"
```

**Deliverables**:
- [ ] `scripts/dev_setup.sh` created
- [ ] Windows compatibility (`dev_setup.bat`)
- [ ] Prerequisite checks
- [ ] Automated setup steps
- [ ] README section on getting started

---

## Testing Requirements

**For All Scripts**:
- [ ] Tested on Linux (Ubuntu 22.04)
- [ ] Tested on macOS (if possible)
- [ ] Tested on Windows (if applicable)
- [ ] Error handling for all failure cases
- [ ] Logging for audit trail
- [ ] CLI help text (`--help` flag)
- [ ] Exit codes (0 = success, 1 = failure)

---

## Documentation Requirements

**Update These Files**:
1. **README.md** - Add sections for:
   - Production deployment
   - Backup and restore procedures
   - CI/CD pipeline
   - Monitoring and health checks
   - Log analysis
   - Development setup

2. **.orchestration/CHANGES_LOG.md** - Log all changes

3. **.orchestration/ISSUES_LOG.md** - Log any issues encountered

4. **docs/deployment/** - Create deployment guide (new file)

---

## Security Considerations

**Critical**:
- [ ] No hardcoded credentials in scripts
- [ ] Use environment variables for secrets
- [ ] Secure S3 bucket permissions (private only)
- [ ] Database backups encrypted at rest
- [ ] Audit logs tamper-proof
- [ ] Health check endpoints don't expose sensitive info
- [ ] CI/CD secrets stored in GitHub Secrets

---

## Coordination

### **With Claude Code (Backend)**:
- Coordinate on database schema for audit logs
- Confirm API endpoints for health checks
- Test backup/restore with real database

### **With Cursor AI (Frontend)**:
- Ensure frontend build works in CI/CD
- Coordinate on deployment artifacts
- Test frontend health checks

### **With User**:
- Confirm S3 bucket name and AWS credentials
- Confirm email/Slack for alerts
- Get approval for production deployment plan

---

## Success Criteria

**Deployment Prep Complete When**:
- ✅ All 6 tasks completed
- ✅ CI/CD pipeline passing
- ✅ Backup/restore tested successfully
- ✅ Health checks running
- ✅ Log analysis tools working
- ✅ Documentation complete
- ✅ Scripts tested on target OS (Linux)
- ✅ Production seed script ready

---

## Time Estimate

| Task | Estimated Time | Priority |
|------|----------------|----------|
| Task 1: Production Seed Script | 2 hours | HIGH |
| Task 2: Backup & Restore | 2 hours | HIGH |
| Task 3: CI/CD Pipeline | 3 hours | HIGH |
| Task 4: Health Check & Monitoring | 2 hours | MEDIUM |
| Task 5: Log Analysis & Audit | 2 hours | MEDIUM |
| Task 6: Dev Setup Script | 1 hour | LOW |
| **Total** | **12 hours** | **2-3 work days** |

---

## Reference Files

**Read Before Starting**:
- `.ai/agents/codex-config.md` - Your configuration
- `TASKS.md` - Task coordination
- `docs/planning/07-DEPLOYMENT-STRATEGY.md` - Deployment plan
- `docs/planning/03-HIPAA-COMPLIANCE-STRATEGY.md` - Audit requirements

**Existing Scripts to Reference**:
- `scripts/seed_users.py` - Seed script pattern
- `scripts/seed_all.py` - Master runner pattern
- `backend/alembic/` - Migration examples

---

## Questions?

- Check TASKS.md for coordination
- Ask Claude Code for database questions
- Ask user for AWS/deployment questions

---

**Ready to Start? Begin with Task 3 (CI/CD Pipeline) - it provides immediate value for testing automation.**

Good luck! 🚀
