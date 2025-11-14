# Risk Register

**Purpose**: Track security, technical, and operational risks
**Last Updated**: 2025-11-04
**Review Frequency**: Weekly during MVP, monthly post-launch

---

## High Priority Risks

### RISK-001: Multi-Agent Code Conflicts
**Category**: Technical
**Probability**: Medium
**Impact**: High
**Risk Score**: 🔴 High

**Description**: Multiple AI agents editing code simultaneously could cause merge conflicts, broken functionality, or overwritten changes.

**Mitigation**:
- ✅ AGENT-OWNERSHIP.yaml defines clear boundaries
- ✅ SYNC-CHECK.py validates ownership compliance
- ✅ API contracts prevent breaking changes
- ✅ GitHub branch strategy (separate branches per agent)
- ⏳ Integration tests (planned)

**Status**: Mitigated (governance system in place)

**Owner**: Claude Code

**Last Reviewed**: 2025-11-04

---

### RISK-002: HIPAA Compliance Violations
**Category**: Security / Compliance
**Probability**: Medium
**Impact**: Critical
**Risk Score**: 🔴 High

**Description**: Storing, processing, or transmitting PHI incorrectly could violate HIPAA regulations, resulting in fines, legal action, and loss of trust.

**Mitigation**:
- ✅ AWS infrastructure with BAA (planned)
- ✅ Encryption at rest (AES-256, planned)
- ✅ Encryption in transit (TLS 1.2+, planned)
- ✅ Audit logging (10-year retention, planned)
- ✅ Access controls (RBAC, planned)
- ✅ AWS Bedrock (HIPAA-compliant AI, planned)
- ⏳ Security audit before production

**Status**: Planned (comprehensive strategy documented)

**Owner**: Claude Code

**Reference**: [docs/planning/03-HIPAA-COMPLIANCE-STRATEGY.md](../planning/03-HIPAA-COMPLIANCE-STRATEGY.md)

**Last Reviewed**: 2025-11-04

---

### RISK-003: AI Extraction Accuracy <80%
**Category**: Product / Technical
**Probability**: High
**Impact**: Medium
**Risk Score**: 🟡 Medium

**Description**: AI document parsing (AWS Bedrock) may extract CME certificate data with <80% accuracy, requiring excessive manual correction and reducing user satisfaction.

**Mitigation**:
- Human verification workflow (planned)
- Confidence scores displayed (planned)
- User feedback loop to improve prompts (planned)
- Start with simpler document formats (planned)
- Iterative prompt engineering (planned)

**Status**: Accepted (MVP includes human verification)

**Owner**: Claude Code

**Last Reviewed**: 2025-11-04

---

### RISK-004: Unauthorized Access to PHI
**Category**: Security
**Probability**: Low
**Impact**: Critical
**Risk Score**: 🟡 Medium

**Description**: Weak authentication, authorization bypass, or session hijacking could allow unauthorized access to PHI.

**Mitigation**:
- JWT-based authentication (planned)
- RBAC with least privilege (planned)
- Secure session management (planned)
- Audit logging for all PHI access (planned)
- Rate limiting on auth endpoints (planned)
- OWASP security testing (planned)

**Status**: Planned (security-first design)

**Owner**: Claude Code

**Last Reviewed**: 2025-11-04

---

## Medium Priority Risks

### RISK-005: State CME Requirements Data Accuracy
**Category**: Product / Data
**Probability**: Medium
**Impact**: Medium
**Risk Score**: 🟡 Medium

**Description**: CME requirements for 50 states may be outdated, incorrect, or incomplete, leading to incorrect compliance calculations.

**Mitigation**:
- Source data from official state medical boards (planned)
- Document sources and last updated dates (planned)
- Disclaimer: "User responsible for verifying requirements" (planned)
- Periodic review and updates (planned)
- User feedback mechanism to report errors (planned)

**Status**: Accepted (user responsible for verification)

**Owner**: ChatGPT Codex (data generation), User (verification)

**Last Reviewed**: 2025-11-04

---

### RISK-006: Timeline Slippage (4-Week MVP)
**Category**: Project Management
**Probability**: High
**Impact**: Low
**Risk Score**: 🟡 Medium

**Description**: 4-week MVP timeline is aggressive and may slip due to technical complexity, scope creep, or unforeseen issues.

**Mitigation**:
- Strict MVP scope control (functional > perfect)
- Phased approach (Phase 1, 2, 3...)
- Daily progress tracking (CHANGE-DASHBOARD.md)
- Defer non-essential features
- User involved in scope decisions

**Status**: Accepted (MVP timeline is aspirational)

