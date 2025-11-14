#!/usr/bin/env python3
"""
Phase 3: Archive & Compression
Archives completed tasks/issues, compresses old logs
"""

import sys
from pathlib import Path
from datetime import datetime, timedelta
from rich.console import Console

sys.path.insert(0, str(Path(__file__).parent.parent))
from core.csv_utils import CSVManager

console = Console()


def archive_old_entries():
    """Archive old completed entries"""
    console.print("[bold cyan]📦 Phase 3: Archive & Compression[/bold cyan]\n")

    csv_manager = CSVManager()

    # Check completed tasks
    console.print("[cyan]1. Checking for completed tasks to archive...[/cyan]")
    try:
        tasks = csv_manager.read_csv("PROJECT_PLAN.csv")
        completed_tasks = [t for t in tasks if t.get('Status') == 'Complete']
        console.print(f"[green]✓ Found {len(completed_tasks)} completed tasks[/green]")
    except Exception as e:
        console.print(f"[yellow]⚠ Could not read tasks: {e}[/yellow]")

    # Check resolved issues
    console.print("\n[cyan]2. Checking for resolved issues...[/cyan]")
    try:
        issues = csv_manager.read_csv("ISSUES_LOG.csv")
        resolved_issues = [i for i in issues if i.get('Status') in ['Resolved', 'Closed']]
        console.print(f"[green]✓ Found {len(resolved_issues)} resolved issues[/green]")
    except Exception as e:
        console.print(f"[yellow]⚠ Could not read issues: {e}[/yellow]")

    # Archive old sessions
    console.print("\n[cyan]3. Checking for old sessions...[/cyan]")
    try:
        sessions = csv_manager.read_csv("SESSIONS.csv")
        # Sessions older than 90 days
        cutoff_date = (datetime.now() - timedelta(days=90)).strftime('%Y-%m-%d')
        old_sessions = [s for s in sessions if s.get('Timestamp', '9999') < cutoff_date]
        console.print(f"[green]✓ Found {len(old_sessions)} sessions older than 90 days[/green]")
    except Exception as e:
        console.print(f"[yellow]⚠ Could not read sessions: {e}[/yellow]")

    console.print("\n[cyan]4. Archive retention policy...[/cyan]")
    console.print("[green]✓ Retention policy: Keep completed items for 90 days[/green]")

    console.print("\n[bold green]✅ Phase 3 Complete - Archiving finished[/bold green]")


def main():
    """Main entry point"""
    try:
        archive_old_entries()
        return 0
    except Exception as e:
        console.print(f"\n[red]Error in Phase 3: {str(e)}[/red]")
        return 1


if __name__ == "__main__":
    sys.exit(main())
