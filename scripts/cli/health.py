"""
System Health Check Commands
"""

import typer
from rich.console import Console
from rich.table import Table
from pathlib import Path
import sys
import os

sys.path.insert(0, str(Path(__file__).parent.parent))
from core.csv_utils import CSVManager

app = typer.Typer(help="System health checks")
console = Console()


@app.command()
def check():
    """Check overall system health"""
    try:
        console.print("[bold cyan]Running system health check...[/bold cyan]\n")

        issues = []

        # Check directory structure
        console.print("[cyan]Checking directory structure...[/cyan]")
        required_dirs = [
            ".orchestration",
            "operations/orchestration",
            "scripts/core",
            "scripts/cli",
            "backend",
            "frontend"
        ]

        for dir_path in required_dirs:
            if not Path(dir_path).exists():
                issues.append(f"Missing directory: {dir_path}")
            else:
                console.print(f"[green]✓[/green] {dir_path}")

        # Check CSV files
        console.print("\n[cyan]Checking CSV files...[/cyan]")
        csv_manager = CSVManager()
        csv_files = [
            "SESSIONS.csv",
            "PROJECT_PLAN.csv",
            "TASK_LOG.csv",
            "ISSUES_LOG.csv",
            "CHANGES_LOG.csv",
            "KNOWLEDGE_BASE.csv",
            "AUTOMATION_LOG.csv"
        ]

        for csv_file in csv_files:
            if csv_manager.validate_file_exists(csv_file):
                row_count = csv_manager.get_row_count(csv_file)
                console.print(f"[green]✓[/green] {csv_file} ({row_count} rows)")
            else:
                issues.append(f"Missing CSV file: {csv_file}")

        # Check schema file
        console.print("\n[cyan]Checking schema definitions...[/cyan]")
        schema_path = Path("operations/orchestration/SCHEMA_DEFINITIONS.yaml")
        if schema_path.exists():
            console.print(f"[green]✓[/green] Schema definitions found")
        else:
            issues.append("Missing SCHEMA_DEFINITIONS.yaml")

        # Check repository size
        console.print("\n[cyan]Checking repository size...[/cyan]")
        total_size = sum(f.stat().st_size for f in Path(".").rglob("*") if f.is_file())
        size_mb = total_size / (1024 * 1024)
        console.print(f"Total size: {size_mb:.2f} MB")

        if size_mb > 1000:
            issues.append(f"Repository size ({size_mb:.2f} MB) exceeds 1GB")

        # Summary
        console.print(f"\n[bold]Health Check Summary:[/bold]")
        if issues:
            console.print(f"[red]Found {len(issues)} issues:[/red]")
            for issue in issues:
                console.print(f"  • {issue}")
            raise typer.Exit(code=1)
        else:
            console.print("[green]✓ All health checks passed![/green]")

    except typer.Exit:
        raise
    except Exception as e:
        console.print(f"[red]Error during health check: {str(e)}[/red]")
        raise typer.Exit(code=1)


@app.command()
def stats():
    """Display repository statistics"""
    try:
        console.print("[bold cyan]Repository Statistics[/bold cyan]\n")

        csv_manager = CSVManager()

        table = Table(title="CSV File Statistics")
        table.add_column("File", style="cyan")
        table.add_column("Rows", style="green", justify="right")
        table.add_column("Size (KB)", style="yellow", justify="right")

        csv_files = [
            "SESSIONS.csv",
            "PROJECT_PLAN.csv",
            "TASK_LOG.csv",
            "ISSUES_LOG.csv",
            "CHANGES_LOG.csv",
            "KNOWLEDGE_BASE.csv",
            "AUTOMATION_LOG.csv"
        ]

        for csv_file in csv_files:
            filepath = csv_manager.base_path / csv_file
            if filepath.exists():
                row_count = csv_manager.get_row_count(csv_file)
                file_size = filepath.stat().st_size / 1024
                table.add_row(csv_file, str(row_count), f"{file_size:.2f}")

        console.print(table)

        # Count files by type
        console.print("\n[bold]File Type Counts:[/bold]")
        file_types = {}
        for file_path in Path(".").rglob("*"):
            if file_path.is_file():
                ext = file_path.suffix or "no extension"
                file_types[ext] = file_types.get(ext, 0) + 1

        for ext, count in sorted(file_types.items(), key=lambda x: x[1], reverse=True)[:10]:
            console.print(f"  {ext}: {count} files")

    except Exception as e:
        console.print(f"[red]Error: {str(e)}[/red]")
        raise typer.Exit(code=1)


if __name__ == "__main__":
    app()
