"""
Metrics and Observability Commands
Generate metrics, track KPIs, and automate metrics collection
"""

import typer
from datetime import datetime, timedelta
from rich.console import Console
from rich.table import Table
import sys
from pathlib import Path
import json as json_module

sys.path.insert(0, str(Path(__file__).parent.parent))
from core.csv_utils import CSVManager

app = typer.Typer(help="Metrics and observability commands")
console = Console()


def calculate_current_metrics():
    """Calculate all current metrics"""
    csv_manager = CSVManager()

    # Load all CSV files
    sessions = csv_manager.read_csv("SESSIONS.csv")
    tasks = csv_manager.read_csv("PROJECT_PLAN.csv")
    issues = csv_manager.read_csv("ISSUES_LOG.csv")
    trackers = csv_manager.read_csv("TRACKERS.csv")
    compliance_items = csv_manager.read_csv("COMPLIANCE.csv")
    risks = csv_manager.read_csv("RISK_REGISTER.csv")

    # Session metrics
    total_sessions = len(sessions)
    complete_sessions = len([s for s in sessions if s.get('Status') == 'Complete'])
    in_progress_sessions = len([s for s in sessions if s.get('Status') == 'In_Progress'])
    failed_sessions = len([s for s in sessions if s.get('Status') == 'Failed'])

    # Task metrics
    total_tasks = len(tasks)
    completed_tasks = len([t for t in tasks if '✅' in t.get('Status', '')])
    in_progress_tasks = len([t for t in tasks if 'In Progress' in t.get('Status', '')])
    blocked_tasks = len([t for t in tasks if 'Blocked' in t.get('Status', '') or 'BLOCKED' in t.get('Status', '')])
    completion_rate = (completed_tasks / total_tasks * 100) if total_tasks > 0 else 0

    # Issue metrics
    total_issues = len(issues)
    open_issues = len([i for i in issues if i.get('Status') in ['Open', 'In Progress', 'Pending']])
    resolved_issues = len([i for i in issues if i.get('Status') == 'Resolved'])
    critical_issues = len([i for i in issues if i.get('Severity') == 'Critical'])

    # Tracker metrics
    total_trackers = len(trackers)
    tested_trackers = len([t for t in trackers if t.get('Test_Result') == 'Pass'])
    failed_test_trackers = len([t for t in trackers if t.get('Test_Result') == 'Fail'])
    untested_trackers = len([t for t in trackers if not t.get('Test_Result')])

    # AI vs Human testing
    ai_tested = len([t for t in trackers if t.get('Tested_By', '').lower() in ['ai', 'claude', 'gpt', 'codex']])
    human_tested = len([t for t in trackers if t.get('Tested_By') and t.get('Tested_By', '').lower() not in ['ai', 'claude', 'gpt', 'codex']])

    # Compliance metrics
    total_compliance = len(compliance_items)
    covered_compliance = len([c for c in compliance_items if c.get('Tracker_IDs')])
    compliance_coverage = (covered_compliance / total_compliance * 100) if total_compliance > 0 else 0

    # Risk metrics
    total_risks = len(risks)
    critical_risks = len([r for r in risks if r.get('Severity') == 'Critical'])
    high_risks = len([r for r in risks if r.get('Severity') == 'High'])
    mitigated_risks = len([r for r in risks if r.get('Status') in ['Mitigated', 'Closed']])

    # Calculate velocity (tasks per day)
    # Look at completed tasks with timestamps
    velocity_tasks_per_day = 0.0
    if completed_tasks > 0:
        # Simple estimate based on total completed tasks
        velocity_tasks_per_day = completed_tasks / max(total_sessions, 1)

    # Average resolution time for issues
    avg_resolution_time = 0.0
    if resolved_issues > 0:
        resolution_times = []
        for issue in issues:
            if issue.get('Status') == 'Resolved' and issue.get('Time_To_Resolve'):
                try:
                    time_str = issue.get('Time_To_Resolve', '0')
                    # Parse time format (could be "X min" or just number)
                    if 'min' in time_str:
                        minutes = float(time_str.split()[0])
                    else:
                        minutes = float(time_str)
                    resolution_times.append(minutes)
                except (ValueError, IndexError):
                    pass

        if resolution_times:
            avg_resolution_time = sum(resolution_times) / len(resolution_times)

    return {
        "Date": datetime.now().strftime("%Y-%m-%d"),
        "Timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "Sessions_Total": total_sessions,
        "Sessions_Complete": complete_sessions,
        "Sessions_In_Progress": in_progress_sessions,
        "Sessions_Failed": failed_sessions,
        "Tasks_Total": total_tasks,
        "Tasks_Completed": completed_tasks,
        "Tasks_In_Progress": in_progress_tasks,
        "Tasks_Blocked": blocked_tasks,
        "Completion_Rate": round(completion_rate, 2),
        "Issues_Total": total_issues,
        "Issues_Open": open_issues,
        "Issues_Resolved": resolved_issues,
        "Issues_Critical": critical_issues,
        "Trackers_Total": total_trackers,
        "Trackers_Tested_Pass": tested_trackers,
        "Trackers_Tested_Fail": failed_test_trackers,
        "Trackers_Untested": untested_trackers,
        "AI_Tested_Count": ai_tested,
        "Human_Tested_Count": human_tested,
        "Compliance_Total": total_compliance,
        "Compliance_Covered": covered_compliance,
        "Compliance_Coverage_Pct": round(compliance_coverage, 2),
        "Risks_Total": total_risks,
        "Risks_Critical": critical_risks,
        "Risks_High": high_risks,
        "Risks_Mitigated": mitigated_risks,
        "Velocity_Tasks_Per_Day": round(velocity_tasks_per_day, 2),
        "Avg_Resolution_Time_Min": round(avg_resolution_time, 2)
    }


