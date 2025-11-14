#!/usr/bin/env python3
"""
Session Counter Auto-Increment
Automatically updates session counters when tasks/issues are modified
"""

import csv
from pathlib import Path
from typing import Dict, Optional


def get_active_session_counters(sessions_csv: str = '.orchestration/SESSIONS.csv') -> Dict[str, int]:
    """
    Get current counter values for active session

    Args:
        sessions_csv: Path to SESSIONS.csv file

    Returns:
        dict: {
            'tasks_completed': int,
            'issues_logged': int,
            'session_id': str
        }
    """
    csv_path = Path(sessions_csv)

    if not csv_path.exists():
        return {
            'tasks_completed': 0,
            'issues_logged': 0,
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
                'tasks_completed': 0,
                'issues_logged': 0,
                'session_id': None
            }

        active_session = active_sessions[0]
        return {
            'tasks_completed': int(active_session.get('Tasks_Completed', 0)),
            'issues_logged': int(active_session.get('Issues_Logged', 0)),
            'session_id': active_session.get('Session_ID', None)
        }

    except Exception:
        return {
            'tasks_completed': 0,
            'issues_logged': 0,
            'session_id': None
        }


def increment_task_counter(sessions_csv: str = '.orchestration/SESSIONS.csv') -> bool:
    """
    Increment Tasks_Completed counter for active session

    Args:
        sessions_csv: Path to SESSIONS.csv file

    Returns:
        bool: True if successful, False otherwise
    """
    csv_path = Path(sessions_csv)

    if not csv_path.exists():
        return False

    try:
        # Read all sessions
        with open(csv_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            fieldnames = reader.fieldnames
            sessions = list(reader)

        # Find and update active session
        updated = False
        for session in sessions:
            if session.get('Status', '').lower() in ['in progress', 'active', 'in_progress']:
                current_count = int(session.get('Tasks_Completed', 0))
                session['Tasks_Completed'] = str(current_count + 1)
                updated = True
                break

        if not updated:
            return False

        # Write back to CSV
        with open(csv_path, 'w', encoding='utf-8', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(sessions)

        return True

    except Exception:
        return False


def increment_issue_counter(sessions_csv: str = '.orchestration/SESSIONS.csv') -> bool:
    """
    Increment Issues_Logged counter for active session

    Args:
        sessions_csv: Path to SESSIONS.csv file

    Returns:
        bool: True if successful, False otherwise
    """
    csv_path = Path(sessions_csv)

    if not csv_path.exists():
        return False

    try:
        # Read all sessions
        with open(csv_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            fieldnames = reader.fieldnames
            sessions = list(reader)

        # Find and update active session
        updated = False
        for session in sessions:
            if session.get('Status', '').lower() in ['in progress', 'active', 'in_progress']:
                current_count = int(session.get('Issues_Logged', 0))
                session['Issues_Logged'] = str(current_count + 1)
                updated = True
                break

        if not updated:
            return False

        # Write back to CSV
        with open(csv_path, 'w', encoding='utf-8', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(sessions)

        return True

    except Exception:
        return False


def update_session_counters(
    sessions_csv: str = '.orchestration/SESSIONS.csv',
    tasks_completed: Optional[int] = None,
    issues_logged: Optional[int] = None
) -> bool:
    """
    Update both counters at once (for bulk updates)

    Args:
        sessions_csv: Path to SESSIONS.csv file
        tasks_completed: New value for Tasks_Completed (None to skip)
        issues_logged: New value for Issues_Logged (None to skip)

    Returns:
        bool: True if successful, False otherwise
    """
    csv_path = Path(sessions_csv)

    if not csv_path.exists():
        return False

    try:
        # Read all sessions
        with open(csv_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            fieldnames = reader.fieldnames
            sessions = list(reader)

        # Find and update active session
        updated = False
        for session in sessions:
            if session.get('Status', '').lower() in ['in progress', 'active', 'in_progress']:
                if tasks_completed is not None:
                    session['Tasks_Completed'] = str(tasks_completed)
                if issues_logged is not None:
                    session['Issues_Logged'] = str(issues_logged)
                updated = True
                break

        if not updated:
            return False

        # Write back to CSV
        with open(csv_path, 'w', encoding='utf-8', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(sessions)

        return True

    except Exception:
        return False


if __name__ == '__main__':
    # Quick test
    print("Session Counter module loaded successfully")
    counters = get_active_session_counters()
    print(f"Current counters: Tasks={counters['tasks_completed']}, Issues={counters['issues_logged']}")
