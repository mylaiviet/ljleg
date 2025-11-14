# Complete Answer: One-Off Tasks, Enhancements & Fixes - Tracking & Governance

**Your Question**: "What about one-off tasks or enhancements or fixes that are identified, where are they tracked, how are they tracked and ensure they follow the governance process?"

**Short Answer**: One-off work is tracked in **TRACKERS.csv** with mandatory QA validation gates, compliance linking, and risk management to ensure HIPAA governance compliance.

---

## 🎯 The 3-Part Answer

### **Part 1: WHERE Are They Tracked?**

```
ONE-OFF WORK TRACKING SYSTEM
╔═════════════════════════════════════════════════════════════════╗
║                                                                 ║
║  TRACKERS.csv (Main Hub)                                        ║
║  ├─ Bug fixes                                                   ║
║  ├─ Enhancements & features                                    ║
║  ├─ Refactoring work                                            ║
║  ├─ Compliance requirements                                     ║
║  ├─ Documentation                                               ║
║  ├─ Testing work                                                ║
║  └─ Infrastructure changes                                      ║
║                                                                 ║
║  SUPPORTING SYSTEMS                                             ║
║  ├─ SESSIONS.csv (Development context)                         ║
║  ├─ COMPLIANCE.csv (Regulatory linking)                        ║
║  ├─ RISK_REGISTER.csv (Risk tracking)                          ║
║  ├─ CHANGES_LOG.csv (Audit trail)                              ║
║  └─ METRICS_HISTORY.csv (KPI tracking)                         ║
║                                                                 ║
╚═════════════════════════════════════════════════════════════════╝
```

**Physical Location**:
```
.orchestration/TRACKERS.csv          ← Main file (currently empty)
.orchestration/COMPLIANCE.csv        ← Regulatory requirements
.orchestration/RISK_REGISTER.csv     ← Risk tracking
.orchestration/SESSIONS.csv          ← Development sessions
.orchestration/CHANGES_LOG.csv       ← Audit trail (auto-populated)
```

---

### **Part 2: HOW Are They Tracked?**

#### **A. The Tracker Lifecycle**

```
CREATION PHASE
├─ Tracker created with:
│  ├─ Unique ID: TRK-YYYYMMDD-HHMMSS
│  ├─ Type: Bug, Feature, Refactor, etc.
│  ├─ Title & Description
│  ├─ Priority: Critical, High, Medium, Low
│  ├─ Owner: Agent/person responsible
│  └─ Linked Session: Development context
│
EXECUTION PHASE
├─ Work is performed
├─ Code is committed (with Tracker ID)
├─ Changes auto-logged to CHANGES_LOG
│
VALIDATION PHASE (MANDATORY GATE)
├─ Unit tests run
├─ Integration tests run
├─ Manual QA verification
├─ Result: Pass/Fail recorded
├─ Status: Tested (if Pass)
│
GOVERNANCE LINKING
├─ Link to Compliance: CMP-XXX (if applicable)
├─ Link to Risks: RISK-XXX (if applicable)
└─ Status: Updated
│
COMPLETION PHASE
├─ Tracker marked Complete (requires Pass test)
├─ Risk status updated (if linked)
├─ Session ended
├─ Metrics recorded
└─ Audit trail finalized
```

#### **B. Data Model**

```
TRACKERS.csv Schema:
┌──────────────────┬────────────────────────────────┐
│ Field            │ Example Value                  │
├──────────────────┼────────────────────────────────┤
│ Tracker_ID       │ TRK-20251110-140001           │
│ Type             │ Bug                            │
│ Title            │ Auth timeout too short        │
│ Description      │ JWT expires after 30min...    │
│ Status           │ Created → Tested → Complete   │
│ Priority         │ Critical                       │
│ Created_Date     │ 2025-11-10 14:05:00          │
│ Updated_Date     │ 2025-11-10 14:50:00          │
│ Session_ID       │ 20251110-140000               │
│ Task_IDs         │ AUTH-001|AUTH-002             │
│ Owner            │ Claude Code                    │
│ Tested_By        │ AI (Claude Code)              │
│ Test_Result      │ Pass                          │
│ Test_Date        │ 2025-11-10 14:45:00          │
│ Compliance_IDs   │ CMP-009 (Authentication)      │
│ Risk_IDs         │ RISK-010                      │
│ Notes            │ Token duration verified...    │
└──────────────────┴────────────────────────────────┘
```

#### **C. Status Tracking**

