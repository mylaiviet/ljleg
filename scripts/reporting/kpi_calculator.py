"""
KPI Calculator for CredentialMate
Calculates key performance indicators from CSV data
"""

import sys
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, List, Any

sys.path.insert(0, str(Path(__file__).parent.parent))
from core.csv_utils import CSVManager


class KPICalculator:
    """Calculate KPIs from orchestration CSV data"""

    def __init__(self):
        self.csv_manager = CSVManager()

    def calculate_all_kpis(self) -> Dict[str, Any]:
        """Calculate all KPIs and return as dictionary"""

        # Load data
        tasks = self.csv_manager.read_csv("PROJECT_PLAN.csv")
        issues = self.csv_manager.read_csv("ISSUES_LOG.csv")
        sessions = self.csv_manager.read_csv("SESSIONS.csv")
        changes = self.csv_manager.read_csv("CHANGES_LOG.csv")

        kpis = {
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'tasks': self._calculate_task_kpis(tasks),
            'issues': self._calculate_issue_kpis(issues),
            'velocity': self._calculate_velocity(tasks, issues),
            'quality': self._calculate_quality_metrics(tasks, issues),
            'agents': self._calculate_agent_metrics(tasks, sessions),
            'risks': self._count_risks(tasks, issues)
        }

        return kpis

    def _calculate_task_kpis(self, tasks: List[Dict]) -> Dict[str, Any]:
        """Calculate task-related KPIs"""
        if not tasks:
            return {'total': 0, 'completed': 0, 'in_progress': 0, 'blocked': 0, 'completion_rate': 0}

        total = len(tasks)
        completed = len([t for t in tasks if 'Complete' in t.get('Status', '') or '✅' in t.get('Status', '')])
        in_progress = len([t for t in tasks if 'In Progress' in t.get('Status', '') or '🔵' in t.get('Status', '')])
        blocked = len([t for t in tasks if 'Blocked' in t.get('Status', '') or '🔴' in t.get('Status', '')])
        not_started = len([t for t in tasks if 'Not Started' in t.get('Status', '')])

        completion_rate = (completed / total * 100) if total > 0 else 0

        return {
            'total': total,
            'completed': completed,
            'in_progress': in_progress,
            'blocked': blocked,
            'not_started': not_started,
            'completion_rate': round(completion_rate, 1)
        }

    def _calculate_issue_kpis(self, issues: List[Dict]) -> Dict[str, Any]:
        """Calculate issue-related KPIs"""
        if not issues:
            return {'total': 0, 'open': 0, 'resolved': 0, 'critical': 0, 'avg_resolution_time': 0}

        total = len(issues)
        open_issues = len([i for i in issues if i.get('Status') in ['OPEN', 'Open', 'NEEDS MANUAL ACTION']])
        resolved = len([i for i in issues if 'RESOLVED' in i.get('Status', '') or 'Resolved' in i.get('Status', '')])
        critical = len([i for i in issues if i.get('Severity') == 'Critical'])
        high = len([i for i in issues if i.get('Severity') == 'High'])

        # Calculate average resolution time
        resolution_times = []
        for issue in issues:
            time_str = issue.get('Time_To_Resolve', '')
            if time_str and 'min' in time_str:
                try:
                    minutes = int(time_str.split()[0])
                    resolution_times.append(minutes)
                except:
                    pass
            elif time_str and 'hour' in time_str:
                try:
                    hours = float(time_str.split()[0])
                    resolution_times.append(hours * 60)
                except:
                    pass

        avg_resolution_time = sum(resolution_times) / len(resolution_times) if resolution_times else 0

        return {
            'total': total,
            'open': open_issues,
            'resolved': resolved,
            'critical': critical,
            'high': high,
            'avg_resolution_time_min': round(avg_resolution_time, 1)
        }

    def _calculate_velocity(self, tasks: List[Dict], issues: List[Dict]) -> Dict[str, Any]:
        """Calculate velocity metrics"""

        # Simple velocity calculation based on completed items
        # In real scenario, you'd calculate based on date ranges
        completed_tasks = len([t for t in tasks if 'Complete' in t.get('Status', '')])
        resolved_issues = len([i for i in issues if 'RESOLVED' in i.get('Status', '')])

        # Estimate daily velocity (this is a simple approximation)
        # In production, you'd track completion dates
        days_active = 30  # Placeholder - should calculate from actual date range

        task_velocity = completed_tasks / days_active if days_active > 0 else 0
        issue_velocity = resolved_issues / days_active if days_active > 0 else 0

        return {
            'tasks_per_day': round(task_velocity, 2),
            'issues_per_day': round(issue_velocity, 2),
            'total_completed': completed_tasks,
            'total_resolved': resolved_issues
        }

    def _calculate_quality_metrics(self, tasks: List[Dict], issues: List[Dict]) -> Dict[str, Any]:
        """Calculate quality-related metrics"""

        completed_tasks = len([t for t in tasks if 'Complete' in t.get('Status', '')])
        total_issues = len(issues)

        # Issues per task ratio
        issues_per_task = total_issues / completed_tasks if completed_tasks > 0 else 0

        return {
            'issues_per_task': round(issues_per_task, 2),
            'critical_issue_count': len([i for i in issues if i.get('Severity') == 'Critical']),
            'quality_score': max(0, 100 - (issues_per_task * 10))  # Simple quality score
        }

    def _calculate_agent_metrics(self, tasks: List[Dict], sessions: List[Dict]) -> Dict[str, Any]:
        """Calculate agent workload and productivity"""

        agent_workload = {}

        for task in tasks:
            agent = task.get('Agent', 'Unknown')
            if agent not in agent_workload:
                agent_workload[agent] = {'total': 0, 'completed': 0, 'in_progress': 0}

            agent_workload[agent]['total'] += 1

            if 'Complete' in task.get('Status', ''):
                agent_workload[agent]['completed'] += 1
            elif 'In Progress' in task.get('Status', ''):
                agent_workload[agent]['in_progress'] += 1

        return {
            'agents': agent_workload,
            'agent_count': len(agent_workload),
            'total_sessions': len(sessions)
        }

    def _count_risks(self, tasks: List[Dict], issues: List[Dict]) -> Dict[str, int]:
        """Count current risks"""

        blocked_tasks = len([t for t in tasks if 'Blocked' in t.get('Status', '') or '🔴' in t.get('Status', '')])
        critical_issues = len([i for i in issues if i.get('Severity') == 'Critical' and i.get('Status') != 'RESOLVED'])
        high_issues_open = len([i for i in issues if i.get('Severity') == 'High' and 'OPEN' in i.get('Status', '')])

        total_risks = blocked_tasks + critical_issues + high_issues_open

        return {
            'blocked_tasks': blocked_tasks,
            'critical_issues_open': critical_issues,
            'high_issues_open': high_issues_open,
            'total_risk_count': total_risks
        }

    def get_yesterday_today_tomorrow(self) -> Dict[str, Any]:
        """Get yesterday/today/tomorrow breakdown for standup"""

        tasks = self.csv_manager.read_csv("PROJECT_PLAN.csv")
        issues = self.csv_manager.read_csv("ISSUES_LOG.csv")

        # Note: This is simplified - in production you'd filter by actual dates
        completed = [t for t in tasks if 'Complete' in t.get('Status', '')]
        in_progress = [t for t in tasks if 'In Progress' in t.get('Status', '') or '🔵' in t.get('Status', '')]
        not_started = [t for t in tasks if 'Not Started' in t.get('Status', '')]

        resolved_issues = [i for i in issues if 'RESOLVED' in i.get('Status', '')]
        open_issues = [i for i in issues if 'OPEN' in i.get('Status', '') or 'NEEDS MANUAL ACTION' in i.get('Status', '')]

        return {
            'yesterday': {
                'tasks_completed': completed[-3:] if len(completed) >= 3 else completed,  # Last 3 as proxy for "yesterday"
                'issues_resolved': resolved_issues[-2:] if len(resolved_issues) >= 2 else resolved_issues,
                'count': len(completed[-3:]) + len(resolved_issues[-2:])
            },
            'today': {
                'tasks_in_progress': in_progress,
                'issues_open': open_issues[:3],  # Top 3 open issues
                'count': len(in_progress)
            },
            'tomorrow': {
                'tasks_planned': not_started[:3],  # Next 3 tasks
                'count': len(not_started[:3])
            }
        }
