# Dev Environment Startup Issues - Session 20251111-075952

> **⭐ PRIMARY STARTUP GUIDE** ⭐
> This is the OFFICIAL guide for starting the local development environment.
> All other startup guides have been archived. See KB-060 in KNOWLEDGE_BASE.csv.
> Archived guides: `.archive/dev-guides-archived-20251111/`
>
> **🔄 UPDATED**: 2025-11-12 - Added Issue 4 for post-HIPAA database configuration

**Date**: 2025-11-11 (Updated: 2025-11-12)
**Session ID**: 20251111-075952 (Updated: 20251112-065800)
**Agent**: Claude (Full-Stack)
**Task**: Start local development environment per [DEV_SERVER_RESTART_GUIDE.md](docs/DEV_SERVER_RESTART_GUIDE.md)
**Status**: ✅ PRIMARY GUIDE (Verified and Battle-Tested)

---

## Summary

While starting the local development environment, encountered and resolved **3 technical issues** related to Windows/Git Bash compatibility and stale process management. All issues resolved successfully, both servers now running.

**Final Status**: ✅ Backend (port 8000) and Frontend (port 3000) running successfully

---

## Issue 1: Windows Command Execution Failures in Git Bash

### Problem
**KB-043** - Windows commands (taskkill /F) fail in Git Bash with error:
```
ERROR: Invalid argument/option - 'F:/'
Type "TASKKILL /?" for usage.
```

### Root Cause
Git Bash interprets Windows command-line flags starting with `/` (like `/F`, `/IM`, `/PID`) as Unix-style file paths. When it sees `/F`, it tries to resolve it as a path starting from the Git installation root.

### Attempted Solutions
1. ❌ Direct `taskkill /F /IM python.exe /T` - Failed with path interpretation error
2. ❌ `cmd.exe /c "taskkill /F /PID ..."` - Executed but didn't produce clear output
3. ✅ **PowerShell with explicit command syntax** - SUCCESS

### Working Solution
```bash
powershell.exe -Command "Stop-Process -Id 6356 -Force -ErrorAction SilentlyContinue"
```

**Why this works:**
- PowerShell uses `-` for flags instead of `/`
- `-Command` flag passes entire command as string
- `-ErrorAction SilentlyContinue` suppresses errors if PID doesn't exist
- `-Force` ensures immediate termination without confirmation

### Prevention
Update [DEV_SERVER_RESTART_GUIDE.md](docs/DEV_SERVER_RESTART_GUIDE.md) to recommend PowerShell for Windows process management in Git Bash contexts.

### Knowledge Base Entry
**KB-043**: Windows commands (taskkill /F) fail in Git Bash - Use PowerShell instead

---

## Issue 2: Port 3000 Blocked by Stale Node.js Processes

### Problem
**KB-044** - Frontend startup failed with:
```
Error: listen EADDRINUSE: address already in use :::3000
```

### Investigation
```bash
$ netstat -ano | grep ":3000"
TCP    0.0.0.0:3000           0.0.0.0:0              LISTENING       6356
TCP    [::]:3000              [::]:0                 LISTENING       6356
TCP    [::1]:3000             [::]:0                 LISTENING       25344
```

**Root Cause**: Two stale Node.js processes (PIDs 6356, 25344) from previous dev session were still holding port 3000. The automated restart script's `taskkill /F /IM node.exe` command likely failed silently in Git Bash context (Issue 1).

### Timeline
1. First frontend start attempt: **Failed** - EADDRINUSE error
2. Attempted taskkill via cmd.exe: No visible effect
3. Verified port still in use: PIDs 6356 and 25344 still present
4. Used PowerShell Stop-Process: **SUCCESS**
5. Verified port free: No output from netstat (port released)
6. Second frontend start attempt: **SUCCESS** - Ready in 2.1s

### Working Solution
```bash
# Step 1: Identify processes
netstat -ano | grep ":3000"

# Step 2: Kill with PowerShell
powershell.exe -Command "Stop-Process -Id 6356 -Force -ErrorAction SilentlyContinue; Stop-Process -Id 25344 -Force -ErrorAction SilentlyContinue; Start-Sleep -Seconds 2"

# Step 3: Verify port is free
netstat -ano | grep ":3000" || echo "Port 3000 is now free"
```

