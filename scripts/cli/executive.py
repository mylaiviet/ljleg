"""
Executive Reporting Commands for CredentialMate
Daily standup reports, KPI metrics, and trend analysis
"""

import typer
import sys
from pathlib import Path
from rich.console import Console

# Fix Windows console encoding
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8')

sys.path.insert(0, str(Path(__file__).parent.parent))

from reporting.standup_generator import StandupGenerator
from reporting.kpi_calculator import KPICalculator
from reporting.risk_analyzer import RiskAnalyzer
from reporting.email_sender import EmailSender
from reporting.metrics_dashboard import MetricsDashboard
from reporting.trend_analyzer import TrendAnalyzer

app = typer.Typer(help="Executive reporting and metrics")
console = Console()


@app.command()
def standup(
    email: bool = typer.Option(False, "--email", "-e", help="Send email alerts if risks detected"),
    output: str = typer.Option(None, "--output", "-o", help="Custom output path")
):
    """
    Generate daily standup report

    Analyzes current project status and generates an HTML report with:
    - Yesterday's progress
    - Today's focus
    - Blockers and risks
    - Key metrics
    - Next actions
    """
    try:
        console.print("[bold cyan]Generating daily standup report...[/bold cyan]\n")

        # Generate standup
        generator = StandupGenerator()
        report_path = generator.generate_standup_report(output)

        console.print(f"[green]OK[/green] Standup report generated")
        console.print(f"[cyan]Saved to:[/cyan] {report_path}")

        # Check for risks
        risk_analyzer = RiskAnalyzer()
        risks = risk_analyzer.analyze_all_risks()

        if risks['summary']['total_risks'] > 0:
            console.print(f"\n[yellow]Warning: {risks['summary']['total_risks']} risk(s) detected[/yellow]")
            console.print(f"[yellow]Severity: {risks['summary']['severity']}[/yellow]")

            # Send email alert if requested
            if email:
                console.print("\n[cyan]Sending email alert...[/cyan]")
                email_sender = EmailSender()
                success = email_sender.send_risk_alert(risks, report_path)

                if success:
                    console.print("[green]OK[/green] Email alert sent successfully")
                else:
                    console.print("[yellow]Warning: Email alert not sent (check configuration)[/yellow]")
        else:
            console.print("\n[green]OK[/green] No risks detected")

        console.print(f"\n[bold]Open the report:[/bold] file:///{Path(report_path).absolute()}")

    except Exception as e:
        console.print(f"[red]Error generating standup: {str(e)}[/red]")
        raise typer.Exit(code=1)


@app.command()
def metrics(
    output: str = typer.Option(None, "--output", "-o", help="Custom output path")
):
    """
    Generate KPI metrics dashboard

    Creates an HTML dashboard with visualizations of:
    - Task completion rates
    - Issue resolution metrics
    - Velocity trends
    - Agent workload
    - Quality scores
    """
    try:
        console.print("[bold cyan]Generating metrics dashboard...[/bold cyan]\n")

        dashboard = MetricsDashboard()
        report_path = dashboard.generate_dashboard(output)

        console.print(f"[green]OK[/green] Metrics dashboard generated")
        console.print(f"[cyan]Saved to:[/cyan] {report_path}")

        # Display some key metrics
        kpi_calc = KPICalculator()
        kpis = kpi_calc.calculate_all_kpis()

        console.print("\n[bold]Key Metrics:[/bold]")
        console.print(f"  Task Completion: {kpis['tasks']['completion_rate']}%")
        console.print(f"  Velocity: {kpis['velocity']['tasks_per_day']} tasks/day")
        console.print(f"  Open Issues: {kpis['issues']['open']}")
        console.print(f"  Critical Issues: {kpis['issues']['critical']}")

        console.print(f"\n[bold]Open the dashboard:[/bold] file:///{Path(report_path).absolute()}")

    except Exception as e:
        console.print(f"[red]Error generating metrics: {str(e)}[/red]")
        raise typer.Exit(code=1)


