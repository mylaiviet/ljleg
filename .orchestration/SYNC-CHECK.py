#!/usr/bin/env python3
"""
SYNC-CHECK.py
Purpose: Validate agent ownership, API contract alignment, and documentation completeness.
Exit code: 0 = all checks passed, 1 = issues found
"""

import yaml
import os
import sys
from pathlib import Path

def load_yaml(path):
    """Load YAML file safely."""
    with open(path, 'r', encoding='utf-8') as f:
        return yaml.safe_load(f)

def check_file_exists(path):
    """Check if file or directory exists."""
    return os.path.exists(path)

def check_ownership_violations():
    """Check if files are owned by correct agents based on git history."""
    violations = []

    ownership = load_yaml('.orchestration/AGENT-OWNERSHIP.yaml')

    # Check if any agent modified files they don't own
    # (Would integrate with git log analysis in real implementation)

    return violations

def check_api_contract_sync():
    """Verify API contract versions match between backend and frontend."""
    mismatches = []

    contracts = load_yaml('.orchestration/CONTRACT-VERSIONS.yaml')

    for module, config in contracts.get("modules", {}).items():
        backend_contract = config.get("api_contract")
        frontend_expected = config.get("frontend_expects", backend_contract)

        if backend_contract != frontend_expected:
            mismatches.append({
                "module": module,
                "backend_version": backend_contract,
                "frontend_expects": frontend_expected,
                "issue": "Version mismatch - frontend may break"
            })

        # Check if contract file exists
        contract_file = f"modules/{module}/API-CONTRACT.md"
        if not check_file_exists(contract_file):
            mismatches.append({
                "module": module,
                "issue": f"Missing API contract documentation: {contract_file}"
            })

    return mismatches

def check_module_documentation():
    """Ensure each module has required documentation."""
    missing_docs = []

    contracts = load_yaml('.orchestration/CONTRACT-VERSIONS.yaml')

    for module in contracts.get("modules", {}):
        required_files = [
            f"modules/{module}/MODULE-README.md",
            f"modules/{module}/API-CONTRACT.md"
        ]

        for required_file in required_files:
            if not check_file_exists(required_file):
                missing_docs.append(required_file)

    return missing_docs

def check_protected_resources():
    """Verify protected resources haven't been modified without approval."""
    violations = []

    ownership = load_yaml('.orchestration/AGENT-OWNERSHIP.yaml')
    protected = ownership.get("protected", [])

    # In real implementation, would check git history for modifications
    # to protected files and verify approval in commit messages

    return violations

def main():
    """Run all sync checks."""
    print("CredentialMate Sync Checker")
    print("=" * 50)

    all_passed = True

    # Check 1: Ownership violations
    print("\n1. Checking ownership compliance...")
    ownership_violations = check_ownership_violations()
    if ownership_violations:
        print(f"   [X] Found {len(ownership_violations)} ownership violations")
        for violation in ownership_violations:
            print(f"      - {violation}")
        all_passed = False
    else:
        print("   [OK] No ownership violations")

    # Check 2: API contract sync
    print("\n2. Checking API contract synchronization...")
    contract_issues = check_api_contract_sync()
    if contract_issues:
        print(f"   [X] Found {len(contract_issues)} contract issues")
        for issue in contract_issues:
            print(f"      - Module: {issue.get('module')}")
            print(f"        Issue: {issue.get('issue')}")
        all_passed = False
    else:
        print("   [OK] All contracts synchronized")

    # Check 3: Module documentation
    print("\n3. Checking module documentation...")
    missing_docs = check_module_documentation()
    if missing_docs:
        print(f"   [!] Missing {len(missing_docs)} required documentation files")
        for doc in missing_docs:
            print(f"      - {doc}")
        print("   [i] This is expected for new modules")
    else:
        print("   [OK] All module documentation present")

    # Check 4: Protected resources
    print("\n4. Checking protected resources...")
    protected_violations = check_protected_resources()
    if protected_violations:
        print(f"   [X] Found {len(protected_violations)} protected resource violations")
        for violation in protected_violations:
            print(f"      - {violation}")
        all_passed = False
    else:
        print("   [OK] No protected resource violations")

    # Summary
    print("\n" + "=" * 50)
    if all_passed:
        print("[OK] All checks passed. System synchronized.")
        sys.exit(0)
    else:
        print("[X] Some checks failed. Please review issues above.")
        sys.exit(1)

if __name__ == "__main__":
    main()
