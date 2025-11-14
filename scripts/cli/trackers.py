"""
Tracker Management Commands
Create, test, and manage work trackers with QA validation and compliance linking
"""

import typer
from datetime import datetime
from rich.console import Console
from rich.table import Table
import sys
from pathlib import Path
import hashlib

sys.path.insert(0, str(Path(__file__).parent.parent))
from core.csv_utils import CSVManager

app = typer.Typer(help="Tracker management commands")
console = Console()


def generate_tracker_id(prefix="TRK"):
    """Generate unique tracker ID"""
    timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
    return f"{prefix}-{timestamp[-8:]}"


@app.command()
def create(
    tracker_type: str = typer.Option(..., "--type", "-t", help="Tracker type (Feature, Bug, Refactor, Compliance, Documentation)"),
    title: str = typer.Option(..., "--title", help="Tracker title"),
    description: str = typer.Option("", "--description", "-d", help="Detailed description"),
    priority: str = typer.Option("Medium", "--priority", "-p", help="Priority (Critical, High, Medium, Low)"),
    session_id: str = typer.Option(None, "--session-id", "-s", help="Session ID to link"),
    task_ids: str = typer.Option("", "--task-ids", help="Comma-separated task IDs from PROJECT_PLAN"),
    owner: str = typer.Option("", "--owner", "-o", help="Owner/agent name"),
    json_output: bool = typer.Option(False, "--json", help="Output as JSON")
):
    """Create a new tracker entry"""
    try:
        # Validate tracker type
        valid_types = ["Feature", "Bug", "Refactor", "Compliance", "Documentation", "Testing", "Deployment"]
        if tracker_type not in valid_types:
            console.print(f"[red]Error: Invalid tracker type. Must be one of: {', '.join(valid_types)}[/red]")
            raise typer.Exit(code=1)

        # Validate priority
        valid_priorities = ["Critical", "High", "Medium", "Low"]
        if priority not in valid_priorities:
            console.print(f"[red]Error: Invalid priority. Must be one of: {', '.join(valid_priorities)}[/red]")
            raise typer.Exit(code=1)

        # Generate tracker ID
        tracker_id = generate_tracker_id()
        created_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        # Create tracker entry
        csv_manager = CSVManager()
        tracker_row = {
            "Tracker_ID": tracker_id,
            "Type": tracker_type,
            "Title": title,
            "Description": description,
            "Status": "Created",
            "Priority": priority,
            "Created_Date": created_date,
            "Updated_Date": created_date,
            "Session_ID": session_id or "",
            "Task_IDs": task_ids,
            "Owner": owner,
            "Tested_By": "",
            "Test_Result": "",
            "Test_Date": "",
            "Compliance_IDs": "",
            "Risk_IDs": "",
            "Notes": ""
        }

        csv_manager.append_row("TRACKERS.csv", tracker_row)

        if json_output:
            import json
            print(json.dumps(tracker_row, indent=2))
        else:
            console.print(f"\n[green]✓ Tracker created successfully[/green]")
            console.print(f"[cyan]Tracker ID:[/cyan] {tracker_id}")
            console.print(f"[cyan]Type:[/cyan] {tracker_type}")
            console.print(f"[cyan]Priority:[/cyan] {priority}")
            console.print(f"[cyan]Title:[/cyan] {title}")

    except Exception as e:
        console.print(f"[red]Error creating tracker: {str(e)}[/red]")
        raise typer.Exit(code=1)


@app.command()
def test(
    tracker_id: str = typer.Option(..., "--tracker-id", "-t", help="Tracker ID to test"),
    tested_by: str = typer.Option(..., "--tested-by", help="Who tested (human name or 'AI')"),
    result: str = typer.Option(..., "--result", "-r", help="Test result (Pass, Fail, Partial)"),
    notes: str = typer.Option("", "--notes", "-n", help="Test notes"),
    json_output: bool = typer.Option(False, "--json", help="Output as JSON")
):
    """Record test validation for a tracker"""
    try:
        # Validate result
        valid_results = ["Pass", "Fail", "Partial"]
        if result not in valid_results:
            console.print(f"[red]Error: Invalid result. Must be one of: {', '.join(valid_results)}[/red]")
            raise typer.Exit(code=1)

        csv_manager = CSVManager()
        trackers = csv_manager.read_csv("TRACKERS.csv")

        # Find tracker
        tracker_found = False
        for tracker in trackers:
            if tracker.get('Tracker_ID') == tracker_id:
                tracker_found = True
                tracker['Tested_By'] = tested_by
                tracker['Test_Result'] = result
                tracker['Test_Date'] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                tracker['Updated_Date'] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                if notes:
                    tracker['Notes'] = f"{tracker.get('Notes', '')} | Test: {notes}".strip(" |")

                # Update status based on test result
                if result == "Pass":
                    tracker['Status'] = "Tested"
                elif result == "Fail":
                    tracker['Status'] = "Failed_Testing"
                elif result == "Partial":
                    tracker['Status'] = "Partially_Tested"

        if not tracker_found:
            console.print(f"[red]Error: Tracker '{tracker_id}' not found[/red]")
            raise typer.Exit(code=1)

        # Write back
        csv_manager.write_csv("TRACKERS.csv", trackers)

        if json_output:
            import json
            tracker_data = next(t for t in trackers if t.get('Tracker_ID') == tracker_id)
            print(json.dumps(tracker_data, indent=2))
        else:
            result_color = {"Pass": "green", "Fail": "red", "Partial": "yellow"}.get(result, "white")
            console.print(f"\n[green]✓ Test recorded successfully[/green]")
            console.print(f"[cyan]Tracker ID:[/cyan] {tracker_id}")
            console.print(f"[cyan]Tested By:[/cyan] {tested_by}")
            console.print(f"[cyan]Result:[/cyan] [{result_color}]{result}[/{result_color}]")

    except Exception as e:
        console.print(f"[red]Error recording test: {str(e)}[/red]")
        raise typer.Exit(code=1)


