#!/usr/bin/env python3
"""
Dashboard Auto-Regeneration
Triggers dashboard regeneration when CSV files are modified
"""

import os
import time
import subprocess
from pathlib import Path
from typing import Dict, Optional


# Debounce state file
DEBOUNCE_FILE = Path('.orchestration/.dashboard_regen_timestamp')

# CSV files to monitor
MONITORED_CSVS = [
    '.orchestration/SESSIONS.csv',
    '.orchestration/PROJECT_PLAN.csv',
    '.orchestration/ISSUES_LOG.csv',
    '.orchestration/KNOWLEDGE_BASE.csv',
    '.orchestration/DEPLOYMENT_LOG.csv',
]


def get_csv_modification_times() -> Dict[str, float]:
    """
    Get modification times for all monitored CSV files

    Returns:
        dict: {csv_path: modification_time}
    """
    mod_times = {}

    for csv_path in MONITORED_CSVS:
        path_obj = Path(csv_path)
        if path_obj.exists():
            try:
                mod_times[csv_path] = os.path.getmtime(csv_path)
            except Exception:
                pass

    return mod_times


def get_last_regeneration_time() -> Optional[float]:
    """
    Get timestamp of last dashboard regeneration

    Returns:
        float: Timestamp of last regeneration, or None if never regenerated
    """
    if not DEBOUNCE_FILE.exists():
        return None

    try:
        with open(DEBOUNCE_FILE, 'r', encoding='utf-8') as f:
            timestamp_str = f.read().strip()
            return float(timestamp_str)
    except Exception:
        return None


def debounce_regeneration(debounce_seconds: int = 60) -> bool:
    """
    Check if enough time has passed since last regeneration

    Args:
        debounce_seconds: Minimum seconds between regenerations

    Returns:
        bool: True if regeneration should proceed, False if debounced
    """
    last_regen = get_last_regeneration_time()

    if last_regen is None:
        # Never regenerated, proceed
        return True

    time_since_last = time.time() - last_regen

    # Allow regeneration if enough time has passed
    return time_since_last >= debounce_seconds


def should_regenerate_dashboard() -> bool:
    """
    Determine if dashboard should be regenerated

    Checks:
    1. If CSV files exist
    2. If dashboard.html exists
    3. If CSV files are newer than dashboard.html
    4. If debounce period has passed

    Returns:
        bool: True if dashboard should be regenerated
    """
    dashboard_path = Path('dashboard.html')

    # If dashboard doesn't exist, regenerate
    if not dashboard_path.exists():
        return True

    # Check if debounce period has passed
    if not debounce_regeneration(debounce_seconds=60):
        return False

    # Get dashboard modification time
    try:
        dashboard_mtime = os.path.getmtime(dashboard_path)
    except Exception:
        return True

    # Check if any CSV is newer than dashboard
    csv_mod_times = get_csv_modification_times()

    for csv_path, csv_mtime in csv_mod_times.items():
        if csv_mtime > dashboard_mtime:
            return True

    return False


def trigger_dashboard_regeneration() -> Dict[str, str]:
    """
    Trigger dashboard regeneration

    Returns:
        dict: {
            'status': 'success' or 'error',
            'message': str,
            'timestamp': float
        }
    """
    try:
        # Update debounce file
        DEBOUNCE_FILE.parent.mkdir(parents=True, exist_ok=True)
        with open(DEBOUNCE_FILE, 'w', encoding='utf-8') as f:
            f.write(str(time.time()))

        # Run dashboard generator
        result = subprocess.run(
            ['npm', 'run', 'dashboard'],
            capture_output=True,
            text=True,
            timeout=30
        )

        if result.returncode == 0:
            return {
                'status': 'success',
                'message': 'Dashboard regenerated successfully',
                'timestamp': time.time()
            }
        else:
            return {
                'status': 'error',
                'message': f'Dashboard regeneration failed: {result.stderr}',
                'timestamp': time.time()
            }

    except subprocess.TimeoutExpired:
        return {
            'status': 'error',
            'message': 'Dashboard regeneration timed out',
            'timestamp': time.time()
        }
    except Exception as e:
        return {
            'status': 'error',
            'message': f'Dashboard regeneration error: {str(e)}',
            'timestamp': time.time()
        }


if __name__ == '__main__':
    # Quick test
    print("Dashboard Regeneration module loaded successfully")

    if should_regenerate_dashboard():
        print("Dashboard regeneration needed")
        result = trigger_dashboard_regeneration()
        print(f"Result: {result['status']} - {result['message']}")
    else:
        print("Dashboard regeneration not needed (debounced or up-to-date)")
