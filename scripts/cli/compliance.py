"""
Compliance Management Commands
Manage HIPAA, SOC2, and other compliance requirements
"""

import typer
from datetime import datetime, timedelta
from rich.console import Console
from rich.table import Table
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from core.csv_utils import CSVManager

app = typer.Typer(help="Compliance management commands")
console = Console()


@app.command()
def add(
    compliance_id: str = typer.Option(..., "--compliance-id", "-i", help="Compliance ID (e.g., CMP-013)"),
    framework: str = typer.Option(..., "--framework", "-f", help="Framework (HIPAA, SOC2, GDPR, etc.)"),
    requirement: str = typer.Option(..., "--requirement", "-r", help="Requirement number/code"),
    description: str = typer.Option(..., "--description", "-d", help="Requirement description"),
    priority: str = typer.Option("High", "--priority", "-p", help="Priority (Critical, High, Medium, Low)"),
    owner: str = typer.Option("", "--owner", "-o", help="Owner/responsible party"),
    json_output: bool = typer.Option(False, "--json", help="Output as JSON")
):
    """Add a new compliance requirement"""
    try:
        valid_priorities = ["Critical", "High", "Medium", "Low"]
        if priority not in valid_priorities:
            console.print(f"[red]Error: Invalid priority. Must be one of: {', '.join(valid_priorities)}[/red]")
            raise typer.Exit(code=1)

        csv_manager = CSVManager()
        compliance_items = csv_manager.read_csv("COMPLIANCE.csv")

        # Check for duplicate ID
        if any(c.get('Compliance_ID') == compliance_id for c in compliance_items):
            console.print(f"[red]Error: Compliance ID '{compliance_id}' already exists[/red]")
            raise typer.Exit(code=1)

        today = datetime.now().strftime("%Y-%m-%d")
        next_review = (datetime.now() + timedelta(days=90)).strftime("%Y-%m-%d")

        compliance_row = {
            "Compliance_ID": compliance_id,
            "Framework": framework,
            "Requirement": requirement,
            "Description": description,
            "Status": "Active",
            "Priority": priority,
            "Owner": owner,
            "Last_Review_Date": today,
            "Next_Review_Date": next_review,
            "Evidence_Links": "",
            "Tracker_IDs": "",
            "Notes": ""
        }

        csv_manager.append_row("COMPLIANCE.csv", compliance_row)

        if json_output:
            import json
            print(json.dumps(compliance_row, indent=2))
        else:
            console.print(f"\n[green]✓ Compliance requirement added[/green]")
            console.print(f"[cyan]Compliance ID:[/cyan] {compliance_id}")
            console.print(f"[cyan]Framework:[/cyan] {framework}")
            console.print(f"[cyan]Requirement:[/cyan] {requirement}")

    except Exception as e:
        console.print(f"[red]Error adding compliance requirement: {str(e)}[/red]")
        raise typer.Exit(code=1)


@app.command()
def list(
    framework_filter: str = typer.Option(None, "--framework", "-f", help="Filter by framework"),
    status_filter: str = typer.Option(None, "--status", "-s", help="Filter by status"),
    limit: int = typer.Option(50, "--limit", "-l", help="Number of items to show"),
    json_output: bool = typer.Option(False, "--json", help="Output as JSON")
):
    """List compliance requirements"""
    try:
        csv_manager = CSVManager()
        compliance_items = csv_manager.read_csv("COMPLIANCE.csv")

        if not compliance_items:
            console.print("[yellow]No compliance requirements found[/yellow]")
            return

        # Apply filters
        if framework_filter:
            compliance_items = [c for c in compliance_items if c.get('Framework') == framework_filter]
        if status_filter:
            compliance_items = [c for c in compliance_items if c.get('Status') == status_filter]

        compliance_items = compliance_items[:limit]

        if json_output:
            import json
            print(json.dumps(compliance_items, indent=2))
        else:
            table = Table(title=f"Compliance Requirements (showing {len(compliance_items)})")
            table.add_column("ID", style="cyan")
            table.add_column("Framework", style="magenta")
            table.add_column("Requirement", style="white")
            table.add_column("Description", style="white")
            table.add_column("Priority", style="yellow")
            table.add_column("Trackers", style="green")

            for item in compliance_items:
                tracker_count = len(item.get('Tracker_IDs', '').split('|')) if item.get('Tracker_IDs') else 0

                table.add_row(
                    item.get('Compliance_ID', ''),
                    item.get('Framework', ''),
                    item.get('Requirement', ''),
                    item.get('Description', '')[:40] + "..." if len(item.get('Description', '')) > 40 else item.get('Description', ''),
                    item.get('Priority', ''),
                    f"{tracker_count} linked"
                )

            console.print(table)

    except Exception as e:
        console.print(f"[red]Error listing compliance requirements: {str(e)}[/red]")
        raise typer.Exit(code=1)


