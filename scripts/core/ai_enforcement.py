#!/usr/bin/env python3
"""
AI Enforcement Wrapper
Provides governance protocol enforcement for AI agents
"""

import csv
from pathlib import Path
from datetime import datetime, timezone
from typing import Dict, Any, List
from csv_hooks import enforce_session_requirement, log_csv_write


def enforce_governance_protocol() -> Dict[str, Any]:
    """
    Enforce core governance protocol requirements

    Returns:
        dict: {
            'status': 'pass' or 'fail',
            'message': str,
            'violations': List[str],
            'timestamp': str
        }
    """
    violations = []

    # Check 1: Active session requirement
    if not enforce_session_requirement():
        violations.append("No active session found in SESSIONS.csv")

    # Check 2: Verify .orchestration directory exists
    orch_dir = Path('.orchestration')
    if not orch_dir.exists():
        violations.append(".orchestration directory does not exist")

    # Check 3: Verify required CSV files exist
    required_csvs = ['SESSIONS.csv', 'PROJECT_PLAN.csv']
    for csv_file in required_csvs:
        if not (orch_dir / csv_file).exists():
            violations.append(f"Required CSV file missing: {csv_file}")

    status = 'pass' if len(violations) == 0 else 'fail'

    result = {
        'status': status,
        'message': 'Governance protocol validation ' + status,
        'violations': violations,
        'timestamp': datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')
    }

    # Log if violations found
    if status == 'fail':
        log_ai_action('GOVERNANCE_CHECK', 'FAIL', f"{len(violations)} violation(s) found")

    return result


def validate_csv_operation(csv_path: str, operation: str) -> Dict[str, Any]:
    """
    Validate CSV operation before execution

    Args:
        csv_path: Path to CSV file
        operation: Operation type (READ, WRITE, UPDATE, DELETE)

    Returns:
        dict: {
            'status': 'pass' or 'fail',
            'operation': str,
            'csv_path': str,
            'message': str
        }
    """
    violations = []

    # Check if file is in .orchestration directory
    path_obj = Path(csv_path)
    if not str(path_obj).startswith('.orchestration'):
        violations.append(f"CSV file must be in .orchestration directory: {csv_path}")

    # For WRITE operations, enforce active session
    if operation in ['WRITE', 'UPDATE', 'DELETE']:
        if not enforce_session_requirement():
            violations.append(f"Cannot perform {operation} without active session")

    # Check file exists for READ/UPDATE/DELETE
    if operation in ['READ', 'UPDATE', 'DELETE']:
        if not path_obj.exists():
            violations.append(f"CSV file does not exist: {csv_path}")

    status = 'pass' if len(violations) == 0 else 'fail'

    result = {
        'status': status,
        'operation': operation,
        'csv_path': csv_path,
        'message': f"CSV {operation} validation " + status,
        'violations': violations
    }

    # Log operation validation
    if status == 'fail':
        log_ai_action(f'CSV_{operation}', 'BLOCKED', f"Validation failed: {csv_path}")
    else:
        log_ai_action(f'CSV_{operation}', 'ALLOWED', f"Validation passed: {csv_path}")

    return result


def log_ai_action(action: str, status: str, message: str) -> None:
    """
    Log AI agent actions to AUTOMATION_LOG.csv

    Args:
        action: Action type (e.g., 'GOVERNANCE_CHECK', 'CSV_WRITE')
        status: Action status (e.g., 'PASS', 'FAIL', 'BLOCKED', 'ALLOWED')
        message: Descriptive message
    """
    log_path = Path('.orchestration/AUTOMATION_LOG.csv')

    # Create log file if doesn't exist
    if not log_path.exists():
        log_path.parent.mkdir(parents=True, exist_ok=True)
        with open(log_path, 'w', encoding='utf-8', newline='') as f:
            writer = csv.writer(f)
            writer.writerow([
                'Timestamp', 'Agent', 'Action', 'Status', 'Message', 'Session_ID'
            ])

    # Append log entry
    timestamp = datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')

    # Try to get active session ID
    session_id = 'UNKNOWN'
    sessions_path = Path('.orchestration/SESSIONS.csv')
    if sessions_path.exists():
        try:
            with open(sessions_path, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                sessions = list(reader)
                active_sessions = [
                    s for s in sessions
                    if s.get('Status', '').lower() in ['in progress', 'active', 'in_progress']
                ]
                if active_sessions:
                    session_id = active_sessions[0].get('Session_ID', 'UNKNOWN')
        except Exception:
            pass

    with open(log_path, 'a', encoding='utf-8', newline='') as f:
        writer = csv.writer(f)
        writer.writerow([
            timestamp,
            'ai_enforcement',
            action,
            status,
            message,
            session_id
        ])


def check_protocol_compliance() -> Dict[str, Any]:
    """
    Comprehensive protocol compliance check

    Returns:
        dict: {
            'compliance_status': 'compliant' or 'non_compliant',
            'active_session': bool,
            'required_files': Dict[str, bool],
            'violations': List[str],
            'timestamp': str
        }
    """
    violations = []

    # Check active session
    active_session = enforce_session_requirement()
    if not active_session:
        violations.append("No active session")

    # Check required files
    orch_dir = Path('.orchestration')
    required_files = {
        'SESSIONS.csv': (orch_dir / 'SESSIONS.csv').exists(),
        'PROJECT_PLAN.csv': (orch_dir / 'PROJECT_PLAN.csv').exists(),
        'ISSUES_LOG.csv': (orch_dir / 'ISSUES_LOG.csv').exists(),
        'KNOWLEDGE_BASE.csv': (orch_dir / 'KNOWLEDGE_BASE.csv').exists(),
    }

    for file_name, exists in required_files.items():
        if not exists:
            violations.append(f"Missing required file: {file_name}")

    compliance_status = 'compliant' if len(violations) == 0 else 'non_compliant'

    result = {
        'compliance_status': compliance_status,
        'active_session': active_session,
        'required_files': required_files,
        'violations': violations,
        'timestamp': datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')
    }

    return result


if __name__ == '__main__':
    # Quick test
    print("AI Enforcement module loaded successfully")
    result = enforce_governance_protocol()
    print(f"Governance Protocol: {result['status']}")
    if result['violations']:
        print(f"Violations: {result['violations']}")
