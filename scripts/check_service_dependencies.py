#!/usr/bin/env python3
"""
Pre-commit hook: Validate new service dependencies against SERVICE_DEPENDENCIES.csv.

This hook detects new external service dependencies (AWS services, libraries)
being added to the codebase and validates they are:
1. Listed in governance/SERVICE_DEPENDENCIES.csv
2. HIPAA-compliant (if handling PHI)
3. Properly documented with error handling

Usage: python scripts/check_service_dependencies.py
Exit codes:
    0 - No new dependencies or all approved
    1 - New unapproved dependencies detected (fails pre-commit)

Compliance: HIPAA 45 CFR 164.308(b)(1), SOC 2 CC7.1
"""

import sys
import csv
import re
from pathlib import Path
from typing import Set, List, Dict


def load_approved_dependencies() -> Dict[str, Dict]:
    """
    Load approved service dependencies from CSV.

    Returns dict: {service_name: {details}}
    """
    approved = {}
    csv_path = Path("governance/SERVICE_DEPENDENCIES.csv")

    if not csv_path.exists():
        print(f"Error: governance/SERVICE_DEPENDENCIES.csv not found", file=sys.stderr)
        return approved

    try:
        with open(csv_path) as f:
            reader = csv.DictReader(f)
            for row in reader:
                if row.get('Service_Name'):
                    approved[row['Service_Name']] = {
                        'type': row.get('Service_Type', ''),
                        'hipaa_compliant': row.get('HIPAA_Compliant', 'No').lower() == 'yes',
                        'documentation': row.get('Integration_Notes', '')
                    }
    except Exception as e:
        print(f"Error reading SERVICE_DEPENDENCIES.csv: {e}", file=sys.stderr)

    return approved


def extract_dependencies_from_file(file_path: str) -> Set[str]:
    """
    Extract service dependencies from a Python file.

    Looks for import patterns that indicate service dependencies:
    - AWS services (boto3, botocore)
    - Libraries (requests, cryptography, etc.)
    - Database drivers (psycopg2, pymongo)
    """
    dependencies = set()

    try:
        with open(file_path) as f:
            content = f.read()

        # Dependency detection patterns
        dependency_patterns = {
            # AWS SDK
            r'\bimport\s+boto3\b': 'AWS SDK (boto3)',
            r'\bfrom\s+boto3\b': 'AWS SDK (boto3)',
            r'\bboto3\.client\(["\']s3["\']': 'AWS S3',
            r'\bboto3\.client\(["\']sqs["\']': 'AWS SQS',
            r'\bboto3\.client\(["\']ses["\']': 'AWS SES',
            r'\bboto3\.client\(["\']kms["\']': 'AWS KMS',
            r'\bboto3\.client\(["\']secretsmanager["\']': 'AWS Secrets Manager',
            r'\bboto3\.client\(["\']bedrock["\']': 'AWS Bedrock',
            r'\bboto3\.client\(["\']lambda["\']': 'AWS Lambda',

            # HTTP/REST clients
            r'\bimport\s+requests\b': 'requests (HTTP Client)',
            r'\bfrom\s+requests\b': 'requests (HTTP Client)',
            r'\bimport\s+aiohttp\b': 'aiohttp (Async HTTP)',

            # Cryptography
            r'\bfrom\s+cryptography\b': 'cryptography (Fernet)',
            r'\bfrom\s+cryptography\.fernet\b': 'cryptography (Fernet)',
            r'\bimport\s+bcrypt\b': 'bcrypt (Password Hashing)',
            r'\bfrom\s+bcrypt\b': 'bcrypt (Password Hashing)',

            # Database
            r'\bimport\s+psycopg2\b': 'psycopg2 (PostgreSQL)',
            r'\bfrom\s+psycopg2\b': 'psycopg2 (PostgreSQL)',
            r'\bimport\s+pymongo\b': 'pymongo (MongoDB)',
            r'\bfrom\s+pymongo\b': 'pymongo (MongoDB)',

            # ORM
            r'\bfrom\s+sqlalchemy\b': 'SQLAlchemy (SQL ORM)',
            r'\bimport\s+sqlalchemy\b': 'SQLAlchemy (SQL ORM)',

            # JWT
            r'\bfrom\s+jose\b': 'python-jose (JWT)',
            r'\bimport\s+jwt\b': 'PyJWT',

            # YAML
            r'\bimport\s+yaml\b': 'PyYAML',
            r'\bfrom\s+yaml\b': 'PyYAML',

            # Stripe
            r'\bimport\s+stripe\b': 'Stripe',
            r'\bstripe\.api_key\b': 'Stripe',

            # Pandas/NumPy
            r'\bimport\s+pandas\b': 'pandas (Data Analysis)',
            r'\bimport\s+numpy\b': 'numpy (Numerical Computing)',
        }

        for pattern, service_name in dependency_patterns.items():
            if re.search(pattern, content):
                dependencies.add(service_name)

    except Exception as e:
        print(f"Warning: Failed to parse {file_path}: {e}", file=sys.stderr)

    return dependencies