@app.command()
def coverage(
    json_output: bool = typer.Option(False, "--json", help="Output as JSON")
):
    """Calculate compliance coverage percentage"""
    try:
        csv_manager = CSVManager()
        compliance_items = csv_manager.read_csv("COMPLIANCE.csv")
        trackers = csv_manager.read_csv("TRACKERS.csv")

        if not compliance_items:
            console.print("[yellow]No compliance requirements found[/yellow]")
            return

        total_requirements = len(compliance_items)
        covered_requirements = 0
        framework_stats = {}

        for item in compliance_items:
            framework = item.get('Framework', 'Unknown')
            if framework not in framework_stats:
                framework_stats[framework] = {"total": 0, "covered": 0}

            framework_stats[framework]["total"] += 1

            # Check if linked to any tracker
            linked_trackers = item.get('Tracker_IDs', '').split('|') if item.get('Tracker_IDs') else []
            if linked_trackers and linked_trackers[0]:  # Has at least one tracker
                covered_requirements += 1
                framework_stats[framework]["covered"] += 1

        coverage_percentage = (covered_requirements / total_requirements * 100) if total_requirements > 0 else 0

        if json_output:
            import json
            output = {
                "total_requirements": total_requirements,
                "covered_requirements": covered_requirements,
                "coverage_percentage": round(coverage_percentage, 2),
                "framework_breakdown": framework_stats
            }
            print(json.dumps(output, indent=2))
        else:
            console.print(f"\n[bold cyan]Compliance Coverage Report[/bold cyan]\n")
            console.print(f"[cyan]Total Requirements:[/cyan] {total_requirements}")
            console.print(f"[cyan]Covered (with trackers):[/cyan] {covered_requirements}")
            console.print(f"[cyan]Coverage Percentage:[/cyan] [bold]{'[green]' if coverage_percentage >= 80 else '[yellow]'}{coverage_percentage:.1f}%[/bold]\n")

            table = Table(title="Framework Breakdown")
            table.add_column("Framework", style="magenta")
            table.add_column("Total", style="cyan")
            table.add_column("Covered", style="green")
            table.add_column("Coverage %", style="yellow")

            for framework, stats in framework_stats.items():
                framework_coverage = (stats["covered"] / stats["total"] * 100) if stats["total"] > 0 else 0
                table.add_row(
                    framework,
                    str(stats["total"]),
                    str(stats["covered"]),
                    f"{framework_coverage:.1f}%"
                )

            console.print(table)

    except Exception as e:
        console.print(f"[red]Error calculating coverage: {str(e)}[/red]")
        raise typer.Exit(code=1)


@app.command()
def info(
    compliance_id: str = typer.Argument(..., help="Compliance ID to display"),
    json_output: bool = typer.Option(False, "--json", help="Output as JSON")
):
    """Display detailed information about a compliance requirement"""
    try:
        csv_manager = CSVManager()
        compliance_items = csv_manager.read_csv("COMPLIANCE.csv")

        item = next((c for c in compliance_items if c.get('Compliance_ID') == compliance_id), None)

        if not item:
            console.print(f"[red]Error: Compliance requirement '{compliance_id}' not found[/red]")
            raise typer.Exit(code=1)

        if json_output:
            import json
            print(json.dumps(item, indent=2))
        else:
            console.print(f"\n[bold cyan]Compliance Requirement: {compliance_id}[/bold cyan]\n")

            for key, value in item.items():
                console.print(f"[cyan]{key}:[/cyan] {value}")

            console.print()

    except Exception as e:
        console.print(f"[red]Error displaying compliance info: {str(e)}[/red]")
        raise typer.Exit(code=1)


if __name__ == "__main__":
    app()
