#!/usr/bin/env python3
"""
Session Compliance Validator
Validates session data for governance compliance

Usage:
  python validate_session_compliance.py
  Returns: Compliance report with violations

Functions:
  - validate_active_session(): Validate currently active session
  - validate_session_fields(): Check required fields present
  - validate_session_timestamps(): Validate timestamp formats
  - validate_session_status(): Check status field values
  - validate_git_commits(): Validate Git commit hashes
  - validate_counters(): Validate counter fields
  - generate_compliance_report(): Full session validation report
"""

import csv
import re
import sys
from pathlib import Path
from datetime import datetime, timezone
from typing import Dict, List, Any, Optional

# Add scripts/core to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / 'core'))


# Session field requirements
REQUIRED_FIELDS = [
    'Session_ID', 'Start_DateTime', 'End_DateTime', 'Status',
    'Agent', 'Tasks_Completed', 'Issues_Created', 'Git_Commit_Start',
    'Git_Commit_End', 'Duration_Hours', 'Notes', 'Tags', 'Outcome'
]

VALID_STATUSES = [
    'In Progress', 'Completed', 'Paused', 'Cancelled',
    'In_Progress', 'Active'  # Alternative formats
]

COUNTER_FIELDS = ['Tasks_Completed', 'Issues_Created', 'Duration_Hours']


def validate_session_fields(session: Dict[str, str]) -> List[str]:
    """
    Validate that session has all required fields

    Args:
        session: Session dictionary

    Returns:
        list: Violation messages
    """
    violations = []

    for field in REQUIRED_FIELDS:
        if field not in session:
            violations.append(f"Missing required field: {field}")
        elif session[field] == '' and field not in ['End_DateTime', 'Git_Commit_End', 'Duration_Hours', 'Notes', 'Tags', 'Outcome']:
            # Allow empty for fields that are filled at session end
            violations.append(f"Required field is empty: {field}")

    # Validate Session_ID format (YYYYMMDD-HHMMSS)
    if 'Session_ID' in session:
        session_id = session['Session_ID']
        if not re.match(r'^\d{8}-\d{6}$', session_id):
            violations.append(f"Invalid Session_ID format: {session_id} (expected: YYYYMMDD-HHMMSS)")

    return violations


def validate_session_timestamps(session: Dict[str, str]) -> List[str]:
    """
    Validate timestamp formats (UTC ISO 8601 with Z)

    Args:
        session: Session dictionary

    Returns:
        list: Violation messages
    """
    violations = []

    timestamp_fields = ['Start_DateTime', 'End_DateTime']

    for field in timestamp_fields:
        value = session.get(field, '')

        # End_DateTime can be empty for active sessions
        if field == 'End_DateTime' and value == '':
            continue

        if value:
            # Check format: YYYY-MM-DDTHH:MM:SSZ
            if not re.match(r'^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$', value):
                violations.append(f"Invalid timestamp format for {field}: {value} (expected: YYYY-MM-DDTHH:MM:SSZ)")
                continue

            # Try to parse timestamp
            try:
                datetime.fromisoformat(value.replace('Z', '+00:00'))
            except ValueError:
                violations.append(f"Invalid timestamp value for {field}: {value}")

    return violations


def validate_session_status(session: Dict[str, str]) -> List[str]:
    """
    Validate session status field

    Args:
        session: Session dictionary

    Returns:
        list: Violation messages
    """
    violations = []

    status = session.get('Status', '')

    if status and status not in VALID_STATUSES:
        violations.append(f"Invalid status: {status} (valid: {', '.join(VALID_STATUSES)})")

    return violations


def validate_git_commits(session: Dict[str, str]) -> List[str]:
    """
    Validate Git commit hash formats

    Args:
        session: Session dictionary

    Returns:
        list: Violation messages
    """
    violations = []

    git_fields = ['Git_Commit_Start', 'Git_Commit_End']

    for field in git_fields:
        value = session.get(field, '')

        # Git_Commit_End can be empty for active sessions
        if field == 'Git_Commit_End' and value == '':
            continue

        if value:
            # Check format: 7-40 hex characters
            if not re.match(r'^[0-9a-f]{7,40}$', value):
                violations.append(f"Invalid Git commit hash for {field}: {value}")

    return violations


def validate_counters(session: Dict[str, str]) -> List[str]:
    """
    Validate counter fields are numeric

    Args:
        session: Session dictionary

    Returns:
        list: Violation messages
    """
    violations = []

    for field in COUNTER_FIELDS:
        value = session.get(field, '')

        if value:
            try:
                num = float(value)
                if num < 0:
                    violations.append(f"Counter {field} must be non-negative: {value}")
            except ValueError:
                violations.append(f"Counter {field} must be numeric: {value}")

    return violations