### Prevention
1. Always verify ports are free before starting servers
2. Use PowerShell for reliable process termination on Windows
3. Wait 2-3 seconds after killing processes for port release
4. Consider adding port check to restart script pre-flight

### Knowledge Base Entry
**KB-044**: Port 3000 blocked by stale Node.js processes - Use PowerShell Stop-Process after identifying PIDs with netstat

---

## Issue 3: Automated Restart Script Visibility Limitation

### Problem
**KB-045** - The automated `restart-dev-servers.bat` script opens new cmd.exe windows, making it difficult to:
- Monitor startup progress programmatically
- Capture logs for debugging
- Verify successful startup in automated contexts

### Script Behavior
```batch
start "Backend Server - Port 8000" cmd /k ".venv\Scripts\activate && python -m uvicorn..."
start "Frontend Server - Port 3000" cmd /k "npm run dev"
```

**Result**: Two new command prompt windows open, but output isn't available to the calling shell.

### Why This Matters
1. Cannot verify "Ready" status programmatically
2. Cannot capture startup errors for debugging
3. Difficult to integrate with CI/CD or remote sessions
4. Background shells (bash processes) remain disconnected from server output

### Solution for Programmatic Control
Run manual steps with background bash shells:

```bash
# Backend in background
cd backend && .venv/Scripts/python.exe -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
# (run_in_background: true, bash_id: d44811)

# Frontend in background
cd frontend && npm run dev
# (run_in_background: true, bash_id: e17a48)

# Monitor output
BashOutput --bash-id d44811  # Backend logs
BashOutput --bash-id e17a48  # Frontend logs
```

### Benefits of Manual Approach
- ✅ Full visibility into startup logs
- ✅ Can verify "Ready" messages programmatically
- ✅ Capture and analyze errors in real-time
- ✅ Keep servers running in background shells
- ✅ Monitor output at any time with BashOutput

### Recommendation
- **Interactive local dev**: Use `restart-dev-servers.bat` (convenient, visual)
- **Programmatic/Remote/CI-CD**: Use manual background shell approach (observable, controllable)

### Knowledge Base Entry
**KB-045**: Automated restart script opens new windows - For programmatic control, use manual steps with background shells

---

## Timeline: Complete Startup Process

| Time | Action | Result |
|------|--------|--------|
| 07:59:52 | Session started (20251111-075952) | ✅ Tracked |
| 08:03:36 | Check PostgreSQL port conflicts | ✅ No conflicts |
| 08:03:45 | Attempt taskkill commands | ❌ Failed (Issue 1) |
| 08:03:52 | Start backend server | ✅ Running on port 8000 |
| 08:04:10 | First frontend start attempt | ❌ EADDRINUSE (Issue 2) |
| 08:04:25 | Attempt cmd.exe taskkill | ❌ No effect |
| 08:06:54 | Use PowerShell Stop-Process | ✅ Processes killed |
| 08:07:15 | Verify port 3000 free | ✅ Port released |
| 08:07:20 | Second frontend start attempt | ✅ Ready in 2.1s |
| 08:07:35 | Health check both services | ✅ All responding |
| 08:22:03 | Session ended | ✅ Complete |

**Total Time**: ~22 minutes (including troubleshooting)
**Pure Startup Time**: ~5 minutes (if no stale processes)

---

## Final Environment Status

### Services Running
```
Backend:  http://localhost:8000 (PID 68976, bash_id: d44811)
Frontend: http://localhost:3000 (PID 48340, bash_id: e17a48)
```

