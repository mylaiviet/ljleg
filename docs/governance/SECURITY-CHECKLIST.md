# Security Checklist

**Purpose**: Track HIPAA compliance and security measures by module
**Last Updated**: 2025-11-04
**Review Frequency**: Before each production deployment

---

## Infrastructure Security

### AWS Configuration

**Status**: ⏸️ Not Started (Phase 1B+ infrastructure work)

- [ ] **EC2 Instance**:
  - [ ] Security groups configured (least privilege)
  - [ ] SSH key-based authentication only
  - [ ] Automatic security updates enabled
  - [ ] CloudWatch monitoring configured
  - [ ] IMDSv2 enabled

- [ ] **RDS PostgreSQL**:
  - [ ] Encryption at rest enabled (AES-256)
  - [ ] Automated backups enabled (35-day retention)
  - [ ] Multi-AZ deployment (production)
  - [ ] Security groups configured (app server only)
  - [ ] SSL/TLS required for connections
  - [ ] Audit logging enabled

- [ ] **S3 Buckets**:
  - [ ] Server-side encryption enabled (AES-256)
  - [ ] Bucket policies configured (least privilege)
  - [ ] Versioning enabled
  - [ ] Access logging enabled
  - [ ] Block public access enabled
  - [ ] Lifecycle policies configured

- [ ] **AWS Bedrock**:
  - [ ] BAA signed with AWS
  - [ ] No data retention configured
  - [ ] Audit logging enabled
  - [ ] Access via IAM roles only

- [ ] **Networking**:
  - [ ] VPC configured
  - [ ] Private subnets for database
  - [ ] Public subnets for app servers
  - [ ] NAT gateway configured
  - [ ] Network ACLs configured
  - [ ] TLS 1.2+ enforced

- [ ] **IAM**:
  - [ ] Least privilege access
  - [ ] No root account usage
  - [ ] MFA enabled for critical accounts
  - [ ] Service accounts for applications
  - [ ] Regular access reviews

**Owner**: Claude Code
**Target Date**: Phase 1B+ (infrastructure setup)

---

## Application Security

### Authentication Module

**Status**: ⏸️ Not Started (Week 1 of MVP)

- [ ] **JWT Implementation**:
  - [ ] Secure secret key (environment variable)
  - [ ] Token expiration configured (30 minutes)
  - [ ] Refresh token strategy
  - [ ] Token revocation mechanism
  - [ ] No sensitive data in JWT payload

- [ ] **Password Security**:
  - [ ] Bcrypt/Argon2 hashing
  - [ ] Minimum password requirements (12+ chars)
  - [ ] Password strength validation
  - [ ] No password exposure in logs
  - [ ] Forgot password flow secure

- [ ] **Session Management**:
  - [ ] Secure session cookies (HttpOnly, Secure)
  - [ ] Session timeout configured
  - [ ] Logout functionality
  - [ ] Concurrent session handling

- [ ] **Rate Limiting**:
  - [ ] Login endpoint rate-limited
  - [ ] Registration endpoint rate-limited
  - [ ] Forgot password rate-limited

**Owner**: Claude Code (backend), Cursor AI (frontend)
**Target Date**: Week 1 of MVP

---

### Authorization & Access Control

**Status**: ⏸️ Not Started (Week 1-2 of MVP)

- [ ] **RBAC Implementation**:
  - [ ] User roles defined (User, Admin, Delegate)
  - [ ] Permission checks on all endpoints
  - [ ] Role-based UI rendering
  - [ ] Delegation system secure

- [ ] **Data Access Controls**:
  - [ ] Users can only access their own data
  - [ ] Admins can only access delegated providers
  - [ ] SQL queries filtered by user_id
  - [ ] No direct object reference vulnerabilities

- [ ] **Audit Logging**:
  - [ ] All PHI access logged
  - [ ] All authentication events logged
  - [ ] All authorization failures logged
  - [ ] Logs immutable (append-only)
  - [ ] 10-year retention configured

