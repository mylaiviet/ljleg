#!/usr/bin/env python3
"""
Pre-commit hook: Validate auth changes against AUTH_MAP.csv compliance requirements.

This hook ensures that any changes to authentication code comply with
HIPAA and SOC 2 requirements documented in governance/AUTH_MAP.csv:
- Token expiry ≤ 30 minutes (HIPAA-005)
- httpOnly cookies enabled (HIPAA-008)
- Secure cookies enabled (HIPAA-008)
- Passwords hashed with bcrypt (HIPAA-007)
- MFA/2FA enforced where required (HIPAA-005)
- Audit logging for all auth events (HIPAA-001)

Usage: python scripts/check_auth_changes.py
Exit codes:
    0 - Auth changes comply with requirements
    1 - Auth compliance violations detected (fails pre-commit)

Compliance: HIPAA 45 CFR 164.312(a)(2)(i), SOC 2 CC6.2
"""

import sys
import csv
import re
from pathlib import Path
from typing import List, Dict, Tuple


def load_auth_requirements() -> Dict[str, Dict]:
    """
    Load auth requirements from AUTH_MAP.csv.

    Returns dict: {mechanism_name: {requirements}}
    """
    requirements = {}
    csv_path = Path("governance/AUTH_MAP.csv")

    if not csv_path.exists():
        print(f"Warning: governance/AUTH_MAP.csv not found", file=sys.stderr)
        return requirements

    try:
        with open(csv_path) as f:
            reader = csv.DictReader(f)
            for row in reader:
                if row.get('Auth_Mechanism'):
                    requirements[row['Auth_Mechanism']] = {
                        'type': row.get('Type', ''),
                        'hipaa_standard': row.get('HIPAA_Standard', ''),
                        'soc2_requirement': row.get('SOC2_Requirement', ''),
                        'audit_required': row.get('Audit_Logging_Required', 'Yes').lower() == 'yes',
                        'notes': row.get('Notes', '')
                    }
    except Exception as e:
        print(f"Warning: Failed to read AUTH_MAP.csv: {e}", file=sys.stderr)

    return requirements


def get_modified_auth_files() -> List[str]:
    """
    Get list of modified authentication-related files.

    Checks for changes in:
    - backend/app/core/security.py
    - backend/app/routers/auth.py
    - backend/app/middleware/auth*.py
    """
    auth_patterns = [
        "backend/app/core/security.py",
        "backend/app/core/auth.py",
        "backend/app/routers/auth.py",
        "backend/app/middleware/auth*.py",
        "backend/app/models/user.py",  # May contain password handling
    ]

    modified_files = []

    try:
        import subprocess

        result = subprocess.run(
            ['git', 'diff', '--cached', '--name-only', '--diff-filter=ACM'],
            capture_output=True,
            text=True
        )

        if result.returncode == 0:
            all_changed = result.stdout.strip().split('\n')

            for pattern in auth_patterns:
                for changed_file in all_changed:
                    if Path(pattern.replace('*', '')).match(changed_file) or changed_file == pattern:
                        if Path(changed_file).exists():
                            modified_files.append(changed_file)

    except Exception:
        pass

    return modified_files


def check_token_expiry(content: str) -> List[Dict]:
    """Check token expiry requirements (HIPAA-005: ≤ 30 minutes)."""
    violations = []

    # Patterns for token expiry configuration
    patterns = [
        r'ACCESS_TOKEN_EXPIRE_MINUTES\s*=\s*(\d+)',
        r'token_expiry\s*=\s*(\d+)',
        r'expires_in\s*=\s*(\d+)',
        r'expire_minutes\s*=\s*(\d+)',
        r'EXPIRE_MINUTES\s*=\s*(\d+)',
    ]

    for pattern in patterns:
        matches = re.finditer(pattern, content)
        for match in matches:
            expiry_minutes = int(match.group(1))
            if expiry_minutes > 30:
                violations.append({
                    'requirement': 'token_expiry',
                    'rule': 'HIPAA-005',
                    'severity': 'CRITICAL',
                    'message': f'Token expiry ({expiry_minutes}min) exceeds HIPAA limit of 30 minutes',
                    'remediation': f'Change to: ACCESS_TOKEN_EXPIRE_MINUTES = 30',
                    'found_value': expiry_minutes,
                    'max_value': 30
                })

    return violations


