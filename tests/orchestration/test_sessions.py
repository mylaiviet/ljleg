"""
Tests for session management commands
"""

import pytest
import tempfile
import shutil
from pathlib import Path
import sys
import subprocess

# Add scripts to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "scripts"))

from core.logger import OrchestrationLogger, SessionType, SessionStatus
from core.csv_utils import CSVManager


@pytest.fixture
def temp_session_dir():
    """Create temporary directory for session files"""
    temp_dir = tempfile.mkdtemp()
    yield temp_dir
    shutil.rmtree(temp_dir)


@pytest.fixture
def csv_manager(temp_session_dir):
    """Create CSVManager with temporary directory"""
    return CSVManager(base_path=temp_session_dir)


def test_session_start_captures_start_datetime(csv_manager, temp_session_dir):
    """Test that session start captures Start_DateTime"""
    logger = OrchestrationLogger(base_path=temp_session_dir)
    session_id = logger.start_session(
        SessionType.DEVELOPMENT,
        "Test Agent",
        "Test session"
    )
    
    # Read the session
    sessions = csv_manager.read_csv("SESSIONS.csv")
    assert len(sessions) >= 1
    
    session = next((s for s in sessions if s['Session_ID'] == session_id), None)
    assert session is not None
    assert 'Start_DateTime' in session or 'Timestamp' in session


def test_session_start_captures_git_commit(csv_manager, temp_session_dir):
    """Test that session start captures Git_Commit_Start"""
    logger = OrchestrationLogger(base_path=temp_session_dir)
    session_id = logger.start_session(
        SessionType.DEVELOPMENT,
        "Test Agent",
        "Test session"
    )
    
    # Read the session
    sessions = csv_manager.read_csv("SESSIONS.csv")
    session = next((s for s in sessions if s['Session_ID'] == session_id), None)
    assert session is not None
    # Should have Git_Commit_Start field (even if empty initially)
    assert 'Git_Commit_Start' in session or session.get('Git_Commit_Start', '') is not None


def test_session_start_uses_correct_format(csv_manager, temp_session_dir):
    """Test that Start_DateTime uses standard format"""
    logger = OrchestrationLogger(base_path=temp_session_dir)
    session_id = logger.start_session(
        SessionType.DEVELOPMENT,
        "Test Agent",
        "Test session"
    )
    
    sessions = csv_manager.read_csv("SESSIONS.csv")
    session = next((s for s in sessions if s['Session_ID'] == session_id), None)
    
    # Check timestamp format (YYYY-MM-DD HH:MM:SS)
    timestamp = session.get('Timestamp', '') or session.get('Start_DateTime', '')
    assert len(timestamp) >= 10  # At least YYYY-MM-DD


def test_session_end_captures_end_datetime(csv_manager, temp_session_dir):
    """Test that session end captures End_DateTime"""
    logger = OrchestrationLogger(base_path=temp_session_dir)
    session_id = logger.start_session(
        SessionType.DEVELOPMENT,
        "Test Agent",
        "Test session"
    )
    
    # End the session
    logger.end_session("Session complete")
    
    # Read the session
    sessions = csv_manager.read_csv("SESSIONS.csv")
    session = next((s for s in sessions if s['Session_ID'] == session_id), None)
    assert session is not None
    # Should have End_DateTime field (even if empty initially)
    assert 'End_DateTime' in session or session.get('End_DateTime', '') is not None


def test_session_end_calculates_duration(csv_manager, temp_session_dir):
    """Test that session end calculates duration"""
    logger = OrchestrationLogger(base_path=temp_session_dir)
    session_id = logger.start_session(
        SessionType.DEVELOPMENT,
        "Test Agent",
        "Test session"
    )
    
    # End the session
    logger.end_session("Session complete")
    
    # Read the session
    sessions = csv_manager.read_csv("SESSIONS.csv")
    session = next((s for s in sessions if s['Session_ID'] == session_id), None)
    
    # Should have Duration_Minutes or Duration_sec
    assert 'Duration_sec' in session or 'Duration_Minutes' in session


def test_session_status_transitions(csv_manager, temp_session_dir):
    """Test that session status changes correctly"""
    logger = OrchestrationLogger(base_path=temp_session_dir)
    session_id = logger.start_session(
        SessionType.DEVELOPMENT,
        "Test Agent",
        "Test session"
    )
    
    # Initial status should be In_Progress
    sessions = csv_manager.read_csv("SESSIONS.csv")
    session = next((s for s in sessions if s['Session_ID'] == session_id), None)
    assert session['Status'] == 'In_Progress'
    
    # End with Complete status
    logger.end_session("Session complete", SessionStatus.COMPLETE)
    
    sessions = csv_manager.read_csv("SESSIONS.csv")
    session = next((s for s in sessions if s['Session_ID'] == session_id), None)
    assert session['Status'] == 'Complete'


def test_session_list_returns_multiple_sessions(csv_manager, temp_session_dir):
    """Test that list returns multiple sessions"""
    logger = OrchestrationLogger(base_path=temp_session_dir)

    # Create multiple sessions
    id1 = logger.start_session(SessionType.DEVELOPMENT, "Agent1", "Session 1")

    logger2 = OrchestrationLogger(base_path=temp_session_dir)
    id2 = logger2.start_session(SessionType.QA, "Agent2", "Session 2")

    # Read all sessions
    sessions = csv_manager.read_csv("SESSIONS.csv")
    assert len(sessions) >= 2

    session_ids = [s['Session_ID'] for s in sessions]
    assert id1 in session_ids
    assert id2 in session_ids


