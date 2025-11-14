# Complete Governance Reference - All Tracking Systems

**Date**: 2025-11-10
**Purpose**: Master reference for all tracking systems (PROJECT_PLAN, TRACKERS, COMPLIANCE, RISK, SESSIONS)

---

## 🎯 Quick Reference: What Goes Where

```
TYPE OF WORK                          WHERE TO TRACK
═══════════════════════════════════════════════════════════
Planned MVP Feature                  → PROJECT_PLAN.csv (AUTH-001)
Planned Post-MVP Feature             → PROJECT_PLAN.csv (NOTIF-001)

Unplanned Bug Fix                    → TRACKERS.csv (TRK-20251110-001)
Unplanned Enhancement               → TRACKERS.csv (TRK-20251110-002)
Code Refactoring                     → TRACKERS.csv (TRK-20251110-003)
HIPAA Compliance Requirement         → TRACKERS.csv + link to COMPLIANCE.csv
Security Risk Identified             → RISK_REGISTER.csv + TRACKERS.csv

Development Work                     → SESSIONS.csv (links to all above)
Test Validation                      → TRACKERS.csv (Test_Result field)
Code Changes                         → CHANGES_LOG.csv (auto-captured)
Audit Trail                          → CHANGES_LOG.csv (HIPAA-required)
```

---

## 📊 The 6-File Governance System

```
                    PROJECT_PLAN.csv
                   (77 planned tasks)
                          │
        ┌───────────────┬──┴───────────────┐
        │               │                  │
    TRACKERS.csv    SESSIONS.csv      COMPLIANCE.csv
  (One-off work)   (Dev sessions)     (HIPAA/SOC2)
        │               │                  │
        └───────────────┼──────────────────┘
                        │
                  CHANGES_LOG.csv
                  (Audit trail)
                        │
                  RISK_REGISTER.csv
                  (Risk tracking)
                        │
                METRICS_HISTORY.csv
                (KPI tracking)
```

---

## 📋 File Details

### **1. PROJECT_PLAN.csv** - Planned Roadmap
**Purpose**: Track planned features in development roadmap
**Owner**: Project Manager
**Update Frequency**: Weekly (status updates)
**Governance**: Links to COMPLIANCE, RISK if applicable

**Contains**: 77 tasks (AUTH, LICENSE, CME, DOC, SECURITY, DEPLOY, TEST, etc.)

**Status Flow**:
```
Planned → In Progress → Completed
                    ↓
              Blocked (if dependencies)
```

**When to use**:
- ✅ Track planned features from roadmap
- ✅ Manage dependencies
- ✅ Long-term project planning
- ✅ Progress reporting

**Examples**:
- AUTH-001: User Authentication Backend
- DOC-001: Document Upload & Storage
- TEST-001: Integration Test Suite

**Governance Requirement**: None (planned work)

---

### **2. TRACKERS.csv** - One-Off Work
**Purpose**: Track unplanned bugs, enhancements, fixes
**Owner**: All agents/developers
**Update Frequency**: Daily (ad-hoc work)
**Governance**: QA validation required, compliance linking required

**Contains**: One-off trackers (TRK-YYYYMMDD-HHMMSS format)

**Type Mapping**:
```
Bug (Fix) ──→ Issue found & fixed
Feature ──→ Enhancement requested
Refactor ──→ Code improvement
Compliance ──→ Regulatory requirement
Documentation ──→ Doc/Guide writing
Testing ──→ QA infrastructure
Deployment ──→ Infrastructure change
```

**Status Flow** (Enforced by system):
```
Created → [Tested: Pass/Fail] → Complete
              ↓
          Failed_Testing (requires rework)
```

**Governance Requirements**:
- ✅ MUST have Test_Result = Pass before completion
- ✅ MUST link to COMPLIANCE if security/privacy related
- ✅ MUST link to RISK if high-risk
- ✅ MUST link to SESSION (development context)
- ✅ MUST be documented in CHANGES_LOG

**When to use**:
- ✅ Bug discovered during testing
- ✅ Urgent security fix needed
- ✅ Customer-requested enhancement
- ✅ Code refactoring
- ✅ Ad-hoc improvements

**Examples**:
- TRK-20251110-120001: SQL Injection fix
- TRK-20251110-150001: CSV export feature
- TRK-20251110-160001: Database pool increase

---