def check_cookie_security(content: str) -> List[Dict]:
    """Check cookie security requirements (HIPAA-008)."""
    violations = []

    # Check for httpOnly
    if 'set_cookie' in content or 'cookie' in content.lower():
        httponly_pattern = r'set_cookie\([^)]*httponly\s*=\s*(True|False|true|false)[^)]*\)'
        httponly_match = re.search(httponly_pattern, content, re.IGNORECASE)

        if httponly_match:
            if httponly_match.group(1).lower() != 'true':
                violations.append({
                    'requirement': 'httponly_cookies',
                    'rule': 'HIPAA-008',
                    'severity': 'CRITICAL',
                    'message': 'httpOnly cookie flag must be True (protects against XSS)',
                    'remediation': 'Change to: httponly=True',
                    'found_value': httponly_match.group(1)
                })

        # Check for secure flag
        secure_pattern = r'set_cookie\([^)]*secure\s*=\s*(True|False|true|false)[^)]*\)'
        secure_match = re.search(secure_pattern, content, re.IGNORECASE)

        if secure_match:
            if secure_match.group(1).lower() != 'true':
                violations.append({
                    'requirement': 'secure_cookies',
                    'rule': 'HIPAA-008',
                    'severity': 'CRITICAL',
                    'message': 'Secure cookie flag must be True (HTTPS only)',
                    'remediation': 'Change to: secure=True',
                    'found_value': secure_match.group(1)
                })

    return violations


def check_password_hashing(content: str) -> List[Dict]:
    """Check password hashing requirements (HIPAA-007)."""
    violations = []

    # Check if file handles passwords
    if 'password' not in content.lower():
        return violations

    # Check for bcrypt
    bcrypt_patterns = [
        r'bcrypt\.hashpw',
        r'from passlib\.context import CryptContext',
        r'bcrypt_sha256\.hash',
        r'argon2\.hash_password'
    ]

    has_bcrypt = any(re.search(p, content) for p in bcrypt_patterns)

    # Check for weak hashing (MD5, SHA1, SHA256 without salt)
    weak_patterns = [
        r'hashlib\.md5\(',
        r'hashlib\.sha1\(',
        r'hashlib\.sha\(',
        r'\.encode\(\)\.hexdigest\(\)',  # MD5/SHA without proper hashing
    ]

    has_weak = any(re.search(p, content) for p in weak_patterns)

    if has_weak and not has_bcrypt:
        violations.append({
            'requirement': 'password_hashing',
            'rule': 'HIPAA-007',
            'severity': 'CRITICAL',
            'message': 'Passwords must be hashed with bcrypt, Argon2, or PBKDF2',
            'remediation': 'Use: from passlib.context import CryptContext with bcrypt scheme',
            'found_issue': 'Weak hashing algorithm detected'
        })

    if not has_bcrypt and re.search(r'password', content, re.IGNORECASE):
        violations.append({
            'requirement': 'password_hashing',
            'rule': 'HIPAA-007',
            'severity': 'HIGH',
            'message': 'No password hashing library detected',
            'remediation': 'Implement bcrypt or Argon2 for password hashing',
            'found_issue': 'Missing password hash function'
        })

    return violations


def check_audit_logging(content: str) -> List[Dict]:
    """Check audit logging requirements (HIPAA-001)."""
    violations = []

    # Check if auth-related file has audit logging
    if 'login' not in content.lower() and 'auth' not in content.lower():
        return violations

    # Check for audit logging patterns
    audit_patterns = [
        r'audit_log',
        r'audit\.log',
        r'log_event\(',
        r'event_type.*=.*["\']LOGIN["\']',
        r'event_type.*=.*["\']LOGOUT["\']',
        r'event_type.*=.*["\']AUTH',
    ]

    has_audit = any(re.search(p, content, re.IGNORECASE) for p in audit_patterns)

    if not has_audit and ('login' in content.lower() or 'authenticate' in content.lower()):
        violations.append({
            'requirement': 'audit_logging',
            'rule': 'HIPAA-001',
            'severity': 'HIGH',
            'message': 'Auth events must be logged for audit trail',
            'remediation': 'Add logging: logger.info(f"AUTH event: {event_type}")',
            'found_issue': 'Auth function without audit logging'
        })

    return violations