**Owner**: Claude Code
**Target Date**: Week 1-2 of MVP

---

### Input Validation & Sanitization

**Status**: ⏸️ Not Started (Week 1+ of MVP)

- [ ] **Backend Validation**:
  - [ ] Pydantic schemas for all requests
  - [ ] SQL injection prevention (parameterized queries)
  - [ ] File upload validation (type, size, content)
  - [ ] NPI validation (10 digits, Luhn algorithm)
  - [ ] Email validation
  - [ ] Date/time validation

- [ ] **Frontend Validation**:
  - [ ] Client-side validation (React Hook Form + Zod)
  - [ ] XSS prevention (React escaping)
  - [ ] CSRF protection
  - [ ] File upload restrictions

- [ ] **API Security**:
  - [ ] CORS configured correctly
  - [ ] Content-Type validation
  - [ ] Request size limits
  - [ ] Input length limits

**Owner**: Claude Code (backend), Cursor AI (frontend)
**Target Date**: Week 1+ of MVP

---

### Data Encryption

**Status**: ⏸️ Not Started (Phase 1B+ infrastructure work)

- [ ] **At Rest**:
  - [ ] Database encrypted (AES-256)
  - [ ] S3 buckets encrypted (AES-256)
  - [ ] Backups encrypted
  - [ ] Logs encrypted (CloudWatch)

- [ ] **In Transit**:
  - [ ] TLS 1.2+ enforced
  - [ ] HTTPS only (HTTP redirects)
  - [ ] SSL certificate valid (AWS Certificate Manager)
  - [ ] Database connections encrypted

- [ ] **Application Level**:
  - [ ] No sensitive data in logs
  - [ ] No sensitive data in URLs
  - [ ] No sensitive data in error messages
  - [ ] Secrets in environment variables (not code)

**Owner**: Claude Code
**Target Date**: Phase 1B+ (infrastructure setup)

---

### AI/LLM Security (AWS Bedrock)

**Status**: ⏸️ Not Started (Week 3 of MVP)

- [ ] **Bedrock Configuration**:
  - [ ] BAA signed with AWS
  - [ ] No data retention enabled
  - [ ] Audit logging enabled
  - [ ] API calls authenticated (IAM)

- [ ] **Prompt Security**:
  - [ ] No PHI in prompts (except necessary for parsing)
  - [ ] Prompt injection prevention
  - [ ] Output validation
  - [ ] Confidence thresholds

- [ ] **Data Handling**:
  - [ ] Minimal PHI sent to Bedrock
  - [ ] Results sanitized
  - [ ] Human verification required
  - [ ] Extraction logged

**Owner**: Claude Code
**Target Date**: Week 3 of MVP

---

### Error Handling & Logging

**Status**: ⏸️ Not Started (Week 1+ of MVP)

- [ ] **Error Handling**:
  - [ ] No sensitive data in error messages
  - [ ] Generic error messages to users
  - [ ] Detailed errors logged securely
  - [ ] Stack traces not exposed

- [ ] **Logging**:
  - [ ] Centralized logging (CloudWatch)
  - [ ] No PHI in logs (except audit logs)
  - [ ] Log retention configured (10 years for audit)
  - [ ] Log access restricted
  - [ ] Logs encrypted

**Owner**: Claude Code
**Target Date**: Week 1+ of MVP

---

### Dependency Security

**Status**: ⏸️ Not Started (Week 1+ of MVP)

- [ ] **Backend Dependencies**:
  - [ ] Dependencies up to date
  - [ ] Known vulnerabilities checked (pip-audit)
  - [ ] Dependency pinning (requirements.txt)
  - [ ] Regular updates scheduled

- [ ] **Frontend Dependencies**:
  - [ ] Dependencies up to date
  - [ ] Known vulnerabilities checked (npm audit)
  - [ ] Dependency pinning (package-lock.json)
  - [ ] Regular updates scheduled

