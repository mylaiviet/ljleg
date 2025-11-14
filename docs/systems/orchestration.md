# CredentialMate Orchestration System

## Overview

The CredentialMate Orchestration System is a comprehensive CSV-first automation framework that provides:

- **Unified CLI** (`credctl`) for all orchestration operations
- **Phase-based automation** (Phases 0-6) for systematic execution
- **CSV tracking** for sessions, tasks, issues, and knowledge
- **Schema validation** to ensure data integrity
- **CI/CD integration** with GitHub Actions
- **Dashboard generation** for observability

## Quick Start

### Installation

```bash
# Install orchestration dependencies
pip install -r requirements.txt

# Install pre-commit hooks (optional)
pre-commit install
```

### Basic Usage

```bash
# Display CLI version
python scripts/credctl.py version

# Start a new session
python scripts/credctl.py session start --type Development --agent "YourName" --summary "Working on feature X"

# Validate all CSV files
python scripts/credctl.py validate all

# Run full orchestration (all phases)
python scripts/credctl.py runphases

# Generate dashboard
python scripts/credctl.py report dashboard

# Check system health
python scripts/credctl.py health check
```

## Architecture

### Directory Structure

```
CredentialMate/
├── scripts/
│   ├── credctl.py              # Main CLI entry point
│   ├── core/                   # Core utilities
│   │   ├── csv_utils.py        # CSV operations
│   │   ├── logger.py           # Session logging
│   │   ├── schema_validator.py # Schema validation
│   │   └── validation.py       # Type & FK validation
│   ├── cli/                    # CLI subcommands
│   │   ├── sessions.py
│   │   ├── tasks.py
│   │   ├── issues.py
│   │   ├── knowledge.py
│   │   ├── validate.py
│   │   ├── audit.py
│   │   ├── health.py
│   │   └── reports.py
│   ├── bootstrap/              # Phase 0-1
│   ├── maintenance/            # Phases 2-3, 5
│   ├── qa/                     # Phase 4
│   ├── dashboard/              # Phase 6
│   └── orchestration/
│       └── PHASE_RUNNER.py     # Master orchestrator
├── .orchestration/             # CSV data files
│   ├── SESSIONS.csv
│   ├── PROJECT_PLAN.csv
│   ├── TASK_LOG.csv
│   ├── ISSUES_LOG.csv
│   ├── CHANGES_LOG.csv
│   ├── KNOWLEDGE_BASE.csv
│   └── AUTOMATION_LOG.csv
├── operations/schemas/
│   └── SCHEMA_DEFINITIONS.yaml # CSV schemas
└── .github/workflows/          # CI/CD automation
    ├── csv-validation.yml
    ├── security-audit.yml
    ├── weekly-health-check.yml
    ├── progress-dashboard.yml
    └── full-orchestration.yml
```

### CSV Schema

All CSV files follow schemas defined in [operations/schemas/SCHEMA_DEFINITIONS.yaml](../../operations/schemas/SCHEMA_DEFINITIONS.yaml).

Key CSV files:
- **SESSIONS.csv** - Tracks all orchestration sessions
- **PROJECT_PLAN.csv** - Master project plan and tasks
- **TASK_LOG.csv** - Append-only task change log
- **ISSUES_LOG.csv** - Issue tracking
- **CHANGES_LOG.csv** - Major code changes
- **KNOWLEDGE_BASE.csv** - Lessons learned and patterns
- **AUTOMATION_LOG.csv** - Automated phase execution log

## CLI Commands

### Session Management

```bash
# Start a session
credctl session start --type Development --agent "Claude Code" --summary "Implementing feature"

# End a session
credctl session end --session-id 20251108-143000 --summary "Feature complete" --status Complete

# List sessions
credctl session list --limit 10 --status In_Progress

# View session details
credctl session info 20251108-143000
```

### Task Management

```bash
# Log a task
credctl task log --task-id CLI-001 --plan-id AUTH-001 --description "Create CLI framework"

# List tasks
credctl task list --limit 20 --status "In Progress"
```

### Issue Tracking

```bash
# Log an issue
credctl issue log --issue-id ISSUE-100 --severity High --category Bug --description "Auth failure"

# List issues
credctl issue list --severity Critical --status Open
```

