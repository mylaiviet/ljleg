"""
Documentation Sync Commands
Automatically sync CSV data to documentation files
"""

import typer
from datetime import datetime
from rich.console import Console
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from core.csv_utils import CSVManager

app = typer.Typer(help="Documentation sync commands")
console = Console()


def generate_change_log():
    """Generate CHANGE_LOG.md from CHANGES_LOG.csv"""
    csv_manager = CSVManager()
    changes = csv_manager.read_csv("CHANGES_LOG.csv")

    if not changes:
        return "# Change Log\n\nNo changes recorded yet.\n"

    # Group by date
    changes_by_date = {}
    for change in changes:
        date = change.get('Timestamp', '')[:10]  # Get date part
        if date not in changes_by_date:
            changes_by_date[date] = []
        changes_by_date[date].append(change)

    # Generate markdown
    md_lines = ["# Change Log\n"]
    md_lines.append(f"*Last updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*\n")
    md_lines.append("---\n\n")

    # Sort dates in reverse (newest first)
    for date in sorted(changes_by_date.keys(), reverse=True):
        md_lines.append(f"## {date}\n\n")

        for change in changes_by_date[date]:
            change_id = change.get('Change_ID', 'N/A')
            title = change.get('Title', 'Untitled')
            agent = change.get('Agent', 'Unknown')
            modules = change.get('Modules', '')
            status = change.get('Status', 'Unknown')

            md_lines.append(f"### {change_id}: {title}\n")
            md_lines.append(f"- **Agent:** {agent}\n")
            md_lines.append(f"- **Modules:** {modules}\n")
            md_lines.append(f"- **Status:** {status}\n")

            changes_made = change.get('Changes_Made', '')
            if changes_made:
                md_lines.append(f"- **Changes:** {changes_made}\n")

            files = change.get('Files_Modified', '')
            if files:
                md_lines.append(f"- **Files:** {files}\n")

            md_lines.append("\n")

    return ''.join(md_lines)


def generate_session_summary():
    """Generate session summary markdown"""
    csv_manager = CSVManager()
    sessions = csv_manager.read_csv("SESSIONS.csv")

    if not sessions:
        return "# Session Summary\n\nNo sessions recorded yet.\n"

    md_lines = ["# Session Summary\n"]
    md_lines.append(f"*Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*\n\n")

    total = len(sessions)
    complete = len([s for s in sessions if s.get('Status') == 'Complete'])
    in_progress = len([s for s in sessions if s.get('Status') == 'In_Progress'])
    failed = len([s for s in sessions if s.get('Status') == 'Failed'])

    md_lines.append(f"**Total Sessions:** {total}\n")
    md_lines.append(f"**Complete:** {complete} ({complete/total*100:.1f}%)\n")
    md_lines.append(f"**In Progress:** {in_progress}\n")
    md_lines.append(f"**Failed:** {failed}\n\n")

    md_lines.append("## Recent Sessions\n\n")

    for session in sessions[-10:]:  # Last 10 sessions
        session_id = session.get('Session_ID', 'N/A')
        session_type = session.get('Session_Type', 'Unknown')
        agent = session.get('Agent', 'Unknown')
        status = session.get('Status', 'Unknown')
        summary = session.get('Summary', 'No summary')

        md_lines.append(f"### {session_id}\n")
        md_lines.append(f"- **Type:** {session_type}\n")
        md_lines.append(f"- **Agent:** {agent}\n")
        md_lines.append(f"- **Status:** {status}\n")
        md_lines.append(f"- **Summary:** {summary}\n\n")

    return ''.join(md_lines)


