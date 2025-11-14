"""
Standup Report Generator for CredentialMate
Generates daily standup reports in HTML format
"""

import sys
from pathlib import Path
from datetime import datetime
from typing import Dict, Any

sys.path.insert(0, str(Path(__file__).parent.parent))

from .kpi_calculator import KPICalculator
from .risk_analyzer import RiskAnalyzer


class StandupGenerator:
    """Generate daily standup reports"""

    def __init__(self):
        self.kpi_calc = KPICalculator()
        self.risk_analyzer = RiskAnalyzer()

    def generate_standup_report(self, output_path: str = None) -> str:
        """
        Generate standup report and save to HTML file

        Args:
            output_path: Optional custom path. If None, uses default location

        Returns:
            Path to saved HTML file
        """

        # Calculate KPIs and risks
        kpis = self.kpi_calc.calculate_all_kpis()
        yesterday_today_tomorrow = self.kpi_calc.get_yesterday_today_tomorrow()
        risks = self.risk_analyzer.analyze_all_risks()

        # Generate HTML
        html_content = self._generate_html(kpis, yesterday_today_tomorrow, risks)

        # Determine output path
        if not output_path:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            output_dir = Path('docs/reports/daily')
            output_dir.mkdir(parents=True, exist_ok=True)
            output_path = output_dir / f'STANDUP_{timestamp}.html'

        # Save file
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(html_content)

        return str(output_path)

    def _generate_html(self, kpis: Dict, ytd: Dict, risks: Dict) -> str:
        """Generate HTML content for standup report"""

        timestamp = datetime.now().strftime('%B %d, %Y %H:%M:%S')

        # Risk banner
        risk_banner = ""
        if risks['summary']['total_risks'] > 0:
            risk_banner = f"""
            <div class="risk-banner {risks['summary']['severity'].lower()}">
                <h2>⚠️ {risks['summary']['total_risks']} RISK(S) DETECTED - SEVERITY: {risks['summary']['severity']}</h2>
                <p>{risks['summary']['total_risks']} items require attention</p>
            </div>
            """

        # Yesterday's progress
        yesterday_html = self._format_yesterday(ytd['yesterday'])

        # Today's focus
        today_html = self._format_today(ytd['today'])

        # Blockers and risks
        blockers_html = self._format_blockers(risks)

        # Key metrics
        metrics_html = self._format_metrics(kpis)

        # Next actions
        actions_html = self._format_next_actions(risks)

        html_template = f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>CredentialMate Daily Standup - {timestamp}</title>
    <style>
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, Cantarell, sans-serif;
            margin: 0;
            padding: 20px;
            background: #f5f7fa;
            color: #2c3e50;
        }}
        .container {{
            max-width: 1200px;
            margin: 0 auto;
            background: white;
            padding: 40px;
            border-radius: 8px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        }}
        h1 {{
            color: #2c3e50;
            margin-bottom: 10px;
            border-bottom: 3px solid #3498db;
            padding-bottom: 10px;
        }}
        .timestamp {{
            color: #7f8c8d;
            font-size: 0.9em;
            margin-bottom: 30px;
        }}
        .risk-banner {{
            padding: 20px;
            margin: 20px 0;
            border-radius: 5px;
            border-left: 5px solid;
        }}
        .risk-banner.high {{
            background: #fee;
            border-color: #e74c3c;
            color: #c0392b;
        }}
        .risk-banner.medium {{
            background: #fef5e7;
            border-color: #f39c12;
            color: #d68910;
        }}
        .risk-banner.low {{
            background: #eafaf1;
            border-color: #27ae60;
            color: #1e8449;
        }}
        .section {{
            margin: 30px 0;
            padding: 20px;
            background: #f8f9fa;
            border-radius: 5px;
            border-left: 4px solid #3498db;
        }}
        .section h2 {{
            margin-top: 0;
            color: #2c3e50;
            font-size: 1.3em;
        }}
        .metric-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 15px;
            margin: 20px 0;
        }}
        .metric-card {{
            background: white;
            padding: 15px;
            border-radius: 5px;
            border: 1px solid #dee2e6;
        }}
        .metric-card .value {{
            font-size: 2em;
            font-weight: bold;
            color: #3498db;
        }}
        .metric-card .label {{
            color: #7f8c8d;
            font-size: 0.9em;
            margin-top: 5px;
        }}
        .task-list {{
            list-style: none;
            padding: 0;
        }}
        .task-list li {{
            padding: 10px;
            margin: 5px 0;
            background: white;
            border-radius: 3px;
            border-left: 3px solid #3498db;
        }}
        .risk-item {{
            padding: 15px;
            margin: 10px 0;
            background: #fff5f5;
            border-radius: 5px;
            border-left: 4px solid #e74c3c;
        }}
        .risk-item .title {{
            font-weight: bold;
            color: #c0392b;
        }}
        .action-item {{
            padding: 15px;
            margin: 10px 0;
            background: #fff9e6;
            border-radius: 5px;
            border-left: 4px solid #f39c12;
        }}
    </style>
</head>
<body>
    <div class="container">
        <h1>🏥 CredentialMate Daily Standup</h1>
        <div class="timestamp">Generated: {timestamp}</div>

        {risk_banner}

        <div class="section">
            <h2>📊 YESTERDAY'S PROGRESS</h2>
            {yesterday_html}
        </div>

        <div class="section">
            <h2>🚀 TODAY'S FOCUS</h2>
            {today_html}
        </div>

        <div class="section">
            <h2>⚠️ BLOCKERS & RISKS</h2>
            {blockers_html}
        </div>

        <div class="section">
            <h2>📈 KEY METRICS</h2>
            {metrics_html}
        </div>

        <div class="section">
            <h2>🎯 NEXT ACTIONS</h2>
            {actions_html}
        </div>
    </div>
