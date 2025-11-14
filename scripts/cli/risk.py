"""
Risk Management Commands
Track and manage project risks with severity calculation
"""

import typer
from datetime import datetime
from rich.console import Console
from rich.table import Table
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from core.csv_utils import CSVManager

app = typer.Typer(help="Risk management commands")
console = Console()


def generate_risk_id():
    """Generate unique risk ID"""
    csv_manager = CSVManager()
    risks = csv_manager.read_csv("RISK_REGISTER.csv")

    # Find highest number
    max_num = 0
    for risk in risks:
        risk_id = risk.get('Risk_ID', '')
        if risk_id.startswith('RISK-'):
            try:
                num = int(risk_id.split('-')[1])
                max_num = max(max_num, num)
            except (IndexError, ValueError):
                pass

    return f"RISK-{max_num + 1:03d}"


def calculate_severity(likelihood: str, impact: str) -> str:
    """Calculate risk severity based on likelihood and impact"""
    severity_matrix = {
        ("Low", "Low"): "Low",
        ("Low", "Medium"): "Low",
        ("Low", "High"): "Medium",
        ("Low", "Critical"): "Medium",
        ("Medium", "Low"): "Low",
        ("Medium", "Medium"): "Medium",
        ("Medium", "High"): "High",
        ("Medium", "Critical"): "High",
        ("High", "Low"): "Medium",
        ("High", "Medium"): "High",
        ("High", "High"): "High",
        ("High", "Critical"): "Critical",
    }
    return severity_matrix.get((likelihood, impact), "Medium")


@app.command()
def add(
    title: str = typer.Option(..., "--title", "-t", help="Risk title"),
    description: str = typer.Option(..., "--description", "-d", help="Risk description"),
    category: str = typer.Option(..., "--category", "-c", help="Category (Security, Compliance, Technical, Process, Financial)"),
    likelihood: str = typer.Option(..., "--likelihood", "-l", help="Likelihood (Low, Medium, High)"),
    impact: str = typer.Option(..., "--impact", "-i", help="Impact (Low, Medium, High, Critical)"),
    owner: str = typer.Option("", "--owner", "-o", help="Risk owner"),
    mitigation: str = typer.Option("", "--mitigation", "-m", help="Mitigation strategy"),
    tracker_id: str = typer.Option("", "--tracker-id", help="Related tracker ID"),
    session_id: str = typer.Option("", "--session-id", help="Session ID"),
    json_output: bool = typer.Option(False, "--json", help="Output as JSON")
):
    """Add a new risk to the risk register"""
    try:
        # Validate inputs
        valid_categories = ["Security", "Compliance", "Technical", "Process", "Financial", "Operational"]
        if category not in valid_categories:
            console.print(f"[red]Error: Invalid category. Must be one of: {', '.join(valid_categories)}[/red]")
            raise typer.Exit(code=1)

        valid_likelihood = ["Low", "Medium", "High"]
        if likelihood not in valid_likelihood:
            console.print(f"[red]Error: Invalid likelihood. Must be one of: {', '.join(valid_likelihood)}[/red]")
            raise typer.Exit(code=1)

        valid_impact = ["Low", "Medium", "High", "Critical"]
        if impact not in valid_impact:
            console.print(f"[red]Error: Invalid impact. Must be one of: {', '.join(valid_impact)}[/red]")
            raise typer.Exit(code=1)

        csv_manager = CSVManager()
        risk_id = generate_risk_id()
        severity = calculate_severity(likelihood, impact)
        today = datetime.now().strftime("%Y-%m-%d")

        risk_row = {
            "Risk_ID": risk_id,
            "Title": title,
            "Description": description,
            "Category": category,
            "Severity": severity,
            "Likelihood": likelihood,
            "Impact": impact,
            "Status": "Identified",
            "Owner": owner,
            "Mitigation_Strategy": mitigation,
            "Tracker_IDs": tracker_id,
            "Session_IDs": session_id,
            "Date_Identified": today,
            "Last_Updated": today,
            "Notes": ""
        }

        csv_manager.append_row("RISK_REGISTER.csv", risk_row)

        if json_output:
            import json
            print(json.dumps(risk_row, indent=2))
        else:
            severity_color = {"Critical": "red", "High": "yellow", "Medium": "blue", "Low": "green"}.get(severity, "white")
            console.print(f"\n[green]✓ Risk added to register[/green]")
            console.print(f"[cyan]Risk ID:[/cyan] {risk_id}")
            console.print(f"[cyan]Severity:[/cyan] [{severity_color}]{severity}[/{severity_color}] (Likelihood: {likelihood}, Impact: {impact})")
            console.print(f"[cyan]Category:[/cyan] {category}")

    except Exception as e:
        console.print(f"[red]Error adding risk: {str(e)}[/red]")
        raise typer.Exit(code=1)


