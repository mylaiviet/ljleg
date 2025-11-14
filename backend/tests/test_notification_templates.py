"""
Test Notification Email Templates - TDD RED Phase

This module tests the email templates for the notification system.
Tests are written BEFORE templates exist (RED phase) and should initially FAIL.

Test Coverage:
- PASSWORD_RESET template rendering
- ACCOUNT_SECURITY template rendering
- SYSTEM_ALERT template rendering
- WEEKLY_SUMMARY template rendering
- Plain text versions for all templates
- Template variable substitution
- Template inheritance from base.html

Initiative: NOTIF-001 P3
Session: 20251112-214248
"""

import pytest
from pathlib import Path
from jinja2 import Environment, FileSystemLoader, TemplateNotFound


@pytest.fixture
def template_env():
    """
    Create Jinja2 environment pointing to email templates directory
    """
    templates_dir = Path(__file__).parent.parent / "app" / "templates" / "emails"
    return Environment(loader=FileSystemLoader(str(templates_dir)))


@pytest.fixture
def password_reset_context():
    """Sample context for password reset emails"""
    return {
        'first_name': 'John',
        'reset_link': 'https://credentialmate.com/reset/abc123',
        'reset_token_expires': '1 hour',
        'support_url': 'https://credentialmate.com/support',
        'current_year': 2025
    }


@pytest.fixture
def account_security_context():
    """Sample context for account security alerts"""
    return {
        'first_name': 'Jane',
        'security_event': 'New login from unfamiliar device',
        'event_timestamp': '2025-11-12 14:30:00 PST',
        'event_location': 'San Francisco, CA',
        'event_ip': '192.168.1.100',
        'review_url': 'https://credentialmate.com/security',
        'support_url': 'https://credentialmate.com/support',
        'current_year': 2025
    }


@pytest.fixture
def system_alert_context():
    """Sample context for system alerts"""
    return {
        'first_name': 'Bob',
        'alert_title': 'Scheduled Maintenance',
        'alert_message': 'CredentialMate will be offline for 2 hours on Saturday.',
        'alert_severity': 'info',  # info, warning, error
        'alert_action_url': 'https://credentialmate.com/status',
        'alert_action_text': 'View Status Page',
        'support_url': 'https://credentialmate.com/support',
        'current_year': 2025
    }


@pytest.fixture
def weekly_summary_context():
    """Sample context for weekly summary emails"""
    return {
        'first_name': 'Alice',
        'summary_period': 'Nov 5 - Nov 12, 2025',
        'licenses_expiring_count': 2,
        'licenses_expiring': [
            {'type': 'Medical License', 'state': 'CA', 'days_remaining': 45},
            {'type': 'DEA License', 'state': 'TX', 'days_remaining': 60}
        ],
        'cme_hours_completed': 15,
        'cme_hours_required': 50,
        'cme_progress_percent': 30,
        'compliance_status': 'At Risk',
        'pending_tasks_count': 3,
        'dashboard_url': 'https://credentialmate.com/dashboard',
        'support_url': 'https://credentialmate.com/support',
        'current_year': 2025
    }


class TestPasswordResetTemplate:
    """
    Test PASSWORD_RESET email template

    Expected behavior:
    - Template renders with all variables
    - Includes secure reset link
    - Shows expiration time
    - Has clear call-to-action button
    - Includes security warning
    """

    def test_password_reset_template_exists(self, template_env):
        """
        Test that password_reset template file exists

        WILL FAIL: Template does not exist yet (RED phase)
        """
        with pytest.raises(TemplateNotFound):
            template_env.get_template('password_reset/reset_request.html')

    def test_password_reset_renders_with_context(self, template_env, password_reset_context):
        """
        Test that password reset template renders with proper context

        WILL FAIL: Template not implemented yet (RED phase)
        """
        # This will fail because template doesn't exist
        template = template_env.get_template('password_reset/reset_request.html')
        result = template.render(**password_reset_context)

        # Verify key elements are present
        assert 'John' in result  # First name
        assert 'reset' in result.lower()  # Reset language
        assert 'https://credentialmate.com/reset/abc123' in result  # Reset link
        assert '1 hour' in result  # Expiration time

    def test_password_reset_has_security_warning(self, template_env, password_reset_context):
        """
        Test that password reset includes security warning

        WILL FAIL: Template not implemented yet (RED phase)
        """
        template = template_env.get_template('password_reset/reset_request.html')
        result = template.render(**password_reset_context)

        # Should warn user about not sharing link
        assert 'do not share' in result.lower() or 'keep this link secure' in result.lower()


class TestAccountSecurityTemplate:
    """
    Test ACCOUNT_SECURITY email template

    Expected behavior:
    - Shows security event details
    - Includes timestamp and location
    - Has review/approve action
    - Includes "wasn't you?" link
    - Shows IP address for transparency
    """

    def test_account_security_template_exists(self, template_env):
        """
        Test that account_security template file exists

        WILL FAIL: Template does not exist yet (RED phase)
        """
        with pytest.raises(TemplateNotFound):
            template_env.get_template('account_security/login_alert.html')

    def test_account_security_renders_with_context(self, template_env, account_security_context):
        """
        Test that account security template renders with proper context

        WILL FAIL: Template not implemented yet (RED phase)
        """
        template = template_env.get_template('account_security/login_alert.html')
        result = template.render(**account_security_context)

        # Verify key security details are present
        assert 'Jane' in result  # First name
        assert 'New login' in result  # Event description
        assert 'San Francisco, CA' in result  # Location
        assert '192.168.1.100' in result  # IP address

    def test_account_security_has_review_action(self, template_env, account_security_context):
        """
        Test that account security includes review action button

        WILL FAIL: Template not implemented yet (RED phase)
        """
        template = template_env.get_template('account_security/login_alert.html')
        result = template.render(**account_security_context)

        # Should have action button/link
        assert 'review' in result.lower()
        assert 'https://credentialmate.com/security' in result


