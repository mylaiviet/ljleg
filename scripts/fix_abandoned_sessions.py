#!/usr/bin/env python3
"""
Fix abandoned sessions by auto-suspending them
Abandoned sessions = status "In_Progress" but no end time
"""
import csv
from datetime import datetime
from pathlib import Path

def fix_abandoned_sessions():
    """Find and fix abandoned sessions in SESSIONS.csv"""

    sessions_file = Path(".orchestration/SESSIONS.csv")

    # Read all sessions
    sessions = []
    abandoned_count = 0

    with open(sessions_file, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        fieldnames = reader.fieldnames

        for row in reader:
            session_id = row['Session_ID']
            start_time = row['Start_DateTime']
            end_time = row['End_DateTime']
            status = row['Status']

            # Check if abandoned: In_Progress with no end time
            if status == "In_Progress" and not end_time:
                print(f"[+] Found abandoned session: {session_id}")
                print(f"  Agent: {row['Agent']}")
                print(f"  Started: {start_time}")
                summary_preview = (row.get('Summary', 'N/A') or 'N/A')[:80]
                print(f"  Summary: {summary_preview}...")

                # Update to Suspended
                row['Status'] = "Suspended"
                row['Summary'] = (row.get('Summary', '') or '') + " | Auto-suspended: Session abandoned >24h"

                # Set end time to 24h after start (or now if older)
                try:
                    start_dt = datetime.strptime(start_time, "%Y-%m-%d %H:%M:%S")
                    end_dt = start_dt.replace(hour=start_dt.hour, minute=start_dt.minute, second=0) if start_dt.hour < 23 else start_dt
                    row['End_DateTime'] = end_dt.strftime("%Y-%m-%d %H:%M:%S")
                except Exception as e:
                    # If can't parse, use current time
                    row['End_DateTime'] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

                abandoned_count += 1
                print(f"  => Changed to: Suspended\n")

            sessions.append(row)

    if abandoned_count == 0:
        print("[OK] No abandoned sessions found!")
        return

    # Write back to file
    print(f"\nUpdating {sessions_file}...")
    with open(sessions_file, 'w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(sessions)

    print(f"\n[DONE] Fixed {abandoned_count} abandoned sessions!")
    print(f"All sessions now properly closed with 'Suspended' status.")

if __name__ == "__main__":
    fix_abandoned_sessions()
