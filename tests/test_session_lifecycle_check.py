#!/usr/bin/env python3
"""
Tests for session lifecycle check hook
Tests session tracking enforcement at various lifecycle points
"""

import csv
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, MagicMock

# Add scripts directory to path
sys.path.insert(0, str(Path(__file__).parent.parent / 'scripts' / 'hooks'))

import session_lifecycle_check


class TestSessionLifecycleCheck(unittest.TestCase):
    """Test session lifecycle enforcement"""

    def setUp(self):
        """Create temporary test environment"""
        self.test_dir = tempfile.mkdtemp()
        self.csv_path = Path(self.test_dir) / 'SESSIONS.csv'

        # Patch the CSV path in the module
        self.original_check = session_lifecycle_check.check_active_session

        def mock_check():
            if not self.csv_path.exists():
                return None
            with open(self.csv_path, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                sessions = list(reader)
            active = [s for s in sessions if s.get('Status', '').lower() in ['in progress', 'active', 'in_progress']]
            return active[0] if active else None

        session_lifecycle_check.check_active_session = mock_check

    def tearDown(self):
        """Cleanup test environment"""
        session_lifecycle_check.check_active_session = self.original_check
        if self.csv_path.exists():
            self.csv_path.unlink()
        Path(self.test_dir).rmdir()

    def _create_sessions_csv(self, sessions):
        """Helper to create test SESSIONS.csv"""
        with open(self.csv_path, 'w', encoding='utf-8', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=['Session_ID', 'Status', 'Agent', 'Timestamp'])
            writer.writeheader()
            writer.writerows(sessions)

    def test_check_active_session_exists(self):
        """Test detecting an active session"""
        self._create_sessions_csv([
            {'Session_ID': 'SES_001', 'Status': 'In Progress', 'Agent': 'Test Agent', 'Timestamp': '2025-11-11'}
        ])

        result = session_lifecycle_check.check_active_session()
        self.assertIsNotNone(result)
        self.assertEqual(result['Session_ID'], 'SES_001')

    def test_check_active_session_not_exists(self):
        """Test when no active session exists"""
        self._create_sessions_csv([
            {'Session_ID': 'SES_001', 'Status': 'Complete', 'Agent': 'Test Agent', 'Timestamp': '2025-11-11'}
        ])

        result = session_lifecycle_check.check_active_session()
        self.assertIsNone(result)

    def test_check_active_session_no_csv(self):
        """Test when CSV file doesn't exist"""
        result = session_lifecycle_check.check_active_session()
        self.assertIsNone(result)

    def test_session_start_check_no_active_session(self):
        """Test SessionStart hook when no active session"""
        self._create_sessions_csv([])

        result = session_lifecycle_check.session_start_check()

        self.assertEqual(result['type'], 'reminder')
        self.assertIn('/start', result['message'])
        self.assertIn('SESSION START REQUIRED', result['message'])

    def test_session_start_check_with_active_session(self):
        """Test SessionStart hook when active session already exists"""
        self._create_sessions_csv([
            {'Session_ID': 'SES_001', 'Status': 'In Progress', 'Agent': 'Previous Agent', 'Timestamp': '2025-11-11 10:00'}
        ])

        result = session_lifecycle_check.session_start_check()

        self.assertEqual(result['type'], 'reminder')
        self.assertIn('ACTIVE SESSION DETECTED', result['message'])
        self.assertIn('SES_001', result['message'])
        self.assertIn('/end', result['message'])

    def test_user_prompt_submit_starting_session(self):
        """Test UserPromptSubmit allows /start commands"""
        self._create_sessions_csv([])

        hook_data = {
            'event': 'UserPromptSubmit',
            'prompt': '/start a new session'
        }

        result = session_lifecycle_check.user_prompt_submit_check(hook_data)

        self.assertEqual(result['type'], 'allow')

    def test_user_prompt_submit_question_without_session(self):
        """Test UserPromptSubmit allows read-only questions"""
        self._create_sessions_csv([])

        hook_data = {
            'event': 'UserPromptSubmit',
            'prompt': 'what is the purpose of this function?'
        }

        result = session_lifecycle_check.user_prompt_submit_check(hook_data)

        self.assertEqual(result['type'], 'allow')

    def test_user_prompt_submit_work_without_session(self):
        """Test UserPromptSubmit blocks work prompts without active session"""
        self._create_sessions_csv([])

        hook_data = {
            'event': 'UserPromptSubmit',
            'prompt': 'implement the new authentication feature'
        }

        result = session_lifecycle_check.user_prompt_submit_check(hook_data)

        self.assertEqual(result['type'], 'block')
        self.assertIn('NO ACTIVE SESSION', result['error'])
        self.assertIn('/start', result['error'])

    def test_user_prompt_submit_work_with_session(self):
        """Test UserPromptSubmit allows work with active session"""
        self._create_sessions_csv([
            {'Session_ID': 'SES_001', 'Status': 'In Progress', 'Agent': 'Test Agent', 'Timestamp': '2025-11-11'}
        ])

        hook_data = {
            'event': 'UserPromptSubmit',
            'prompt': 'implement the new authentication feature'
        }

        result = session_lifecycle_check.user_prompt_submit_check(hook_data)

        self.assertEqual(result['type'], 'allow')

    def test_user_prompt_submit_ending_session_reminder(self):
        """Test UserPromptSubmit reminds about /end command"""
        self._create_sessions_csv([
            {'Session_ID': 'SES_001', 'Status': 'In Progress', 'Agent': 'Test Agent', 'Timestamp': '2025-11-11'}
        ])

        hook_data = {
            'event': 'UserPromptSubmit',
            'prompt': 'end this session please'
        }

        result = session_lifecycle_check.user_prompt_submit_check(hook_data)

        self.assertEqual(result['type'], 'reminder')
        self.assertIn('PROPER SESSION END REQUIRED', result['message'])
        self.assertIn('/end', result['message'])

    def test_work_keywords_detection(self):
        """Test various work keywords are properly detected"""
        work_prompts = [
            'create a new component',
            'fix the bug in authentication',
            'update the database schema',
            'refactor the API code',
            'delete the old files',
            'add tests for the feature'
        ]

        self._create_sessions_csv([])

        for prompt in work_prompts:
            hook_data = {'event': 'UserPromptSubmit', 'prompt': prompt}
            result = session_lifecycle_check.user_prompt_submit_check(hook_data)
            self.assertEqual(result['type'], 'block', f"Failed to block work prompt: {prompt}")

    def test_question_keywords_detection(self):
        """Test various question keywords are properly allowed"""
        question_prompts = [
            'what is this function doing?',
            'how do I run tests?',
            'can you explain the architecture?',
            'show me the API endpoints',
            'where is the configuration file?'
        ]

        self._create_sessions_csv([])

        for prompt in question_prompts:
            hook_data = {'event': 'UserPromptSubmit', 'prompt': prompt}
            result = session_lifecycle_check.user_prompt_submit_check(hook_data)
            self.assertEqual(result['type'], 'allow', f"Failed to allow question: {prompt}")


class TestSessionLifecycleCheckIntegration(unittest.TestCase):
    """Integration tests for the hook script"""

    def setUp(self):
        """Setup test environment"""
        self.test_dir = tempfile.mkdtemp()
        self.csv_path = Path(self.test_dir) / '.orchestration' / 'SESSIONS.csv'
        self.csv_path.parent.mkdir(parents=True, exist_ok=True)

    def tearDown(self):
        """Cleanup"""
        if self.csv_path.exists():
            self.csv_path.unlink()
        self.csv_path.parent.rmdir()
        Path(self.test_dir).rmdir()

    @patch('sys.stdin')
    @patch('sys.exit')
    def test_main_session_start_event(self, mock_exit, mock_stdin):
        """Test main() with SessionStart event"""
        mock_stdin.isatty.return_value = False
        mock_stdin.read.return_value = json.dumps({'event': 'SessionStart'})

        # Mock check_active_session to return None
        with patch.object(session_lifecycle_check, 'check_active_session', return_value=None):
            session_lifecycle_check.main()

        # Should exit 0 (allow with reminder)
        mock_exit.assert_called_with(0)

    @patch('sys.stdin')
    @patch('sys.exit')
    def test_main_unknown_event_allows(self, mock_exit, mock_stdin):
        """Test main() allows unknown events by default"""
        mock_stdin.isatty.return_value = False
        mock_stdin.read.return_value = json.dumps({'event': 'UnknownEvent'})

        session_lifecycle_check.main()

        # Should exit 0 (allow)
        mock_exit.assert_called_with(0)

    @patch('sys.stdin')
    @patch('sys.exit')
    def test_main_exception_fails_open(self, mock_exit, mock_stdin):
        """Test main() fails open on exceptions"""
        mock_stdin.isatty.return_value = False
        mock_stdin.read.side_effect = Exception("Test error")

        session_lifecycle_check.main()

        # Should exit 0 (fail open for safety)
        mock_exit.assert_called_with(0)


if __name__ == '__main__':
    unittest.main()
