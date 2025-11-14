#!/usr/bin/env python3
"""
Migrate SESSIONS.csv from old schema to enhanced 13-field schema
Safe migration with backup and rollback capability

OLD SCHEMA (7 fields):
Session_ID,Timestamp,Session_Type,Status,Agent,Summary,Duration_sec

NEW SCHEMA (13 fields):
Session_ID,Start_DateTime,End_DateTime,Session_Type,Agent,Role,Status,Summary,
Tasks_Completed,Issues_Logged,Git_Commit_Start,Git_Commit_End,Duration_Minutes,Notes
"""

import csv
import shutil
from pathlib import Path
from datetime import datetime, timezone
import sys

def migrate_sessions():
    """Migrate session data to new enhanced schema"""

    csv_path = Path('.orchestration/SESSIONS.csv')
    backup_path = Path('.orchestration/SESSIONS.csv.backup-migration')

    print(f"[MIGRATE] Starting SESSIONS.csv migration...")

    # Backup original
    if csv_path.exists():
        shutil.copy(csv_path, backup_path)
        print(f"[OK] Backup created: {backup_path}")
    else:
        print(f"[ERROR] {csv_path} not found")
        return False

    try:
        # Read old data
        with open(csv_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            old_data = list(reader)

        print(f"[OK] Read {len(old_data)} existing sessions")

        # Transform to new schema
        new_data = []
        for row in old_data:
            # Convert old Timestamp to Start_DateTime (add 'Z' if not present)
            old_timestamp = row.get('Timestamp', '')
            if old_timestamp and not old_timestamp.endswith('Z'):
                start_datetime = old_timestamp + 'Z' if old_timestamp else ''
            else:
                start_datetime = old_timestamp

            # Convert duration_sec to duration_minutes
            duration_sec = row.get('Duration_sec', '0')
            try:
                duration_minutes = str(float(duration_sec) / 60.0) if duration_sec else '0'
            except (ValueError, ZeroDivisionError):
                duration_minutes = '0'

            new_row = {
                'Session_ID': row.get('Session_ID', ''),
                'Start_DateTime': start_datetime,
                'End_DateTime': '',  # Unknown for old sessions
                'Session_Type': row.get('Session_Type', 'Development'),
                'Agent': row.get('Agent', 'Unknown'),
                'Role': 'Developer',  # Default for old sessions
                'Status': row.get('Status', 'Complete'),
                'Summary': row.get('Summary', ''),
                'Tasks_Completed': '0',  # Unknown for old sessions
                'Issues_Logged': '0',    # Unknown for old sessions
                'Git_Commit_Start': '',  # Unknown for old sessions
                'Git_Commit_End': '',    # Unknown for old sessions
                'Duration_Minutes': duration_minutes,
                'Notes': ''
            }
            new_data.append(new_row)

        print(f"[OK] Transformed {len(new_data)} sessions to new schema")

        # Write new data with enhanced schema
        new_headers = [
            'Session_ID', 'Start_DateTime', 'End_DateTime', 'Session_Type',
            'Agent', 'Role', 'Status', 'Summary', 'Tasks_Completed',
            'Issues_Logged', 'Git_Commit_Start', 'Git_Commit_End',
            'Duration_Minutes', 'Notes'
        ]

        with open(csv_path, 'w', encoding='utf-8', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=new_headers)
            writer.writeheader()
            writer.writerows(new_data)

        print(f"[OK] Migration complete!")
        print(f"[OK] New schema: {len(new_headers)} fields")
        print(f"[OK] Rollback available: mv {backup_path} {csv_path}")
        return True

    except Exception as e:
        print(f"[ERROR] Migration failed: {e}")
        print(f"[OK] Original file preserved at: {backup_path}")
        return False

if __name__ == '__main__':
    success = migrate_sessions()
    sys.exit(0 if success else 1)
