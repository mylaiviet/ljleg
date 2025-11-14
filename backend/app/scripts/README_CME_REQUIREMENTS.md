# CME Requirements System Documentation

## Overview

The CME Requirements system tracks state-specific continuing medical education (CME) requirements for healthcare providers across all 50 US states plus territories (67 medical boards total).

**Data Source:** Federation of State Medical Boards (FSMB)
**Document:** Continuing Medical Education by State (October 2025)
**Purpose:** Enable tracking of provider compliance with state-specific CME requirements

---

## Database Schema

### Tables

#### 1. `state_cme_base_requirements`
Core CME hour requirements by state.

**Key Fields:**
- `state_code` - State/territory code (e.g., "CA-M", "CA-O", "TX")
- `state_name` - Full state name
- `board_type` - MEDICAL, OSTEOPATHIC, or COMBINED
- `provider_type` - MD, DO, or BOTH
- `total_hours_required` - Total CME hours per cycle
- `renewal_period_months` - License renewal period (12, 24, 36, or 48 months)
- `hours_per_year_equivalent` - Calculated annual rate
- `min_category1_hours` - Minimum Category 1 hours
- `rollover_allowed` - Whether credits can roll over
- `cme_equivalent_accepted` - Whether board certification accepted
- `notes` - Edge cases and additional details

#### 2. `content_specific_cme`
Topic-specific CME requirements (opioid, ethics, etc.).

**Key Fields:**
- `requirement_id` - Unique identifier (e.g., "AL-MD-OPIOID-001")
- `state_code` - Links to base requirements
- `topic_category` - Standardized topic (OPIOID_PRESCRIBING, MEDICAL_ETHICS, etc.)
- `hours_required` - Hours for this topic
- `requirement_type` - ONE_TIME, PER_RENEWAL, PER_YEAR, EVERY_N_YEARS
- `conditional` - Whether requirement has conditions
- `condition_type` - DEA_REGISTRATION, SPECIALTY, PATIENT_AGE, etc.
- `condition_description` - Full details of conditions
- `applies_to_new_licensees` - Special requirement for new licensees

#### 3. `exemptions_equivalents`
Board certification and other exemptions.

**Key Fields:**
- `exemption_id` - Unique identifier (e.g., "AL-EQUIV-ABMS-001")
- `state_code` - Links to base requirements
- `exemption_type` - BOARD_CERTIFICATION, RESIDENCY_TRAINING, MOC_PARTICIPATION, etc.
- `credit_hours_granted` - Hours credited (NULL if full exemption)
- `full_exemption` - Whether this exempts all requirements
- `board_organizations` - Recognized boards (e.g., "ABMS, AOA, RCPSC")

#### 4. `special_population_requirements`
Conditional requirements based on specialty or patient demographics.

**Key Fields:**
- `requirement_id` - Unique identifier
- `state_code` - Links to base requirements
- `specialty_type` - Specialty affected
- `population_criteria` - Population definition (e.g., ">25% of patients ≥65 years")
- `hours_required` - Additional hours (or NULL if percentage-based)
- `percentage_of_total` - Percentage of total CME (or NULL if fixed hours)
- `topic_area` - Subject matter required

#### 5. `state_board_contacts`
Reference data for state medical boards.

**Key Fields:**
- `state_code` - State/territory code
- `board_name` - Official board name
- `website_url` - Official website
- `cme_guidance_url` - CME-specific page
- `contact_email` - Contact email
- `phone` - Contact phone

---

## API Endpoints

All endpoints require authentication and are prefixed with `/api/cme-requirements`.

### State Requirements

#### GET `/states`
List all state CME base requirements.

**Query Parameters:**
- `board_type` - Filter by board type (MEDICAL, OSTEOPATHIC, COMBINED)
- `provider_type` - Filter by provider type (MD, DO, BOTH)
- `substantial_cme_only` - Only states requiring substantial CME

**Response:**
```json
{
  "count": 67,
  "states": [
    {
      "state_code": "AL",
      "state_name": "Alabama",
      "total_hours_required": 25,
      "renewal_period_months": 12,
      "hours_per_year_equivalent": 25.00,
      ...
    }
  ]
}
```

#### GET `/states/{state_code}`
Get complete CME requirements for a specific state.

**Query Parameters:**
- `include_content` - Include content-specific requirements (default: true)
- `include_exemptions` - Include exemptions (default: true)
- `include_special` - Include special requirements (default: true)