- [ ] **Infrastructure Dependencies**:
  - [ ] Terraform providers up to date
  - [ ] Docker base images updated
  - [ ] OS packages updated

**Owner**: Claude Code (backend/infra), Cursor AI (frontend)
**Target Date**: Week 1+ of MVP

---

### CI/CD Security

**Status**: ⏸️ Not Started (Week 4 of MVP)

- [ ] **GitHub Actions**:
  - [ ] Secrets stored in GitHub Secrets
  - [ ] No secrets in code
  - [ ] Least privilege for workflows
  - [ ] Dependency scanning enabled
  - [ ] Code scanning enabled (CodeQL)

- [ ] **Deployment**:
  - [ ] Deployment requires approval
  - [ ] Production secrets separate
  - [ ] Rollback strategy documented
  - [ ] Deployment audited

**Owner**: Claude Code
**Target Date**: Week 4 of MVP

---

## HIPAA Compliance Checklist

### Administrative Safeguards

**Status**: ⏸️ Not Started (Pre-launch)

- [ ] Security risk assessment completed
- [ ] Security policies documented
- [ ] Workforce training (if applicable)
- [ ] Incident response plan documented
- [ ] Business Associate Agreements (BAAs):
  - [ ] AWS BAA signed
  - [ ] Any third-party services (BAAs signed)

**Owner**: User (with Claude Code support)
**Target Date**: Before production launch

---

### Physical Safeguards

**Status**: ⏸️ Not Started (Phase 1B+ infrastructure work)

- [ ] AWS infrastructure (handled by AWS)
- [ ] Workstation security (development machines)
- [ ] Device and media controls

**Owner**: User (workstation), AWS (infrastructure)
**Target Date**: Phase 1B+

---

### Technical Safeguards

**Status**: ⏸️ Not Started (Week 1+ of MVP)

- [ ] Access control (RBAC)
- [ ] Audit controls (logging)
- [ ] Integrity controls (encryption)
- [ ] Transmission security (TLS)
- [ ] Authentication (JWT)

**Owner**: Claude Code
**Target Date**: Week 1+ of MVP

---

## Pre-Production Security Review

**Status**: ⏸️ Not Started (Week 4 of MVP)

- [ ] All high-priority risks mitigated
- [ ] All security checklist items complete
- [ ] Penetration testing completed (optional for MVP)
- [ ] Security audit completed (internal)
- [ ] HIPAA compliance checklist 100% complete
- [ ] Incident response plan tested
- [ ] Backup and recovery tested
- [ ] Monitoring and alerting tested

**Owner**: Claude Code, User
**Target Date**: Week 4 of MVP (before production launch)

---

## Security Testing

### Manual Testing

**Status**: ⏸️ Not Started (Week 4 of MVP)

- [ ] Authentication bypass attempts
- [ ] Authorization bypass attempts
- [ ] SQL injection testing
- [ ] XSS testing
- [ ] CSRF testing
- [ ] File upload security testing
- [ ] Session management testing

**Owner**: Claude Code, Cursor AI
**Target Date**: Week 4 of MVP

---

### Automated Testing

**Status**: ⏸️ Not Started (Week 2+ of MVP)

- [ ] OWASP ZAP scanning
- [ ] Dependency vulnerability scanning
- [ ] Code scanning (CodeQL)
- [ ] Security unit tests

**Owner**: Claude Code
**Target Date**: Week 2+ of MVP

---

## Metrics

### Current Status
- **Total Items**: 150+
- **Completed**: 0
- **In Progress**: 0
- **Not Started**: 150+
- **Completion**: 0%

### By Category
- **Infrastructure Security**: 0% complete
- **Application Security**: 0% complete
- **HIPAA Compliance**: 0% complete
- **Security Testing**: 0% complete

---

**Note**: This checklist will be updated as each module is developed. Items will be checked off as they are completed and verified. Frontend dashboard (Phase 2) will provide visual representation of security compliance status.