### **3. COMPLIANCE.csv** - Regulatory Requirements
**Purpose**: Track HIPAA/SOC2 requirements and coverage
**Owner**: Compliance/Security team
**Update Frequency**: Quarterly reviews
**Governance**: Linked to TRACKERS and PROJECT_PLAN

**Contains**: 12+ pre-loaded compliance requirements

**Frameworks**:
- HIPAA (10 requirements)
  - CMP-001: Security Management
  - CMP-002: Workforce Security
  - CMP-006: Access Control
  - CMP-007: Audit Controls ← CRITICAL
  - CMP-008: Integrity Controls
  - CMP-009: Authentication
  - CMP-010: Transmission Security
- SOC2 (2 requirements)
  - CMP-011: Logical Access
  - CMP-012: System Monitoring

**Status**: Active, Inactive, Superseded

**Governance Requirements**:
- ✅ Target: ≥80% coverage
- ✅ Link to trackers that implement each requirement
- ✅ Review quarterly
- ✅ Maintain evidence links

**When to link**:
- ✅ Creating security feature → CMP-006, CMP-009
- ✅ Adding audit logging → CMP-007
- ✅ Data privacy feature → CMP-008, CMP-009
- ✅ Transmission security → CMP-010

---

### **4. RISK_REGISTER.csv** - Risk Management
**Purpose**: Track identified risks and mitigation
**Owner**: Compliance/DevOps
**Update Frequency**: Weekly (new risks, updates)
**Governance**: Linked to TRACKERS, severity auto-calculated

**Contains**: 5+ identified risks

**Risk Matrix** (Auto-calculated):
```
          Critical Impact
High      High           | Critical
Likelihood
Medium    Medium         | High
Low       Low            | Medium
          ─ Low | Medium | High | Critical
              Likelihood
```

**Categories**:
- Security (highest priority)
- Compliance
- Technical
- Process
- Financial
- Operational

**Status Flow**:
```
Identified → Mitigating → Mitigated → Closed
           ↓
        Accepted (requires executive approval)
```

**Governance Requirements**:
- ✅ All Critical risks → MUST have mitigation plan
- ✅ All Security risks → Link to TRACKERS
- ✅ Update status ≥ weekly
- ✅ Critical risks reviewed daily

**When to create**:
- ✅ Security vulnerability identified
- ✅ High-impact technical debt
- ✅ Compliance gap found
- ✅ Operational bottleneck
- ✅ Data breach potential

---

### **5. SESSIONS.csv** - Development Context
**Purpose**: Link work to development sessions for audit trail
**Owner**: All agents
**Update Frequency**: Per session (start/end)
**Governance**: Links TRACKERS, PROJECT_PLAN to sessions

**Contains**: 17+ development/QA/planning sessions

**Session Types**:
- Development (code work)
- QA (testing work)
- Planning (design/architecture)
- Orchestration (coordination)
- Documentation (doc writing)
- Automation (script/tool work)

**Status**: In_Progress → Complete (or Failed)

**Governance Requirements**:
- ✅ All work must be linked to a session
- ✅ Sessions must be ended promptly
- ✅ Duration tracked (for velocity metrics)

**When to use**:
- ✅ Starting development work
- ✅ Starting QA/testing
- ✅ Planning sessions
- ✅ Any coordinated work

---

### **6. CHANGES_LOG.csv** - Audit Trail (Auto-Generated)
**Purpose**: Complete HIPAA-compliant change history
**Owner**: System (auto-populated)
**Update Frequency**: Per change (automatic)
**Governance**: Required for HIPAA 164.312(b) compliance

**Contains**: 100+ entries documenting every change

**Captured Automatically**:
- Every tracker created
- Every test recorded
- Every status change
- Every compliance link
- Every risk update
- All timestamps
- Who made changes

**Governance Requirement**: Immutable (append-only)

---

## 🔄 Complete End-to-End Example

### **Scenario: Security Bug Found During Testing**