```
Status Flow with Governance:

Created
  ↓ (Work started)
  ├─→ Testing (Unit tests, integration tests, manual QA)
  │   ├─ Pass → Status: Tested
  │   └─ Fail → Status: Failed_Testing (requires rework)
  │
  └─→ Tested
      ├─ Link compliance (if applicable)
      ├─ Link risks (if applicable)
      └─ Ready for completion
          │
          ├─ Governance Gate: Test_Result MUST = "Pass"
          │
          └─→ Complete (ONLY if test passed)

Key Rule: Cannot move to Complete without Test_Result = Pass
          → Enforced by credctl.py CLI tool
          → Prevents untested work from being considered done
```

---

### **Part 3: HOW Is Governance Ensured?**

#### **A. Five Governance Gates**

```
GATE 1: QA VALIDATION (Mandatory)
├─ Requirement: Tracker MUST have Test_Result = "Pass"
├─ Enforcement: credctl.py tracker complete rejects without Pass
├─ Exception: --force flag (not recommended)
└─ Command:
   python credctl.py tracker test \
     --tracker-id TRK-001 \
     --tested-by "AI" \
     --result Pass

GATE 2: COMPLIANCE LINKING (Conditional)
├─ Requirement: Security/privacy work MUST link to CMP-XXX
├─ Enforcement: Weekly compliance coverage check (target ≥80%)
├─ Verification: python credctl.py compliance coverage
└─ Example Linkages:
   ├─ Auth feature → CMP-006 (Access Control)
   ├─ Data access → CMP-008 (Integrity Controls)
   ├─ Audit logging → CMP-007 (Audit Controls)
   └─ Transmission → CMP-010 (Transmission Security)

GATE 3: RISK MANAGEMENT (Conditional)
├─ Requirement: High-risk work MUST have risk assessment
├─ Enforcement: RISK_REGISTER tracking with status updates
├─ Verification: python credctl.py risk list --severity Critical
└─ Risk Categories:
   ├─ Security (highest priority)
   ├─ Compliance
   ├─ Technical
   ├─ Operational
   └─ Financial

GATE 4: SESSION LINKAGE (Mandatory)
├─ Requirement: All work MUST link to development session
├─ Enforcement: Session_ID required when creating tracker
├─ Purpose: Provides audit trail of who/when/what
└─ Command: python credctl.py session start --type Development

GATE 5: AUDIT TRAIL (Automatic)
├─ Requirement: Complete HIPAA audit trail (HIPAA 164.312(b))
├─ Enforcement: CHANGES_LOG.csv auto-captures all changes
├─ Properties: Immutable (append-only), timestamped
└─ Result: Every tracker change recorded with:
   ├─ Date/Time
   ├─ Agent/Person
   ├─ Change details
   └─ Previous & new values
```

#### **B. Governance Workflow (Real Example)**

```
REAL SCENARIO: SQL Injection Bug Found

Step 1: BUG IDENTIFIED
├─ Security review finds SQL injection in search
├─ Risk: Data breach potential
└─ Action: Create tracker

Step 2: CREATE TRACKER
$ credctl tracker create \
  --type Bug \
  --title "SQL Injection in search endpoint" \
  --priority Critical \
  --session-id 20251110-120000

Status: Created
Tracker_ID: TRK-20251110-120001

Step 3: ADD TO RISK REGISTER
$ credctl risk add \
  --title "SQL Injection Vulnerability" \
  --category Security \
  --likelihood High \
  --impact Critical \
  --mitigation "Implement parameterized queries" \
  --tracker-id TRK-20251110-120001

Risk_ID: RISK-010

Step 4: IMPLEMENT FIX
├─ Update code: parameterized queries
├─ Commit with tracker ID: "Fix: SQL injection [TRK-20251110-120001]"
└─ CHANGES_LOG auto-captures: 2025-11-10 14:15:00 | Fix | TRK-20251110-120001

Step 5: TEST (GATEWAY 1)
$ pytest tests/search_endpoints.py -v
├─ Security tests: 6 passing
├─ Regression tests: 18 passing
└─ Manual QA: SQL injection blocked ✅

Step 6: RECORD TEST RESULT
$ credctl tracker test \
  --tracker-id TRK-20251110-120001 \
  --tested-by "AI" \
  --result Pass

Status: Tested (can now proceed to completion)

Step 7: LINK COMPLIANCE (GATEWAY 2)
$ credctl tracker link-compliance \
  --tracker-id TRK-20251110-120001 \
  --compliance-id CMP-008  # Integrity Controls

Governance: HIPAA requirement linked ✅

Step 8: COMPLETE TRACKER (GATES 1+2 PASSED)
$ credctl tracker complete \
  --tracker-id TRK-20251110-120001

✅ Status: Complete (allowed because Test_Result = Pass)
✅ CHANGES_LOG auto-entry: Bug fix completed
✅ All governance gates passed

Step 9: UPDATE RISK (GATEWAY 3)
$ credctl risk update \
  --risk-id RISK-010 \
  --status Mitigated

Risk Status: Mitigated ✅

Step 10: END SESSION
$ credctl session end \
  --session-id 20251110-120000 \
  --status Complete

Session Duration: 45 minutes
Context: Audit trail linked to all work

RESULT: Bug fixed with COMPLETE GOVERNANCE COMPLIANCE
├─ ✅ QA validation gate passed
├─ ✅ Compliance linked
├─ ✅ Risk mitigated
├─ ✅ Session tracked
└─ ✅ HIPAA audit trail created
```

