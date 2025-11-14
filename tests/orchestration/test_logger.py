"""
Tests for orchestration logger
"""

import pytest
import tempfile
import shutil
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent.parent / "scripts"))

from core.logger import OrchestrationLogger, SessionType, SessionStatus
from core.csv_utils import CSVManager


@pytest.fixture
def temp_dir():
    """Create temporary directory"""
    temp_dir = tempfile.mkdtemp()
    yield temp_dir
    shutil.rmtree(temp_dir)


@pytest.fixture
def logger(temp_dir):
    """Create logger with temporary directory"""
    return OrchestrationLogger(base_path=temp_dir)


def test_start_session(temp_dir, logger):
    """Test starting a session"""
    session_id = logger.start_session(
        SessionType.DEVELOPMENT,
        "TestAgent",
        "Test session"
    )

    assert session_id is not None
    assert len(session_id) == 15  # YYYYMMDD-HHMMSS format

    # Verify session was logged
    csv_manager = CSVManager(base_path=temp_dir)
    sessions = csv_manager.read_csv("SESSIONS.csv")
    assert len(sessions) == 1
    assert sessions[0]["Session_ID"] == session_id
    assert sessions[0]["Session_Type"] == "Development"
    assert sessions[0]["Agent"] == "TestAgent"


def test_log_task(temp_dir, logger):
    """Test logging a task"""
    logger.log_task(
        task_id="TEST-001",
        plan_id="PLAN-001",
        description="Test task",
        status="Pending",
        agent="TestAgent"
    )

    # Verify task was logged
    csv_manager = CSVManager(base_path=temp_dir)
    tasks = csv_manager.read_csv("TASK_LOG.csv")
    assert len(tasks) == 1
    assert tasks[0]["Task_ID"] == "TEST-001"
    assert tasks[0]["Description"] == "Test task"


def test_log_issue(temp_dir, logger):
    """Test logging an issue"""
    logger.log_issue(
        issue_id="ISSUE-001",
        severity="High",
        category="Bug",
        description="Test issue",
        status="Open"
    )

    # Verify issue was logged
    csv_manager = CSVManager(base_path=temp_dir)
    issues = csv_manager.read_csv("ISSUES_LOG.csv")
    assert len(issues) == 1
    assert issues[0]["Issue_ID"] == "ISSUE-001"
    assert issues[0]["Severity"] == "High"


def test_log_knowledge(temp_dir, logger):
    """Test logging knowledge base entry"""
    logger.log_knowledge(
        kb_id="KB-001",
        category="Pattern",
        problem="Test problem",
        solution="Test solution",
        tags="test,unit"
    )

    # Verify knowledge was logged
    csv_manager = CSVManager(base_path=temp_dir)
    kb = csv_manager.read_csv("KNOWLEDGE_BASE.csv")
    assert len(kb) == 1
    assert kb[0]["KB_ID"] == "KB-001"
    assert kb[0]["Category"] == "Pattern"


def test_log_automation_event(temp_dir, logger):
    """Test logging automation event"""
    logger.log_automation_event(
        phase=0,
        phase_name="Test Phase",
        status="SUCCESS",
        duration=1.5,
        details="Test completed"
    )

    # Verify event was logged
    csv_manager = CSVManager(base_path=temp_dir)
    events = csv_manager.read_csv("AUTOMATION_LOG.csv")
    assert len(events) == 1
    assert events[0]["Phase"] == "0"
    assert events[0]["Status"] == "SUCCESS"