</body>
</html>
"""
        return html_template

    def _format_yesterday(self, yesterday: Dict) -> str:
        """Format yesterday's progress section"""
        html = []

        if yesterday['count'] == 0:
            return "<p>No completed tasks or resolved issues recorded.</p>"

        html.append(f"<p><strong>{yesterday['count']} items completed</strong></p>")

        if yesterday['tasks_completed']:
            html.append("<h3>Tasks Completed:</h3>")
            html.append("<ul class='task-list'>")
            for task in yesterday['tasks_completed']:
                task_id = task.get('Task_ID', 'Unknown')
                task_name = task.get('Task_Name', 'No name')
                html.append(f"<li>✅ <strong>{task_id}</strong>: {task_name}</li>")
            html.append("</ul>")

        if yesterday['issues_resolved']:
            html.append("<h3>Issues Resolved:</h3>")
            html.append("<ul class='task-list'>")
            for issue in yesterday['issues_resolved']:
                issue_id = issue.get('Issue_ID', 'Unknown')
                title = issue.get('Title', 'No title')
                html.append(f"<li>✅ <strong>{issue_id}</strong>: {title}</li>")
            html.append("</ul>")

        return "\n".join(html)

    def _format_today(self, today: Dict) -> str:
        """Format today's focus section"""
        html = []

        if today['count'] == 0:
            return "<p>No tasks currently in progress.</p>"

        html.append(f"<p><strong>{today['count']} tasks in progress</strong></p>")

        if today['tasks_in_progress']:
            html.append("<ul class='task-list'>")
            for task in today['tasks_in_progress']:
                task_id = task.get('Task_ID', 'Unknown')
                task_name = task.get('Task_Name', 'No name')
                agent = task.get('Agent', 'Unassigned')
                html.append(f"<li>🔵 <strong>{task_id}</strong>: {task_name} <em>(Agent: {agent})</em></li>")
            html.append("</ul>")

        return "\n".join(html)

    def _format_blockers(self, risks: Dict) -> str:
        """Format blockers and risks section"""
        html = []

        total_risks = risks['summary']['total_risks']

        if total_risks == 0:
            return "<p style='color: green;'>✅ No blockers or critical risks detected.</p>"

        html.append(f"<p><strong style='color: #e74c3c;'>{total_risks} risk(s) identified</strong></p>")

        # Critical issues
        if risks['critical_issues']:
            html.append("<h3>Critical Issues:</h3>")
            for issue in risks['critical_issues']:
                html.append(f"""
                <div class="risk-item">
                    <div class="title">🔴 {issue['issue_id']}: {issue['title']}</div>
                    <div>Status: {issue['status']} | Age: {issue['age_days']} days</div>
                    <div>Module: {issue['module']}</div>
                </div>
                """)

        # Blocked tasks
        if risks['blocked_tasks']:
            html.append("<h3>Blocked Tasks:</h3>")
            for task in risks['blocked_tasks']:
                html.append(f"""
                <div class="risk-item">
                    <div class="title">⚠️ {task['task_id']}: {task['task_name']}</div>
                    <div>Agent: {task['agent']} | Priority: {task['priority']}</div>
                </div>
                """)

        # Dependency issues
        if risks['dependency_issues']:
            html.append(f"<p>🔗 {len(risks['dependency_issues'])} task(s) waiting on dependencies</p>")

        return "\n".join(html)

    def _format_metrics(self, kpis: Dict) -> str:
        """Format key metrics section"""
        tasks = kpis['tasks']
        issues = kpis['issues']
        velocity = kpis['velocity']

        html = f"""
        <div class="metric-grid">
            <div class="metric-card">
                <div class="value">{tasks['completion_rate']}%</div>
                <div class="label">Task Completion Rate</div>
            </div>
            <div class="metric-card">
                <div class="value">{tasks['completed']}/{tasks['total']}</div>
                <div class="label">Tasks Completed</div>
            </div>
            <div class="metric-card">
                <div class="value">{issues['open']}</div>
                <div class="label">Issues Open</div>
            </div>
            <div class="metric-card">
                <div class="value">{issues['critical']}</div>
                <div class="label">Critical Issues</div>
            </div>
            <div class="metric-card">
                <div class="value">{velocity['tasks_per_day']}</div>
                <div class="label">Tasks/Day Velocity</div>
            </div>
            <div class="metric-card">
                <div class="value">{issues['avg_resolution_time_min']} min</div>
                <div class="label">Avg Resolution Time</div>
            </div>
        </div>
        """
        return html

    def _format_next_actions(self, risks: Dict) -> str:
        """Format next actions section"""
        html = []

        if risks['summary']['requires_immediate_action']:
            html.append("""
            <div class="action-item">
                <strong>🚨 IMMEDIATE ACTION REQUIRED</strong>
                <ul>
            """)

            if risks['critical_issues']:
                for issue in risks['critical_issues'][:2]:
                    html.append(f"<li>Resolve critical issue: {issue['issue_id']}</li>")

            if risks['blocked_tasks']:
                for task in risks['blocked_tasks'][:2]:
                    html.append(f"<li>Unblock task: {task['task_id']}</li>")

            html.append("</ul></div>")
        else:
            html.append("<p>✅ Continue with planned work. No urgent actions required.</p>")

        return "\n".join(html)