@app.command()
def record(
    json_output: bool = typer.Option(False, "--json", help="Output as JSON")
):
    """Record current metrics to METRICS_HISTORY.csv"""
    try:
        csv_manager = CSVManager()
        metrics = calculate_current_metrics()

        # Check if we already have a record for today
        history = csv_manager.read_csv("METRICS_HISTORY.csv")
        today = datetime.now().strftime("%Y-%m-%d")

        # Remove today's entry if it exists (we'll replace it)
        history = [h for h in history if h.get('Date') != today]

        # Append new metrics
        csv_manager.write_csv("METRICS_HISTORY.csv", history)
        csv_manager.append_row("METRICS_HISTORY.csv", metrics)

        if json_output:
            print(json_module.dumps(metrics, indent=2))
        else:
            console.print(f"\n[green]✓ Metrics recorded successfully[/green]")
            console.print(f"[cyan]Date:[/cyan] {metrics['Date']}")
            console.print(f"[cyan]Tasks Completion:[/cyan] {metrics['Completion_Rate']}%")
            console.print(f"[cyan]Compliance Coverage:[/cyan] {metrics['Compliance_Coverage_Pct']}%")

    except Exception as e:
        console.print(f"[red]Error recording metrics: {str(e)}[/red]")
        raise typer.Exit(code=1)


@app.command()
def generate(
    period: str = typer.Option("weekly", "--period", "-p", help="Period (daily, weekly, monthly)"),
    json_output: bool = typer.Option(False, "--json", help="Output as JSON")
):
    """Generate metrics report for specified period"""
    try:
        csv_manager = CSVManager()
        current_metrics = calculate_current_metrics()

        if json_output:
            print(json_module.dumps(current_metrics, indent=2))
        else:
            console.print(f"\n[bold cyan]Metrics Report - {period.title()}[/bold cyan]")
            console.print(f"[dim]Generated: {current_metrics['Timestamp']}[/dim]\n")

            # Sessions
            console.print("[bold]Session Metrics:[/bold]")
            console.print(f"  Total Sessions: {current_metrics['Sessions_Total']}")
            console.print(f"  Complete: [green]{current_metrics['Sessions_Complete']}[/green]")
            console.print(f"  In Progress: [yellow]{current_metrics['Sessions_In_Progress']}[/yellow]")
            console.print(f"  Failed: [red]{current_metrics['Sessions_Failed']}[/red]\n")

            # Tasks
            console.print("[bold]Task Metrics:[/bold]")
            console.print(f"  Total Tasks: {current_metrics['Tasks_Total']}")
            console.print(f"  Completed: [green]{current_metrics['Tasks_Completed']}[/green] ({current_metrics['Completion_Rate']}%)")
            console.print(f"  In Progress: [yellow]{current_metrics['Tasks_In_Progress']}[/yellow]")
            console.print(f"  Blocked: [red]{current_metrics['Tasks_Blocked']}[/red]")
            console.print(f"  Velocity: {current_metrics['Velocity_Tasks_Per_Day']} tasks/day\n")

            # Issues
            console.print("[bold]Issue Metrics:[/bold]")
            console.print(f"  Total Issues: {current_metrics['Issues_Total']}")
            console.print(f"  Open: [yellow]{current_metrics['Issues_Open']}[/yellow]")
            console.print(f"  Resolved: [green]{current_metrics['Issues_Resolved']}[/green]")
            console.print(f"  Critical: [red]{current_metrics['Issues_Critical']}[/red]")
            console.print(f"  Avg Resolution Time: {current_metrics['Avg_Resolution_Time_Min']} min\n")

            # Trackers & QA
            console.print("[bold]Tracker & QA Metrics:[/bold]")
            console.print(f"  Total Trackers: {current_metrics['Trackers_Total']}")
            console.print(f"  Tested (Pass): [green]{current_metrics['Trackers_Tested_Pass']}[/green]")
            console.print(f"  Tested (Fail): [red]{current_metrics['Trackers_Tested_Fail']}[/red]")
            console.print(f"  Untested: [yellow]{current_metrics['Trackers_Untested']}[/yellow]")
            console.print(f"  AI Tested: {current_metrics['AI_Tested_Count']}")
            console.print(f"  Human Tested: {current_metrics['Human_Tested_Count']}\n")

            # Compliance
            console.print("[bold]Compliance Metrics:[/bold]")
            coverage_color = "green" if current_metrics['Compliance_Coverage_Pct'] >= 80 else "yellow"
            console.print(f"  Total Requirements: {current_metrics['Compliance_Total']}")
            console.print(f"  Covered (with trackers): {current_metrics['Compliance_Covered']}")
            console.print(f"  Coverage: [{coverage_color}]{current_metrics['Compliance_Coverage_Pct']}%[/{coverage_color}]\n")

            # Risks
            console.print("[bold]Risk Metrics:[/bold]")
            console.print(f"  Total Risks: {current_metrics['Risks_Total']}")
            console.print(f"  Critical: [red]{current_metrics['Risks_Critical']}[/red]")
            console.print(f"  High: [yellow]{current_metrics['Risks_High']}[/yellow]")
            console.print(f"  Mitigated/Closed: [green]{current_metrics['Risks_Mitigated']}[/green]\n")

    except Exception as e:
        console.print(f"[red]Error generating metrics: {str(e)}[/red]")
        raise typer.Exit(code=1)