@app.command()
def update(
    risk_id: str = typer.Option(..., "--risk-id", "-r", help="Risk ID to update"),
    status: str = typer.Option(None, "--status", "-s", help="New status (Identified, Mitigating, Mitigated, Accepted, Closed)"),
    likelihood: str = typer.Option(None, "--likelihood", "-l", help="New likelihood (Low, Medium, High)"),
    impact: str = typer.Option(None, "--impact", "-i", help="New impact (Low, Medium, High, Critical)"),
    notes: str = typer.Option("", "--notes", "-n", help="Update notes"),
    json_output: bool = typer.Option(False, "--json", help="Output as JSON")
):
    """Update an existing risk"""
    try:
        csv_manager = CSVManager()
        risks = csv_manager.read_csv("RISK_REGISTER.csv")

        risk_found = None
        for risk in risks:
            if risk.get('Risk_ID') == risk_id:
                risk_found = risk

                if status:
                    valid_statuses = ["Identified", "Mitigating", "Mitigated", "Accepted", "Closed"]
                    if status not in valid_statuses:
                        console.print(f"[red]Error: Invalid status. Must be one of: {', '.join(valid_statuses)}[/red]")
                        raise typer.Exit(code=1)
                    risk['Status'] = status

                if likelihood:
                    valid_likelihood = ["Low", "Medium", "High"]
                    if likelihood not in valid_likelihood:
                        console.print(f"[red]Error: Invalid likelihood[/red]")
                        raise typer.Exit(code=1)
                    risk['Likelihood'] = likelihood

                if impact:
                    valid_impact = ["Low", "Medium", "High", "Critical"]
                    if impact not in valid_impact:
                        console.print(f"[red]Error: Invalid impact[/red]")
                        raise typer.Exit(code=1)
                    risk['Impact'] = impact

                # Recalculate severity if likelihood or impact changed
                if likelihood or impact:
                    risk['Severity'] = calculate_severity(
                        risk.get('Likelihood', 'Medium'),
                        risk.get('Impact', 'Medium')
                    )

                risk['Last_Updated'] = datetime.now().strftime("%Y-%m-%d")

                if notes:
                    risk['Notes'] = f"{risk.get('Notes', '')} | {notes}".strip(" |")

        if not risk_found:
            console.print(f"[red]Error: Risk '{risk_id}' not found[/red]")
            raise typer.Exit(code=1)

        csv_manager.write_csv("RISK_REGISTER.csv", risks)

        if json_output:
            import json
            print(json.dumps(risk_found, indent=2))
        else:
            console.print(f"\n[green]✓ Risk updated successfully[/green]")
            console.print(f"[cyan]Risk ID:[/cyan] {risk_id}")
            if status:
                console.print(f"[cyan]New Status:[/cyan] {status}")

    except Exception as e:
        console.print(f"[red]Error updating risk: {str(e)}[/red]")
        raise typer.Exit(code=1)