---

## 📊 Complete Governance System Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    ONE-OFF WORK GOVERNANCE                  │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  INPUT: Bug/Enhancement/Fix Identified                     │
│    ↓                                                        │
│  SESSION.csv                                               │
│  └─ Start development session for context                 │
│    ↓                                                        │
│  TRACKERS.csv (Created)                                    │
│  ├─ Type: Bug/Feature/Refactor/etc.                        │
│  ├─ Title & Description                                    │
│  ├─ Priority: Critical/High/Medium/Low                     │
│  ├─ Owner: Assigned responsibility                         │
│  └─ Session_ID: Link to context                            │
│    ↓                                                        │
│  EXECUTE WORK                                              │
│  ├─ Develop/Fix/Enhance                                    │
│  ├─ Git commit with [TRK-ID]                              │
│  └─ Auto → CHANGES_LOG.csv                                │
│    ↓                                                        │
│  TEST (MANDATORY GATE 1)                                  │
│  ├─ Unit tests                                             │
│  ├─ Integration tests                                      │
│  ├─ Manual QA                                              │
│  └─ Result: Pass/Fail                                      │
│    ├─ Pass → Continue                                      │
│    └─ Fail → Rework required                              │
│    ↓                                                        │
│  RECORD TEST RESULT                                        │
│  ├─ Tested_By: AI or Human name                            │
│  ├─ Test_Result: Pass                                      │
│  ├─ Test_Date: Auto-timestamp                              │
│  └─ Status: Tested                                         │
│    ↓                                                        │
│  GOVERNANCE LINKING (GATES 2+3)                           │
│  ├─ COMPLIANCE.csv: Link to CMP-XXX (if applicable)       │
│  │  └─ Security → CMP-006, CMP-009                        │
│  │  └─ Data → CMP-008                                      │
│  │  └─ Audit → CMP-007                                     │
│  │  └─ Transmission → CMP-010                              │
│  │                                                         │
│  └─ RISK_REGISTER.csv: Link/Add risks (if applicable)     │
│     ├─ High-risk work → Add risk                           │
│     ├─ Security issues → Add risk                          │
│     └─ Link tracker to risk                                │
│    ↓                                                        │
│  COMPLETION (REQUIRES TEST PASS)                          │
│  ├─ Status: Complete                                       │
│  ├─ Governance Gate: Test_Result MUST = Pass             │
│  ├─ Compliance: All required links verified               │
│  └─ Risk: All risks tracked                                │
│    ↓                                                        │
│  FINALIZATION                                              │
│  ├─ End session                                            │
│  ├─ Record metrics                                         │
│  ├─ Auto → METRICS_HISTORY.csv                            │
│  └─ Auto → CHANGES_LOG.csv (immutable audit)              │
│    ↓                                                        │
│  OUTPUT: Complete HIPAA-Compliant Governance Trail        │
│  ├─ ✅ Work item tracked (TRACKERS)                        │
│  ├─ ✅ Development context (SESSIONS)                      │
│  ├─ ✅ Compliance verified (COMPLIANCE)                    │
│  ├─ ✅ Risks managed (RISK_REGISTER)                      │
│  ├─ ✅ Audit trail (CHANGES_LOG)                          │
│  └─ ✅ Metrics recorded (METRICS_HISTORY)                 │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

---

## 🔐 Ensuring Governance Compliance

### **Automated Enforcement**

The system AUTOMATICALLY enforces governance through **credctl.py CLI tool**:

```bash
# Trying to complete without test pass → REJECTED
$ credctl tracker complete --tracker-id TRK-001
❌ Error: Tracker TRK-001 has not passed testing
   Solution: Run tracker test first

# Pre-commit hook validation
$ git commit -m "Fix something"
Running pre-commit CSV validation...
❌ CSV validation failed: TRACKERS.csv has invalid data
   Fix CSV and try again

# Weekly compliance audit
$ credctl compliance coverage
Coverage: 75% (below target of 80%)
❌ Warning: Not enough compliance-linked trackers
   Action: Link more security features to compliance requirements

# Critical risk review
$ credctl risk list --severity Critical
5 critical risks found
⚠️ Action: All must be "Mitigating" or "Mitigated"
```

### **Manual Verification**

Weekly governance audit:

```bash
#!/bin/bash
echo "=== GOVERNANCE AUDIT ==="

# 1. No untested trackers
credctl tracker list --status Created
# Result: Should be empty (no untested trackers)

# 2. Compliance coverage ≥80%
credctl compliance coverage
# Result: Should be ≥80%

# 3. Critical risks tracked
credctl risk list --severity Critical
# Result: All should be "Mitigating" or "Mitigated"

# 4. All CSV files valid
credctl validate all
# Result: "All validations passed"

# 5. Session completion
credctl session list --status In_Progress
# Result: Should be empty (no dangling sessions)

echo "=== AUDIT COMPLETE ==="
```

---

## 📋 Key Differences: PROJECT_PLAN vs TRACKERS

| Aspect | PROJECT_PLAN.csv | TRACKERS.csv |
|--------|------------------|--------------|
| **Purpose** | Planned roadmap | One-off work |
| **Ownership** | PM/Leadership | Developers/QA |
| **Update Frequency** | Weekly | Daily |
| **Status Flow** | Planned → In Progress → Complete | Created → Tested → Complete |
| **Governance** | Basic tracking | 5-gate enforcement |
| **Test Requirement** | Not enforced | MANDATORY |
| **Compliance Linking** | Optional | Conditional (required for security) |
| **Risk Tracking** | At project level | Per-tracker |
| **Example** | AUTH-001, DOC-001 | TRK-20251110-001 |

---

## 🎓 Summary: The Complete Answer

### **WHERE**: TRACKERS.csv (with supporting COMPLIANCE, RISK, SESSIONS, CHANGES_LOG files)

### **HOW**:
1. Create tracker when one-off work identified
2. Execute work (tracked in git)
3. Test (mandatory governance gate)
4. Link compliance if applicable (governance gate)
5. Link risks if applicable (governance gate)
6. Complete tracker (only after test passes)
7. End session (audit trail finalized)

### **GOVERNANCE**:
1. **QA Validation Gate** - Must pass test before completion
2. **Compliance Linking** - Security/privacy work must link to HIPAA requirements
3. **Risk Management** - High-risk work tracked in risk register
4. **Session Context** - All work linked to development session for audit
5. **Immutable Audit Trail** - Complete CHANGES_LOG for HIPAA compliance

**Result: Zero untracked one-off work. Complete HIPAA-compliant governance.**

---

## 🚀 Getting Started

To track one-off work:

```bash
# 1. Start session
python scripts/credctl.py session start --type Development

# 2. Create tracker
python scripts/credctl.py tracker create --type Bug --title "Your title"

# 3. Do the work

# 4. Test and record
python scripts/credctl.py tracker test --result Pass

# 5. Link governance
python scripts/credctl.py tracker link-compliance --compliance-id CMP-006

# 6. Complete
python scripts/credctl.py tracker complete

# 7. End session
python scripts/credctl.py session end

# 8. Verify
python scripts/credctl.py validate all
```

---

## 📚 Complete Documentation

See the following files for detailed information:

1. **GOVERNANCE_README.md** - Full governance system reference
2. **GOVERNANCE_QUICKSTART.md** - 10-minute getting started guide
3. **GOVERNANCE_ONEOFF_TASKS_GUIDE.md** - Complete one-off tracking guide (you're reading this!)
4. **GOVERNANCE_COMPLETE_REFERENCE.md** - All tracking systems explained
5. **GOVERNANCE_ARCHITECTURE.md** - System architecture

---

**Bottom Line**: Your organization now has a complete governance system that:
- ✅ Tracks ALL one-off work (bugs, enhancements, fixes)
- ✅ Enforces QA validation with automated gates
- ✅ Ensures HIPAA compliance linkage
- ✅ Manages risks automatically
- ✅ Creates immutable audit trails
- ✅ Prevents governance bypass through CLI enforcement

No one-off work slips through untracked or untested! 🎉