@app.command()
def history(
    days: int = typer.Option(7, "--days", "-d", help="Number of days to show"),
    json_output: bool = typer.Option(False, "--json", help="Output as JSON")
):
    """Show metrics history"""
    try:
        csv_manager = CSVManager()
        history = csv_manager.read_csv("METRICS_HISTORY.csv")

        if not history:
            console.print("[yellow]No metrics history found. Run 'credctl metrics record' to start tracking.[/yellow]")
            return

        # Get last N days
        history = history[-days:]

        if json_output:
            print(json_module.dumps(history, indent=2))
        else:
            table = Table(title=f"Metrics History (last {len(history)} records)")
            table.add_column("Date", style="cyan")
            table.add_column("Tasks %", style="green")
            table.add_column("Issues", style="yellow")
            table.add_column("Compliance %", style="magenta")
            table.add_column("Risks", style="red")
            table.add_column("Velocity", style="blue")

            for record in history:
                table.add_row(
                    record.get('Date', ''),
                    f"{record.get('Completion_Rate', 0)}%",
                    f"{record.get('Issues_Open', 0)}/{record.get('Issues_Total', 0)}",
                    f"{record.get('Compliance_Coverage_Pct', 0)}%",
                    f"{record.get('Risks_Critical', 0)}C/{record.get('Risks_High', 0)}H",
                    f"{record.get('Velocity_Tasks_Per_Day', 0)}"
                )

            console.print(table)

    except Exception as e:
        console.print(f"[red]Error displaying history: {str(e)}[/red]")
        raise typer.Exit(code=1)


@app.command()
def dashboard(
    export_json: bool = typer.Option(False, "--export-json", help="Export dashboard data as JSON"),
    output_file: str = typer.Option("dashboard_data.json", "--output", "-o", help="Output file for JSON export")
):
    """Generate dashboard data for visualization"""
    try:
        csv_manager = CSVManager()
        current_metrics = calculate_current_metrics()
        history = csv_manager.read_csv("METRICS_HISTORY.csv")

        dashboard_data = {
            "current": current_metrics,
            "history": history[-30:],  # Last 30 days
            "kpis": {
                "task_completion_rate": current_metrics['Completion_Rate'],
                "compliance_coverage": current_metrics['Compliance_Coverage_Pct'],
                "open_critical_issues": current_metrics['Issues_Critical'],
                "critical_risks": current_metrics['Risks_Critical'],
                "qa_pass_rate": (current_metrics['Trackers_Tested_Pass'] / max(current_metrics['Trackers_Total'], 1) * 100) if current_metrics['Trackers_Total'] > 0 else 0
            },
            "trends": {
                "velocity": current_metrics['Velocity_Tasks_Per_Day'],
                "avg_resolution_time": current_metrics['Avg_Resolution_Time_Min']
            }
        }

        if export_json:
            import json
            with open(output_file, 'w') as f:
                json.dump(dashboard_data, f, indent=2)
            console.print(f"[green]✓ Dashboard data exported to {output_file}[/green]")
        else:
            print(json_module.dumps(dashboard_data, indent=2))

    except Exception as e:
        console.print(f"[red]Error generating dashboard: {str(e)}[/red]")
        raise typer.Exit(code=1)


if __name__ == "__main__":
    app()
