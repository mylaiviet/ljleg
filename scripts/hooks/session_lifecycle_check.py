#!/usr/bin/env python3
"""
Session lifecycle enforcement hook
Validates session tracking at key lifecycle points

Usage: Called by Claude Code hooks (SessionStart, UserPromptSubmit)
Returns: JSON with blocking errors or reminders
"""

import csv
import json
import sys
from pathlib import Path
from typing import Dict, Any, Optional


def check_active_session() -> Optional[Dict[str, Any]]:
    """
    Check if there's an active (In Progress) session in SESSIONS.csv

    Returns:
        dict: Session data if active session exists, None otherwise
    """
    csv_path = Path('.orchestration/SESSIONS.csv')

    if not csv_path.exists():
        return None

    try:
        with open(csv_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            sessions = list(reader)

        # Check for sessions with "In Progress" or "Active" status
        active_sessions = [
            s for s in sessions
            if s.get('Status', '').lower() in ['in progress', 'active', 'in_progress']
        ]

        return active_sessions[0] if active_sessions else None

    except Exception as e:
        print(f"[ERROR] Failed to read SESSIONS.csv: {e}", file=sys.stderr)
        return None


def get_recent_session_count() -> int:
    """Count sessions to determine if user has been using session tracking"""
    csv_path = Path('.orchestration/SESSIONS.csv')

    if not csv_path.exists():
        return 0

    try:
        with open(csv_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            sessions = list(reader)
        return len(sessions)
    except:
        return 0


def session_start_check() -> Dict[str, Any]:
    """
    Check session tracking on SessionStart

    Returns:
        dict: Hook response with reminder or error
    """
    active_session = check_active_session()
    session_count = get_recent_session_count()

    # If there's already an active session, remind about /end
    if active_session:
        session_id = active_session.get('Session_ID', 'unknown')
        agent = active_session.get('Agent', 'Unknown Agent')
        started = active_session.get('Timestamp', 'unknown time')

        return {
            "type": "reminder",
            "message": f"""
⚠️  ACTIVE SESSION DETECTED

There is already an active session:
• Session ID: {session_id}
• Agent: {agent}
• Started: {started}

Did you forget to run /end on the previous session?

If the previous session is complete:
1. Run: /end

Then start your new session:
2. Run: /start
""".strip()
        }

    # Remind user to run /start
    return {
        "type": "reminder",
        "message": """
🚀 SESSION START REQUIRED

Please start a tracked session before beginning work:

Run: /start

This will:
✓ Create a unique Session_ID for tracking
✓ Load project context and recent activity
✓ Enable proper audit trail

The /start command takes ~2 minutes and is REQUIRED by governance policy.
""".strip()
    }


def user_prompt_submit_check(hook_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Check session tracking on UserPromptSubmit

    Args:
        hook_data: Hook JSON data from stdin

    Returns:
        dict: Hook response with error if no session active
    """
    active_session = check_active_session()
    user_prompt = hook_data.get('prompt', '').lower()

    # Check if user is trying to start session
    is_starting_session = any(keyword in user_prompt for keyword in [
        '/start', 'start session', 'start tracked session'
    ])

    # If starting session, allow
    if is_starting_session:
        return {"type": "allow"}

    # Check if user is asking questions (read-only, no tracking needed)
    is_question = any(keyword in user_prompt for keyword in [
        'what is', 'how do', 'can you explain', 'tell me about',
        'where is', 'which file', 'show me', 'help me understand'
    ])

    # If it's a read-only question and short, allow without session
    if is_question and len(user_prompt) < 200:
        return {"type": "allow"}

    # If no active session, block work prompts
    if not active_session:
        # Check if this is likely a work prompt (not a question)
        work_keywords = [
            'implement', 'create', 'write', 'add', 'fix', 'update',
            'modify', 'change', 'refactor', 'delete', 'remove',
            'deploy', 'build', 'test', 'debug', 'commit', 'push'
        ]

        is_work_prompt = any(keyword in user_prompt for keyword in work_keywords)

        if is_work_prompt:
            return {
                "type": "block",
                "error": """
🚫 NO ACTIVE SESSION

You must start a tracked session before performing work.

Run: /start

Quick questions and read-only queries are allowed without a session,
but any code changes, commits, or significant work requires tracking.

This ensures proper audit trails for HIPAA compliance.
""".strip()
            }

    # Check for "end session" keywords
    is_ending_session = any(keyword in user_prompt for keyword in [
        '/end', 'end session', 'close session', 'finish session',
        'end this session', 'done with session'
    ])

    # If user says they're done but hasn't run /end, remind them
    if active_session and is_ending_session:
        return {
            "type": "reminder",
            "message": """
📝 PROPER SESSION END REQUIRED

To properly close your session, run:

/end

This will:
✓ Prompt you to log knowledge learned
✓ Update session status in SESSIONS.csv
✓ Complete the audit trail
✓ Ensure all work is documented

Simply saying "end session" is not enough - you must use the /end command.
""".strip()
        }

    # Allow all other prompts
    return {"type": "allow"}


def main():
    """
    Main entry point for hook

    Reads JSON from stdin, processes hook event, returns result
    """
    try:
        # Read hook data from stdin
        hook_data = json.loads(sys.stdin.read()) if not sys.stdin.isatty() else {}

        event_type = hook_data.get('event', 'unknown')

        # Route to appropriate handler
        if event_type == 'SessionStart':
            result = session_start_check()
        elif event_type == 'UserPromptSubmit':
            result = user_prompt_submit_check(hook_data)
        else:
            # Unknown event, allow by default
            result = {"type": "allow"}

        # Output result
        if result.get("type") == "block":
            # Block with error code 2
            print(result.get("error", "Blocked by governance policy"), file=sys.stderr)
            sys.exit(2)
        elif result.get("type") == "reminder":
            # Show reminder but allow
            print(result.get("message", ""), file=sys.stderr)
            sys.exit(0)
        else:
            # Allow silently
            sys.exit(0)

    except Exception as e:
        # On any error, allow (fail open for safety)
        print(f"[ERROR] Hook failed: {e}", file=sys.stderr)
        sys.exit(0)


if __name__ == '__main__':
    main()
