#!/usr/bin/env python3
"""
Auto-expire abandoned sessions daily
Runs as scheduled task or can be manually invoked
Finds sessions In_Progress >24h and auto-suspends them
"""
import csv
from datetime import datetime, timedelta
from pathlib import Path

def auto_expire_sessions(hours=24):
    """
    Auto-expire sessions that have been In_Progress for more than X hours

    Args:
        hours: Number of hours before auto-expiring (default: 24)
    """
    sessions_file = Path(".orchestration/SESSIONS.csv")
    now = datetime.now()
    expired_count = 0

    # Read all sessions
    sessions = []

    with open(sessions_file, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        fieldnames = reader.fieldnames

        for row in reader:
            session_id = row['Session_ID']
            start_time = row['Start_DateTime']
            end_time = row['End_DateTime']
            status = row['Status']

            # Check if session is In_Progress with no end time
            if status == "In_Progress" and not end_time:
                try:
                    # Parse start time
                    start_dt = datetime.strptime(start_time, "%Y-%m-%d %H:%M:%S")

                    # Calculate age
                    age = now - start_dt

                    # If older than threshold, auto-expire
                    if age > timedelta(hours=hours):
                        print(f"[EXPIRE] Session {session_id}")
                        print(f"  Agent: {row['Agent']}")
                        print(f"  Started: {start_time}")
                        print(f"  Age: {age.total_seconds() / 3600:.1f} hours")

                        # Update to Suspended
                        row['Status'] = "Suspended"
                        row['End_DateTime'] = now.strftime("%Y-%m-%d %H:%M:%S")

                        # Append to summary
                        original_summary = row.get('Summary', '') or ''
                        row['Summary'] = f"{original_summary} | Auto-expired after {hours}h inactivity"

                        # Calculate duration
                        duration_mins = (now - start_dt).total_seconds() / 60
                        row['Duration_Minutes'] = str(int(duration_mins))

                        expired_count += 1
                        print(f"  => Suspended\n")

                except Exception as e:
                    print(f"[ERROR] Could not process session {session_id}: {e}")

            sessions.append(row)

    if expired_count == 0:
        print(f"[OK] No sessions older than {hours}h found")
        return 0

    # Write back to file
    print(f"\nUpdating {sessions_file}...")
    with open(sessions_file, 'w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(sessions)

    print(f"\n[DONE] Auto-expired {expired_count} sessions")
    return expired_count

if __name__ == "__main__":
    import sys

    # Allow custom threshold from command line
    hours = 24
    if len(sys.argv) > 1:
        try:
            hours = int(sys.argv[1])
        except ValueError:
            print(f"Usage: {sys.argv[0]} [hours]")
            print(f"  hours: Number of hours before auto-expiring (default: 24)")
            sys.exit(1)

    print(f"Checking for sessions older than {hours} hours...")
    expired = auto_expire_sessions(hours)

    if expired > 0:
        print(f"\nRecommendation: Review suspended sessions and document any important work")

    sys.exit(0)