### Knowledge Base

```bash
# Add knowledge entry
credctl knowledge add --kb-id KB-050 --category Pattern --problem "Rate limiting" --solution "Use exponential backoff"

# Search knowledge base
credctl knowledge search "authentication" --category Pattern

# List knowledge entries
credctl knowledge list --limit 10
```

### Validation

```bash
# Validate all CSV files
credctl validate all

# Validate specific CSV file
credctl validate csv .orchestration/SESSIONS.csv SESSIONS

# Validate guardrails
credctl validate guardrails
```

### Audit & Security

```bash
# Run security audit
credctl audit security

# Run code quality checks
credctl audit code-quality

# Check dependencies for vulnerabilities
credctl audit dependencies
```

### Health Checks

```bash
# Check system health
credctl health check

# Display repository statistics
credctl health stats
```

### Reports

```bash
# Generate dashboard
credctl report dashboard

# Export comprehensive report
credctl report export --output report.json --format json

# Generate session summary
credctl report session-summary 20251108-143000
```

### Phase Orchestration

```bash
# Run all phases (0-6)
credctl runphases

# Run specific phase range
credctl runphases --from-phase 2 --to-phase 4

# Dry run (show what would be executed)
credctl runphases --from-phase 0 --to-phase 6 --dry-run

# Run bootstrap + Phase 1 automation
credctl auto
```

## Phase System

The orchestration system consists of 7 phases executed sequentially:

### Phase 0: Bootstrap Validator
**Script:** `scripts/bootstrap/validate_structure.py`
- Validates repository structure
- Checks required directories and files
- Verifies CSV schemas exist
- Auto-triggers Phase 1 on success

### Phase 1: Auto-Orchestration Launcher
**Script:** `scripts/bootstrap/launch_phase1.py`
- Creates/validates CSV schemas
- Scaffolds CLI structure
- Logs automation event
- Triggers validation checks

### Phase 2: Documentation Cleanup
**Script:** `scripts/maintenance/cleanup_docs.py`
- Archives old documentation
- Removes duplicates
- Standardizes formatting

### Phase 3: Archive & Compression
**Script:** `scripts/maintenance/archive_old_entries.py`
- Archives completed tasks/issues
- Compresses old logs
- Maintains retention policy (90 days)

### Phase 4: Code & Quality Audit
**Script:** `scripts/qa/run_code_audit.py`
- Runs code quality checks (flake8, mypy)
- Security scanning (Bandit)
- Generates audit report

### Phase 5: Workspace Restructuring
**Script:** `scripts/maintenance/restructure_workspace.py`
- Reorganizes files as needed
- Updates references
- Validates structure

### Phase 6: Dashboard & Observability
**Script:** `scripts/dashboard/generate_dashboard.py`
- Generates HTML dashboard
- Creates progress reports
- Updates observability metrics

### Running Phases

```bash
# Run all phases
python scripts/orchestration/PHASE_RUNNER.py

# Run specific phases
python scripts/orchestration/PHASE_RUNNER.py --from-phase 0 --to-phase 3

# Via CLI
python scripts/credctl.py runphases --from-phase 2 --to-phase 6
```

## CI/CD Workflows

### 1. CSV Validation
**File:** `.github/workflows/csv-validation.yml`
**Triggers:** Push, PR, Daily schedule
- Validates CSV schemas
- Checks foreign key integrity
- Validates governance rules

### 2. Security Audit
**File:** `.github/workflows/security-audit.yml`
**Triggers:** Push, PR, Weekly schedule
- Bandit security scan
- Safety vulnerability check
- Trivy container scanning
- Credential exposure check

### 3. Weekly Health Check
**File:** `.github/workflows/weekly-health-check.yml`
**Triggers:** Weekly on Monday
- Repository size check
- Large file detection
- Duplicate file analysis
- Branch staleness check
- Creates GitHub issue on failure

### 4. Progress Dashboard
**File:** `.github/workflows/progress-dashboard.yml`
**Triggers:** Every 6 hours, Push to master
- Generates HTML dashboard
- Updates progress reports
- Commits changes automatically

