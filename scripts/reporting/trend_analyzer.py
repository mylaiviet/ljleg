"""
Trend Analyzer for CredentialMate
Tracks historical metrics and generates trend analysis
"""

import sys
from pathlib import Path
from datetime import datetime
import csv

sys.path.insert(0, str(Path(__file__).parent.parent))

from .kpi_calculator import KPICalculator


class TrendAnalyzer:
    """Analyze trends from historical metrics data"""

    def __init__(self):
        self.kpi_calc = KPICalculator()
        self.history_file = Path('.orchestration/METRICS_HISTORY.csv')

    def record_current_metrics(self) -> bool:
        """Record current metrics to history file"""

        kpis = self.kpi_calc.calculate_all_kpis()

        # Prepare row
        row = {
            'Date': datetime.now().strftime('%Y-%m-%d'),
            'Timestamp': kpis['timestamp'],
            'Tasks_Total': kpis['tasks']['total'],
            'Tasks_Completed': kpis['tasks']['completed'],
            'Tasks_In_Progress': kpis['tasks']['in_progress'],
            'Tasks_Blocked': kpis['tasks']['blocked'],
            'Completion_Rate': kpis['tasks']['completion_rate'],
            'Issues_Total': kpis['issues']['total'],
            'Issues_Open': kpis['issues']['open'],
            'Issues_Resolved': kpis['issues']['resolved'],
            'Issues_Critical': kpis['issues']['critical'],
            'Velocity_Tasks_Per_Day': kpis['velocity']['tasks_per_day'],
            'Avg_Resolution_Time_Min': kpis['issues']['avg_resolution_time_min'],
            'Total_Risks': kpis['risks']['total_risk_count']
        }

        # Append to file
        file_exists = self.history_file.exists()

        try:
            with open(self.history_file, 'a', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=row.keys())
                if not file_exists:
                    writer.writeheader()
                writer.writerow(row)

            print(f"Metrics recorded to {self.history_file}")
            return True

        except Exception as e:
            print(f"Error recording metrics: {e}")
            return False

    def get_trend_summary(self, days: int = 7) -> dict:
        """Get trend summary for the specified number of days"""

        if not self.history_file.exists():
            return {'error': 'No historical data available'}

        try:
            with open(self.history_file, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                history = list(reader)

            if not history:
                return {'error': 'No historical data available'}

            # Get last N days
            recent = history[-days:] if len(history) >= days else history

            if len(recent) < 2:
                return {'error': 'Insufficient data for trend analysis'}

            # Calculate trends
            first = recent[0]
            last = recent[-1]

            trends = {
                'period': f'{len(recent)} days',
                'completion_rate': {
                    'start': float(first.get('Completion_Rate', 0)),
                    'end': float(last.get('Completion_Rate', 0)),
                    'change': float(last.get('Completion_Rate', 0)) - float(first.get('Completion_Rate', 0))
                },
                'velocity': {
                    'start': float(first.get('Velocity_Tasks_Per_Day', 0)),
                    'end': float(last.get('Velocity_Tasks_Per_Day', 0)),
                    'change': float(last.get('Velocity_Tasks_Per_Day', 0)) - float(first.get('Velocity_Tasks_Per_Day', 0))
                },
                'issues_open': {
                    'start': int(first.get('Issues_Open', 0)),
                    'end': int(last.get('Issues_Open', 0)),
                    'change': int(last.get('Issues_Open', 0)) - int(first.get('Issues_Open', 0))
                },
                'critical_issues': {
                    'start': int(first.get('Issues_Critical', 0)),
                    'end': int(last.get('Issues_Critical', 0)),
                    'change': int(last.get('Issues_Critical', 0)) - int(first.get('Issues_Critical', 0))
                }
            }

            return trends

        except Exception as e:
            return {'error': f'Error analyzing trends: {e}'}

    def generate_weekly_summary(self, output_path: str = None) -> str:
        """Generate weekly executive summary"""

        kpis = self.kpi_calc.calculate_all_kpis()
        trends = self.get_trend_summary(days=7)

        if not output_path:
            week = datetime.now().strftime('%Y_W%W')
            output_dir = Path('docs/reports/weekly')
            output_dir.mkdir(parents=True, exist_ok=True)
            output_path = output_dir / f'SUMMARY_{week}.html'

        html = self._generate_weekly_html(kpis, trends)

        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(html)

        return str(output_path)

    def _generate_weekly_html(self, kpis: dict, trends: dict) -> str:
        """Generate weekly summary HTML"""

        timestamp = datetime.now().strftime('%B %d, %Y')
        week = datetime.now().strftime('Week %W, %Y')

        html = f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>CredentialMate Weekly Summary</title>
    <style>
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            margin: 40px;
            background: #f5f7fa;
        }}
        .container {{
            max-width: 900px;
            margin: 0 auto;
            background: white;
            padding: 40px;
            border-radius: 8px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        }}
        h1 {{
            color: #2c3e50;
            border-bottom: 3px solid #3498db;
            padding-bottom: 10px;
        }}
        .metric-box {{
            display: inline-block;
            padding: 20px;
            margin: 10px;
            background: #f8f9fa;
            border-radius: 5px;
            min-width: 200px;
        }}
        .metric-box .value {{
            font-size: 2.5em;
            font-weight: bold;
            color: #3498db;
        }}
        .trend {{
            font-size: 1.2em;
            margin: 5px 0;
        }}
        .trend.up {{ color: #27ae60; }}
        .trend.down {{ color: #e74c3c; }}
        .trend.neutral {{ color: #7f8c8d; }}
    </style>
</head>
<body>
    <div class="container">
        <h1>📊 Weekly Executive Summary</h1>
        <p><strong>{week}</strong> | Generated: {timestamp}</p>

        <h2>Key Metrics</h2>
        <div>
            <div class="metric-box">
                <div class="value">{kpis['tasks']['completion_rate']}%</div>
                <div>Completion Rate</div>
"""

        if 'error' not in trends:
            change = trends['completion_rate']['change']
            arrow = '↑' if change > 0 else '↓' if change < 0 else '→'
            trend_class = 'up' if change > 0 else 'down' if change < 0 else 'neutral'
            html += f'<div class="trend {trend_class}">{arrow} {abs(change):.1f}%</div>'

        html += f"""
            </div>

            <div class="metric-box">
                <div class="value">{kpis['velocity']['tasks_per_day']}</div>
                <div>Tasks/Day</div>
"""

        if 'error' not in trends:
            change = trends['velocity']['change']
            arrow = '↑' if change > 0 else '↓' if change < 0 else '→'
            trend_class = 'up' if change > 0 else 'down' if change < 0 else 'neutral'
            html += f'<div class="trend {trend_class}">{arrow} {abs(change):.2f}</div>'

        html += f"""
            </div>

            <div class="metric-box">
                <div class="value">{kpis['issues']['open']}</div>
                <div>Open Issues</div>
"""

        if 'error' not in trends:
            change = trends['issues_open']['change']
            arrow = '↑' if change > 0 else '↓' if change < 0 else '→'
            trend_class = 'down' if change > 0 else 'up' if change < 0 else 'neutral'
            html += f'<div class="trend {trend_class}">{arrow} {abs(change)}</div>'

        html += f"""
            </div>
        </div>

        <h2>Summary</h2>
        <ul>
            <li>{kpis['tasks']['completed']} tasks completed this period</li>
            <li>{kpis['issues']['resolved']} issues resolved</li>
            <li>{kpis['risks']['total_risk_count']} current risks</li>
            <li>{len(kpis['agents']['agents'])} active agents</li>
        </ul>

        <h2>Next Week Focus</h2>
        <ul>
            <li>Complete {kpis['tasks']['in_progress']} in-progress tasks</li>
            <li>Resolve {kpis['issues']['critical']} critical issues</li>
            <li>Unblock {kpis['risks']['blocked_tasks']} blocked tasks</li>
        </ul>
    </div>
</body>
</html>
"""
        return html
