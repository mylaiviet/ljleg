"""
Email Sender for CredentialMate
Sends email alerts for critical issues and risks
"""

import smtplib
import yaml
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from pathlib import Path
from typing import Dict, List


class EmailSender:
    """Send email notifications"""

    def __init__(self, config_path: str = ".orchestration/email_config.yaml"):
        self.config_path = Path(config_path)
        self.config = self._load_config()

    def _load_config(self) -> Dict:
        """Load email configuration from YAML file"""
        if not self.config_path.exists():
            print(f"Warning: Email config not found at {self.config_path}")
            print("Email notifications are disabled. Create email_config.yaml to enable.")
            return {'email': {'enabled': False}}

        try:
            with open(self.config_path, 'r') as f:
                return yaml.safe_load(f)
        except Exception as e:
            print(f"Error loading email config: {e}")
            return {'email': {'enabled': False}}

    def send_risk_alert(self, risks: Dict, standup_file_path: str = None) -> bool:
        """
        Send email alert for detected risks

        Args:
            risks: Risk data from RiskAnalyzer
            standup_file_path: Optional path to standup HTML report

        Returns:
            True if email sent successfully
        """
        if not self.config.get('email', {}).get('enabled', False):
            print("Email notifications are disabled in config")
            return False

        # Check if we should send based on alert settings
        alerts = self.config.get('alerts', {})

        if not alerts.get('send_on_critical_issues', True) and len(risks.get('critical_issues', [])) == 0:
            if not alerts.get('send_on_blockers', True) and len(risks.get('blocked_tasks', [])) == 0:
                print("No alerts configured for current risk types")
                return False

        # Build email content
        subject, body = self._build_alert_email(risks, standup_file_path)

        # Send email
        return self._send_email(subject, body, is_html=True)

    def send_standup_summary(self, standup_file_path: str, kpis: Dict) -> bool:
        """
        Send daily standup summary email

        Args:
            standup_file_path: Path to standup HTML file
            kpis: KPI data

        Returns:
            True if email sent successfully
        """
        if not self.config.get('email', {}).get('enabled', False):
            return False

        subject = f"Daily Standup - {kpis['timestamp']}"

        # Read HTML file
        try:
            with open(standup_file_path, 'r', encoding='utf-8') as f:
                body = f.read()
        except Exception as e:
            print(f"Error reading standup file: {e}")
            return False

        return self._send_email(subject, body, is_html=True)

    def _build_alert_email(self, risks: Dict, standup_link: str = None) -> tuple:
        """Build alert email subject and body"""

        total_risks = risks['summary']['total_risks']
        severity = risks['summary']['severity']

        subject = f"🚨 CredentialMate Alert - {total_risks} Risk(s) Detected ({severity})"

        body_parts = []
        body_parts.append("<html><body style='font-family: Arial, sans-serif;'>")
        body_parts.append(f"<h2 style='color: #e74c3c;'>⚠️ ATTENTION REQUIRED</h2>")
        body_parts.append(f"<p><strong>{total_risks} risk(s) detected with {severity} severity</strong></p>")

        # Critical issues
        if risks['critical_issues']:
            body_parts.append("<h3>Critical Issues:</h3><ul>")
            for issue in risks['critical_issues']:
                body_parts.append(f"""
                <li style='margin: 10px 0; padding: 10px; background: #fee; border-left: 4px solid #e74c3c;'>
                    <strong>{issue['issue_id']}</strong>: {issue['title']}<br/>
                    <em>Severity: {issue['severity']} | Status: {issue['status']} | Age: {issue['age_days']} days</em><br/>
                    <em>Module: {issue['module']}</em>
                </li>
                """)
            body_parts.append("</ul>")

        # Blocked tasks
        if risks['blocked_tasks']:
            body_parts.append(f"<h3>Blocked Tasks ({len(risks['blocked_tasks'])}):</h3><ul>")
            for task in risks['blocked_tasks'][:5]:
                body_parts.append(f"""
                <li style='margin: 10px 0; padding: 10px; background: #fff5e6; border-left: 4px solid #f39c12;'>
                    <strong>{task['task_id']}</strong>: {task['task_name']}<br/>
                    <em>Agent: {task['agent']} | Priority: {task['priority']}</em>
                </li>
                """)
            body_parts.append("</ul>")

        # Action required
        body_parts.append("<h3>Action Required:</h3>")
        body_parts.append("<p>Please prioritize resolving the above issues to unblock progress.</p>")

        if standup_link:
            body_parts.append(f"<p><a href='file:///{standup_link}'>View Full Standup Report</a></p>")

        body_parts.append("</body></html>")

        return subject, "".join(body_parts)

    def _send_email(self, subject: str, body: str, is_html: bool = True) -> bool:
        """Send email via SMTP"""

        email_config = self.config.get('email', {})

        try:
            # Create message
            msg = MIMEMultipart('alternative')
            msg['Subject'] = subject
            msg['From'] = email_config.get('from_address', 'credentialmate@example.com')
            msg['To'] = ', '.join(email_config.get('to_addresses', []))

            # Attach body
            if is_html:
                msg.attach(MIMEText(body, 'html'))
            else:
                msg.attach(MIMEText(body, 'plain'))

            # Send via SMTP
            smtp_host = email_config.get('smtp_host', 'smtp.gmail.com')
            smtp_port = email_config.get('smtp_port', 587)
            username = email_config.get('username')
            password = email_config.get('password')

            server = smtplib.SMTP(smtp_host, smtp_port)
            server.starttls()

            if username and password:
                server.login(username, password)

            server.send_message(msg)
            server.quit()

            print(f"✓ Email sent successfully to {msg['To']}")
            return True

        except Exception as e:
            print(f"Error sending email: {e}")
            return False

    def test_connection(self) -> bool:
        """Test email configuration and connection"""

        if not self.config.get('email', {}).get('enabled', False):
            print("Email is not enabled in configuration")
            return False

        print("Testing email configuration...")

        email_config = self.config.get('email', {})
        print(f"SMTP Host: {email_config.get('smtp_host')}")
        print(f"SMTP Port: {email_config.get('smtp_port')}")
        print(f"From: {email_config.get('from_address')}")
        print(f"To: {email_config.get('to_addresses')}")

        # Try to send test email
        subject = "CredentialMate - Test Email"
        body = "<html><body><p>This is a test email from CredentialMate orchestration system.</p></body></html>"

        success = self._send_email(subject, body, is_html=True)

        if success:
            print("✓ Email configuration test passed!")
        else:
            print("✗ Email configuration test failed")

        return success
