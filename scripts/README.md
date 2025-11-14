# CredentialMate Scripts Toolkit

Utility scripts that support the multi-agent TDD workflow, deterministic test data, and sample document generation.

## TDD Support Utilities

- `run_all_tests.py` – Unified orchestrator that performs pre-flight checks, executes backend + frontend suites, and writes structured logs under `test_results/`.
  ```bash
  python3 scripts/run_all_tests.py                                # full run
  python3 scripts/run_all_tests.py --skip-backend                 # frontend only
  python3 scripts/run_all_tests.py --allow-partial                # continue even if PostgreSQL is offline
  python3 scripts/run_all_tests.py --summary-dir tmp/test_results # custom artifact directory
  ```

- `tdd_dashboard.py` – Runs backend/front-end tests and emits `tdd_dashboard.html` summarising pass/fail counts, coverage, and time spent in the current Red/Green/Refactor phase.
  ```bash
  python3 scripts/tdd_dashboard.py --skip-frontend          # backend only
  python3 scripts/tdd_dashboard.py --open                   # run both suites and open the HTML report
  python3 scripts/tdd_dashboard.py --output tmp/dashboard.html
  ```

- `watch_tests.sh` – Continuous test runner for fast TDD feedback (requires `fswatch`).
  ```bash
  ./scripts/watch_tests.sh                                   # watch backend/app + backend/tests
  ./scripts/watch_tests.sh --frontend                        # also run npm tests
  ./scripts/watch_tests.sh --no-coverage                     # faster backend runs
  ./scripts/watch_tests.sh --once                            # single pass without watching
  ```

- `track_tdd_phase.py` – Annotates `TASKS.md` with phase status updates.
  ```bash
  python3 scripts/track_tdd_phase.py LICENSE-001 1 "RED – Complete ✅"
  python3 scripts/track_tdd_phase.py LICENSE-001 2 "GREEN – In Progress 🔄" LICENSE-001 3 "REFACTOR – Pending" --stamp
  python3 scripts/track_tdd_phase.py LICENSE-001 1 "RED – Complete ✅" --dry-run
  ```

## Seed Data + Fixtures

- `seed_all.py` – Run every seed in a single transaction (users → licenses → CME). Rolls back everything on failure.
  ```bash
  python3 -m scripts.seed_all --truncate --use-test-db
  python3 -m scripts.seed_all --database-url postgresql://postgres:pass@localhost:5432/credentialmate
  ```

- `seed_users.py` – Seeds 14 deterministic users (12 providers, 2 admins) with hashed credentials.
  ```bash
  python3 scripts/seed_users.py --output data/users_seed.json --pretty
  python3 scripts/seed_users.py --apply --use-test-db --truncate
  python3 scripts/seed_users.py --apply --database-url postgresql://postgres:pass@localhost:5432/credentialmate
  ```

- `seed_licenses.py` – Seeds 42 medical licenses across 30+ states with metadata aligned to CME requirements.
  ```bash
  python3 scripts/seed_licenses.py --output data/licenses_seed.json --pretty
  python3 scripts/seed_licenses.py --apply --skip-missing-users
  ```

- `seed_cme_activities.py` – Generates 126 CME activities that hit the major compliance categories (Pain Management, Cultural Competency, Telehealth, etc.). Supports JSON, CSV, or direct DB insert.
  ```bash
  python3 scripts/seed_cme_activities.py --output data/cme_seed.json --pretty
  python3 scripts/seed_cme_activities.py --format csv --stdout
  python3 scripts/seed_cme_activities.py --apply --use-test-db
  ```

- `data/generate_test_data.py` – Emits deterministic JSON fixtures for tests.
  ```bash
  python3 scripts/data/generate_test_data.py licenses --pretty --stdout
  python3 scripts/data/generate_test_data.py users --output data/users_test.json
  python3 scripts/data/generate_test_data.py cme --output tmp/cme.json --stdout
  ```

- `data/create_sample_certificates.py` – Creates fake CME certificate PDFs used in parser tests (writes into `data/sample_documents/cme_certificates/`).
  ```bash
  python3 scripts/data/create_sample_certificates.py
  python3 scripts/data/create_sample_certificates.py --output-dir tmp/certificates
  ```

All generated assets are clearly marked as synthetic and intended only for automated testing and local development workflows.

### State Requirement Reference

- `data/state_requirements/cme_requirements.json` – Comprehensive CME requirements for all 50 states (immune to PII, aligned to the latest research snapshot). Use it to cross-check renewal cycles, mandatory categories, and accepted providers when extending seeds or UI.
