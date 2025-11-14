"""
Issue Tracking Commands
"""

import typer
from rich.console import Console
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from core.logger import OrchestrationLogger
from core.csv_utils import CSVManager

app = typer.Typer(help="Issue tracking commands")
console = Console()


@app.command()
def log(
    issue_id: str = typer.Option(..., "--issue-id", help="Issue ID"),
    severity: str = typer.Option(..., "--severity", help="Severity (Critical, High, Medium, Low)"),
    category: str = typer.Option(..., "--category", help="Category (Bug, Enhancement, etc.)"),
    description: str = typer.Option(..., "--description", "-d", help="Issue description"),
    status: str = typer.Option("Open", "--status", "-s", help="Issue status"),
    session_id: str = typer.Option(None, "--session-id", help="Session ID")
):
    """Log an issue to ISSUES_LOG.csv"""
    try:
        logger = OrchestrationLogger(session_id=session_id)
        logger.log_issue(issue_id, severity, category, description, status)
        console.print(f"[green]✓ Issue logged: {issue_id}[/green]")
    except Exception as e:
        console.print(f"[red]Error logging issue: {str(e)}[/red]")
        raise typer.Exit(code=1)


@app.command()
def list(
    limit: int = typer.Option(20, "--limit", "-l", help="Number of issues to show"),
    severity_filter: str = typer.Option(None, "--severity", help="Filter by severity"),
    status_filter: str = typer.Option(None, "--status", help="Filter by status")
):
    """List issues from ISSUES_LOG.csv"""
    try:
        csv_manager = CSVManager()
        issues = csv_manager.read_csv("ISSUES_LOG.csv")

        if not issues:
            console.print("[yellow]No issues found[/yellow]")
            return

        if severity_filter:
            issues = [i for i in issues if i.get('Severity') == severity_filter]

        if status_filter:
            issues = [i for i in issues if i.get('Status') == status_filter]

        issues = issues[-limit:]

        from rich.table import Table
        table = Table(title=f"Issues (showing {len(issues)})")
        table.add_column("Issue ID", style="cyan")
        table.add_column("Severity", style="red")
        table.add_column("Category", style="magenta")
        table.add_column("Description", style="white")
        table.add_column("Status", style="bold")

        for issue in issues:
            table.add_row(
                issue.get('Issue_ID', ''),
                issue.get('Severity', ''),
                issue.get('Category', ''),
                issue.get('Description', '')[:50] + "..." if len(issue.get('Description', '')) > 50 else issue.get('Description', ''),
                issue.get('Status', '')
            )

        console.print(table)

    except Exception as e:
        console.print(f"[red]Error listing issues: {str(e)}[/red]")
        raise typer.Exit(code=1)


if __name__ == "__main__":
    app()
