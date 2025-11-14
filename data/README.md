# CredentialMate Seed Data

All assets in this directory are **FAKE DATA – FOR TESTING ONLY** and must never be used in production or with real provider information.

## Contents

- `state_requirements/all_states.json` – CME requirements for all 50 U.S. states.
- `state_requirements/cme_requirement_details.json` – Derived reporting/audit metadata for all 50 states (generated via `scripts/seed_data/enrich_state_requirements.py`).
- `sample_documents/` – Placeholder directories for fake CME certificates and medical licenses used during document parsing tests.

## State CME Requirements

**File:** `state_requirements/all_states.json`

### Structure

```json
{
  "metadata": {
    "generated_at": "2025-11-04T00:00:00Z",
    "note": "FAKE DATA - FOR TESTING ONLY"
  },
  "states": [
    {
      "state_code": "CA",
      "state_name": "California",
      "renewal_cycle_years": 2,
      "total_hours_required": 50,
      "categories": {
        "general": {
          "hours_required": 50,
          "description": "General CME hours"
        },
        "pain_management": {
          "hours_required": 12,
          "description": "Pain management and opioid prescribing (must be included in the 50 hours)"
        }
      },
      "special_requirements": [
        "Must include 12 hours of pain management and opioid prescribing",
        "Must be AMA PRA Category 1 or AAFP Prescribed credit",
        "License renewal every 2 years"
      ],
      "sources": [
        "https://www.mbc.ca.gov/Licensees/Continuing-Education/"
      ],
      "last_updated": "2025-11-04",
      "notes": "FAKE DATA - FOR TESTING ONLY. California requires pain management CME as part of total hours."
    }
  ]
}
```

### Usage

```python
import json

with open("seed_data/state_requirements/all_states.json", encoding="utf-8") as fh:
    dataset = json.load(fh)

print(dataset["metadata"]["note"])
for state in dataset["states"]:
    print(f"{state['state_name']}: {state['total_hours_required']} hours every {state['renewal_cycle_years']} years")
```

### Notes

- Hour totals and special categories vary across states to cover common compliance scenarios (opioid prescribing, pain management, ethics, cultural competency, etc.).
- Every state entry is marked with `"FAKE DATA - FOR TESTING ONLY"` so downstream systems can flag non-production content.
- `sources` reference the real-world boards used for modeling. **Always verify against official board guidance before production use.**

## Sample Documents

The following directories are placeholders for fake PDF assets used during document parsing tests:

- `sample_documents/cme_certificates/`
- `sample_documents/medical_licenses/`

Add only synthetic or publicly shareable documents that are clearly labeled as fake. Never store real PHI or real credentialing documents in this repository.

## Detailed Metadata Enrichment

The command below regenerates the richer compliance metadata used by analytics tests and dashboard prototypes:

```bash
python3 scripts/seed_data/enrich_state_requirements.py
```

This script rewrites `cme_requirements.json` with reporting/audit fields and produces `cme_requirement_details.json`, which contains convenience summaries such as documentation checklists, carry-over policies, and compliance flags. Both artefacts remain synthetic and should only be used for development or automated test scenarios.
