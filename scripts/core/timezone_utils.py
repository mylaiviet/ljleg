#!/usr/bin/env python3
"""
Timezone utilities for orchestration system
Two-timezone system: Session IDs in local time, timestamps in UTC
"""

from datetime import datetime, timezone, timedelta
from typing import Tuple


def get_local_session_id() -> str:
    """
    Generate session ID in local timezone (CST)
    Format: YYYYMMDD-HHMMSS

    Returns:
        str: Session ID like "20251110-185214"
    """
    # CST is UTC-6
    CST = timezone(timedelta(hours=-6))
    now_cst = datetime.now(CST)
    return now_cst.strftime('%Y%m%d-%H%M%S')


def get_utc_timestamp() -> str:
    """
    Get current UTC timestamp in ISO 8601 format with 'Z' suffix

    Returns:
        str: UTC timestamp like "2025-11-10T18:52:14Z"
    """
    return datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')


def calculate_duration_minutes(start: str, end: str) -> float:
    """
    Calculate duration in minutes between two ISO 8601 timestamps

    Args:
        start: Start timestamp "2025-11-10T18:12:09Z"
        end: End timestamp "2025-11-10T20:45:33Z"

    Returns:
        float: Duration in minutes (153.4)
    """
    try:
        # Parse timestamps
        start_dt = datetime.fromisoformat(start.replace('Z', '+00:00'))
        end_dt = datetime.fromisoformat(end.replace('Z', '+00:00'))

        # Calculate difference
        duration_sec = (end_dt - start_dt).total_seconds()
        return round(duration_sec / 60.0, 2)
    except (ValueError, AttributeError):
        return 0.0


def format_duration(minutes: float) -> str:
    """
    Format duration minutes into human-readable string

    Args:
        minutes: Duration in minutes (153.4)

    Returns:
        str: Formatted duration "2h 33m"
    """
    if minutes < 60:
        return f"{int(minutes)}m"

    hours = int(minutes // 60)
    mins = int(minutes % 60)
    return f"{hours}h {mins}m"


def parse_session_id_to_datetime(session_id: str) -> Tuple[datetime, str]:
    """
    Parse session ID to datetime object

    Args:
        session_id: Session ID like "20251110-185214"

    Returns:
        tuple: (datetime object, error string if any)
    """
    try:
        # Parse format: YYYYMMDD-HHMMSS
        dt = datetime.strptime(session_id, '%Y%m%d-%H%M%S')
        # Assume CST timezone
        CST = timezone(timedelta(hours=-6))
        dt = dt.replace(tzinfo=CST)
        return (dt, "")
    except ValueError as e:
        return (None, f"Invalid session_id format: {e}")
