
# Phase 0: RepoAuditor - Master Census Summary

**Generated:** 2025-11-12 17:07:12 UTC

## Overview

| Metric | Count |
|--------|-------|
| Backend API Endpoints | 81 |
| Frontend API Calls | 43 |
| External Services | 34 |
| Auth Mechanisms | 5 |

## Backend API Endpoints

| Category | Count |
|----------|-------|
| Authenticated (yes) | 58 |
| Public (no) | 23 |

**Modules:**
- cme_requirements: 13 endpoints
- governance: 11 endpoints
- compliance: 10 endpoints
- admin: 9 endpoints
- auth: 6 endpoints
- documents: 6 endpoints
- upload: 5 endpoints
- licenses: 5 endpoints
- cme: 5 endpoints
- delegation: 4 endpoints
- password_reset: 3 endpoints
- settings: 2 endpoints
- system: 2 endpoints

## Frontend API Calls

**Total Calls:** 43
**Error Handling Coverage:** 43/43 (100%)

## External Services

| Type | Count |
|------|-------|
| Critical | 17 |
| HIPAA Compliant | 33 |
| SOC2 Compliant | 0 |

## Authentication

| Status | Count |
|--------|-------|
| Implemented | 0 |
| Missing | 0 |
| HIPAA Compliant | 5 |

## Compliance Status

- HIPAA 45 CFR 164.312(b): DOCUMENTED
- SOC2 CC6.6: DOCUMENTED

## Files Generated

1. **governance/API_CENSUS_BACKEND.csv** - 81 backend endpoints
2. **governance/API_CENSUS_FRONTEND.csv** - 43 frontend API calls
3. **governance/EXTERNAL_SERVICES_INVENTORY.csv** - 34 external services
4. **governance/AUTH_MAP.csv** - 5 authentication mechanisms
5. **governance/API_CENSUS_MASTER.csv** - Master denormalized census
6. **governance/api_census_master.json** - Master JSON mirror

## Next Steps

- Phase 1: Create API contracts for each endpoint
- Phase 2: Integrate into CI/CD governance validation
- Phase 3: Set up observability and monitoring
- Phase 4: Implement continuous governance checks