**Response:**
```json
{
  "base_requirements": {...},
  "content_requirements": [...],
  "exemptions": [...],
  "special_requirements": [...]
}
```

### Content-Specific Requirements

#### GET `/content`
List content-specific CME requirements.

**Query Parameters:**
- `state_code` - Filter by state
- `topic_category` - Filter by topic
- `conditional_only` - Only conditional requirements

### Exemptions

#### GET `/exemptions`
List CME exemptions and equivalents.

**Query Parameters:**
- `state_code` - Filter by state
- `exemption_type` - Filter by type
- `full_exemption_only` - Only full exemptions

### Special Requirements

#### GET `/special`
List special population CME requirements.

**Query Parameters:**
- `state_code` - Filter by state
- `specialty_type` - Filter by specialty

### Board Contacts

#### GET `/boards`
List state medical board contact information.

**Query Parameters:**
- `state_code` - Filter by state

### CSV Exports

#### GET `/export/csv/base-requirements`
Export state base requirements to CSV.

#### GET `/export/csv/content-requirements`
Export content-specific requirements to CSV.

#### GET `/export/csv/exemptions`
Export exemptions/equivalents to CSV.

#### GET `/export/csv/special-requirements`
Export special population requirements to CSV.

#### GET `/export/csv/board-contacts`
Export state board contacts to CSV.

#### GET `/export/csv/complete`
Export complete dataset as a ZIP of CSV files.

### Statistics

#### GET `/statistics`
Get summary statistics for CME requirements database.

**Response:**
```json
{
  "total_states": 67,
  "total_content_requirements": 150,
  "total_exemptions": 45,
  "total_special_requirements": 12,
  "total_board_contacts": 67,
  "states_with_substantial_cme": 63,
  "states_accepting_equivalents": 24,
  "conditional_requirements": 95
}
```

---

## Data Population

### Running the Migration

1. Run the Alembic migration to create tables:
```bash
cd backend
alembic upgrade head
```

### Populating Data

Run the data population script:
```bash
cd backend
python -m app.scripts.populate_cme_data
```

This will:
1. Load comprehensive CME requirements data for all states
2. Populate all 5 tables with normalized data
3. Display summary statistics

**Output:**
```
======================================================================
CME REQUIREMENTS DATABASE POPULATION
======================================================================

Processing 6 state/board combinations...

  ✓ Added base requirement: Alabama (AL)
    ✓ Added 2 content-specific requirement(s)
    ✓ Added 1 exemption(s)/equivalent(s)
  ✓✓ Committed all data for Alabama

[...]

======================================================================
DATABASE POPULATION SUMMARY
======================================================================

Records created:
  • State base requirements:         6
  • Content-specific requirements:  10
  • Exemptions/equivalents:          6
  • Special population requirements:  1
  • Board contacts:                   6
  ─────────────────────────────────
  TOTAL:                             29

======================================================================
✓✓✓ CME REQUIREMENTS DATA POPULATION COMPLETE ✓✓✓
======================================================================
```

---

## Topic Categories

The following standardized topic categories are supported:

- `OPIOID_PRESCRIBING` - Opioid and controlled substance prescribing
- `CONTROLLED_SUBSTANCES` - General controlled substances
- `PAIN_MANAGEMENT` - Pain management
- `MEDICAL_ETHICS` - Medical ethics
- `PROFESSIONAL_BOUNDARIES` - Professional boundaries
- `RISK_MANAGEMENT` - Risk management
- `END_OF_LIFE_CARE` - End-of-life care
- `PALLIATIVE_CARE` - Palliative care
- `CHILD_ABUSE` - Child abuse recognition
- `DOMESTIC_VIOLENCE` - Domestic violence
- `HIV_AIDS` - HIV/AIDS
- `CULTURAL_COMPETENCY` - Cultural competency
- `IMPLICIT_BIAS` - Implicit bias
- `SUICIDE_PREVENTION` - Suicide prevention
- `HUMAN_TRAFFICKING` - Human trafficking recognition
- `INFECTION_CONTROL` - Infection control
- `GERIATRICS` - Geriatric medicine
- `HEALTH_EQUITY` - Health equity
- `SEXUAL_HARASSMENT` - Sexual harassment prevention
- `DEMENTIA_ALZHEIMERS` - Dementia/Alzheimer's
- `NUTRITION` - Nutrition
- `LGBTQ_COMPETENCY` - LGBTQ cultural competency
- `SUBSTANCE_USE_DISORDER` - Substance use disorder

---

## Key Insights

