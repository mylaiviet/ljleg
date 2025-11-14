"""
Metrics Dashboard Generator for CredentialMate
Creates HTML dashboard with KPI visualizations
"""

import sys
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent.parent))

from .kpi_calculator import KPICalculator


class MetricsDashboard:
    """Generate metrics dashboard with visualizations"""

    def __init__(self):
        self.kpi_calc = KPICalculator()

    def generate_dashboard(self, output_path: str = None) -> str:
        """
        Generate metrics dashboard and save to HTML

        Returns:
            Path to saved HTML file
        """

        kpis = self.kpi_calc.calculate_all_kpis()

        html_content = self._generate_html(kpis)

        if not output_path:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            output_dir = Path('docs/reports/metrics')
            output_dir.mkdir(parents=True, exist_ok=True)
            output_path = output_dir / f'METRICS_{timestamp}.html'

        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(html_content)

        return str(output_path)

    def _generate_html(self, kpis: dict) -> str:
        """Generate HTML with charts and metrics"""

        timestamp = datetime.now().strftime('%B %d, %Y %H:%M:%S')

        html = f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>CredentialMate Metrics Dashboard</title>
    <style>
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            margin: 0;
            padding: 20px;
            background: #f5f7fa;
        }}
        .container {{
            max-width: 1400px;
            margin: 0 auto;
        }}
        h1 {{
            color: #2c3e50;
            margin-bottom: 10px;
        }}
        .timestamp {{
            color: #7f8c8d;
            margin-bottom: 30px;
        }}
        .metrics-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 20px;
            margin: 20px 0;
        }}
        .metric-card {{
            background: white;
            padding: 25px;
            border-radius: 8px;
            box-shadow: 0 2px 8px rgba(0,0,0,0.1);
        }}
        .metric-card .value {{
            font-size: 3em;
            font-weight: bold;
            color: #3498db;
            margin: 10px 0;
        }}
        .metric-card .label {{
            color: #7f8c8d;
            font-size: 0.95em;
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }}
        .metric-card .delta {{
            font-size: 0.9em;
            margin-top: 10px;
        }}
        .section {{
            background: white;
            padding: 30px;
            margin: 20px 0;
            border-radius: 8px;
            box-shadow: 0 2px 8px rgba(0,0,0,0.1);
        }}
        .section h2 {{
            color: #2c3e50;
            margin-top: 0;
        }}
        .agent-table {{
            width: 100%;
            border-collapse: collapse;
        }}
        .agent-table th, .agent-table td {{
            padding: 12px;
            text-align: left;
            border-bottom: 1px solid #dee2e6;
        }}
        .agent-table th {{
            background: #f8f9fa;
            font-weight: 600;
            color: #495057;
        }}
        .progress-bar {{
            width: 100%;
            height: 30px;
            background: #e9ecef;
            border-radius: 5px;
            overflow: hidden;
            margin: 20px 0;
        }}
        .progress-fill {{
            height: 100%;
            background: linear-gradient(90deg, #3498db, #2ecc71);
            display: flex;
            align-items: center;
            justify-content: center;
            color: white;
            font-weight: bold;
        }}
    </style>
</head>
<body>
    <div class="container">
        <h1>📊 CredentialMate Metrics Dashboard</h1>
        <div class="timestamp">Generated: {timestamp}</div>

        <div class="metrics-grid">
            <div class="metric-card">
                <div class="label">Task Completion</div>
                <div class="value">{kpis['tasks']['completion_rate']}%</div>
                <div class="delta">{kpis['tasks']['completed']}/{kpis['tasks']['total']} tasks</div>
            </div>

            <div class="metric-card">
                <div class="label">Velocity</div>
                <div class="value">{kpis['velocity']['tasks_per_day']}</div>
                <div class="delta">tasks per day</div>
            </div>

            <div class="metric-card">
                <div class="label">Open Issues</div>
                <div class="value">{kpis['issues']['open']}</div>
                <div class="delta">{kpis['issues']['critical']} critical</div>
            </div>

            <div class="metric-card">
                <div class="label">Resolution Time</div>
                <div class="value">{kpis['issues']['avg_resolution_time_min']}</div>
                <div class="delta">minutes (avg)</div>
            </div>

            <div class="metric-card">
                <div class="label">Quality Score</div>
                <div class="value">{round(kpis['quality']['quality_score'])}</div>
                <div class="delta">out of 100</div>
            </div>

            <div class="metric-card">
                <div class="label">Total Risks</div>
                <div class="value">{kpis['risks']['total_risk_count']}</div>
                <div class="delta">{kpis['risks']['critical_issues_open']} critical</div>
            </div>
        </div>

        <div class="section">
            <h2>Task Progress</h2>
            <div class="progress-bar">
                <div class="progress-fill" style="width: {kpis['tasks']['completion_rate']}%;">
                    {kpis['tasks']['completion_rate']}% Complete
                </div>
            </div>
            <p>
                ✅ {kpis['tasks']['completed']} Completed |
                🔵 {kpis['tasks']['in_progress']} In Progress |
                🔴 {kpis['tasks']['blocked']} Blocked |
                ⚪ {kpis['tasks']['not_started']} Not Started
            </p>
        </div>

        <div class="section">
            <h2>Agent Workload</h2>
            <table class="agent-table">
                <thead>
                    <tr>
                        <th>Agent</th>
                        <th>Total Tasks</th>
                        <th>Completed</th>
                        <th>In Progress</th>
                        <th>Completion %</th>
                    </tr>
                </thead>
                <tbody>
"""

        # Add agent rows
        for agent, metrics in kpis['agents']['agents'].items():
            completion_pct = (metrics['completed'] / metrics['total'] * 100) if metrics['total'] > 0 else 0
            html += f"""
                    <tr>
                        <td><strong>{agent}</strong></td>
                        <td>{metrics['total']}</td>
                        <td>{metrics['completed']}</td>
                        <td>{metrics['in_progress']}</td>
                        <td>{round(completion_pct, 1)}%</td>
                    </tr>
"""

        html += """
                </tbody>
            </table>
        </div>

        <div class="section">
            <h2>Issue Summary</h2>
            <table class="agent-table">
                <thead>
                    <tr>
                        <th>Category</th>
                        <th>Count</th>
                    </tr>
                </thead>
                <tbody>
"""
        html += f"""
                    <tr>
                        <td>Total Issues</td>
                        <td>{kpis['issues']['total']}</td>
                    </tr>
                    <tr>
                        <td>Open</td>
                        <td>{kpis['issues']['open']}</td>
                    </tr>
                    <tr>
                        <td>Resolved</td>
                        <td>{kpis['issues']['resolved']}</td>
                    </tr>
                    <tr style="background: #fee;">
                        <td><strong>Critical</strong></td>
                        <td><strong>{kpis['issues']['critical']}</strong></td>
                    </tr>
                    <tr style="background: #fff5e6;">
                        <td><strong>High</strong></td>
                        <td><strong>{kpis['issues']['high']}</strong></td>
                    </tr>
                </tbody>
            </table>
        </div>
    </div>
</body>
</html>
"""
        return html
