#!/usr/bin/env python3
"""
Simple installation validator for CredentialMate orchestration system
No Unicode characters for Windows compatibility
"""

import sys
from pathlib import Path


def validate_installation():
    """Validate orchestration system installation"""
    print("=" * 60)
    print("CredentialMate Orchestration System - Installation Validator")
    print("=" * 60)
    print()

    errors = []
    warnings = []

    # Check directories
    print("[1/7] Checking directories...")
    required_dirs = [
        ".orchestration",
        "operations/orchestration",
        "scripts/core",
        "scripts/cli",
        "scripts/bootstrap",
        "scripts/orchestration",
        "scripts/maintenance",
        "scripts/qa",
        "scripts/dashboard"
    ]

    for dir_path in required_dirs:
        if Path(dir_path).exists():
            print(f"  [OK] {dir_path}")
        else:
            print(f"  [MISSING] {dir_path}")
            errors.append(f"Missing directory: {dir_path}")

    # Check CSV files
    print("\n[2/7] Checking CSV files...")
    csv_files = [
        ".orchestration/SESSIONS.csv",
        ".orchestration/PROJECT_PLAN.csv",
        ".orchestration/TASK_LOG.csv",
        ".orchestration/ISSUES_LOG.csv",
        ".orchestration/CHANGES_LOG.csv",
        ".orchestration/KNOWLEDGE_BASE.csv",
        ".orchestration/AUTOMATION_LOG.csv"
    ]

    for csv_file in csv_files:
        if Path(csv_file).exists():
            print(f"  [OK] {csv_file}")
        else:
            print(f"  [MISSING] {csv_file}")
            errors.append(f"Missing CSV file: {csv_file}")

    # Check schema
    print("\n[3/7] Checking schema definitions...")
    schema_file = Path("operations/orchestration/SCHEMA_DEFINITIONS.yaml")
    if schema_file.exists():
        print(f"  [OK] SCHEMA_DEFINITIONS.yaml")
    else:
        print(f"  [MISSING] SCHEMA_DEFINITIONS.yaml")
        errors.append("Missing SCHEMA_DEFINITIONS.yaml")

    # Check core modules
    print("\n[4/7] Checking core modules...")
    core_modules = [
        "scripts/core/csv_utils.py",
        "scripts/core/logger.py",
        "scripts/core/schema_validator.py",
        "scripts/core/validation.py"
    ]

    for module in core_modules:
        if Path(module).exists():
            print(f"  [OK] {module}")
        else:
            print(f"  [MISSING] {module}")
            errors.append(f"Missing core module: {module}")

    # Check CLI
    print("\n[5/7] Checking CLI framework...")
    cli_files = [
        "scripts/credctl.py",
        "scripts/cli/sessions.py",
        "scripts/cli/tasks.py",
        "scripts/cli/issues.py",
        "scripts/cli/knowledge.py",
        "scripts/cli/validate.py",
        "scripts/cli/audit.py",
        "scripts/cli/health.py",
        "scripts/cli/reports.py"
    ]

    for cli_file in cli_files:
        if Path(cli_file).exists():
            print(f"  [OK] {cli_file}")
        else:
            print(f"  [MISSING] {cli_file}")
            errors.append(f"Missing CLI file: {cli_file}")

    # Check phase scripts
    print("\n[6/7] Checking phase scripts...")
    phase_scripts = [
        "scripts/bootstrap/validate_structure.py",
        "scripts/bootstrap/launch_phase1.py",
        "scripts/maintenance/cleanup_docs.py",
        "scripts/maintenance/archive_old_entries.py",
        "scripts/qa/run_code_audit.py",
        "scripts/maintenance/restructure_workspace.py",
        "scripts/dashboard/generate_dashboard.py",
        "scripts/orchestration/PHASE_RUNNER.py"
    ]

    for script in phase_scripts:
        if Path(script).exists():
            print(f"  [OK] {script}")
        else:
            print(f"  [MISSING] {script}")
            errors.append(f"Missing phase script: {script}")

    # Check GitHub workflows
    print("\n[7/7] Checking GitHub Actions workflows...")
    workflows = [
        ".github/workflows/ci.yml",
        ".github/workflows/csv-validation.yml",
        ".github/workflows/security-audit.yml",
        ".github/workflows/weekly-health-check.yml",
        ".github/workflows/progress-dashboard.yml",
        ".github/workflows/full-orchestration.yml"
    ]

    for workflow in workflows:
        if Path(workflow).exists():
            print(f"  [OK] {workflow}")
        else:
            print(f"  [WARNING] {workflow}")
            warnings.append(f"Missing workflow: {workflow}")

    # Summary
    print("\n" + "=" * 60)
    print("VALIDATION SUMMARY")
    print("=" * 60)

    if errors:
        print(f"\nERRORS: {len(errors)}")
        for error in errors:
            print(f"  - {error}")

    if warnings:
        print(f"\nWARNINGS: {len(warnings)}")
        for warning in warnings:
            print(f"  - {warning}")

    if not errors and not warnings:
        print("\n[SUCCESS] All components installed correctly!")
        print("\nYou can now use the orchestration system:")
        print("  python scripts/credctl.py version")
        print("  python scripts/credctl.py validate all")
        print("  python scripts/credctl.py runphases")
        return 0
    elif errors:
        print("\n[FAILED] Installation incomplete. Please fix the errors above.")
        return 1
    else:
        print("\n[PARTIAL] Installation mostly complete with some warnings.")
        return 0


if __name__ == "__main__":
    exit_code = validate_installation()
    sys.exit(exit_code)
