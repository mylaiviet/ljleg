# Issues Log

## Active Issues

### ISSUE-034: Backend Healthcheck Endpoint Not Implemented
**Date Discovered**: 2025-11-11 (Session: 20251111-125643)
**Status**: OPEN (Non-Critical)
**Severity**: LOW
**Component**: Backend (FastAPI)

**Description**:
The docker-compose healthcheck for the backend tries to curl `http://localhost:8000/healthz`, which returns HTTP 404. This causes the container to show as "unhealthy" in `docker ps` output even though the API is fully functional.

**Impact**:
- Container shows "unhealthy" status even though API works
- May cause orchestration tools (Kubernetes, ECS) to treat container as failed
- Monitoring systems may trigger false alerts

**Root Cause**:
The /healthz endpoint is not implemented in the FastAPI application. The healthcheck probe expects this endpoint but it doesn't exist.

**Solution Options**:
1. **Option A (Recommended)**: Implement /healthz endpoint in backend
   - Should return JSON: `{"status": "ok", "timestamp": "2025-11-11T..."}`
   - Should check database connectivity
   - Estimated effort: 30 minutes

2. **Option B (Quick Fix)**: Remove healthcheck from docker-compose.prod.yml
   - Healthcheck will be disabled
   - Not recommended for production

3. **Option C (Workaround)**: Change healthcheck to check /api/auth/login endpoint
   - Less ideal as login endpoint requires auth

**Recommended Action**: Implement Option A (/healthz endpoint)

**Follow-up Task**: Create backend issue to implement /healthz endpoint before production release to monitoring teams.

---

### ISSUE-035: Security Group Rule Modifications Not in Terraform
**Date Discovered**: 2025-11-11 (Session: 20251111-125643)
**Status**: OPEN (Medium Priority)
**Severity**: MEDIUM
**Component**: Infrastructure / AWS

**Description**:
Security group rules for ports 3001 and 8001 were added manually via AWS CLI during deployment. These changes are NOT reflected in the Terraform code (`infrastructure/terraform/main.tf`).

**Impact**:
- If infrastructure is destroyed and recreated with Terraform, ports 3001/8001 will not be accessible
- Drift between code and infrastructure
- Makes infrastructure non-reproducible
- Future deployments may fail without these rules

**Root Cause**:
Terraform originally only configured ports 22, 80, 443. Ports 3001/8001 were added via AWS CLI as a hotfix without updating Terraform.

**Solution**:
Update `infrastructure/terraform/main.tf` to include inbound rules for ports 3001 and 8001 in the EC2 security group resource.

**Implementation Steps**:
1. Open `infrastructure/terraform/main.tf`
2. Find the `aws_security_group.ec2` resource
3. Add ingress blocks for TCP ports 3001 and 8001
4. Run `terraform plan` to verify
5. Consider running `terraform import` or manual state adjustment

**Recommended Action**: Update Terraform code to match current infrastructure before any other infrastructure changes.

**Follow-up Task**: Create infrastructure issue to sync Terraform with manual AWS changes.

---

## Resolved Issues

### ISSUE-033: Backend Container Ubuntu User Missing Docker Permissions
**Date Discovered**: 2025-11-11 (Session: 20251111-125643)
**Status**: RESOLVED ✅
**Severity**: HIGH (at time of discovery)
**Component**: EC2 / Docker

**Description**:
When trying to load Docker images on EC2, the ubuntu user received "permission denied while trying to connect to the docker API at unix:///var/run/docker.sock" error.

**Root Cause**:
The ubuntu user was not part of the docker group and lacked permissions to interact with the Docker daemon.

**Solution Applied**:
```bash
sudo usermod -aG docker ubuntu
```

**Result**:
Docker commands now work without requiring sudo for individual commands (though docker-compose still requires sudo in this case due to system configuration).

**Status**: RESOLVED - Successfully loaded Docker images and started containers.

---

## Archive (Past Deployments)

### Historical Issues from Earlier Sessions
- See ISSUE-029, ISSUE-030, ISSUE-031, ISSUE-032 in session logs for earlier issues
- Document upload feature issues resolved in previous sessions
- Development environment restart issues resolved

---

## Issue Tracking Notes

**For Next Sessions**:
1. Implement /healthz endpoint to resolve ISSUE-034
2. Update Terraform to reflect security group changes (ISSUE-035)
3. Test infrastructure recreation with updated Terraform
4. Consider implementing automated healthcheck monitoring

**Issue Severity Guide**:
- CRITICAL: Blocks production use or data loss risk
- HIGH: Feature broken or security risk
- MEDIUM: Infrastructure drift or partial functionality
- LOW: Cosmetic or non-critical warnings

**Status Types**:
- OPEN: Active, needs resolution
- IN PROGRESS: Being worked on
- RESOLVED: Fixed and verified
- WONT FIX: Accepted technical debt or design decision