```
STEP 1: Discover Issue (Testing Phase)
├─ QA finds: Authentication token expires after 30 min
├─ Should expire after 24 hours
└─ Risk: Users get logged out unexpectedly
    ↓
STEP 2: Add to Risk Register (Governance)
├─ python credctl.py risk add \
│   --title "Authentication timeout too short" \
│   --category Technical \
│   --likelihood High (users affected) \
│   --impact High (data access lost) \
│   → Severity: HIGH (auto-calculated)
├─ Status: Identified
└─ Risk_ID: RISK-010
    ↓
STEP 3: Start Development Session (Context)
├─ python credctl.py session start \
│   --type Development \
│   --agent "Claude Code" \
│   --summary "Fixing authentication timeout"
├─ Session_ID: 20251110-140000
├─ Status: In_Progress
└─ Timestamp: 2025-11-10 14:00:00
    ↓
STEP 4: Create Tracker for Fix (One-off work)
├─ python credctl.py tracker create \
│   --type Bug \
│   --title "Authentication timeout too short (30min → 24h)" \
│   --description "JWT token expires after 30 min but should be 24h" \
│   --priority Critical \
│   --session-id 20251110-140000 \
│   --owner "Claude Code"
├─ Tracker_ID: TRK-20251110-140001
├─ Status: Created
└─ Timestamp: 2025-11-10 14:05:00
    ↓
STEP 5: Link to Compliance (Governance)
├─ This affects authentication (CMP-009)
├─ python credctl.py tracker link-compliance \
│   --tracker-id TRK-20251110-140001 \
│   --compliance-id CMP-009 (Person/Entity Authentication)
└─ Compliance_Link: TRK-20251110-140001 → CMP-009
    ↓
STEP 6: Link to Risk (Governance)
├─ Add risk ID to tracker
├─ Risk_ID: RISK-010
└─ Track connection between tracker and risk
    ↓
STEP 7: Do the Work
├─ Update JWT token expiration: 30min → 24h
├─ Update test fixtures
├─ Commit: "Fix: Auth timeout [TRK-20251110-140001]"
└─ Work tracked in git
    ↓
STEP 8: Run Tests
├─ Unit tests: 24 passing
├─ Integration tests: 8 passing
├─ Manual QA: Verified token persists 24h
└─ All tests PASS
    ↓
STEP 9: Record Test Results (Governance Gate)
├─ python credctl.py tracker test \
│   --tracker-id TRK-20251110-140001 \
│   --tested-by "AI (Claude Code)" \
│   --result Pass \
│   --notes "All 32 tests passing. Manual verification: Token duration correct"
├─ Tracker Status: Tested
├─ Test_Date: 2025-11-10 14:45:00
└─ Test_Result: Pass (REQUIRED for completion)
    ↓
STEP 10: Complete Tracker (Requires Pass test)
├─ python credctl.py tracker complete \
│   --tracker-id TRK-20251110-140001 \
│   --notes "Authentication timeout fixed. 24h token duration verified."
├─ Tracker Status: Complete
├─ Updated_Date: 2025-11-10 14:50:00
└─ Governance Gate: PASSED ✅
    ↓
STEP 11: Update Risk Status (Governance)
├─ python credctl.py risk update \
│   --risk-id RISK-010 \
│   --status Mitigated \
│   --notes "Token duration increased to 24h. Tests passing."
├─ Risk Status: Mitigated
└─ Risk closed
    ↓
STEP 12: End Development Session (Complete context)
├─ python credctl.py session end \
│   --session-id 20251110-140000 \
│   --summary "Auth timeout fix complete. All tests passing." \
│   --status Complete
├─ Session Status: Complete
├─ Duration_sec: 2700 (45 minutes)
└─ Timestamp: 2025-11-10 14:50:00
    ↓
STEP 13: Automatic Audit Trail Creation (HIPAA)
├─ CHANGES_LOG auto-entry:
│   - Date: 2025-11-10 14:50:00
│   - Type: Bug Fix
│   - Tracker: TRK-20251110-140001
│   - Session: 20251110-140000
│   - Status: Complete
│   - Test: Pass
│   - Compliance: CMP-009 linked
│   - Risk: RISK-010 mitigated
├─ Complete HIPAA audit trail created
└─ Immutable record for compliance
    ↓
STEP 14: Validation & Metrics (Quality)
├─ python credctl.py validate all
│   → All CSV files valid ✅
├─ python credctl.py metrics record
│   → Metrics snapshot recorded
└─ python credctl.py compliance coverage
   → Coverage: 85% (CMP-009 linked) ✅
    ↓
✅ COMPLETE - HIPAA-COMPLIANT WORKFLOW EXECUTED

RESULT:
├─ Bug fixed and tested ✅
├─ Risk identified and mitigated ✅
├─ Compliance requirement linked ✅
├─ Complete audit trail created ✅
├─ No governance gates bypassed ✅
└─ HIPAA 164.312(b) compliance satisfied ✅
```

