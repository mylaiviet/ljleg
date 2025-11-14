"""
Risk Analyzer for CredentialMate
Identifies blockers, critical issues, and risks requiring attention
"""

import sys
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, List, Any

sys.path.insert(0, str(Path(__file__).parent.parent))
from core.csv_utils import CSVManager


class RiskAnalyzer:
    """Analyze and identify risks in the project"""

    def __init__(self):
        self.csv_manager = CSVManager()

    def analyze_all_risks(self) -> Dict[str, Any]:
        """Analyze all risks and return structured data"""

        tasks = self.csv_manager.read_csv("PROJECT_PLAN.csv")
        issues = self.csv_manager.read_csv("ISSUES_LOG.csv")
        sessions = self.csv_manager.read_csv("SESSIONS.csv")

        risks = {
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'critical_issues': self._find_critical_issues(issues),
            'blocked_tasks': self._find_blocked_tasks(tasks),
            'overdue_items': self._find_overdue_items(tasks),
            'dependency_issues': self._find_dependency_issues(tasks),
            'inactivity_warnings': self._check_inactivity(sessions),
            'summary': {}
        }

        # Calculate summary
        total_risks = (
            len(risks['critical_issues']) +
            len(risks['blocked_tasks']) +
            len(risks['overdue_items']) +
            len(risks['dependency_issues'])
        )

        risks['summary'] = {
            'total_risks': total_risks,
            'severity': 'HIGH' if total_risks >= 3 else 'MEDIUM' if total_risks >= 1 else 'LOW',
            'requires_immediate_action': len(risks['critical_issues']) > 0 or len(risks['blocked_tasks']) > 2,
            'alert_required': len(risks['critical_issues']) > 0
        }

        return risks

    def _find_critical_issues(self, issues: List[Dict]) -> List[Dict]:
        """Find all critical issues that are open"""

        critical_issues = []

        for issue in issues:
            if issue.get('Severity') == 'Critical' and issue.get('Status') != 'RESOLVED':
                critical_issues.append({
                    'issue_id': issue.get('Issue_ID', 'Unknown'),
                    'title': issue.get('Title', 'No title'),
                    'severity': issue.get('Severity', 'Unknown'),
                    'status': issue.get('Status', 'Unknown'),
                    'date': issue.get('Date', 'Unknown'),
                    'module': issue.get('Module', 'Unknown'),
                    'root_cause': issue.get('Root_Cause', 'Not analyzed'),
                    'age_days': self._calculate_age(issue.get('Date', ''))
                })

        return critical_issues

    def _find_blocked_tasks(self, tasks: List[Dict]) -> List[Dict]:
        """Find all blocked tasks"""

        blocked = []

        for task in tasks:
            status = task.get('Status', '')
            if 'Blocked' in status or 'blocked' in status or '🔴' in status:
                blocked.append({
                    'task_id': task.get('Task_ID', 'Unknown'),
                    'task_name': task.get('Task_Name', 'No name'),
                    'status': status,
                    'agent': task.get('Agent', 'Unassigned'),
                    'module': task.get('Module', 'Unknown'),
                    'dependencies': task.get('Dependencies', 'None'),
                    'priority': task.get('Priority', 'Unknown')
                })

        return blocked

    def _find_overdue_items(self, tasks: List[Dict]) -> List[Dict]:
        """Find overdue or long-running tasks"""

        overdue = []

        # Note: This is simplified - in production you'd check actual dates
        # For now, we'll identify tasks that are "In Progress" as potentially at risk

        for task in tasks:
            status = task.get('Status', '')
            if 'In Progress' in status or 'in_progress' in status or '🔵' in status:
                # Check if task has been updated recently (if tracking is available)
                overdue.append({
                    'task_id': task.get('Task_ID', 'Unknown'),
                    'task_name': task.get('Task_Name', 'No name'),
                    'status': status,
                    'agent': task.get('Agent', 'Unassigned'),
                    'estimated_hours': task.get('Estimated_Hours', '0'),
                    'warning': 'In progress - monitor for delays'
                })

        return overdue[:5]  # Return top 5 as risks

    def _find_dependency_issues(self, tasks: List[Dict]) -> List[Dict]:
        """Find tasks with blocking dependencies"""

        dependency_issues = []

        for task in tasks:
            dependencies = task.get('Dependencies', '')
            if dependencies and dependencies != 'None' and dependencies != '':
                # Check if task is not completed and has dependencies
                if 'Complete' not in task.get('Status', ''):
                    dependency_issues.append({
                        'task_id': task.get('Task_ID', 'Unknown'),
                        'task_name': task.get('Task_Name', 'No name'),
                        'dependencies': dependencies,
                        'status': task.get('Status', 'Unknown'),
                        'impact': 'Waiting on: ' + dependencies
                    })

        return dependency_issues

    def _check_inactivity(self, sessions: List[Dict]) -> List[Dict]:
        """Check for inactivity warnings"""

        warnings = []

        if not sessions:
            warnings.append({
                'type': 'NO_SESSIONS',
                'message': 'No sessions logged - consider starting work tracking',
                'severity': 'MEDIUM'
            })
            return warnings

        # Check last session date
        if sessions:
            last_session = sessions[-1]
            last_timestamp = last_session.get('Timestamp', '')

            # Simple check - in production you'd parse the datetime
            warnings.append({
                'type': 'SESSION_ACTIVITY',
                'message': f'Last session: {last_timestamp}',
                'severity': 'INFO'
            })

        return warnings

    def _calculate_age(self, date_str: str) -> int:
        """Calculate age in days from date string"""

        if not date_str:
            return 0

        try:
            # Try to parse date (format: YYYY-MM-DD or similar)
            date_obj = datetime.strptime(date_str.split()[0], '%Y-%m-%d')
            age = (datetime.now() - date_obj).days
            return age
        except:
            return 0

    def get_risk_summary_text(self) -> str:
        """Get a text summary of risks for email/display"""

        risks = self.analyze_all_risks()

        summary_parts = []

        if risks['summary']['total_risks'] == 0:
            return "✅ No significant risks detected. All systems normal."

        summary_parts.append(f"⚠️ {risks['summary']['total_risks']} RISK(S) DETECTED")
        summary_parts.append(f"Severity: {risks['summary']['severity']}")
        summary_parts.append("")

        if risks['critical_issues']:
            summary_parts.append(f"🔴 {len(risks['critical_issues'])} Critical Issue(s):")
            for issue in risks['critical_issues'][:3]:
                summary_parts.append(f"  - {issue['issue_id']}: {issue['title']} ({issue['age_days']} days old)")

        if risks['blocked_tasks']:
            summary_parts.append(f"\n⚠️ {len(risks['blocked_tasks'])} Blocked Task(s):")
            for task in risks['blocked_tasks'][:3]:
                summary_parts.append(f"  - {task['task_id']}: {task['task_name']}")

        if risks['dependency_issues']:
            summary_parts.append(f"\n🔗 {len(risks['dependency_issues'])} Dependency Issue(s)")

        if risks['summary']['requires_immediate_action']:
            summary_parts.append("\n🚨 IMMEDIATE ACTION REQUIRED")

        return "\n".join(summary_parts)