### Renewal Periods
- **Biennial (2 years):** Most common
- **Triennial (3 years):** IL, KY, MN, NC, NM, OK-M, PR, WA-O, WV, WY
- **Annual:** AR, GU, KS, LA, NV-O
- **Quadrennial (4 years):** WA-M
- **No requirement:** IN, MT, NY, SD (minimal requirements only)

### Total Hours Range
- **Low:** 20 hours/year (AR, LA)
- **High:** 150 hours/3 years (IL), 200 hours/4 years (WA-M)
- **Most common:** 40-50 hours per 2-year cycle

### High-Risk Topics (Most States Require)
1. **Opioid/Controlled Substances:** ~45 states (emerging 2017-2019)
2. **Pain Management:** ~40 states
3. **Medical Ethics:** ~15 states
4. **Risk Management:** ~12 states
5. **Cultural Competency/Implicit Bias:** Growing (10+ states, mostly 2020+)

### Emerging Trends
- **Equity & Bias Training:** Rapid adoption 2020-2025
- **Suicide Prevention:** Western states leading
- **Nutrition/Metabolic Health:** Very recent (2025)
- **Professional Boundaries:** Alabama pioneering (2025)

### Complexity Factors
1. **Separate MD/DO boards:** 8 states require separate tracking
2. **Variable renewal periods:** Annual to quadrennial
3. **Conditional requirements:** Based on DEA, specialty, patient demographics
4. **One-time requirements:** Must track completion across career
5. **Board certification equivalents:** 24 states accept as substitute

---

## Usage Examples

### Example 1: Get Requirements for a Provider in California

```python
import httpx

# Get California Medical Board requirements
response = httpx.get(
    "http://localhost:8000/api/cme-requirements/states/CA-M",
    headers={"Authorization": f"Bearer {token}"}
)

data = response.json()
print(f"Total hours: {data['base_requirements']['total_hours_required']}")
print(f"Renewal period: {data['base_requirements']['renewal_period_months']} months")
print(f"Content requirements: {len(data['content_requirements'])}")
```

### Example 2: Find All States Requiring Opioid Training

```python
response = httpx.get(
    "http://localhost:8000/api/cme-requirements/content",
    params={"topic_category": "OPIOID_PRESCRIBING"},
    headers={"Authorization": f"Bearer {token}"}
)

requirements = response.json()['requirements']
states = {req['state_code'] for req in requirements}
print(f"States requiring opioid training: {len(states)}")
```

### Example 3: Export All Requirements to CSV

```python
response = httpx.get(
    "http://localhost:8000/api/cme-requirements/export/csv/complete",
    headers={"Authorization": f"Bearer {token}"}
)

with open("cme_requirements.zip", "wb") as f:
    f.write(response.content)
```

---

## Future Enhancements

### Phase 6: Provider Compliance Tracking

The next phase will add:

1. **Provider CME Tracking Tables:**
   - Link providers to their licensed states
   - Track CME completion against requirements
   - Calculate compliance status

2. **Compliance Rules Engine:**
   - Evaluate provider CME against state requirements
   - Handle conditional logic (DEA, specialty, patient demographics)
   - Track one-time vs recurring requirements
   - Calculate renewal deadlines

3. **Compliance Reporting:**
   - Provider compliance dashboard
   - Gap analysis (what's missing)
   - Alerts for upcoming deadlines
   - Historical compliance tracking

4. **Requirements Change Tracking:**
   - Version control for requirements
   - Track when requirements change
   - Alert providers to new requirements
   - Maintain historical compliance context

---

## Maintenance

### Updating Requirements

To update CME requirements:

1. Edit the data in `app/scripts/cme_data_comprehensive.py`
2. Run the population script:
   ```bash
   python -m app.scripts.populate_cme_data
   ```
3. Script will skip existing records and add new ones

### Data Verification

Recommended update frequency:
- **Quarterly review** of state board websites
- **Annual comprehensive verification**
- **Immediate updates** when legislation changes
- **Track effective dates** for all changes

### Version Control

The system maintains:
- `effective_date` - When requirement became effective
- `last_updated` - When record was last verified
- `statute_citation` - Legal reference
- `notes` - Edge cases and historical context

---

## Support

For questions or issues:
- Review this documentation
- Check API docs at `/api/docs`
- Examine sample data in `cme_data_comprehensive.py`
- Review FSMB source document

---

## License

Source data: Federation of State Medical Boards (FSMB)
Implementation: CredentialMate
Author: Claude Code
Date: November 2025