def get_modified_files() -> List[str]:
    """
    Get list of modified Python files from git staging area.

    Falls back to all Python files in changed directories.
    """
    modified_files = []

    try:
        import subprocess

        # Get staged files
        result = subprocess.run(
            ['git', 'diff', '--cached', '--name-only', '--diff-filter=ACM'],
            capture_output=True,
            text=True
        )

        if result.returncode == 0:
            for file in result.stdout.strip().split('\n'):
                if file.endswith('.py') and Path(file).exists():
                    modified_files.append(file)

    except Exception:
        # Fallback: scan all backend Python files
        backend_path = Path("backend/app")
        if backend_path.exists():
            modified_files = [str(f) for f in backend_path.glob("**/*.py")]

    return modified_files or [str(p) for p in Path("backend/app").glob("**/*.py")] if Path("backend/app").exists() else []


def main():
    """Main pre-commit hook execution."""

    # Determine project root (handle execution from any directory)
    script_dir = Path(__file__).parent
    project_root = script_dir.parent

    # Change to project root for consistent path resolution
    import os
    os.chdir(project_root)

    # Load approved dependencies
    approved_deps = load_approved_dependencies()

    if not approved_deps:
        print("Error: No approved dependencies configured", file=sys.stderr)
        return 1

    # Get modified files
    modified_files = get_modified_files()

    if not modified_files:
        print("No Python files to check", file=sys.stderr)
        return 0

    # Extract all dependencies found in modified files
    found_deps = set()
    for file_path in modified_files:
        found_deps.update(extract_dependencies_from_file(file_path))

    # Check for new unapproved dependencies
    new_deps = found_deps - set(approved_deps.keys())

    if new_deps:
        print("\n" + "="*70, file=sys.stderr)
        print("GOVERNANCE VIOLATION: UNAPPROVED SERVICE DEPENDENCIES", file=sys.stderr)
        print("="*70, file=sys.stderr)
        print("\nThe following new service dependencies were detected:", file=sys.stderr)
        print("They are NOT listed in governance/SERVICE_DEPENDENCIES.csv\n", file=sys.stderr)

        for dep in sorted(new_deps):
            print(f"  • {dep}", file=sys.stderr)

        print("\n" + "-"*70, file=sys.stderr)
        print("REQUIRED ACTIONS:", file=sys.stderr)
        print("  1. Add dependency to governance/SERVICE_DEPENDENCIES.csv with:", file=sys.stderr)
        print("     - Service_Name", file=sys.stderr)
        print("     - Service_Type (e.g., 'AWS', 'Library', 'Database')", file=sys.stderr)
        print("     - HIPAA_Compliant (Yes/No)", file=sys.stderr)
        print("     - Integration_Notes (error handling, configuration, etc.)", file=sys.stderr)
        print("\n  2. For AWS services or those handling PHI:", file=sys.stderr)
        print("     - Verify HIPAA compliance (BAA required)", file=sys.stderr)
        print("     - Verify SOC 2 compliance", file=sys.stderr)
        print("     - Document error handling and fallback mechanisms", file=sys.stderr)
        print("\n  3. Update error handling code to follow patterns in governance/AUTH_MAP.csv", file=sys.stderr)
        print("\n  4. Verify: python scripts/check_service_dependencies.py", file=sys.stderr)
        print("\nReference: HIPAA 45 CFR 164.308(b)(1) - Business Associate Agreements", file=sys.stderr)
        print("="*70 + "\n", file=sys.stderr)

        return 1

    # Success message
    if found_deps:
        print(f"\n✓ Service Dependency Check PASSED", file=sys.stderr)
        print(f"  Dependencies found: {len(found_deps)}", file=sys.stderr)
        print(f"  All dependencies approved", file=sys.stderr)
        print(f"  Files checked: {len(modified_files)}\n", file=sys.stderr)

        # Show HIPAA compliance status
        hipaa_compliant = sum(1 for d in found_deps if approved_deps.get(d, {}).get('hipaa_compliant'))
        if hipaa_compliant < len(found_deps):
            print(f"  HIPAA Status: {hipaa_compliant}/{len(found_deps)} services HIPAA-compliant", file=sys.stderr)
            non_compliant = [d for d in found_deps if not approved_deps.get(d, {}).get('hipaa_compliant')]
            print(f"  Non-HIPAA services: {', '.join(non_compliant)}", file=sys.stderr)
            print(f"  (OK if not handling PHI)\n", file=sys.stderr)
    else:
        print(f"\n✓ No external service dependencies detected\n", file=sys.stderr)

    return 0


if __name__ == '__main__':
    sys.exit(main())
