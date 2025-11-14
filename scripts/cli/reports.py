"""
Report Generation Commands
"""

import typer
from rich.console import Console
from rich.table import Table
from pathlib import Path
from datetime import datetime
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))
from core.csv_utils import CSVManager

app = typer.Typer(help="Report generation")
console = Console()


@app.command()
def dashboard():
    """Generate dashboard report"""
    try:
        console.print("[bold cyan]📊 Generating Dashboard...[/bold cyan]\n")

        csv_manager = CSVManager()

        # Get statistics
        sessions = csv_manager.read_csv("SESSIONS.csv")
        tasks = csv_manager.read_csv("PROJECT_PLAN.csv")
        issues = csv_manager.read_csv("ISSUES_LOG.csv")
        kb_entries = csv_manager.read_csv("KNOWLEDGE_BASE.csv")

        # Session summary
        console.print("[bold]Session Summary:[/bold]")
        if sessions:
            session_types = {}
            for s in sessions:
                stype = s.get('Session_Type', 'Unknown')
                session_types[stype] = session_types.get(stype, 0) + 1

            for stype, count in session_types.items():
                console.print(f"  {stype}: {count}")

        # Task summary
        console.print("\n[bold]Task Summary:[/bold]")
        if tasks:
            task_statuses = {}
            for t in tasks:
                status = t.get('Status', 'Unknown')
                task_statuses[status] = task_statuses.get(status, 0) + 1

            for status, count in task_statuses.items():
                console.print(f"  {status}: {count}")

        # Issue summary
        console.print("\n[bold]Issue Summary:[/bold]")
        if issues:
            issue_statuses = {}
            issue_severities = {}
            for i in issues:
                status = i.get('Status', 'Unknown')
                severity = i.get('Severity', 'Unknown')
                issue_statuses[status] = issue_statuses.get(status, 0) + 1
                issue_severities[severity] = issue_severities.get(severity, 0) + 1

            console.print("  By Status:")
            for status, count in issue_statuses.items():
                console.print(f"    {status}: {count}")

            console.print("  By Severity:")
            for severity, count in issue_severities.items():
                console.print(f"    {severity}: {count}")

        # Knowledge base summary
        console.print(f"\n[bold]Knowledge Base:[/bold] {len(kb_entries)} entries")

        console.print("\n[green]✓ Dashboard generated successfully[/green]")

    except Exception as e:
        console.print(f"[red]Error generating dashboard: {str(e)}[/red]")
        raise typer.Exit(code=1)


@app.command()
def export(
    output_file: str = typer.Option("report.json", "--output", "-o", help="Output file path"),
    format: str = typer.Option("json", "--format", "-f", help="Output format (json, csv, markdown)")
):
    """Export comprehensive report"""
    try:
        console.print(f"[cyan]Exporting report to {output_file}...[/cyan]")

        csv_manager = CSVManager()

        # Collect all data
        data = {
            "generated_at": datetime.now().isoformat(),
            "sessions": csv_manager.read_csv("SESSIONS.csv"),
            "tasks": csv_manager.read_csv("PROJECT_PLAN.csv"),
            "issues": csv_manager.read_csv("ISSUES_LOG.csv"),
            "changes": csv_manager.read_csv("CHANGES_LOG.csv"),
            "knowledge": csv_manager.read_csv("KNOWLEDGE_BASE.csv"),
            "automation": csv_manager.read_csv("AUTOMATION_LOG.csv")
        }

        if format == "json":
            import json
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2)

        elif format == "markdown":
            with open(output_file, 'w', encoding='utf-8') as f:
                f.write(f"# CredentialMate Report\n\n")
                f.write(f"Generated: {data['generated_at']}\n\n")
                f.write(f"## Summary\n\n")
                f.write(f"- Sessions: {len(data['sessions'])}\n")
                f.write(f"- Tasks: {len(data['tasks'])}\n")
                f.write(f"- Issues: {len(data['issues'])}\n")
                f.write(f"- Changes: {len(data['changes'])}\n")
                f.write(f"- Knowledge Entries: {len(data['knowledge'])}\n")
                f.write(f"- Automation Events: {len(data['automation'])}\n")

        else:
            console.print(f"[red]Unsupported format: {format}[/red]")
            raise typer.Exit(code=1)

        console.print(f"[green]✓ Report exported to {output_file}[/green]")

    except Exception as e:
        console.print(f"[red]Error exporting report: {str(e)}[/red]")
        raise typer.Exit(code=1)


@app.command()
def session_summary(
    session_id: str = typer.Argument(..., help="Session ID")
):
    """Generate summary for a specific session"""
    try:
        csv_manager = CSVManager()

        # Find session
        sessions = csv_manager.read_csv("SESSIONS.csv")
        session = next((s for s in sessions if s.get('Session_ID') == session_id), None)

        if not session:
            console.print(f"[red]Session '{session_id}' not found[/red]")
            raise typer.Exit(code=1)

        console.print(f"\n[bold cyan]Session Summary: {session_id}[/bold cyan]\n")

        # Session details
        console.print("[bold]Session Details:[/bold]")
        for key, value in session.items():
            console.print(f"  {key}: {value}")

        # Related tasks
        task_log = csv_manager.read_csv("TASK_LOG.csv")
        related_tasks = [t for t in task_log if t.get('Session_ID') == session_id]

        if related_tasks:
            console.print(f"\n[bold]Related Tasks:[/bold] {len(related_tasks)}")
            for task in related_tasks[:5]:  # Show first 5
                console.print(f"  • {task.get('Description', '')[:60]}")

        console.print()

    except Exception as e:
        console.print(f"[red]Error: {str(e)}[/red]")
        raise typer.Exit(code=1)


if __name__ == "__main__":
    app()