def validate_active_session(sessions_csv: str = '.orchestration/SESSIONS.csv') -> Dict[str, Any]:
    """
    Validate the currently active session

    Args:
        sessions_csv: Path to SESSIONS.csv

    Returns:
        dict: Validation result with status and violations
    """
    csv_path = Path(sessions_csv)

    if not csv_path.exists():
        return {
            'status': 'no_active_session',
            'violations': ['SESSIONS.csv not found'],
            'session_id': None
        }

    try:
        with open(csv_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            sessions = list(reader)

        # Find active session
        active_sessions = [
            s for s in sessions
            if s.get('Status', '').lower() in ['in progress', 'active', 'in_progress']
        ]

        if not active_sessions:
            return {
                'status': 'no_active_session',
                'violations': ['No active session found'],
                'session_id': None
            }

        if len(active_sessions) > 1:
            return {
                'status': 'fail',
                'violations': [f'Multiple active sessions found: {[s.get("Session_ID") for s in active_sessions]}'],
                'session_id': active_sessions[0].get('Session_ID')
            }

        # Validate the active session
        session = active_sessions[0]
        violations = []

        violations.extend(validate_session_fields(session))
        violations.extend(validate_session_timestamps(session))
        violations.extend(validate_session_status(session))
        violations.extend(validate_git_commits(session))
        violations.extend(validate_counters(session))

        status = 'pass' if len(violations) == 0 else 'fail'

        return {
            'status': status,
            'violations': violations,
            'session_id': session.get('Session_ID'),
            'session': session
        }

    except Exception as e:
        return {
            'status': 'error',
            'violations': [f'Error validating session: {str(e)}'],
            'session_id': None
        }


def generate_compliance_report(sessions_csv: str = '.orchestration/SESSIONS.csv') -> Dict[str, Any]:
    """
    Generate full compliance report for all sessions

    Args:
        sessions_csv: Path to SESSIONS.csv

    Returns:
        dict: Compliance report with overall status
    """
    csv_path = Path(sessions_csv)

    if not csv_path.exists():
        return {
            'overall_status': 'error',
            'total_sessions': 0,
            'total_violations': 1,
            'violations_by_session': {},
            'timestamp': datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z'),
            'errors': ['SESSIONS.csv not found']
        }

    try:
        with open(csv_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            sessions = list(reader)

        violations_by_session = {}
        total_violations = 0

        for session in sessions:
            session_id = session.get('Session_ID', 'UNKNOWN')
            violations = []

            violations.extend(validate_session_fields(session))
            violations.extend(validate_session_timestamps(session))
            violations.extend(validate_session_status(session))
            violations.extend(validate_git_commits(session))
            violations.extend(validate_counters(session))

            if violations:
                violations_by_session[session_id] = violations
                total_violations += len(violations)

        overall_status = 'pass' if total_violations == 0 else 'fail'

        return {
            'overall_status': overall_status,
            'total_sessions': len(sessions),
            'total_violations': total_violations,
            'violations_by_session': violations_by_session,
            'timestamp': datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')
        }

    except Exception as e:
        return {
            'overall_status': 'error',
            'total_sessions': 0,
            'total_violations': 0,
            'violations_by_session': {},
            'timestamp': datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z'),
            'errors': [f'Error generating report: {str(e)}']
        }


def main():
    """
    Main entry point for session validator
    """
    print("[SESSION VALIDATOR] Starting compliance check...")

    # Validate active session
    result = validate_active_session()

    print(f"\n[ACTIVE SESSION] Status: {result['status']}")
    print(f"[ACTIVE SESSION] Session ID: {result.get('session_id', 'N/A')}")

    if result['violations']:
        print(f"\n[VIOLATIONS] Found {len(result['violations'])} violation(s):")
        for violation in result['violations']:
            print(f"  - {violation}")
    else:
        print("\n[OK] No violations found")

    # Generate full report
    print("\n[COMPLIANCE REPORT] Generating full report...")
    report = generate_compliance_report()

    print(f"\n[REPORT] Overall Status: {report['overall_status']}")
    print(f"[REPORT] Total Sessions: {report['total_sessions']}")
    print(f"[REPORT] Total Violations: {report['total_violations']}")

    if report['violations_by_session']:
        print(f"\n[REPORT] Sessions with violations:")
        for session_id, violations in report['violations_by_session'].items():
            print(f"  {session_id}: {len(violations)} violation(s)")

    sys.exit(0 if result['status'] == 'pass' else 1)


if __name__ == '__main__':
    main()