@app.command()
def link_compliance(
    tracker_id: str = typer.Option(..., "--tracker-id", "-t", help="Tracker ID"),
    compliance_id: str = typer.Option(..., "--compliance-id", "-c", help="Compliance ID (e.g., CMP-001)"),
    json_output: bool = typer.Option(False, "--json", help="Output as JSON")
):
    """Link a tracker to a compliance requirement"""
    try:
        csv_manager = CSVManager()

        # Verify compliance ID exists
        compliance_items = csv_manager.read_csv("COMPLIANCE.csv")
        compliance_exists = any(c.get('Compliance_ID') == compliance_id for c in compliance_items)

        if not compliance_exists:
            console.print(f"[red]Error: Compliance ID '{compliance_id}' not found in COMPLIANCE.csv[/red]")
            raise typer.Exit(code=1)

        # Update tracker
        trackers = csv_manager.read_csv("TRACKERS.csv")
        tracker_found = False

        for tracker in trackers:
            if tracker.get('Tracker_ID') == tracker_id:
                tracker_found = True
                existing_ids = tracker.get('Compliance_IDs', '').split('|') if tracker.get('Compliance_IDs') else []
                if compliance_id not in existing_ids:
                    existing_ids.append(compliance_id)
                    tracker['Compliance_IDs'] = '|'.join(filter(None, existing_ids))
                    tracker['Updated_Date'] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        if not tracker_found:
            console.print(f"[red]Error: Tracker '{tracker_id}' not found[/red]")
            raise typer.Exit(code=1)

        csv_manager.write_csv("TRACKERS.csv", trackers)

        # Also update compliance item to link back to tracker
        for comp in compliance_items:
            if comp.get('Compliance_ID') == compliance_id:
                existing_trackers = comp.get('Tracker_IDs', '').split('|') if comp.get('Tracker_IDs') else []
                if tracker_id not in existing_trackers:
                    existing_trackers.append(tracker_id)
                    comp['Tracker_IDs'] = '|'.join(filter(None, existing_trackers))

        csv_manager.write_csv("COMPLIANCE.csv", compliance_items)

        if json_output:
            import json
            print(json.dumps({"tracker_id": tracker_id, "compliance_id": compliance_id, "status": "linked"}, indent=2))
        else:
            console.print(f"\n[green]✓ Compliance linkage created[/green]")
            console.print(f"[cyan]Tracker:[/cyan] {tracker_id}")
            console.print(f"[cyan]Compliance:[/cyan] {compliance_id}")

    except Exception as e:
        console.print(f"[red]Error linking compliance: {str(e)}[/red]")
        raise typer.Exit(code=1)


