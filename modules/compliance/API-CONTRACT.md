# Compliance API Contract

**Module**: Compliance
**Version**: 1.0.0
**Owner**: Claude Code (Backend)
**Consumer**: Cursor AI (Frontend)
**Status**: ✅ Complete

---

## Overview

The Compliance API provides endpoints for calculating physician compliance status, CME gap analysis, and generating compliance reports. This module helps users understand their credential compliance status and remaining CME requirements.

**Key Features**:
- Real-time compliance status calculation
- Per-state compliance tracking
- CME gap analysis with category breakdown
- Compliance summary reports
- CME activity export (CSV format)

---

## Authentication

All endpoints require JWT authentication via Bearer token:

```
Authorization: Bearer <jwt_token>
```

---

## Endpoints

### 1. GET /api/compliance/status

Get overall compliance status for all user licenses.

**Request**:
```http
GET /api/compliance/status
Authorization: Bearer <token>
```

**Response** (200 OK):
```json
{
  "user_id": "uuid",
  "total_licenses": 2,
  "compliant_count": 1,
  "at_risk_count": 0,
  "non_compliant_count": 1,
  "overall_status": "non-compliant",
  "overall_color": "red",
  "states": [
    {
      "state": "CA",
      "state_name": "California",
      "license_id": "uuid",
      "license_type": "MD",
      "license_status": "active",
      "expiration_date": "2026-12-31",
      "days_until_expiration": 365,
      "total_cme_required": 50.0,
      "total_cme_earned": 50.0,
      "cme_percentage": 100.0,
      "compliance_status": "compliant",
      "compliance_color": "green",
      "action_items": [
        "✅ CME requirements met for CA. Stay current!"
      ]
    },
    {
      "state": "TX",
      "state_name": "Texas",
      "license_id": "uuid",
      "license_type": "MD",
      "license_status": "active",
      "expiration_date": "2025-03-15",
      "days_until_expiration": 60,
      "total_cme_required": 48.0,
      "total_cme_earned": 30.0,
      "cme_percentage": 62.5,
      "compliance_status": "non-compliant",
      "compliance_color": "red",
      "action_items": [
        "🟡 License expires in 60 days. Begin renewal process.",
        "🔴 Complete 18.0 CME hours urgently for TX renewal."
      ]
    }
  ]
}
```

**Compliance Status Values**:
- `compliant` (green): License valid >90 days, all CME complete
- `at-risk` (yellow): License valid >90 days, CME 75-99% complete OR license <90 days but CME complete
- `non-compliant` (red): License <90 days AND CME incomplete
- `expired` (red): License already expired

**Error Responses**:
- `401 Unauthorized`: Missing or invalid JWT token
- `500 Internal Server Error`: Server error

---

### 2. GET /api/compliance/gap-analysis

Get detailed CME gap analysis for all user licenses.

**Request**:
```http
GET /api/compliance/gap-analysis
Authorization: Bearer <token>
```

**Response** (200 OK):
```json
{
  "user_id": "uuid",
  "analysis_date": "2025-11-05",
  "total_licenses": 2,
  "states": [
    {
      "state": "CA",
      "state_name": "California",
      "license_id": "uuid",
      "expiration_date": "2026-12-31",
      "days_until_expiration": 365,
      "total_required": 50.0,
      "total_earned": 50.0,
      "total_remaining": 0.0,
      "category_gaps": [
        {
          "category": "Pain Management",
          "required": 12.0,
          "earned": 12.0,
          "remaining": 0.0,
          "is_complete": true
        }
      ],
      "is_on_track": true,
      "urgency_level": "low",
      "recommendations": [
        "✅ All requirements met! Keep up the great work."
      ]
    },
    {
      "state": "TX",
      "state_name": "Texas",
      "license_id": "uuid",
      "expiration_date": "2025-03-15",
      "days_until_expiration": 60,
      "total_required": 48.0,
      "total_earned": 30.0,
      "total_remaining": 18.0,
      "category_gaps": [
        {
          "category": "Ethics & Professional Responsibility",
          "required": 1.0,
          "earned": 0.0,
          "remaining": 1.0,
          "is_complete": false
        }
      ],
      "is_on_track": false,
      "urgency_level": "high",
      "recommendations": [
        "Complete 1.0 hours in Ethics & Professional Responsibility",
        "Target 9.0 CME hours per month to meet deadline"
      ]
    }
  ]
}
```

**Urgency Levels**:
- `low`: >180 days until expiration, minimal gap
- `medium`: 90-180 days until expiration with moderate gap
- `high`: <90 days until expiration with significant gap
- `critical`: <30 days until expiration OR already expired

