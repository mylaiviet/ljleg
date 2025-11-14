#!/usr/bin/env python3
"""
Post-commit hook to update active session's Git_Commit_End field

Usage: Called by git post-commit hook
Returns: Always 0 (non-blocking)
"""

import csv
import subprocess
import sys
from pathlib import Path
from datetime import datetime, timezone


def get_current_commit() -> str:
    """Get current git commit hash (short format)"""
    try:
        result = subprocess.run(
            ['git', 'rev-parse', '--short', 'HEAD'],
            capture_output=True,
            text=True,
            timeout=5
        )
        if result.returncode == 0:
            return result.stdout.strip()
        return ""
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return ""


def update_active_session_commit():
    """
    Update Git_Commit_End for the active session
    """
    csv_path = Path('.orchestration/SESSIONS.csv')

    if not csv_path.exists():
        print("[WARN] SESSIONS.csv not found, skipping update")
        return

    current_commit = get_current_commit()
    if not current_commit:
        print("[WARN] Could not get current commit hash")
        return

    try:
        # Read all sessions
        with open(csv_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            fieldnames = reader.fieldnames
            sessions = list(reader)

        # Find active session(s)
        updated = False
        for session in sessions:
            status = session.get('Status', '').lower()
            if status in ['in progress', 'active', 'in_progress']:
                # Update Git_Commit_End
                session['Git_Commit_End'] = current_commit

                # If Git_Commit_Start is empty, set it too
                if not session.get('Git_Commit_Start'):
                    session['Git_Commit_Start'] = current_commit

                updated = True

        if updated:
            # Write back to CSV
            with open(csv_path, 'w', encoding='utf-8', newline='') as f:
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(sessions)

            print(f"[OK] Updated active session with commit: {current_commit}")
        else:
            print("[INFO] No active session to update")

    except Exception as e:
        print(f"[WARN] Failed to update session: {e}")


def main():
    """
    Main entry point for post-commit hook
    """
    update_active_session_commit()
    sys.exit(0)  # Always succeed, don't block


if __name__ == '__main__':
    main()
