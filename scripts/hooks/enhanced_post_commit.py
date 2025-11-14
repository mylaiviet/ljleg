#!/usr/bin/env python3
"""
Enhanced Post-Commit Hook
Extends basic post-commit with CHANGES_LOG, dashboard regen, and counter updates

Usage: Called by git post-commit hook
Returns: Always 0 (non-blocking)
"""

import csv
import subprocess
import sys
import re
from pathlib import Path
from datetime import datetime, timezone
from typing import List, Dict, Any

# Add scripts/core to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / 'core'))

from update_session_commit import update_active_session_commit, get_current_commit


def get_commit_files() -> List[str]:
    """
    Get list of files modified in current commit

    Returns:
        list: List of file paths modified in HEAD commit
    """
    try:
        result = subprocess.run(
            ['git', 'diff-tree', '--no-commit-id', '--name-only', '-r', 'HEAD'],
            capture_output=True,
            text=True,
            timeout=5
        )
        if result.returncode == 0:
            return [f.strip() for f in result.stdout.strip().split('\n') if f.strip()]
        return []
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return []


def get_commit_message() -> str:
    """
    Get the commit message for HEAD

    Returns:
        str: Commit message
    """
    try:
        result = subprocess.run(
            ['git', 'log', '-1', '--pretty=%B'],
            capture_output=True,
            text=True,
            timeout=5
        )
        if result.returncode == 0:
            return result.stdout.strip()
        return ""
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return ""


def log_commit_changes(commit_hash: str, commit_message: str, files: List[str]) -> bool:
    """
    Log commit changes to CHANGES_LOG.csv

    Args:
        commit_hash: Git commit hash
        commit_message: Commit message
        files: List of modified files

    Returns:
        bool: True if logged successfully
    """
    log_path = Path('.orchestration/CHANGES_LOG.csv')

    try:
        # Create log file if doesn't exist
        if not log_path.exists():
            log_path.parent.mkdir(parents=True, exist_ok=True)
            with open(log_path, 'w', encoding='utf-8', newline='') as f:
                writer = csv.writer(f)
                writer.writerow([
                    'Timestamp', 'Commit_Hash', 'Commit_Message',
                    'Files_Changed', 'CSV_Modified', 'Session_ID'
                ])

        # Determine if CSV files were modified
        csv_modified = any('.csv' in f.lower() for f in files)

        # Get active session ID
        session_id = 'UNKNOWN'
        sessions_path = Path('.orchestration/SESSIONS.csv')
        if sessions_path.exists():
            try:
                with open(sessions_path, 'r', encoding='utf-8') as f:
                    reader = csv.DictReader(f)
                    sessions = list(reader)
                    active = [s for s in sessions if s.get('Status', '').lower() in ['in progress', 'active', 'in_progress']]
                    if active:
                        session_id = active[0].get('Session_ID', 'UNKNOWN')
            except Exception:
                pass

        # Append log entry
        timestamp = datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')
        files_str = ', '.join(files[:5])  # First 5 files
        if len(files) > 5:
            files_str += f' (+{len(files) - 5} more)'

        with open(log_path, 'a', encoding='utf-8', newline='') as f:
            writer = csv.writer(f)
            writer.writerow([
                timestamp,
                commit_hash,
                commit_message[:100],  # Truncate long messages
                files_str,
                'Yes' if csv_modified else 'No',
                session_id
            ])

        return True

    except Exception as e:
        print(f"[WARN] Failed to log commit changes: {e}")
        return False


def trigger_dashboard_if_needed(files: List[str]) -> Dict[str, Any]:
    """
    Trigger dashboard regeneration if CSV files were modified

    Args:
        files: List of modified files

    Returns:
        dict: {'status': str, 'triggered': bool, 'message': str}
    """
    # Check if any CSV files in .orchestration were modified
    csv_files = [f for f in files if '.orchestration' in f and f.endswith('.csv')]

    if not csv_files:
        return {
            'status': 'skipped',
            'triggered': False,
            'message': 'No orchestration CSV files modified'
        }

    try:
        # Import dashboard_regen module
        from dashboard_regen import should_regenerate_dashboard, trigger_dashboard_regeneration

        # Check if regeneration needed (respects debounce)
        if not should_regenerate_dashboard():
            return {
                'status': 'debounced',
                'triggered': False,
                'message': 'Dashboard regeneration debounced'
            }

        # Trigger regeneration in background (non-blocking)
        # Note: In production, this would be async
        result = trigger_dashboard_regeneration()

        return {
            'status': result['status'],
            'triggered': True,
            'message': result['message']
        }

    except Exception as e:
        return {
            'status': 'error',
            'triggered': False,
            'message': f'Dashboard trigger error: {str(e)}'
        }


def increment_task_counter_if_needed(commit_message: str) -> bool:
    """
    Increment task counter if commit indicates task completion

    Args:
        commit_message: Git commit message

    Returns:
        bool: True if counter was incremented
    """
    # Keywords indicating task completion
    completion_patterns = [
        r'✅\s*completed',
        r'completed\s+dash-\d+',
        r'\[complete\]',
        r'\[done\]',
        r'finished\s+task',
    ]

    commit_lower = commit_message.lower()

    for pattern in completion_patterns:
        if re.search(pattern, commit_lower, re.IGNORECASE):
            try:
                from session_counter import increment_task_counter
                return increment_task_counter()
            except Exception as e:
                print(f"[WARN] Failed to increment task counter: {e}")
                return False

    return False


def enhanced_post_commit_hook() -> Dict[str, Any]:
    """
    Main enhanced post-commit hook orchestrator

    Performs:
    1. Update session Git_Commit_End (from original hook)
    2. Log changes to CHANGES_LOG.csv
    3. Trigger dashboard regeneration if CSV files modified
    4. Increment task counter if commit indicates completion

    Returns:
        dict: Results of all actions
    """
    results = {
        'session_updated': False,
        'changes_logged': False,
        'dashboard_triggered': False,
        'task_counter_incremented': False,
        'errors': []
    }

    try:
        # 1. Update active session commit (original functionality)
        update_active_session_commit()
        results['session_updated'] = True
    except Exception as e:
        results['errors'].append(f"Session update error: {str(e)}")

    try:
        # 2. Get commit details
        commit_hash = get_current_commit()
        commit_message = get_commit_message()
        files = get_commit_files()

        # 3. Log changes
        if commit_hash and files:
            results['changes_logged'] = log_commit_changes(commit_hash, commit_message, files)
    except Exception as e:
        results['errors'].append(f"Changes log error: {str(e)}")

    try:
        # 4. Trigger dashboard if needed
        if files:
            dashboard_result = trigger_dashboard_if_needed(files)
            results['dashboard_triggered'] = dashboard_result.get('triggered', False)
            results['dashboard_status'] = dashboard_result.get('status', 'unknown')
    except Exception as e:
        results['errors'].append(f"Dashboard trigger error: {str(e)}")

    try:
        # 5. Increment task counter if needed
        if commit_message:
            results['task_counter_incremented'] = increment_task_counter_if_needed(commit_message)
    except Exception as e:
        results['errors'].append(f"Task counter error: {str(e)}")

    return results


def main():
    """
    Main entry point for enhanced post-commit hook
    """
    results = enhanced_post_commit_hook()

    # Print summary (non-blocking)
    if results.get('errors'):
        print(f"[WARN] Post-commit completed with {len(results['errors'])} warning(s)")
    else:
        print("[OK] Post-commit hook completed successfully")

    sys.exit(0)  # Always succeed, don't block


if __name__ == '__main__':
    main()
