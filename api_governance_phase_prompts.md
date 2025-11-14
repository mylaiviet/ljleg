# CredentialMate Governance Phase Prompts (Execution Plan)

> Use this document to run the CredentialMate API Governance & Observability system step-by-step in Cursor, Claude Code, or other AI agent environments. Each phase prompt is self-contained and can be executed independently.

---

## Phase 0 – RepoAuditor (Retroactive Repository Analysis)

**Purpose:** Establish baseline visibility and traceability of all APIs, services, and connections.

**Compliance:** HIPAA 45 CFR 164.312(b), SOC 2 CC6.6

**Prompt:**
```yaml
type: code-analysis
agent: RepoAuditor
context: credentialmate
priority: high
goal: >
  Perform a full repository census of backend, frontend, and integrations to create an auditable API inventory.

tasks:
  - step: "Backend Route Census"
    actions:
      - Scan /backend/app/routers/**/*.py for @router decorators.
      - Extract endpoint path, method, auth, input/output schema, external dependencies, and owner.
      - Emit Prometheus metric credentialmate_api_census_total.
      - Output CSV to /GOVERNANCE/API_CENSUS_BACKEND.csv.

  - step: "Frontend API Call Census"
    actions:
      - Parse /frontend/src/**/*.ts(x) for fetch() or axios() calls.
      - Capture endpoint URL, method, credentials mode, error handling, caller component.
      - Output CSV to /GOVERNANCE/API_CENSUS_FRONTEND.csv.

  - step: "External Services Inventory"
    actions:
      - Identify AWS SDK (boto3) usage and third-party APIs.
      - List S3, SES, Bedrock, and any external REST/GraphQL clients.
      - Output CSV to /GOVERNANCE/SERVICE_DEPENDENCIES.csv.

  - step: "Auth & Token Mapping"
    actions:
      - Detect JWT, cookies, and refresh tokens across frontend/backend.
      - Document expiry, rotation, and secure storage.
      - Output /GOVERNANCE/AUTH_MAP.csv.

  - step: "Aggregate Master Map"
    actions:
      - Merge all census CSVs into /GOVERNANCE/API_CENSUS_MASTER.csv.
      - Generate JSON mirror at /observability/api_census.json.
```

---

## Phase 1 – GovernanceBuilder (Foundation)

**Purpose:** Establish contracts, local enforcement, and observability for traceability.

**Compliance:** HIPAA 45 CFR 164.312(b), SOC 2 CC7.2

**Prompt:**
```yaml
type: fullstack-development
agent: GovernanceBuilder
context: credentialmate
priority: critical
goal: >
  Create and validate OpenAPI contracts for each endpoint. Enforce local governance through pre-commit hooks and observability setup.

tasks:
  - step: "Contracts Setup"
    actions:
      - Create /contracts/{service}/{endpoint}.yaml for each FastAPI route.
      - Populate with method, path, input/output schema, auth_required, owner, version.
      - Validate YAML syntax.

  - step: "Pre-Commit Enforcement"
    actions:
      - Add .pre-commit-config.yaml to invoke scripts/run_api_governance_checklist.sh.
      - Ensure local installation with `pre-commit install`.

  - step: "Local Observability"
    actions:
      - Add TraceMiddleware to backend/app/middleware/logging.py.
      - Confirm Prometheus endpoint exposes credentialmate_api_requests_total.

  - step: "Validation"
    actions:
      - Run bash scripts/run_api_governance_checklist.sh.
      - Verify creation of /GOVERNANCE/API_REGISTRY.csv.
```

---

## Phase 2 – CodeOps (CI/CD Automation)

**Purpose:** Automate governance validation and security scanning within GitHub Actions.

**Compliance:** SOC 2 CC6.6, CC7.2

**Prompt:**
```yaml
type: devops-automation
agent: CodeOps
context: credentialmate
priority: high
goal: >
  Integrate governance validation into CI/CD pipeline using GitHub Actions, Prometheus metrics, and Trivy security scanning.

tasks:
  - step: "Add Workflow"
    actions:
      - Create .github/workflows/api-governance.yml.
      - Trigger on push/pull_request to master or develop.
      - Run governance checklist and emit metrics.

  - step: "Security Scanning"
    actions:
      - Integrate Trivy scan prior to governance validation.
      - Upload SARIF results to GitHub Security tab.

  - step: "Prometheus Pushgateway"
    actions:
      - Push governance metrics to Prometheus gateway after workflow completion.

  - step: "Alerting"
    actions:
      - Configure failure notifications via GitHub Actions comment or Slack.
```

---

## Phase 3 – TelemetryOps (Observability & Telemetry)

**Purpose:** Enable full observability across APIs, metrics, and audit logs.

**Compliance:** HIPAA 45 CFR 164.308(a)(1)(ii)(D), SOC 2 CC7.2

**Prompt:**
```yaml
type: observability-enhancement
agent: TelemetryOps
context: credentialmate
priority: high
goal: >
  Integrate Prometheus + Grafana dashboards and HIPAA audit logging to visualize API governance data.

tasks:
  - step: "Metrics Integration"
    actions:
      - Extend prometheus/prometheus.yml to include /metrics scrape target.
      - Expose credentialmate_governance_status_total and related metrics.

  - step: "Grafana Dashboard Setup"
    actions:
      - Create dashboards/governance.json for governance metrics.
      - Panels: Governance Status, Latency, CI/CD Runs, HIPAA Audit Summary.

  - step: "Audit Logging"
    actions:
      - Verify AuditLoggingMiddleware records governance events.
      - Confirm logs meet HIPAA 45 CFR 164.312(b) format requirements.
```

---

## Phase 4 – GovernanceGuardian (Continuous Governance & AI Enforcement)

**Purpose:** Ensure continuous compliance validation and AI-aware enforcement.

**Compliance:** HIPAA 45 CFR 164.312(b), SOC 2 CC6.6

**Prompt:**
```yaml
type: compliance-automation
agent: GovernanceGuardian
context: credentialmate
priority: highest
goal: >
  Implement continuous governance checks, AI-agent enforcement, and daily audit logging with Prometheus and SES alerts.

tasks:
  - step: "Daily Audit Script"
    actions:
      - Create scripts/lambda_daily_governance_audit.py.
      - Schedule AWS Lambda daily run to execute checklist and emit Prometheus metrics.

  - step: "AI Enforcement"
    actions:
      - Ensure AI agents (Cursor, Claude, etc.) invoke scripts/run_api_governance_checklist.sh before API code commits.

  - step: "Compliance Reporting"
    actions:
      - Log governance results to HIPAA Audit Log.
      - Send alert via AWS SES for any violations.

expected_outcome: >
  Continuous, auditable API governance with daily validation, AI alignment, and automated compliance evidence generation.
```