**Owner**: User

**Last Reviewed**: 2025-11-04

---

### RISK-007: Database Schema Drift
**Category**: Technical
**Probability**: Low
**Impact**: High
**Risk Score**: 🟡 Medium

**Description**: Alembic migrations and SQLAlchemy models getting out of sync, similar to Issue 5 from old CME Tracker project.

**Mitigation**:
- ✅ PostgreSQL only (no SQLite fallback, ADR-002)
- ✅ Lessons learned documented (01-LESSONS-LEARNED.md)
- Alembic migration best practices (planned)
- Migration review before merging (planned)
- Database validation in CI/CD (planned)

**Status**: Mitigated (PostgreSQL-only approach)

**Owner**: Claude Code

**Reference**: [docs/planning/01-LESSONS-LEARNED.md](../planning/01-LESSONS-LEARNED.md#issue-5)

**Last Reviewed**: 2025-11-04

---

### RISK-008: API Breaking Changes
**Category**: Technical
**Probability**: Medium
**Impact**: Medium
**Risk Score**: 🟡 Medium

**Description**: Backend API changes breaking frontend without coordination between Claude Code and Cursor AI.

**Mitigation**:
- ✅ API-CONTRACT.md for each module
- ✅ CONTRACT-VERSIONS.yaml tracking
- ✅ SYNC-CHECK.py validation
- Integration tests (planned)
- Agent handoff protocols (planned)

**Status**: Mitigated (API contract system in place)

**Owner**: Claude Code, Cursor AI

**Last Reviewed**: 2025-11-04

---

## Low Priority Risks

### RISK-009: AWS Cost Overruns
**Category**: Operational / Financial
**Probability**: Low
**Impact**: Low
**Risk Score**: 🟢 Low

**Description**: AWS infrastructure costs exceeding budget, especially AWS Bedrock token usage.

**Mitigation**:
- Start with small EC2/RDS instances (planned)
- Monitor AWS costs weekly (planned)
- Set billing alerts (planned)
- Optimize Bedrock prompts for efficiency (planned)
- Cache AI results (planned)

**Status**: Planned (cost monitoring)

**Owner**: Claude Code, User

**Last Reviewed**: 2025-11-04

---

### RISK-010: Browser Compatibility Issues
**Category**: Technical
**Probability**: Low
**Impact**: Low
**Risk Score**: 🟢 Low

**Description**: Frontend not working correctly in certain browsers (especially older versions).

**Mitigation**:
- Modern stack (Next.js, React 19)
- Support latest 2 versions of major browsers
- Browser testing (planned)
- Graceful degradation (planned)

**Status**: Accepted (support modern browsers only)

**Owner**: Cursor AI

**Last Reviewed**: 2025-11-04

---

## Risk Matrix

| Risk ID | Category | Probability | Impact | Score |
|---------|----------|-------------|--------|-------|
| RISK-001 | Technical | Medium | High | 🔴 High |
| RISK-002 | Security | Medium | Critical | 🔴 High |
| RISK-003 | Product | High | Medium | 🟡 Medium |
| RISK-004 | Security | Low | Critical | 🟡 Medium |
| RISK-005 | Data | Medium | Medium | 🟡 Medium |
| RISK-006 | Project | High | Low | 🟡 Medium |
| RISK-007 | Technical | Low | High | 🟡 Medium |
| RISK-008 | Technical | Medium | Medium | 🟡 Medium |
| RISK-009 | Financial | Low | Low | 🟢 Low |
| RISK-010 | Technical | Low | Low | 🟢 Low |

---

## Risk Scoring

**Probability**:
- High: >50% chance
- Medium: 25-50% chance
- Low: <25% chance

**Impact**:
- Critical: Showstopper, legal/compliance issue
- High: Major feature broken, significant rework
- Medium: Minor feature impacted, moderate effort
- Low: Minor inconvenience, quick fix

**Risk Score**:
- 🔴 High: Probability × Impact = Critical/High
- 🟡 Medium: Probability × Impact = Medium
- 🟢 Low: Probability × Impact = Low

---

## Review Process

**Weekly Reviews** (during MVP):
- Review all high-priority risks
- Update mitigation status
- Add new risks as identified
- Archive resolved risks

**Monthly Reviews** (post-launch):
- Review all risks
- Update probabilities based on actual data
- Identify new risks
- Archive resolved risks

---

## Archived Risks

*(Risks that have been fully mitigated or are no longer applicable)*

None yet.

---

**Note**: This risk register will be reviewed and updated regularly. Frontend dashboard (Phase 2) will provide visual representation of risk status.