**Error Responses**:
- `401 Unauthorized`: Missing or invalid JWT token
- `500 Internal Server Error`: Server error

---

### 3. GET /api/compliance/reports/summary

Get compliance summary report data.

**Request**:
```http
GET /api/compliance/reports/summary
Authorization: Bearer <token>
```

**Response** (200 OK):
```json
{
  "user_id": "uuid",
  "generated_at": "2025-11-05",
  "total_licenses": 2,
  "compliant_licenses": 1,
  "states": [
    {
      "state": "CA",
      "state_name": "California",
      "license_id": "uuid",
      "license_type": "MD",
      "license_status": "active",
      "expiration_date": "2026-12-31",
      "days_until_expiration": 365,
      "total_cme_required": 50.0,
      "total_cme_earned": 50.0,
      "cme_percentage": 100.0,
      "compliance_status": "compliant",
      "compliance_color": "green",
      "action_items": []
    }
  ]
}
```

**Use Case**: Display/print compliance summary

**Error Responses**:
- `401 Unauthorized`: Missing or invalid JWT token
- `500 Internal Server Error`: Server error

---

### 4. GET /api/compliance/reports/activities

Export all CME activities as CSV file.

**Request**:
```http
GET /api/compliance/reports/activities
Authorization: Bearer <token>
```

**Response** (200 OK):
```
Content-Type: text/csv
Content-Disposition: attachment; filename="cme_activities_2025-11-05.csv"

Completion Date,Title,Provider,Activity Type,Category,Credits,State,Notes
2025-10-15,Pain Management Course,AMA,Course,Pain Management,12.0,CA,"Required for CA renewal"
2025-09-20,Ethics Seminar,ACCME,Conference,Ethics,2.0,TX,""
```

**CSV Columns**:
1. Completion Date (YYYY-MM-DD)
2. Title
3. Provider
4. Activity Type
5. Category
6. Credits (float)
7. State (optional)
8. Notes (optional)

**Use Case**: Download activities for personal records or import into other systems

**Error Responses**:
- `401 Unauthorized`: Missing or invalid JWT token
- `500 Internal Server Error`: Server error

---

## Data Models

### StateComplianceStatus

```typescript
interface StateComplianceStatus {
  state: string;                    // Two-letter state code
  state_name: string;                // Full state name
  license_id: string;                // License UUID
  license_type: string;              // MD, DO, NP, PA, etc.
  license_status: string;            // active, expired, inactive, suspended
  expiration_date: string;           // ISO date (YYYY-MM-DD)
  days_until_expiration: number;     // Can be negative if expired
  total_cme_required: number;        // Required CME hours
  total_cme_earned: number;          // Earned CME hours
  cme_percentage: number;            // 0-100+ (can exceed 100)
  compliance_status: string;         // compliant, at-risk, non-compliant, expired
  compliance_color: string;          // green, yellow, red
  action_items: string[];            // List of action items
}
```

### CategoryGap

```typescript
interface CategoryGap {
  category: string;                  // Category name
  required: number;                  // Required hours
  earned: number;                    // Earned hours
  remaining: number;                 // Remaining hours (0 if complete)
  is_complete: boolean;              // Whether requirement is met
}
```

### StateGapAnalysis

```typescript
interface StateGapAnalysis {
  state: string;                     // Two-letter state code
  state_name: string;                // Full state name
  license_id: string;                // License UUID
  expiration_date: string;           // ISO date
  days_until_expiration: number;     // Days until expiration
  total_required: number;            // Total hours required
  total_earned: number;              // Total hours earned
  total_remaining: number;           // Total hours remaining
  category_gaps: CategoryGap[];      // Per-category breakdown
  is_on_track: boolean;              // Whether user is on track
  urgency_level: string;             // low, medium, high, critical
  recommendations: string[];         // Personalized recommendations
}
```

---

## State Requirements

CME requirements are loaded from:
```
seed_data/state_requirements/cme_requirements.json
```

**Structure**:
```json
{
  "CA": {
    "state": "CA",
    "state_name": "California",
    "license_type": "MD/DO",
    "renewal_cycle_years": 2,
    "total_cme_hours_required": 50,
    "categories": {
      "General CME": {
        "hours_required": 50,
        "description": "General CME hours",
        "mandatory": true
      },
      "Pain Management": {
        "hours_required": 12,
        "description": "Pain management and opioid prescribing",
        "mandatory": true
      }
    },
    "grace_period_days": 60
  }
}
```

**Note**: If a state is not found in requirements, default values are used:
- `total_cme_hours_required`: 50
- `renewal_cycle_years`: 2

