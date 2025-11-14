"""
Orchestration Logger for CredentialMate
Session-based logging with timestamps and structured output
"""

import csv
import os
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any
from enum import Enum
from rich.console import Console

console = Console()


class LogLevel(Enum):
    """Log severity levels"""
    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


class SessionType(Enum):
    """Session types for orchestration"""
    DEVELOPMENT = "Development"
    QA = "QA"
    PLANNING = "Planning"
    ORCHESTRATION = "Orchestration"
    DOCUMENTATION = "Documentation"
    AUTOMATION = "Automation"


class SessionStatus(Enum):
    """Session status values"""
    IN_PROGRESS = "In_Progress"
    COMPLETE = "Complete"
    SUSPENDED = "Suspended"
    FAILED = "Failed"


class OrchestrationLogger:
    """
    Centralized logging for orchestration activities
    Logs to both console and CSV files
    """

    def __init__(self, base_path: str = ".orchestration", session_id: Optional[str] = None):
        self.base_path = Path(base_path)
        self.base_path.mkdir(parents=True, exist_ok=True)

        # Generate session ID if not provided
        self.session_id = session_id or self._generate_session_id()
        self.session_start_time = datetime.now()

    def _generate_session_id(self) -> str:
        """Generate unique session ID: YYYYMMDD-HHMMSS"""
        return datetime.now().strftime('%Y%m%d-%H%M%S')

    def _get_timestamp(self) -> str:
        """Get current timestamp in standard format"""
        return datetime.now().strftime('%Y-%m-%d %H:%M:%S')

    def _get_git_commit(self) -> str:
        """Get current git commit hash"""
        try:
            result = subprocess.run(
                ['git', 'rev-parse', 'HEAD'],
                capture_output=True,
                text=True,
                timeout=5
            )
            if result.returncode == 0:
                return result.stdout.strip()[:7]  # Short hash
        except (subprocess.TimeoutExpired, FileNotFoundError, OSError):
            pass
        return ""

    def log(self, message: str, level: LogLevel = LogLevel.INFO):
        """
        Log message to console with appropriate formatting

        Args:
            message: Log message
            level: Log severity level
        """
        timestamp = self._get_timestamp()
        color_map = {
            LogLevel.DEBUG: "dim",
            LogLevel.INFO: "white",
            LogLevel.WARNING: "yellow",
            LogLevel.ERROR: "red",
            LogLevel.CRITICAL: "bold red"
        }

        color = color_map.get(level, "white")
        console.print(f"[{color}][{timestamp}] [{level.value}] {message}[/{color}]")

    def start_session(self, session_type: SessionType, agent: str, summary: str) -> str:
        """
        Start a new orchestration session

        Args:
            session_type: Type of session
            agent: Name of the agent/tool executing
            summary: Session summary/description

        Returns:
            Session ID
        """
        start_time = self._get_timestamp()
        git_commit = self._get_git_commit()

        # Match the exact column order in SESSIONS.csv header
        session_row = {
            'Session_ID': self.session_id,
            'Start_DateTime': start_time,
            'End_DateTime': '',  # Filled in when session ends
            'Session_Type': session_type.value,
            'Agent': agent,
            'Role': '',  # Optional role field
            'Status': SessionStatus.IN_PROGRESS.value,
            'Summary': summary,
            'Tasks_Completed': '0',
            'Issues_Logged': '0',
            'Git_Commit_Start': git_commit,
            'Git_Commit_End': '',  # Filled in when session ends
            'Duration_Minutes': '',  # Filled in when session ends
            'Notes': '',  # Optional notes field
            'Duration_sec': ''  # Filled in when session ends
        }

        sessions_file = self.base_path / 'SESSIONS.csv'
        file_exists = sessions_file.exists()

        # Define fieldnames to match CSV header order
        fieldnames = [
            'Session_ID', 'Start_DateTime', 'End_DateTime', 'Session_Type',
            'Agent', 'Role', 'Status', 'Summary', 'Tasks_Completed',
            'Issues_Logged', 'Git_Commit_Start', 'Git_Commit_End',
            'Duration_Minutes', 'Notes', 'Duration_sec'
        ]

        with open(sessions_file, 'a', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)

            if not file_exists:
                writer.writeheader()

            writer.writerow(session_row)

        self.log(f"Started {session_type.value} session: {self.session_id}", LogLevel.INFO)
        return self.session_id

    def end_session(self, summary: str, status: SessionStatus = SessionStatus.COMPLETE):
        """
        End the current session

        Args:
            summary: Final session summary
            status: Final session status
        """
        duration = (datetime.now() - self.session_start_time).total_seconds()
        end_time = self._get_timestamp()
        git_commit_end = self._get_git_commit()
        duration_minutes = duration / 60

        # Update session in SESSIONS.csv
        sessions_file = self.base_path / 'SESSIONS.csv'

        if not sessions_file.exists():
            self.log("Sessions file not found, cannot update session", LogLevel.WARNING)
            return

        # Read all sessions
        rows = []
        with open(sessions_file, 'r', newline='', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            rows = list(reader)

        # Update the current session
        for row in rows:
            if row['Session_ID'] == self.session_id:
                row['Status'] = status.value
                row['Summary'] = f"{row.get('Summary', '')} | {summary}"
                row['End_DateTime'] = end_time
                row['Git_Commit_End'] = git_commit_end
                row['Duration_sec'] = f"{duration:.2f}"
                row['Duration_Minutes'] = f"{duration_minutes:.1f}"
                break

        # Write back with consistent field order
        fieldnames = [
            'Session_ID', 'Start_DateTime', 'End_DateTime', 'Session_Type',
            'Agent', 'Role', 'Status', 'Summary', 'Tasks_Completed',
            'Issues_Logged', 'Git_Commit_Start', 'Git_Commit_End',
            'Duration_Minutes', 'Notes', 'Duration_sec'
        ]
        with open(sessions_file, 'w', newline='', encoding='utf-8') as f:
            if rows:
                writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction='ignore')
                writer.writeheader()
                writer.writerows(rows)

        self.log(f"Ended session {self.session_id} with status: {status.value} ({duration:.2f}s)", LogLevel.INFO)

    def log_task(self, task_id: str, plan_id: str, description: str,
                 status: str = "Pending", agent: str = "System"):
        """
        Log a task to TASK_LOG.csv

        Args:
            task_id: Unique task identifier
            plan_id: Reference to PROJECT_PLAN task
            description: Task description
            status: Task status
            agent: Agent responsible
        """
        task_row = {
            'Task_ID': task_id,
            'Session_ID': self.session_id,
            'Timestamp': self._get_timestamp(),
            'Plan_ID': plan_id,
            'Description': description,
            'Status': status,
            'Agent': agent
        }

        task_log_file = self.base_path / 'TASK_LOG.csv'
        file_exists = task_log_file.exists()

        with open(task_log_file, 'a', newline='', encoding='utf-8') as f:
            fieldnames = task_row.keys()
            writer = csv.DictWriter(f, fieldnames=fieldnames)

            if not file_exists:
                writer.writeheader()

            writer.writerow(task_row)

        self.log(f"Logged task: {task_id} - {description[:50]}...", LogLevel.INFO)

    def log_automation_event(self, phase: int, phase_name: str, status: str,
                             duration: float, details: str = ""):
        """
        Log automation phase execution to AUTOMATION_LOG.csv

        Args:
            phase: Phase number (0-6)
            phase_name: Phase name
            status: Execution status (SUCCESS, FAIL, ERROR)
            duration: Execution time in seconds
            details: Additional details or error messages
        """
        import time

        event_row = {
            'Event_ID': f'{phase}-{int(time.time())}',
            'Timestamp': self._get_timestamp(),
            'Phase': phase,
            'Name': phase_name,
            'Status': status,
            'Duration_sec': round(duration, 2),
            'Details': details[:500]  # Limit details length
        }

        automation_log_file = self.base_path / 'AUTOMATION_LOG.csv'
        file_exists = automation_log_file.exists()

        with open(automation_log_file, 'a', newline='', encoding='utf-8') as f:
            fieldnames = event_row.keys()
            writer = csv.DictWriter(f, fieldnames=fieldnames)

            if not file_exists:
                writer.writeheader()

            writer.writerow(event_row)

        status_color = "green" if status == "SUCCESS" else "red"
        console.print(f"[{status_color}][{event_row['Timestamp']}] Phase {phase} — {phase_name}: {status} ({duration:.2f}s)[/{status_color}]")

    def log_issue(self, issue_id: str, severity: str, category: str,
                  description: str, status: str = "Open"):
        """
        Log an issue to ISSUES_LOG.csv

        Args:
            issue_id: Unique issue identifier
            severity: Critical, High, Medium, Low
            category: Bug, Enhancement, Documentation, etc.
            description: Issue description
            status: Open, In Progress, Resolved, Closed
        """
        issue_row = {
            'Issue_ID': issue_id,
            'Session_ID': self.session_id,
            'Timestamp': self._get_timestamp(),
            'Severity': severity,
            'Category': category,
            'Description': description,
            'Status': status
        }

        issues_file = self.base_path / 'ISSUES_LOG.csv'

        # Read existing to avoid duplicates
        existing_ids = set()
        if issues_file.exists():
            with open(issues_file, 'r', newline='', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                existing_ids = {row['Issue_ID'] for row in reader}

        if issue_id in existing_ids:
            self.log(f"Issue {issue_id} already exists", LogLevel.WARNING)
            return

        file_exists = issues_file.exists()

        with open(issues_file, 'a', newline='', encoding='utf-8') as f:
            fieldnames = issue_row.keys()
            writer = csv.DictWriter(f, fieldnames=fieldnames)

            if not file_exists:
                writer.writeheader()

            writer.writerow(issue_row)

        self.log(f"Logged issue: {issue_id} [{severity}] - {description[:50]}...", LogLevel.WARNING)

    def log_knowledge(self, kb_id: str, category: str, problem: str,
                      solution: str, tags: str = ""):
        """
        Log knowledge base entry to KNOWLEDGE_BASE.csv

        Args:
            kb_id: Unique knowledge base entry ID
            category: Category (Pattern, Bug, Lesson Learned, etc.)
            problem: Problem description
            solution: Solution description
            tags: Comma-separated tags
        """
        kb_row = {
            'KB_ID': kb_id,
            'Session_ID': self.session_id,
            'Timestamp': self._get_timestamp(),
            'Category': category,
            'Problem': problem,
            'Solution': solution,
            'Tags': tags
        }

        kb_file = self.base_path / 'KNOWLEDGE_BASE.csv'
        file_exists = kb_file.exists()

        with open(kb_file, 'a', newline='', encoding='utf-8') as f:
            fieldnames = kb_row.keys()
            writer = csv.DictWriter(f, fieldnames=fieldnames)

            if not file_exists:
                writer.writeheader()

            writer.writerow(kb_row)

        self.log(f"Logged knowledge: {kb_id} - {problem[:50]}...", LogLevel.INFO)

    def log_test_result(self, test_run_id: str, suite_name: str,
                        tests_passed: int, tests_failed: int,
                        coverage_pct: float, duration_sec: float):
        """
        Log test execution results to TESTING_RESULTS.csv

        Args:
            test_run_id: Unique test run identifier
            suite_name: Name of test suite executed
            tests_passed: Number of tests that passed
            tests_failed: Number of tests that failed
            coverage_pct: Code coverage percentage (0-100)
            duration_sec: Test execution time in seconds
        """
        test_row = {
            'Test_Run_ID': test_run_id,
            'Timestamp': self._get_timestamp(),
            'Suite_Name': suite_name,
            'Tests_Passed': tests_passed,
            'Tests_Failed': tests_failed,
            'Coverage_Pct': f"{coverage_pct:.2f}",
            'Duration_Sec': f"{duration_sec:.2f}"
        }

        testing_file = self.base_path / 'TESTING_RESULTS.csv'
        file_exists = testing_file.exists()

        with open(testing_file, 'a', newline='', encoding='utf-8') as f:
            fieldnames = test_row.keys()
            writer = csv.DictWriter(f, fieldnames=fieldnames)

            if not file_exists:
                writer.writeheader()

            writer.writerow(test_row)

        status = "PASS" if tests_failed == 0 else "FAIL"
        self.log(f"Test run {test_run_id}: {tests_passed} passed, {tests_failed} failed ({status})",
                 LogLevel.INFO if tests_failed == 0 else LogLevel.ERROR)

    def log_classification_result(self, doc_id: str, detected_type: str,
                                  confidence: float, ground_truth: str = "",
                                  model_used: str = ""):
        """
        Log document classification result to CLASSIFICATION_RESULTS.csv

        Args:
            doc_id: Document ID or filename
            detected_type: Detected document type
            confidence: Confidence score (0.0-1.0)
            ground_truth: Actual document type (if known)
            model_used: Model used for classification (e.g., "haiku", "sonnet")
        """
        match_status = ""
        if ground_truth:
            match_status = "Match" if detected_type == ground_truth else "Mismatch"

        classification_row = {
            'Doc_ID': doc_id,
            'Timestamp': self._get_timestamp(),
            'Detected_Type': detected_type,
            'Confidence': f"{confidence:.4f}",
            'Ground_Truth': ground_truth,
            'Match_Status': match_status,
            'Model_Used': model_used
        }

        classification_file = self.base_path / 'CLASSIFICATION_RESULTS.csv'
        file_exists = classification_file.exists()

        with open(classification_file, 'a', newline='', encoding='utf-8') as f:
            fieldnames = classification_row.keys()
            writer = csv.DictWriter(f, fieldnames=fieldnames)

            if not file_exists:
                writer.writeheader()

            writer.writerow(classification_row)

        self.log(f"Classification: {doc_id} → {detected_type} ({confidence:.2%})", LogLevel.INFO)

    def log_extraction_result(self, doc_id: str, fields_extracted: int,
                              field_confidence_json: str, validation_errors: str = "",
                              parser_method: str = ""):
        """
        Log document extraction result to EXTRACTION_RESULTS.csv

        Args:
            doc_id: Document ID or filename
            fields_extracted: Number of fields successfully extracted
            field_confidence_json: JSON string of field-level confidence scores
            validation_errors: Comma-separated list of validation errors
            parser_method: Parser method used (e.g., "rigid_schema", "conversational")
        """
        extraction_row = {
            'Doc_ID': doc_id,
            'Timestamp': self._get_timestamp(),
            'Fields_Extracted': fields_extracted,
            'Field_Confidence_JSON': field_confidence_json,
            'Validation_Errors': validation_errors[:500],  # Limit length
            'Parser_Method': parser_method
        }

        extraction_file = self.base_path / 'EXTRACTION_RESULTS.csv'
        file_exists = extraction_file.exists()

        with open(extraction_file, 'a', newline='', encoding='utf-8') as f:
            fieldnames = extraction_row.keys()
            writer = csv.DictWriter(f, fieldnames=fieldnames)

            if not file_exists:
                writer.writeheader()

            writer.writerow(extraction_row)

        status = "✓" if not validation_errors else "⚠"
        self.log(f"Extraction {status}: {doc_id} - {fields_extracted} fields",
                 LogLevel.INFO if not validation_errors else LogLevel.WARNING)

    def log_change(self, file_path: str, change_type: str, lines_changed: int = 0,
                   commit_hash: str = ""):
        """
        Log file change to CHANGE_LOG.csv

        Args:
            file_path: Path to file that was changed
            change_type: Type of change (created, modified, deleted)
            lines_changed: Number of lines added/removed
            commit_hash: Git commit hash (if committed)
        """
        if not commit_hash:
            commit_hash = self._get_git_commit()

        change_row = {
            'Timestamp': self._get_timestamp(),
            'Session_ID': self.session_id,
            'File_Path': file_path,
            'Change_Type': change_type,
            'Lines_Changed': lines_changed,
            'Commit_Hash': commit_hash
        }

        change_file = self.base_path / 'CHANGE_LOG.csv'
        file_exists = change_file.exists()

        with open(change_file, 'a', newline='', encoding='utf-8') as f:
            fieldnames = change_row.keys()
            writer = csv.DictWriter(f, fieldnames=fieldnames)

            if not file_exists:
                writer.writeheader()

            writer.writerow(change_row)

        self.log(f"Change logged: {change_type} {file_path}", LogLevel.INFO)