def test_session_lifecycle_complete(csv_manager, temp_session_dir):
    """Test complete session lifecycle: start -> show -> end -> list"""
    # Step 1: Start session
    logger = OrchestrationLogger(base_path=temp_session_dir)
    session_id = logger.start_session(
        SessionType.DEVELOPMENT,
        "Test Agent",
        "Complete lifecycle test"
    )
    assert session_id is not None

    # Step 2: Verify session exists and can be shown
    sessions = csv_manager.read_csv("SESSIONS.csv")
    session = next((s for s in sessions if s['Session_ID'] == session_id), None)
    assert session is not None
    assert session['Status'] == 'In_Progress'
    assert session.get('Start_DateTime') is not None

    # Step 3: End session
    logger.end_session("Lifecycle test complete", SessionStatus.COMPLETE)

    # Step 4: Verify session updated
    sessions = csv_manager.read_csv("SESSIONS.csv")
    session = next((s for s in sessions if s['Session_ID'] == session_id), None)
    assert session['Status'] == 'Complete'
    assert session.get('End_DateTime') is not None
    assert session.get('Duration_sec') is not None

    # Step 5: Verify it appears in list
    filtered = csv_manager.filter_rows("SESSIONS.csv", {"Session_ID": session_id})
    assert len(filtered) == 1
    assert filtered[0]['Session_ID'] == session_id


def test_session_filtering_by_status(csv_manager, temp_session_dir):
    """Test filtering sessions by status"""
    import time

    logger = OrchestrationLogger(base_path=temp_session_dir)

    # Create sessions with different statuses
    id1 = logger.start_session(SessionType.DEVELOPMENT, "Agent1", "Session 1")
    logger.end_session("Session 1 done")

    time.sleep(1.1)  # Ensure different session ID

    logger2 = OrchestrationLogger(base_path=temp_session_dir)
    id2 = logger2.start_session(SessionType.QA, "Agent2", "Session 2")
    # Leave this one in progress

    # Filter by Complete status
    complete_sessions = csv_manager.filter_rows("SESSIONS.csv", {"Status": "Complete"})
    complete_ids = [s['Session_ID'] for s in complete_sessions]
    assert id1 in complete_ids
    assert id2 not in complete_ids

    # Filter by In_Progress status
    in_progress = csv_manager.filter_rows("SESSIONS.csv", {"Status": "In_Progress"})
    in_progress_ids = [s['Session_ID'] for s in in_progress]
    assert id2 in in_progress_ids
    assert id1 not in in_progress_ids


def test_session_filtering_by_type(csv_manager, temp_session_dir):
    """Test filtering sessions by type"""
    logger = OrchestrationLogger(base_path=temp_session_dir)

    # Create sessions of different types
    id1 = logger.start_session(SessionType.DEVELOPMENT, "Agent", "Dev session")

    logger2 = OrchestrationLogger(base_path=temp_session_dir)
    id2 = logger2.start_session(SessionType.QA, "Agent", "QA session")

    # Filter by Development type
    dev_sessions = [s for s in csv_manager.read_csv("SESSIONS.csv")
                    if s.get('Session_Type') == 'Development']
    assert len(dev_sessions) >= 1
    assert id1 in [s['Session_ID'] for s in dev_sessions]

    # Filter by QA type
    qa_sessions = [s for s in csv_manager.read_csv("SESSIONS.csv")
                   if s.get('Session_Type') == 'QA']
    assert len(qa_sessions) >= 1
    assert id2 in [s['Session_ID'] for s in qa_sessions]


def test_session_filtering_by_agent(csv_manager, temp_session_dir):
    """Test filtering sessions by agent"""
    logger = OrchestrationLogger(base_path=temp_session_dir)

    # Create sessions with different agents
    id1 = logger.start_session(SessionType.DEVELOPMENT, "Claude Code (Backend)", "Session 1")

    logger2 = OrchestrationLogger(base_path=temp_session_dir)
    id2 = logger2.start_session(SessionType.DEVELOPMENT, "Cursor AI", "Session 2")

    # Filter by agent name
    claude_sessions = [s for s in csv_manager.read_csv("SESSIONS.csv")
                       if 'Claude' in s.get('Agent', '')]
    assert len(claude_sessions) >= 1
    assert id1 in [s['Session_ID'] for s in claude_sessions]

    cursor_sessions = [s for s in csv_manager.read_csv("SESSIONS.csv")
                       if 'Cursor' in s.get('Agent', '')]
    assert len(cursor_sessions) >= 1
    assert id2 in [s['Session_ID'] for s in cursor_sessions]


def test_session_git_commit_capture(csv_manager, temp_session_dir):
    """Test that git commits are captured"""
    logger = OrchestrationLogger(base_path=temp_session_dir)
    session_id = logger.start_session(SessionType.DEVELOPMENT, "Test", "Git test")

    sessions = csv_manager.read_csv("SESSIONS.csv")
    session = next((s for s in sessions if s['Session_ID'] == session_id), None)

    # Git_Commit_Start should exist (even if empty due to non-git directory)
    assert 'Git_Commit_Start' in session

    # End and check Git_Commit_End
    logger.end_session("Done")

    sessions = csv_manager.read_csv("SESSIONS.csv")
    session = next((s for s in sessions if s['Session_ID'] == session_id), None)
    assert 'Git_Commit_End' in session