@app.command()
def list(
    severity_filter: str = typer.Option(None, "--severity", "-s", help="Filter by severity"),
    status_filter: str = typer.Option(None, "--status", help="Filter by status"),
    category_filter: str = typer.Option(None, "--category", "-c", help="Filter by category"),
    limit: int = typer.Option(50, "--limit", "-l", help="Number of risks to show"),
    json_output: bool = typer.Option(False, "--json", help="Output as JSON")
):
    """List risks from the risk register"""
    try:
        csv_manager = CSVManager()
        risks = csv_manager.read_csv("RISK_REGISTER.csv")

        if not risks:
            console.print("[yellow]No risks found in register[/yellow]")
            return

        # Apply filters
        if severity_filter:
            risks = [r for r in risks if r.get('Severity') == severity_filter]
        if status_filter:
            risks = [r for r in risks if r.get('Status') == status_filter]
        if category_filter:
            risks = [r for r in risks if r.get('Category') == category_filter]

        risks = risks[:limit]

        if json_output:
            import json
            print(json.dumps(risks, indent=2))
        else:
            table = Table(title=f"Risk Register (showing {len(risks)})")
            table.add_column("Risk ID", style="cyan")
            table.add_column("Title", style="white")
            table.add_column("Category", style="magenta")
            table.add_column("Severity", style="bold")
            table.add_column("Status", style="bold")
            table.add_column("Owner", style="blue")

            for risk in risks:
                severity_color = {
                    "Critical": "red",
                    "High": "yellow",
                    "Medium": "blue",
                    "Low": "green"
                }.get(risk.get('Severity', ''), "white")

                status_color = {
                    "Identified": "yellow",
                    "Mitigating": "blue",
                    "Mitigated": "green",
                    "Accepted": "dim",
                    "Closed": "green"
                }.get(risk.get('Status', ''), "white")

                table.add_row(
                    risk.get('Risk_ID', ''),
                    risk.get('Title', '')[:40] + "..." if len(risk.get('Title', '')) > 40 else risk.get('Title', ''),
                    risk.get('Category', ''),
                    f"[{severity_color}]{risk.get('Severity', '')}[/{severity_color}]",
                    f"[{status_color}]{risk.get('Status', '')}[/{status_color}]",
                    risk.get('Owner', '')
                )

            console.print(table)

    except Exception as e:
        console.print(f"[red]Error listing risks: {str(e)}[/red]")
        raise typer.Exit(code=1)


@app.command()
def summary(
    json_output: bool = typer.Option(False, "--json", help="Output as JSON")
):
    """Display risk summary statistics"""
    try:
        csv_manager = CSVManager()
        risks = csv_manager.read_csv("RISK_REGISTER.csv")

        if not risks:
            console.print("[yellow]No risks found in register[/yellow]")
            return

        total_risks = len(risks)
        severity_counts = {"Critical": 0, "High": 0, "Medium": 0, "Low": 0}
        status_counts = {}
        category_counts = {}

        for risk in risks:
            severity = risk.get('Severity', 'Medium')
            status = risk.get('Status', 'Identified')
            category = risk.get('Category', 'Unknown')

            severity_counts[severity] = severity_counts.get(severity, 0) + 1
            status_counts[status] = status_counts.get(status, 0) + 1
            category_counts[category] = category_counts.get(category, 0) + 1

        if json_output:
            import json
            output = {
                "total_risks": total_risks,
                "severity_breakdown": severity_counts,
                "status_breakdown": status_counts,
                "category_breakdown": category_counts
            }
            print(json.dumps(output, indent=2))
        else:
            console.print(f"\n[bold cyan]Risk Summary[/bold cyan]\n")
            console.print(f"[cyan]Total Risks:[/cyan] {total_risks}\n")

            # Severity breakdown
            console.print("[bold]By Severity:[/bold]")
            console.print(f"  [red]Critical:[/red] {severity_counts.get('Critical', 0)}")
            console.print(f"  [yellow]High:[/yellow] {severity_counts.get('High', 0)}")
            console.print(f"  [blue]Medium:[/blue] {severity_counts.get('Medium', 0)}")
            console.print(f"  [green]Low:[/green] {severity_counts.get('Low', 0)}\n")

            # Status breakdown
            console.print("[bold]By Status:[/bold]")
            for status, count in status_counts.items():
                console.print(f"  {status}: {count}")

            console.print()

    except Exception as e:
        console.print(f"[red]Error generating summary: {str(e)}[/red]")
        raise typer.Exit(code=1)


@app.command()
def info(
    risk_id: str = typer.Argument(..., help="Risk ID to display"),
    json_output: bool = typer.Option(False, "--json", help="Output as JSON")
):
    """Display detailed information about a specific risk"""
    try:
        csv_manager = CSVManager()
        risks = csv_manager.read_csv("RISK_REGISTER.csv")

        risk = next((r for r in risks if r.get('Risk_ID') == risk_id), None)

        if not risk:
            console.print(f"[red]Error: Risk '{risk_id}' not found[/red]")
            raise typer.Exit(code=1)

        if json_output:
            import json
            print(json.dumps(risk, indent=2))
        else:
            console.print(f"\n[bold cyan]Risk Details: {risk_id}[/bold cyan]\n")

            for key, value in risk.items():
                console.print(f"[cyan]{key}:[/cyan] {value}")

            console.print()

    except Exception as e:
        console.print(f"[red]Error displaying risk info: {str(e)}[/red]")
        raise typer.Exit(code=1)


if __name__ == "__main__":
    app()