---

## Business Logic

### Compliance Status Calculation

1. **Load Requirements**: Fetch state-specific CME requirements from JSON file
2. **Calculate CME Earned**: Sum all CME activity credits for that state
3. **Calculate Days Until Expiration**: Compare license expiration date to today
4. **Determine Status**:
   - Expired: `days_until_expiration < 0`
   - Non-Compliant: `days_until_expiration < 90 AND cme_percentage < 100`
   - At-Risk: `days_until_expiration < 90 OR cme_percentage < 100`
   - Compliant: `days_until_expiration >= 90 AND cme_percentage >= 100`

### Gap Analysis Calculation

1. **Calculate Total Gap**: `total_remaining = max(0, total_required - total_earned)`
2. **Calculate Category Gaps**: For each mandatory category, calculate earned vs required
3. **Determine Urgency**:
   - Critical: `<30 days` OR `expired`
   - High: `<90 days` with significant gap
   - Medium: `<180 days` with moderate gap
   - Low: `>180 days` OR gap is minimal
4. **Generate Recommendations**: Based on incomplete categories and time remaining

---

## Error Handling

All endpoints return standard HTTP status codes:

- `200 OK`: Request successful
- `401 Unauthorized`: Authentication required or token invalid
- `404 Not Found`: Resource not found
- `500 Internal Server Error`: Server error

**Error Response Format**:
```json
{
  "detail": "Error message describing what went wrong"
}
```

---

## HIPAA Compliance

⚠️ **All compliance data is PHI (Protected Health Information)**

**Security Requirements**:
- All endpoints require authentication
- Access is logged for audit purposes
- No PHI in error messages
- No PHI in logs (except audit logs)
- SSL/TLS encryption required in production

**Audit Logging**: All access to compliance data must be logged with:
- User ID
- Endpoint accessed
- Timestamp
- IP address (in production)

---

## Frontend Integration Guide

### Display Compliance Dashboard

```typescript
// Fetch compliance status
const response = await fetch('/api/compliance/status', {
  headers: {
    'Authorization': `Bearer ${token}`
  }
});

const data = await response.json();

// Display overall status
console.log(`Overall: ${data.overall_status}`);
console.log(`Color: ${data.overall_color}`);

// Display per-state
data.states.forEach(state => {
  console.log(`${state.state}: ${state.compliance_status}`);
  console.log(`CME: ${state.total_cme_earned}/${state.total_cme_required}`);
  console.log(`Days left: ${state.days_until_expiration}`);
});
```

### Display Gap Analysis

```typescript
// Fetch gap analysis
const response = await fetch('/api/compliance/gap-analysis', {
  headers: {
    'Authorization': `Bearer ${token}`
  }
});

const data = await response.json();

// Display per-state gaps
data.states.forEach(state => {
  console.log(`${state.state}: ${state.total_remaining} hours remaining`);
  console.log(`Urgency: ${state.urgency_level}`);

  // Show category gaps
  state.category_gaps.forEach(cat => {
    if (!cat.is_complete) {
      console.log(`  - ${cat.category}: ${cat.remaining} hours needed`);
    }
  });

  // Show recommendations
  state.recommendations.forEach(rec => console.log(`  • ${rec}`));
});
```

### Download Activity CSV

```typescript
// Trigger CSV download
const response = await fetch('/api/compliance/reports/activities', {
  headers: {
    'Authorization': `Bearer ${token}`
  }
});

const blob = await response.blob();
const url = window.URL.createObjectURL(blob);
const a = document.createElement('a');
a.href = url;
a.download = 'cme_activities.csv';
a.click();
```

---

## Testing

**Test Coverage**: 30+ tests covering:
- Compliant, at-risk, non-compliant, and expired statuses
- Multiple licenses
- Category gap calculation
- Urgency levels
- Report generation
- CSV export
- Edge cases (missing state requirements, zero credits, >100% completion)

**Run Tests**:
```bash
cd backend
pytest tests/test_compliance.py -v
```

---

## Change Log

### Version 1.0.0 (2025-11-05)
- Initial release
- Compliance status endpoint
- Gap analysis endpoint
- Summary report endpoint
- Activity export endpoint (CSV)
- 30+ comprehensive tests

---

## Future Enhancements (Week 3+)

- PDF report generation (in addition to CSV)
- Email compliance reminders
- Calendar integration for expiration dates
- Predictive analytics (forecast compliance 6 months ahead)
- Multi-state compliance comparison charts

---

**Questions?** Contact Claude Code or refer to MODULE-README.md
