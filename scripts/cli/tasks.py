"""
Task Management Commands
"""

import typer
from rich.console import Console
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from core.logger import OrchestrationLogger
from core.csv_utils import CSVManager

app = typer.Typer(help="Task management commands")
console = Console()


@app.command()
def log(
    task_id: str = typer.Option(..., "--task-id", help="Task ID"),
    plan_id: str = typer.Option(..., "--plan-id", help="Reference to PROJECT_PLAN task"),
    description: str = typer.Option(..., "--description", "-d", help="Task description"),
    status: str = typer.Option("Pending", "--status", "-s", help="Task status"),
    agent: str = typer.Option("System", "--agent", "-a", help="Agent responsible"),
    session_id: str = typer.Option(None, "--session-id", help="Session ID (auto-generated if not provided)")
):
    """Log a task to TASK_LOG.csv"""
    try:
        logger = OrchestrationLogger(session_id=session_id)
        logger.log_task(task_id, plan_id, description, status, agent)
        console.print(f"[green]✓ Task logged: {task_id}[/green]")
    except Exception as e:
        console.print(f"[red]Error logging task: {str(e)}[/red]")
        raise typer.Exit(code=1)


@app.command()
def list(
    limit: int = typer.Option(20, "--limit", "-l", help="Number of tasks to show"),
    status_filter: str = typer.Option(None, "--status", help="Filter by status")
):
    """List tasks from PROJECT_PLAN.csv"""
    try:
        csv_manager = CSVManager()
        tasks = csv_manager.read_csv("PROJECT_PLAN.csv")

        if not tasks:
            console.print("[yellow]No tasks found[/yellow]")
            return

        if status_filter:
            tasks = [t for t in tasks if t.get('Status') == status_filter]

        tasks = tasks[-limit:]

        from rich.table import Table
        table = Table(title=f"Tasks (showing {len(tasks)})")
        table.add_column("Task ID", style="cyan")
        table.add_column("Task Name", style="white")
        table.add_column("Status", style="bold")
        table.add_column("Priority", style="magenta")
        table.add_column("Assigned To", style="blue")

        for task in tasks:
            table.add_row(
                task.get('Task_ID', ''),
                task.get('Task_Name', ''),
                task.get('Status', ''),
                task.get('Priority', ''),
                task.get('Assigned_To', '')
            )

        console.print(table)

    except Exception as e:
        console.print(f"[red]Error listing tasks: {str(e)}[/red]")
        raise typer.Exit(code=1)


if __name__ == "__main__":
    app()