### Health Verification
```bash
# Backend API docs - ✅ Responding
$ curl -s http://localhost:8000/api/docs | head -5
<!DOCTYPE html>
<html>
<head>
<link type="text/css" rel="stylesheet" href="https://cdn.jsdelivr.net/npm/swagger-ui-dist@5.9.0/swagger-ui.css">
<link rel="shortcut icon" href="https://fastapi.tiangolo.com/img/favicon.png">

# Frontend - ✅ Responding
$ curl -s http://localhost:3000 | head -3
<!DOCTYPE html><html lang="en"><head><meta charSet="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<link rel="stylesheet" href="/_next/static/css/app/layout.css?v=1762870088472"
```

### Port Status
```bash
$ netstat -ano | grep -E ":(8000|3000)" | grep "LISTENING"
TCP    0.0.0.0:3000           0.0.0.0:0              LISTENING       48340
TCP    0.0.0.0:8000           0.0.0.0:0              LISTENING       68976
TCP    [::]:3000              [::]:0                 LISTENING       48340
```

---

## Knowledge Base Additions

All issues documented in `.orchestration/KNOWLEDGE_BASE.csv`:

1. **KB-043**: Windows command execution in Git Bash
2. **KB-044**: Port 3000 stale process cleanup
3. **KB-045**: Automated script visibility limitations

---

## Recommendations

### For DEV_SERVER_RESTART_GUIDE.md Updates

1. **Add Windows/Git Bash Section**:
   ```markdown
   ### Windows with Git Bash

   If using Git Bash on Windows, standard Windows commands may fail.
   For reliable process management, use PowerShell:

   ```bash
   # Kill processes
   powershell.exe -Command "Get-Process python,node -ErrorAction SilentlyContinue | Stop-Process -Force"

   # Check ports
   powershell.exe -Command "Get-NetTCPConnection -LocalPort 3000,8000 -ErrorAction SilentlyContinue"
   ```
   ```

2. **Enhanced Port Conflict Section**:
   - Add explicit port verification before startup
   - Provide PowerShell commands for port cleanup
   - Show how to identify PIDs with netstat

3. **Troubleshooting: Stale Processes**:
   - Add section for "Frontend fails with EADDRINUSE"
   - Include netstat + PowerShell cleanup workflow
   - Link to KB-043 and KB-044

### For Future Dev Environment Improvements

1. **Pre-flight Port Check Script**:
   ```bash
   # scripts/check-dev-ports.ps1
   $ports = @(3000, 8000)
   foreach ($port in $ports) {
       $process = Get-NetTCPConnection -LocalPort $port -ErrorAction SilentlyContinue
       if ($process) {
           Write-Warning "Port $port in use by PID $($process.OwningProcess)"
           # Optionally: Stop-Process -Id $process.OwningProcess -Force
       }
   }
   ```

2. **Platform-Aware Restart Script**:
   - Detect if running in Git Bash vs cmd.exe vs PowerShell
   - Use appropriate commands for each context
   - Provide better error messages

3. **Health Check Endpoint**:
   - Add `/healthz` or `/health` endpoint to backend
   - Script can poll until services are ready
   - Return structured status (DB connected, services initialized)

---

## Issue 4: Post-HIPAA Database Container and Port Configuration

### Problem
**KB-064** - After HIPAA clean slate deployment (Session 20251111-195014), backend fails to start with database connection errors:
```
psycopg2.OperationalError: connection to server at "localhost", port 5434 failed
```

### Root Cause
The HIPAA security implementation (Session 20251111-195014) required a "clean slate schema deployment - nuke all DBs and rebuild with 23-table enhancement". This created a **new** PostgreSQL container:

- **Old**: `credentialmate-postgres` on port 5434 (from docker-compose.yml)
- **New**: `credentialmate-postgres-temp` on port 5435 (HIPAA deployment)

The `.env` file still pointed to port 5434, but the new container was on port 5435.

### Investigation Steps
1. ✅ Check Docker containers: `docker ps -a`
   - Found `credentialmate-postgres-temp` (port 5435:5432)
   - Container was stopped after clean slate deployment
2. ✅ Verify port mapping: `docker port credentialmate-postgres-temp`
   - Confirmed: `5432/tcp -> 0.0.0.0:5435`
3. ✅ Test direct connection: `psycopg2.connect('postgresql://credentialmate:dev_password_123@127.0.0.1:5435/credentialmate_dev')`
   - SUCCESS after starting container