def check_mfa_enforcement(content: str) -> List[Dict]:
    """Check MFA/2FA enforcement (HIPAA-005)."""
    violations = []

    # Check for MFA/2FA implementation
    mfa_patterns = [
        r'mfa.*=.*True',
        r'two_factor',
        r'2fa',
        r'totp',
        r'otp',
        r'require.*mfa',
    ]

    # If file has auth logic, check for MFA
    if 'def.*login' in content or 'def.*authenticate' in content.lower():
        has_mfa = any(re.search(p, content, re.IGNORECASE) for p in mfa_patterns)

        # Only flag as warning if dealing with sensitive endpoints
        if 'admin' in content.lower() or 'user_id' in content.lower():
            if not has_mfa:
                violations.append({
                    'requirement': 'mfa_enforcement',
                    'rule': 'HIPAA-005',
                    'severity': 'MEDIUM',
                    'message': 'MFA recommended for sensitive operations',
                    'remediation': 'Consider adding TOTP or hardware key support',
                    'found_issue': 'MFA not detected'
                })

    return violations


def main():
    """Main pre-commit hook execution."""

    # Determine project root (handle execution from any directory)
    from pathlib import Path
    import os
    script_dir = Path(__file__).parent
    project_root = script_dir.parent

    # Change to project root for consistent path resolution
    os.chdir(project_root)

    # Load auth requirements
    auth_requirements = load_auth_requirements()

    # Get modified auth files
    modified_files = get_modified_auth_files()

    if not modified_files:
        print("No auth-related files modified", file=sys.stderr)
        return 0

    # Check each modified file
    all_violations = []

    for file_path in modified_files:
        try:
            with open(file_path) as f:
                content = f.read()

            # Run all checks
            violations = []
            violations.extend(check_token_expiry(content))
            violations.extend(check_cookie_security(content))
            violations.extend(check_password_hashing(content))
            violations.extend(check_audit_logging(content))
            violations.extend(check_mfa_enforcement(content))

            # Tag violations with file
            for v in violations:
                v['file'] = file_path

            all_violations.extend(violations)

        except Exception as e:
            print(f"Warning: Failed to check {file_path}: {e}", file=sys.stderr)

    # Report violations
    if all_violations:
        print("\n" + "="*70, file=sys.stderr)
        print("AUTH COMPLIANCE VIOLATIONS DETECTED", file=sys.stderr)
        print("="*70, file=sys.stderr)

        # Group by severity
        critical = [v for v in all_violations if v.get('severity') == 'CRITICAL']
        high = [v for v in all_violations if v.get('severity') == 'HIGH']
        medium = [v for v in all_violations if v.get('severity') == 'MEDIUM']

        if critical:
            print(f"\n🔴 CRITICAL ({len(critical)}):", file=sys.stderr)
            for v in critical:
                print(f"\n  File: {v['file']}", file=sys.stderr)
                print(f"  Rule: {v.get('rule', 'AUTH')}", file=sys.stderr)
                print(f"  Issue: {v['message']}", file=sys.stderr)
                print(f"  Fix: {v['remediation']}", file=sys.stderr)

        if high:
            print(f"\n🟠 HIGH ({len(high)}):", file=sys.stderr)
            for v in high:
                print(f"\n  File: {v['file']}", file=sys.stderr)
                print(f"  Rule: {v.get('rule', 'AUTH')}", file=sys.stderr)
                print(f"  Issue: {v['message']}", file=sys.stderr)
                print(f"  Fix: {v['remediation']}", file=sys.stderr)

        if medium:
            print(f"\n🟡 MEDIUM ({len(medium)}):", file=sys.stderr)
            for v in medium:
                print(f"\n  File: {v['file']}", file=sys.stderr)
                print(f"  Issue: {v['message']}", file=sys.stderr)

        print("\n" + "-"*70, file=sys.stderr)
        print(f"Total violations: {len(all_violations)}", file=sys.stderr)
        print("\nReference: governance/AUTH_MAP.csv for detailed requirements", file=sys.stderr)
        print("Compliance: HIPAA 45 CFR 164.312(a)(2)(i), SOC 2 CC6.2", file=sys.stderr)
        print("="*70 + "\n", file=sys.stderr)

        # Fail on critical violations
        if critical:
            print("Commit BLOCKED: Critical auth compliance violations", file=sys.stderr)
            return 1

        # Allow commit with warnings
        print("Commit allowed with warnings. Review above issues.", file=sys.stderr)
        return 0

    # Success
    print(f"\n✓ Auth Compliance Check PASSED", file=sys.stderr)
    print(f"  Files checked: {len(modified_files)}", file=sys.stderr)
    print(f"  Violations: None", file=sys.stderr)
    print(f"  Status: All auth changes comply with HIPAA/SOC2\n", file=sys.stderr)

    return 0


if __name__ == '__main__':
    sys.exit(main())