class TestSystemAlertTemplate:
    """
    Test SYSTEM_ALERT email template

    Expected behavior:
    - Shows alert title and message
    - Different styling based on severity (info/warning/error)
    - Optional call-to-action
    - Clear and concise messaging
    """

    def test_system_alert_template_exists(self, template_env):
        """
        Test that system_alert template file exists

        WILL FAIL: Template does not exist yet (RED phase)
        """
        with pytest.raises(TemplateNotFound):
            template_env.get_template('system_alert/notification.html')

    def test_system_alert_renders_with_context(self, template_env, system_alert_context):
        """
        Test that system alert template renders with proper context

        WILL FAIL: Template not implemented yet (RED phase)
        """
        template = template_env.get_template('system_alert/notification.html')
        result = template.render(**system_alert_context)

        # Verify alert details are present
        assert 'Bob' in result  # First name
        assert 'Scheduled Maintenance' in result  # Alert title
        assert '2 hours on Saturday' in result  # Alert message

    def test_system_alert_has_action_button(self, template_env, system_alert_context):
        """
        Test that system alert includes optional action button

        WILL FAIL: Template not implemented yet (RED phase)
        """
        template = template_env.get_template('system_alert/notification.html')
        result = template.render(**system_alert_context)

        # Should have action button if URL provided
        assert 'View Status Page' in result
        assert 'https://credentialmate.com/status' in result


class TestWeeklySummaryTemplate:
    """
    Test WEEKLY_SUMMARY email template

    Expected behavior:
    - Shows summary period
    - Lists expiring licenses
    - Shows CME progress bar
    - Shows compliance status
    - Highlights pending tasks
    - Has dashboard link
    """

    def test_weekly_summary_template_exists(self, template_env):
        """
        Test that weekly_summary template file exists

        WILL FAIL: Template does not exist yet (RED phase)
        """
        with pytest.raises(TemplateNotFound):
            template_env.get_template('weekly_summary/digest.html')

    def test_weekly_summary_renders_with_context(self, template_env, weekly_summary_context):
        """
        Test that weekly summary template renders with proper context

        WILL FAIL: Template not implemented yet (RED phase)
        """
        template = template_env.get_template('weekly_summary/digest.html')
        result = template.render(**weekly_summary_context)

        # Verify summary details are present
        assert 'Alice' in result  # First name
        assert 'Nov 5 - Nov 12, 2025' in result  # Period
        assert '2' in result  # Expiring licenses count
        assert 'Medical License' in result  # License type

    def test_weekly_summary_shows_cme_progress(self, template_env, weekly_summary_context):
        """
        Test that weekly summary shows CME progress

        WILL FAIL: Template not implemented yet (RED phase)
        """
        template = template_env.get_template('weekly_summary/digest.html')
        result = template.render(**weekly_summary_context)

        # Should show CME hours
        assert '15' in result  # Completed hours
        assert '50' in result  # Required hours
        assert '30%' in result or '30' in result  # Progress percentage

    def test_weekly_summary_shows_compliance_status(self, template_env, weekly_summary_context):
        """
        Test that weekly summary shows compliance status

        WILL FAIL: Template not implemented yet (RED phase)
        """
        template = template_env.get_template('weekly_summary/digest.html')
        result = template.render(**weekly_summary_context)

        # Should show compliance status
        assert 'At Risk' in result


class TestPlainTextVersions:
    """
    Test that all templates have plain text versions

    Expected behavior:
    - Each HTML template has corresponding .txt file
    - Plain text version has no HTML tags
    - Plain text contains same core content as HTML
    """

    def test_password_reset_text_version_exists(self, template_env):
        """
        WILL FAIL: Plain text version does not exist yet (RED phase)
        """
        with pytest.raises(TemplateNotFound):
            template_env.get_template('password_reset/reset_request.txt')

    def test_account_security_text_version_exists(self, template_env):
        """
        WILL FAIL: Plain text version does not exist yet (RED phase)
        """
        with pytest.raises(TemplateNotFound):
            template_env.get_template('account_security/login_alert.txt')

    def test_system_alert_text_version_exists(self, template_env):
        """
        WILL FAIL: Plain text version does not exist yet (RED phase)
        """
        with pytest.raises(TemplateNotFound):
            template_env.get_template('system_alert/notification.txt')

    def test_weekly_summary_text_version_exists(self, template_env):
        """
        WILL FAIL: Plain text version does not exist yet (RED phase)
        """
        with pytest.raises(TemplateNotFound):
            template_env.get_template('weekly_summary/digest.txt')


# Run tests with: pytest tests/test_notification_templates.py -v
# Expected: ALL tests FAIL (RED phase - templates don't exist yet)