4. ❌ Backend still failing: Uvicorn started BEFORE database was available
   - Reload doesn't retry failed DB connections

### Working Solution

**Step 1: Start the HIPAA database container**
```bash
docker start credentialmate-postgres-temp
```

**Step 2: Verify PostgreSQL is ready**
```bash
docker exec credentialmate-postgres-temp pg_isready -U credentialmate
# Output: /var/run/postgresql:5432 - accepting connections
```

**Step 3: Update backend/.env to correct port**
```bash
# backend/.env - Line 12
DATABASE_URL=postgresql://credentialmate:dev_password_123@localhost:5435/credentialmate_dev
```

**Step 4: Restart backend (kill existing shell first)**
```bash
# Backend auto-reload doesn't retry DB connections on startup
cd backend && .venv/Scripts/python.exe -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

**Step 5: Fix missing import (if needed)**
```python
# backend/app/routers/admin.py - Line 17
from fastapi.responses import HTMLResponse
```

### Why This Happened
1. HIPAA clean slate deployment created new container with different port
2. Old docker-compose containers were stopped/removed
3. `.env` configuration wasn't updated to match new container
4. Container was stopped after deployment and didn't auto-start

### Prevention

**Quick Start Checklist (Post-HIPAA):**
```bash
# 1. Ensure HIPAA database container is running
docker start credentialmate-postgres-temp
docker exec credentialmate-postgres-temp pg_isready -U credentialmate

# 2. Verify .env points to correct port
# backend/.env should have: DATABASE_URL=postgresql://credentialmate:dev_password_123@localhost:5435/credentialmate_dev

# 3. Clear any stale processes (if needed)
powershell.exe -Command "Get-Process python,node -ErrorAction SilentlyContinue | Stop-Process -Force"

# 4. Start backend
cd backend && .venv/Scripts/python.exe -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# 5. Start frontend (in new terminal/background)
cd frontend && npm run dev
```

### Container Management Notes

**CredentialMate containers:**
- `credentialmate-postgres-temp` (port 5435) - **CURRENT** HIPAA database with 17 tables - DO NOT DELETE
  - Has HIPAA tables: `audit_logs`, `change_events`, `keystroke_logs`, `token_blacklist`
  - Has new features: CME compliance, password reset, notifications, state requirements
- ~~`credentialmate-postgres` (no exposed port)~~ - **DELETED** (old 5-table schema, pre-HIPAA)
- Backend/Frontend containers from docker-compose - Can run alongside local dev servers

**Other application containers:**
- `karematch-db` (port 5433) - **SEPARATE APPLICATION** - Safe to keep running
- Multiple Docker apps can run simultaneously on different ports

**Schema Verification (if needed):**
```bash
# Check which container has HIPAA schema (should see 17 tables)
docker exec credentialmate-postgres-temp psql -U credentialmate -d credentialmate_dev -c '\dt'
```

### Knowledge Base Entry
**KB-064**: Post-HIPAA database container (credentialmate-postgres-temp) runs on port 5435, not 5434. Update backend/.env and ensure container is started before backend server.

---

## Related Documentation

- [DEV_SERVER_RESTART_GUIDE.md](docs/DEV_SERVER_RESTART_GUIDE.md) - Primary restart guide
- [SESSION_START_CHECKLIST.md](.orchestration/SESSION_START_CHECKLIST.md) - Session start protocol
- [KNOWLEDGE_BASE.csv](.orchestration/KNOWLEDGE_BASE.csv) - KB-043, KB-044, KB-045, KB-064
- [SESSIONS.csv](.orchestration/SESSIONS.csv) - Session 20251111-075952, 20251112-065800
- Session 20251111-195014 - HIPAA clean slate schema deployment

---

**Document Created**: 2025-11-11
**Last Updated**: 2025-11-12
**Sessions**: 20251111-075952, 20251112-065800
**Status**: Complete
**Knowledge Entries**: 4 (KB-043, KB-044, KB-045, KB-064)