@app.command()
def sync(
    changelog: bool = typer.Option(True, "--changelog", help="Update CHANGE_LOG.md"),
    sessions: bool = typer.Option(True, "--sessions", help="Update SESSION_SUMMARY.md"),
    all: bool = typer.Option(True, "--all", help="Sync all documentation")
):
    """Sync CSV data to documentation files"""
    try:
        synced_files = []

        if changelog or all:
            console.print("[cyan]Generating CHANGE_LOG.md...[/cyan]")
            change_log_md = generate_change_log()

            with open("CHANGE_LOG.md", "w", encoding="utf-8") as f:
                f.write(change_log_md)

            synced_files.append("CHANGE_LOG.md")
            console.print("[green]✓ CHANGE_LOG.md updated[/green]")

        if sessions or all:
            console.print("[cyan]Generating SESSION_SUMMARY.md...[/cyan]")
            session_summary_md = generate_session_summary()

            with open("SESSION_SUMMARY.md", "w", encoding="utf-8") as f:
                f.write(session_summary_md)

            synced_files.append("SESSION_SUMMARY.md")
            console.print("[green]✓ SESSION_SUMMARY.md updated[/green]")

        console.print(f"\n[green]✓ Documentation sync complete ({len(synced_files)} files updated)[/green]")

    except Exception as e:
        console.print(f"[red]Error syncing documentation: {str(e)}[/red]")
        raise typer.Exit(code=1)


@app.command()
def export(
    scope: str = typer.Option("week", "--scope", "-s", help="Scope (day, week, month, all)"),
    format: str = typer.Option("zip", "--format", "-f", help="Format (zip, tar, folder)"),
    output: str = typer.Option("audit_export", "--output", "-o", help="Output filename (without extension)")
):
    """Export audit bundle for compliance reporting"""
    try:
        import shutil
        from datetime import timedelta

        csv_manager = CSVManager()

        # Determine date range
        now = datetime.now()
        if scope == "day":
            start_date = now - timedelta(days=1)
        elif scope == "week":
            start_date = now - timedelta(days=7)
        elif scope == "month":
            start_date = now - timedelta(days=30)
        else:  # all
            start_date = datetime(2020, 1, 1)

        console.print(f"[cyan]Exporting audit data from {start_date.strftime('%Y-%m-%d')} to {now.strftime('%Y-%m-%d')}...[/cyan]")

        # Create export directory
        export_dir = Path(f"{output}_{now.strftime('%Y%m%d_%H%M%S')}")
        export_dir.mkdir(exist_ok=True)

        # Copy CSV files
        csv_files = [
            "SESSIONS.csv",
            "PROJECT_PLAN.csv",
            "ISSUES_LOG.csv",
            "CHANGES_LOG.csv",
            "KNOWLEDGE_BASE.csv",
            "TRACKERS.csv",
            "COMPLIANCE.csv",
            "RISK_REGISTER.csv",
            "METRICS_HISTORY.csv"
        ]

        orchestration_dir = Path(".orchestration")
        for csv_file in csv_files:
            # Check both root and .orchestration directories
            for source_dir in [Path("."), orchestration_dir]:
                source = source_dir / csv_file
                if source.exists():
                    shutil.copy2(source, export_dir / csv_file)
                    console.print(f"[green]✓ Copied {csv_file}[/green]")
                    break

        # Copy documentation
        doc_files = [
            "CHANGE_LOG.md",
            "README.md",
            "TRACKING_SYSTEM_INDEX.md",
            "GOVERNANCE_README.md"
        ]

        for doc_file in doc_files:
            source = Path(doc_file)
            if source.exists():
                shutil.copy2(source, export_dir / doc_file)
                console.print(f"[green]✓ Copied {doc_file}[/green]")

        # Create archive if requested
        if format == "zip":
            shutil.make_archive(str(export_dir), 'zip', export_dir)
            shutil.rmtree(export_dir)
            console.print(f"\n[green]✓ Audit export created: {export_dir}.zip[/green]")
        elif format == "tar":
            shutil.make_archive(str(export_dir), 'gztar', export_dir)
            shutil.rmtree(export_dir)
            console.print(f"\n[green]✓ Audit export created: {export_dir}.tar.gz[/green]")
        else:
            console.print(f"\n[green]✓ Audit export created: {export_dir}/[/green]")

    except Exception as e:
        console.print(f"[red]Error exporting audit data: {str(e)}[/red]")
        raise typer.Exit(code=1)


if __name__ == "__main__":
    app()