@app.command()
def complete(
    tracker_id: str = typer.Option(..., "--tracker-id", "-t", help="Tracker ID to complete"),
    notes: str = typer.Option("", "--notes", "-n", help="Completion notes"),
    force: bool = typer.Option(False, "--force", "-f", help="Force completion even if not tested"),
    json_output: bool = typer.Option(False, "--json", help="Output as JSON")
):
    """Mark a tracker as complete (requires passing tests unless forced)"""
    try:
        csv_manager = CSVManager()
        trackers = csv_manager.read_csv("TRACKERS.csv")

        tracker_found = None
        for tracker in trackers:
            if tracker.get('Tracker_ID') == tracker_id:
                tracker_found = tracker

                # Check if tracker has passed tests
                if not force and tracker.get('Test_Result') != 'Pass':
                    console.print(f"[yellow]Warning: Tracker has not passed testing (Test_Result: '{tracker.get('Test_Result', 'N/A')}')[/yellow]")
                    console.print("[yellow]Use --force to override this check[/yellow]")
                    raise typer.Exit(code=1)

                tracker['Status'] = "Complete"
                tracker['Updated_Date'] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                if notes:
                    tracker['Notes'] = f"{tracker.get('Notes', '')} | Completion: {notes}".strip(" |")

        if not tracker_found:
            console.print(f"[red]Error: Tracker '{tracker_id}' not found[/red]")
            raise typer.Exit(code=1)

        csv_manager.write_csv("TRACKERS.csv", trackers)

        if json_output:
            import json
            print(json.dumps(tracker_found, indent=2))
        else:
            console.print(f"\n[green]✓ Tracker marked as complete[/green]")
            console.print(f"[cyan]Tracker ID:[/cyan] {tracker_id}")
            console.print(f"[cyan]Status:[/cyan] Complete")

    except Exception as e:
        console.print(f"[red]Error completing tracker: {str(e)}[/red]")
        raise typer.Exit(code=1)


@app.command()
def list(
    limit: int = typer.Option(20, "--limit", "-l", help="Number of trackers to show"),
    status_filter: str = typer.Option(None, "--status", help="Filter by status"),
    type_filter: str = typer.Option(None, "--type", help="Filter by type"),
    owner_filter: str = typer.Option(None, "--owner", help="Filter by owner"),
    json_output: bool = typer.Option(False, "--json", help="Output as JSON")
):
    """List trackers"""
    try:
        csv_manager = CSVManager()
        trackers = csv_manager.read_csv("TRACKERS.csv")

        if not trackers:
            console.print("[yellow]No trackers found[/yellow]")
            return

        # Apply filters
        if status_filter:
            trackers = [t for t in trackers if t.get('Status') == status_filter]
        if type_filter:
            trackers = [t for t in trackers if t.get('Type') == type_filter]
        if owner_filter:
            trackers = [t for t in trackers if owner_filter.lower() in t.get('Owner', '').lower()]

        # Limit results
        trackers = trackers[-limit:]

        if json_output:
            import json
            print(json.dumps(trackers, indent=2))
        else:
            table = Table(title=f"Trackers (showing {len(trackers)})")
            table.add_column("Tracker ID", style="cyan")
            table.add_column("Type", style="magenta")
            table.add_column("Title", style="white")
            table.add_column("Status", style="bold")
            table.add_column("Test", style="bold")
            table.add_column("Priority", style="yellow")

            for tracker in reversed(trackers):
                status_color = {
                    "Complete": "green",
                    "Tested": "green",
                    "Created": "yellow",
                    "Failed_Testing": "red",
                    "Partially_Tested": "yellow"
                }.get(tracker.get('Status', ''), "white")

                test_color = {
                    "Pass": "green",
                    "Fail": "red",
                    "Partial": "yellow"
                }.get(tracker.get('Test_Result', ''), "dim")

                table.add_row(
                    tracker.get('Tracker_ID', ''),
                    tracker.get('Type', ''),
                    tracker.get('Title', '')[:40] + "..." if len(tracker.get('Title', '')) > 40 else tracker.get('Title', ''),
                    f"[{status_color}]{tracker.get('Status', '')}[/{status_color}]",
                    f"[{test_color}]{tracker.get('Test_Result', 'N/A')}[/{test_color}]",
                    tracker.get('Priority', '')
                )

            console.print(table)

    except Exception as e:
        console.print(f"[red]Error listing trackers: {str(e)}[/red]")
        raise typer.Exit(code=1)


@app.command()
def info(
    tracker_id: str = typer.Argument(..., help="Tracker ID to display"),
    json_output: bool = typer.Option(False, "--json", help="Output as JSON")
):
    """Display detailed information about a specific tracker"""
    try:
        csv_manager = CSVManager()
        trackers = csv_manager.read_csv("TRACKERS.csv")

        tracker = next((t for t in trackers if t.get('Tracker_ID') == tracker_id), None)

        if not tracker:
            console.print(f"[red]Error: Tracker '{tracker_id}' not found[/red]")
            raise typer.Exit(code=1)

        if json_output:
            import json
            print(json.dumps(tracker, indent=2))
        else:
            console.print(f"\n[bold cyan]Tracker Details: {tracker_id}[/bold cyan]\n")

            for key, value in tracker.items():
                console.print(f"[cyan]{key}:[/cyan] {value}")

            console.print()

    except Exception as e:
        console.print(f"[red]Error displaying tracker info: {str(e)}[/red]")
        raise typer.Exit(code=1)


if __name__ == "__main__":
    app()
