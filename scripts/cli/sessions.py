"""
Session Management Commands
Start, end, and list orchestration sessions
"""

import typer
from datetime import datetime
from rich.console import Console
from rich.table import Table
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from core.logger import OrchestrationLogger, SessionType, SessionStatus
from core.csv_utils import CSVManager

app = typer.Typer(help="Session management commands")
console = Console()


@app.command()
def start(
    session_type: str = typer.Option(..., "--type", "-t", help="Session type (Development, QA, Planning, Orchestration, Documentation, Automation)"),
    agent: str = typer.Option(..., "--agent", "-a", help="Agent/tool name"),
    summary: str = typer.Option(..., "--summary", "-s", help="Session summary/description"),
    json_output: bool = typer.Option(False, "--json", help="Output as JSON")
):
    """Start a new orchestration session"""
    try:
        # Validate session type
        valid_types = ["Development", "QA", "Planning", "Orchestration", "Documentation", "Automation", "Maintenance"]
        if session_type not in valid_types:
            console.print(f"[red]Error: Invalid session type. Must be one of: {', '.join(valid_types)}[/red]")
            raise typer.Exit(code=1)

        # Create logger and start session
        logger = OrchestrationLogger()
        session_id = logger.start_session(
            SessionType[session_type.upper()],
            agent,
            summary
        )

        if json_output:
            import json
            print(json.dumps({
                "session_id": session_id,
                "type": session_type,
                "agent": agent,
                "summary": summary,
                "status": "started"
            }))
        else:
            console.print(f"\n[green]✓ Session started successfully[/green]")
            console.print(f"[cyan]Session ID:[/cyan] {session_id}")
            console.print(f"[cyan]Type:[/cyan] {session_type}")
            console.print(f"[cyan]Agent:[/cyan] {agent}")

    except Exception as e:
        console.print(f"[red]Error starting session: {str(e)}[/red]")
        raise typer.Exit(code=1)


@app.command()
def end(
    session_id: str = typer.Option(..., "--session-id", "-s", help="Session ID to end"),
    summary: str = typer.Option("Session ended", "--summary", help="Final summary"),
    status: str = typer.Option("Complete", "--status", help="Final status (Complete, Failed, Suspended)"),
    json_output: bool = typer.Option(False, "--json", help="Output as JSON")
):
    """End an orchestration session"""
    try:
        # Validate status
        valid_statuses = ["Complete", "Failed", "Suspended"]
        if status not in valid_statuses:
            console.print(f"[red]Error: Invalid status. Must be one of: {', '.join(valid_statuses)}[/red]")
            raise typer.Exit(code=1)

        # End session
        logger = OrchestrationLogger(session_id=session_id)
        logger.end_session(summary, SessionStatus[status.upper().replace(" ", "_")])

        if json_output:
            import json
            print(json.dumps({
                "session_id": session_id,
                "summary": summary,
                "status": status
            }))
        else:
            console.print(f"\n[green]✓ Session ended successfully[/green]")
            console.print(f"[cyan]Session ID:[/cyan] {session_id}")
            console.print(f"[cyan]Status:[/cyan] {status}")

    except Exception as e:
        console.print(f"[red]Error ending session: {str(e)}[/red]")
        raise typer.Exit(code=1)


@app.command()
def list(
    limit: int = typer.Option(20, "--limit", "-l", help="Number of sessions to show"),
    status: str = typer.Option(None, "--status", help="Filter by status (Complete, In_Progress, Failed, Suspended)"),
    agent: str = typer.Option(None, "--agent", "-a", help="Filter by agent name"),
    type_filter: str = typer.Option(None, "--type", help="Filter by type (Development, QA, Planning, etc)"),
    json_output: bool = typer.Option(False, "--json", help="Output as JSON")
):
    """List orchestration sessions with filtering and pagination"""
    try:
        csv_manager = CSVManager()
        sessions = csv_manager.read_csv("SESSIONS.csv")

        if not sessions:
            console.print("[yellow]No sessions found[/yellow]")
            return

        # Apply filters using improved filter_rows if available
        filters = {}
        if status:
            filters['Status'] = status

        if filters:
            sessions = csv_manager.filter_rows("SESSIONS.csv", filters)
        else:
            sessions = csv_manager.read_csv("SESSIONS.csv")

        if agent:
            # Agent filtering with partial match
            sessions = [s for s in sessions if agent.lower() in s.get('Agent', '').lower()]

        if type_filter:
            sessions = [s for s in sessions if s.get('Session_Type') == type_filter]

        # Sort by Session_ID (most recent first)
        sessions = sorted(sessions, key=lambda s: s.get('Session_ID', ''), reverse=True)

        # Limit results (pagination)
        sessions = sessions[:limit]

        if json_output:
            import json
            print(json.dumps(sessions, indent=2))
        else:
            # Build title with filter info
            filter_info = []
            if status:
                filter_info.append(f"Status: {status}")
            if agent:
                filter_info.append(f"Agent: {agent}")
            if type_filter:
                filter_info.append(f"Type: {type_filter}")

            title_suffix = f" ({', '.join(filter_info)})" if filter_info else ""
            all_sessions = csv_manager.read_csv("SESSIONS.csv")
            table = Table(title=f"Orchestration Sessions (showing {len(sessions)}/{len(all_sessions)}){title_suffix}")
            table.add_column("Session ID", style="cyan")
            table.add_column("Start Time", style="white")
            table.add_column("Type", style="magenta")
            table.add_column("Status", style="bold")
            table.add_column("Agent", style="blue")
            table.add_column("Duration", style="green")

            for session in sessions:  # Already sorted most recent first
                status_color = {
                    "Complete": "green",
                    "In_Progress": "yellow",
                    "Failed": "red",
                    "Suspended": "dim"
                }.get(session.get('Status', ''), "white")

                # Use Start_DateTime if available, fall back to Timestamp
                start_time = session.get('Start_DateTime', '') or session.get('Timestamp', '')
                # Safely handle duration - fix NoneType concatenation error
                duration_min = session.get('Duration_Minutes', '')
                duration_sec = session.get('Duration_sec', '0')
                duration = duration_min or (str(duration_sec or '0') + 's')

                table.add_row(
                    session.get('Session_ID', ''),
                    start_time[:16] if start_time else 'N/A',
                    session.get('Session_Type', ''),
                    f"[{status_color}]{session.get('Status', '')}[/{status_color}]",
                    session.get('Agent', '')[:30],
                    str(duration)
                )

            console.print(table)

    except Exception as e:
        console.print(f"[red]Error listing sessions: {str(e)}[/red]")
        raise typer.Exit(code=1)


@app.command()
def info(
    session_id: str = typer.Argument(..., help="Session ID to display"),
    json_output: bool = typer.Option(False, "--json", help="Output as JSON")
):
    """Display detailed information about a specific session"""
    try:
        csv_manager = CSVManager()
        sessions = csv_manager.read_csv("SESSIONS.csv")

        # Find the session
        session = next((s for s in sessions if s.get('Session_ID') == session_id), None)

        if not session:
            console.print(f"[red]Error: Session '{session_id}' not found[/red]")
            raise typer.Exit(code=1)

        if json_output:
            import json
            print(json.dumps(session, indent=2))
        else:
            console.print(f"\n[bold cyan]Session Details: {session_id}[/bold cyan]\n")

            for key, value in session.items():
                console.print(f"[cyan]{key}:[/cyan] {value}")

            console.print()

    except Exception as e:
        console.print(f"[red]Error displaying session info: {str(e)}[/red]")
        raise typer.Exit(code=1)


if __name__ == "__main__":
    app()