### 5. Full Orchestration
**File:** `.github/workflows/full-orchestration.yml`
**Triggers:** Weekly, Manual dispatch
- Runs all phases (0-6)
- Logs automation events
- Creates GitHub issues on success/failure
- Commits orchestration results

## Pre-commit Hooks

Automated validation before each commit:

```bash
# Install hooks
pre-commit install

# Run manually
pre-commit run --all-files

# Update hooks
pre-commit autoupdate
```

Hooks included:
- CSV schema validation
- Security audit (secrets check)
- Python code formatting (Black, isort)
- Style checking (flake8)
- File quality checks
- Markdown quality

## Schema Validation

CSV files must conform to schemas defined in `SCHEMA_DEFINITIONS.yaml`:

```yaml
SESSIONS:
  columns:
    Session_ID:
      type: string
      pattern: "^(HIST-)?\\d{8}-\\d{6}(-\\d{3})?$"
      required: true
      primary_key: true
```

Validation checks:
- **Type validation** - Ensures correct data types
- **Pattern matching** - Regex validation for formats
- **Enum values** - Restricted value lists
- **Required fields** - Non-empty constraints
- **Primary keys** - Uniqueness constraints
- **Foreign keys** - Referential integrity

## Best Practices

### 1. Session Management
- Always start a session before major work
- End sessions with meaningful summaries
- Use descriptive session summaries

### 2. Task Logging
- Log task changes to TASK_LOG.csv
- Reference PROJECT_PLAN tasks via Task_ID
- Keep descriptions concise but informative

### 3. Issue Tracking
- Assign appropriate severity levels
- Link issues to related tasks when applicable
- Update resolution details when closing

### 4. Knowledge Base
- Document lessons learned immediately
- Use descriptive tags for searchability
- Include problem AND solution context

### 5. CSV Management
- Never manually edit CSV files (use CLI)
- Maintain backup copies before bulk operations
- Validate CSV integrity after changes

## Troubleshooting

### Common Issues

**Issue:** CSV validation fails
```bash
# Check specific CSV file
python scripts/credctl.py validate csv .orchestration/SESSIONS.csv SESSIONS

# View detailed error messages
python scripts/credctl.py validate all
```

**Issue:** Foreign key errors
```bash
# Verify referenced records exist
python scripts/validation/validate_csv_integrity.py
```

**Issue:** CLI command not found
```bash
# Ensure you're running from repository root
cd /path/to/CredentialMate

# Use full path to credctl
python scripts/credctl.py <command>
```

**Issue:** Phase execution fails
```bash
# Run individual phase to see detailed errors
python scripts/bootstrap/validate_structure.py

# Check automation log
tail .orchestration/AUTOMATION_LOG.csv
```

### Getting Help

```bash
# Display CLI help
python scripts/credctl.py --help

# Command-specific help
python scripts/credctl.py session --help
python scripts/credctl.py validate --help
```

## Development

### Adding New CSV Files

1. Add schema to `SCHEMA_DEFINITIONS.yaml`
2. Create CSV with proper headers
3. Update validation scripts
4. Add to CI/CD workflows

### Adding New CLI Commands

1. Create new file in `scripts/cli/`
2. Import and register in `scripts/credctl.py`
3. Follow Typer command patterns
4. Add documentation

### Adding New Phases

1. Create phase script in appropriate directory
2. Add to `PHASES` list in `PHASE_RUNNER.py`
3. Document phase purpose and outputs
4. Test standalone and via PHASE_RUNNER

## References

- [CSV Schema Definitions](../../operations/schemas/SCHEMA_DEFINITIONS.yaml)
- [Orchestration Quick Start](../guides/orchestration-quickstart.md)
- [Phase Runner Prompt](../../archive/prompts/2025-11-08/credentialmate_phase_runner_prompt.md)
- [Reset Prompt v4](../../archive/prompts/2025-11-08/credentialmate_reset_prompt_v_4.md)
- [Agent Ownership](../../governance/AGENT-OWNERSHIP.yaml)

## Support

For issues or questions:
1. Check this documentation
2. Review [KNOWLEDGE_BASE.csv](../../.orchestration/KNOWLEDGE_BASE.csv)
3. Search [ISSUES_LOG.csv](../../.orchestration/ISSUES_LOG.csv)
4. Create new issue with appropriate labels