@app.command()
def weekly(
    output: str = typer.Option(None, "--output", "-o", help="Custom output path")
):
    """
    Generate weekly executive summary

    Creates a one-page summary with:
    - Week-over-week comparisons
    - Key trends
    - Sprint progress
    - Next week focus
    """
    try:
        console.print("[bold cyan]Generating weekly summary...[/bold cyan]\n")

        # Record current metrics first
        trend_analyzer = TrendAnalyzer()
        trend_analyzer.record_current_metrics()

        # Generate summary
        report_path = trend_analyzer.generate_weekly_summary(output)

        console.print(f"[green]OK[/green] Weekly summary generated")
        console.print(f"[cyan]Saved to:[/cyan] {report_path}")

        # Display trends
        trends = trend_analyzer.get_trend_summary(days=7)

        if 'error' not in trends:
            console.print("\n[bold]7-Day Trends:[/bold]")

            comp_change = trends['completion_rate']['change']
            console.print(f"  Completion Rate: {comp_change:+.1f}%")

            vel_change = trends['velocity']['change']
            console.print(f"  Velocity: {vel_change:+.2f} tasks/day")

            issue_change = trends['issues_open']['change']
            console.print(f"  Open Issues: {issue_change:+d}")

        console.print(f"\n[bold]Open the summary:[/bold] file:///{Path(report_path).absolute()}")

    except Exception as e:
        console.print(f"[red]Error generating weekly summary: {str(e)}[/red]")
        raise typer.Exit(code=1)


@app.command()
def trends(
    days: int = typer.Option(30, "--days", "-d", help="Number of days to analyze"),
    output: str = typer.Option(None, "--output", "-o", help="Custom output path")
):
    """
    Analyze and display trends

    Shows historical trends for:
    - Task completion
    - Velocity
    - Issue resolution
    - Quality metrics
    """
    try:
        console.print(f"[bold cyan]Analyzing {days}-day trends...[/bold cyan]\n")

        trend_analyzer = TrendAnalyzer()
        trends = trend_analyzer.get_trend_summary(days=days)

        if 'error' in trends:
            console.print(f"[yellow]{trends['error']}[/yellow]")
            console.print("\n[cyan]Tip: Run 'credctl executive standup' to start recording metrics[/cyan]")
            return

        console.print(f"[bold]Trend Analysis ({trends['period']}):[/bold]\n")

        # Completion rate
        comp = trends['completion_rate']
        console.print(f"[bold]Completion Rate:[/bold]")
        console.print(f"  Start: {comp['start']}%")
        console.print(f"  End: {comp['end']}%")
        console.print(f"  Change: {comp['change']:+.1f}%\n")

        # Velocity
        vel = trends['velocity']
        console.print(f"[bold]Velocity:[/bold]")
        console.print(f"  Start: {vel['start']} tasks/day")
        console.print(f"  End: {vel['end']} tasks/day")
        console.print(f"  Change: {vel['change']:+.2f} tasks/day\n")

        # Issues
        issues = trends['issues_open']
        console.print(f"[bold]Open Issues:[/bold]")
        console.print(f"  Start: {issues['start']}")
        console.print(f"  End: {issues['end']}")
        console.print(f"  Change: {issues['change']:+d}\n")

        # Critical issues
        critical = trends['critical_issues']
        console.print(f"[bold]Critical Issues:[/bold]")
        console.print(f"  Start: {critical['start']}")
        console.print(f"  End: {critical['end']}")
        console.print(f"  Change: {critical['change']:+d}")

    except Exception as e:
        console.print(f"[red]Error analyzing trends: {str(e)}[/red]")
        raise typer.Exit(code=1)


@app.command()
def test_email():
    """
    Test email configuration

    Sends a test email to verify SMTP settings
    """
    try:
        console.print("[bold cyan]Testing email configuration...[/bold cyan]\n")

        email_sender = EmailSender()
        success = email_sender.test_connection()

        if not success:
            console.print("\n[yellow]Tip: Configure email settings in .orchestration/email_config.yaml[/yellow]")
            raise typer.Exit(code=1)

    except Exception as e:
        console.print(f"[red]Error: {str(e)}[/red]")
        raise typer.Exit(code=1)


if __name__ == "__main__":
    app()
