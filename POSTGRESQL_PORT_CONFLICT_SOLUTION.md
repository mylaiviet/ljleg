# PostgreSQL Port Conflict - Root Cause & Solution

**Date**: 2025-11-10
**Issue ID**: ISSUE-025
**Severity**: Critical - Recurring Issue
**Status**: Documented - Requires Manual Admin Action

---

## Executive Summary

The recurring "password authentication failed" error you've experienced **every time** starting the dev environment is caused by a Windows PostgreSQL 17 service that auto-starts on boot and conflicts with the Docker PostgreSQL container.

**Time Wasted Per Session**: 15-30+ minutes
**Frequency**: Every dev environment startup
**Impact**: Complete database inaccessibility, blocks all backend functionality

---

## Root Cause Analysis

### What's Happening

1. **Windows PostgreSQL 17 service** (`postgresql-x64-17`) starts automatically when Windows boots
2. This service binds to port **5432** (standard PostgreSQL port)
3. Docker container `credentialmate-postgres` starts successfully
4. **Both services run simultaneously** on port 5432
5. When your backend connects to `localhost:5432`, Windows routes the connection to the **native PostgreSQL 17** instead of the Docker PostgreSQL 15
6. The native PostgreSQL has a different/unknown password
7. Result: `password authentication failed for user 'credentialmate'`

### Evidence

```
Port 5432 Status:
├─ Process 7944: postgres.exe (Native Windows PostgreSQL 17)
└─ Process 6356: com.docker.backend.exe (Docker PostgreSQL 15)
```

**Both are listening on the same port**, creating a routing conflict.

---

## Why This is Recurring

The Windows PostgreSQL service is configured to **auto-start on boot** (Startup Type: Automatic). Every time you restart your computer or start developing:

1. Windows starts `postgresql-x64-17` service
2. It grabs port 5432
3. Docker container starts but port conflict exists
4. Backend fails to connect
5. You waste 15-30 minutes troubleshooting

This explains your quote: *"why does the .env file password continue to be an issue, it was an issue everytime"*

The password was never wrong - you were connecting to the wrong PostgreSQL instance!

---

## PERMANENT SOLUTION (Recommended)

**Action Required**: One-time manual fix (requires Administrator privileges)

### Steps:

1. **Open Windows Services**
   - Press `Win + R`
   - Type `services.msc`
   - Press Enter

2. **Find PostgreSQL Service**
   - Scroll down to `postgresql-x64-17 - PostgreSQL Server 17`

3. **Disable Auto-Start**
   - Right-click → **Properties**
   - **Startup type**: Change to **Manual**
   - Click **Stop** button (if running)
   - Click **OK**

4. **Restart Computer**
   - Ensures the service doesn't restart
   - Clears any port locks

5. **Verify Fix**
   ```bash
   .\scripts\check-port-conflicts.bat
   ```
   Should show: `[OK] No services detected on port 5432`

### After This Fix

- PostgreSQL will ONLY run when you explicitly start it in Services
- Docker container will have exclusive access to port 5432
- No more password authentication failures
- **Saves 15-30+ minutes every dev startup**

---

## ALTERNATIVE SOLUTIONS

### Option A: Use Different Port for Docker (No Admin Required)

**Modify** `docker-compose.yml`:
```yaml
postgres:
  ports:
    - "5433:5432"  # Changed from 5432:5432
```

**Modify** `backend/.env`:
```
DATABASE_URL=postgresql://credentialmate:dev_password_change_in_production@localhost:5433/credentialmate_dev
```

**Pros**: No admin privileges needed
**Cons**: Non-standard port, may confuse other developers

### Option B: Stop Service Manually Each Time (Temporary)

**Requires**: Administrator Command Prompt every time

```bash
sc stop postgresql-x64-17
```

**Pros**: Works immediately
**Cons**: Must do this EVERY startup, doesn't solve recurring issue

---

## Prevention Strategy

### 1. Pre-Flight Check Script

Created: `scripts/check-port-conflicts.bat`

Run this BEFORE starting dev environment:
```bash
.\scripts\check-port-conflicts.bat
```

Detects port conflicts and provides fix instructions.

### 2. Updated Documentation

- **DEV_SERVER_RESTART_GUIDE.md**: Added Issue 0 (PostgreSQL Port Conflict) as top priority
- **Pre-Flight Checks section**: Mandatory port conflict check before startup

### 3. Governance Documentation

- **ISSUE-025**: Full incident report in `.orchestration/ISSUES_LOG.csv`
- **KB-039**: Knowledge base entry for native service port conflict patterns

### 4. Onboarding Update Needed

New developers should:
1. Disable Windows PostgreSQL auto-start during environment setup
2. Run port conflict checker as part of first-time setup
3. Understand why this conflict occurs

---

## Testing the Fix

After implementing the PERMANENT SOLUTION:

1. **Restart Computer** (full reboot)

2. **Run Port Check**
   ```bash
   .\scripts\check-port-conflicts.bat
   ```
   Expected: `[OK] No services detected on port 5432`

3. **Start Docker PostgreSQL**
   ```bash
   docker-compose up -d postgres
   ```

4. **Verify Connection**
   ```bash
   docker exec credentialmate-postgres psql -U credentialmate -d credentialmate_dev -c "SELECT version();"
   ```
   Expected: PostgreSQL version displayed

5. **Run Alembic Migrations**
   ```bash
   cd backend
   .venv\Scripts\python.exe -m alembic upgrade head
   ```
   Expected: Migrations run successfully

6. **Test Backend Login**
   - Start backend server
   - Try to login via frontend
   - Should work without password errors

---

## Summary

**Question**: *"How do we avoid wasting time like this next time?"*

**Answer**:
1. ✅ **Root cause identified**: Windows PostgreSQL 17 service port conflict
2. ✅ **Permanent fix documented**: Disable auto-start (one-time admin action)
3. ✅ **Detection script created**: `check-port-conflicts.bat`
4. ✅ **Documentation updated**: Pre-flight checks added to restart guide
5. ✅ **Governance logged**: ISSUE-025, KB-039 for future reference
6. ⏳ **Action required**: Follow PERMANENT SOLUTION steps above

**Estimated Time Savings**: 15-30 minutes per dev startup × future sessions = Significant productivity gain

---

## Related Documentation

- **Issue Log**: `.orchestration/ISSUES_LOG.csv` → ISSUE-025
- **Knowledge Base**: `.orchestration/KNOWLEDGE_BASE.csv` → KB-039
- **Dev Guide**: `docs/DEV_SERVER_RESTART_GUIDE.md` → Issue 0
- **Detection Script**: `scripts/check-port-conflicts.bat`

---

*This document was created to prevent the recurring database connection failures that have been "an issue everytime" during dev environment startup.*
