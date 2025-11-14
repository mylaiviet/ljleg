#!/usr/bin/env python3
"""
CSV Write Hooks with Validation
Provides decorators and validators for CSV write operations
"""

import csv
from pathlib import Path
from datetime import datetime, timezone
from typing import List, Optional


def validate_csv_write(csv_path: str, required_headers: List[str]) -> bool:
    """
    Validate CSV file has required headers

    Args:
        csv_path: Path to CSV file
        required_headers: List of required header names

    Returns:
        bool: True if all required headers present, False otherwise
    """
    try:
        with open(csv_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            actual_headers = set(reader.fieldnames or [])
            required = set(required_headers)
            return required.issubset(actual_headers)
    except Exception:
        return False


def validate_csv_integrity(csv_path: str, id_field: str) -> List[str]:
    """
    Check CSV integrity - detect duplicate IDs

    Args:
        csv_path: Path to CSV file
        id_field: Name of ID field to check for duplicates

    Returns:
        List[str]: List of error messages (empty if no errors)
    """
    errors = []

    try:
        with open(csv_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            ids_seen = set()

            for row_num, row in enumerate(reader, start=2):  # Start at 2 (after header)
                row_id = row.get(id_field, '')
                if row_id in ids_seen:
                    errors.append(f"Duplicate {id_field} '{row_id}' at row {row_num}")
                ids_seen.add(row_id)

    except Exception as e:
        errors.append(f"Error reading CSV: {e}")

    return errors


def log_csv_write(
    file_name: str,
    operation: str,
    rows_added: int,
    rows_modified: int
) -> None:
    """
    Log CSV write operations to AUTOMATION_LOG.csv

    Args:
        file_name: Name of CSV file modified
        operation: Type of operation (CREATE, UPDATE, DELETE)
        rows_added: Number of rows added
        rows_modified: Number of rows modified
    """
    log_path = Path('.orchestration/AUTOMATION_LOG.csv')

    # Create log file if doesn't exist
    if not log_path.exists():
        with open(log_path, 'w', encoding='utf-8', newline='') as f:
            writer = csv.writer(f)
            writer.writerow([
                'Timestamp', 'File', 'Operation', 'Rows_Added',
                'Rows_Modified', 'Agent', 'Session_ID'
            ])

    # Append log entry
    timestamp = datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')

    with open(log_path, 'a', encoding='utf-8', newline='') as f:
        writer = csv.writer(f)
        writer.writerow([
            timestamp,
            file_name,
            operation,
            rows_added,
            rows_modified,
            'csv_hooks',
            'AUTO'
        ])


def enforce_session_requirement() -> bool:
    """
    Check if an active session exists in SESSIONS.csv

    Returns:
        bool: True if active session exists, False otherwise
    """
    csv_path = Path('.orchestration/SESSIONS.csv')

    if not csv_path.exists():
        return False

    try:
        with open(csv_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            sessions = list(reader)

        # Check for sessions with "In Progress" or "Active" status
        active_sessions = [
            s for s in sessions
            if s.get('Status', '').lower() in ['in progress', 'active', 'in_progress']
        ]

        return len(active_sessions) > 0

    except Exception:
        return False


if __name__ == '__main__':
    # Quick test
    print("CSV Hooks module loaded successfully")