---

## 🛡️ Governance Layers

### **Layer 1: Test Validation (Mandatory)**
```
All trackers MUST pass testing before completion
├─ Automated: pytest, npm test
├─ Manual: QA verification
└─ Result: Pass/Fail/Partial
   Status cannot be "Complete" without "Pass"
```

### **Layer 2: Compliance Linking (When applicable)**
```
Security/privacy work MUST link to HIPAA/SOC2 requirements
├─ CMP-006: Access Control
├─ CMP-007: Audit Controls
├─ CMP-008: Integrity Controls
├─ CMP-009: Authentication
└─ CMP-010: Transmission Security
   Coverage target: ≥80%
```

### **Layer 3: Risk Management (When applicable)**
```
High-risk work MUST have risk assessment
├─ Identify: What could go wrong?
├─ Assess: Likelihood + Impact → Severity
├─ Mitigate: What's the plan?
└─ Track: Update status regularly
   Critical risks: Review daily
```

### **Layer 4: Session Tracking (Always)**
```
All work must be linked to development session
├─ Start session (context)
├─ Create tracker (work item)
├─ Complete tracker (results)
└─ End session (wrap up)
   Provides audit trail of who/when/what
```

### **Layer 5: Change Logging (Automatic)**
```
Complete audit trail created automatically
├─ CHANGES_LOG.csv captures everything
├─ Immutable (append-only)
├─ Timestamps all changes
└─ HIPAA 164.312(b) compliant
```

---

## 📈 KPI Tracking

The system automatically tracks:

```
Development Metrics:
├─ Task Completion Rate: 18.2% (14/77 tasks)
├─ Tracker Creation Rate: X per day
├─ Session Duration: Avg minutes per session
├─ Development Velocity: Tasks/day

Quality Metrics:
├─ QA Pass Rate: 98.9% (87/88 tests)
├─ AI vs Human Testing Ratio: %
├─ Failed Tests: X per week
└─ Test Execution Time: minutes

Governance Metrics:
├─ Compliance Coverage: 85% (CMP linked)
├─ Risk Mitigation Rate: % mitigated
├─ Tracker Test Validation: 100% passing
└─ Session Completion Rate: %

Timeline Metrics:
├─ Average Resolution Time: 50.6 minutes
├─ Time to Test: Avg minutes
├─ Time to Complete: Avg minutes
└─ Development Cycle: days
```

---

## 🔐 Compliance Checklist

### **Before Every Release**

```bash
✅ Validate all CSV files
   python credctl.py validate all

✅ Check tracker test coverage
   python credctl.py tracker list --status Created
   (Should be EMPTY - no untested trackers)

✅ Verify compliance coverage
   python credctl.py compliance coverage
   (Should be ≥80%)

✅ Review critical risks
   python credctl.py risk list --severity Critical
   (Should all be "Mitigating" or "Mitigated")

✅ Generate audit bundle
   python credctl.py docs export --scope all

✅ Review change log
   python credctl.py validate all
   (All changes documented)

✅ Metrics snapshot
   python credctl.py metrics generate --period monthly
```

---

## 📚 Quick Command Reference

```bash
# Start work
credctl session start --type Development
credctl tracker create --type Bug

# Validate work
credctl tracker test --result Pass
credctl tracker link-compliance

# Manage risks
credctl risk add --category Security
credctl risk update --status Mitigated

# Complete work
credctl tracker complete
credctl session end

# Report on governance
credctl compliance coverage
credctl metrics generate --period weekly
credctl docs export --scope week
```

---

## 🎯 Summary

| System | Purpose | Governance |
|--------|---------|-----------|
| **PROJECT_PLAN.csv** | Planned roadmap | Status tracking |
| **TRACKERS.csv** | One-off work | Test validation gate |
| **COMPLIANCE.csv** | HIPAA/SOC2 | Requirement coverage |
| **RISK_REGISTER.csv** | Risk management | Status updates |
| **SESSIONS.csv** | Development context | Audit trail link |
| **CHANGES_LOG.csv** | Audit trail | Immutable record |

**All systems interconnected for complete governance and HIPAA compliance!**
