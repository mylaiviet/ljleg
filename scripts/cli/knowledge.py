"""
Knowledge Base Commands
"""

import typer
from rich.console import Console
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from core.logger import OrchestrationLogger
from core.csv_utils import CSVManager

app = typer.Typer(help="Knowledge base operations")
console = Console()


@app.command()
def add(
    kb_id: str = typer.Option(..., "--kb-id", help="Knowledge base entry ID"),
    category: str = typer.Option(..., "--category", help="Category (Pattern, Bug, Lesson Learned, etc.)"),
    problem: str = typer.Option(..., "--problem", "-p", help="Problem description"),
    solution: str = typer.Option(..., "--solution", "-s", help="Solution description"),
    tags: str = typer.Option("", "--tags", "-t", help="Comma-separated tags"),
    session_id: str = typer.Option(None, "--session-id", help="Session ID")
):
    """Add entry to KNOWLEDGE_BASE.csv"""
    try:
        logger = OrchestrationLogger(session_id=session_id)
        logger.log_knowledge(kb_id, category, problem, solution, tags)
        console.print(f"[green]✓ Knowledge entry added: {kb_id}[/green]")
    except Exception as e:
        console.print(f"[red]Error adding knowledge: {str(e)}[/red]")
        raise typer.Exit(code=1)


@app.command()
def search(
    query: str = typer.Argument(..., help="Search query"),
    category_filter: str = typer.Option(None, "--category", help="Filter by category"),
    limit: int = typer.Option(10, "--limit", "-l", help="Number of results")
):
    """Search knowledge base"""
    try:
        csv_manager = CSVManager()
        entries = csv_manager.read_csv("KNOWLEDGE_BASE.csv")

        if not entries:
            console.print("[yellow]No knowledge base entries found[/yellow]")
            return

        # Simple text search
        query_lower = query.lower()
        results = [
            e for e in entries
            if query_lower in e.get('Problem', '').lower() or
               query_lower in e.get('Solution', '').lower() or
               query_lower in e.get('Tags', '').lower()
        ]

        if category_filter:
            results = [r for r in results if r.get('Category') == category_filter]

        results = results[:limit]

        if not results:
            console.print(f"[yellow]No results found for '{query}'[/yellow]")
            return

        from rich.table import Table
        table = Table(title=f"Knowledge Base Results ({len(results)} found)")
        table.add_column("KB ID", style="cyan")
        table.add_column("Category", style="magenta")
        table.add_column("Problem", style="white")
        table.add_column("Tags", style="dim")

        for entry in results:
            table.add_row(
                entry.get('KB_ID', ''),
                entry.get('Category', ''),
                entry.get('Problem', '')[:60] + "..." if len(entry.get('Problem', '')) > 60 else entry.get('Problem', ''),
                entry.get('Tags', '')
            )

        console.print(table)

    except Exception as e:
        console.print(f"[red]Error searching knowledge base: {str(e)}[/red]")
        raise typer.Exit(code=1)


@app.command()
def list(
    limit: int = typer.Option(20, "--limit", "-l", help="Number of entries to show"),
    category_filter: str = typer.Option(None, "--category", help="Filter by category")
):
    """List knowledge base entries"""
    try:
        csv_manager = CSVManager()
        entries = csv_manager.read_csv("KNOWLEDGE_BASE.csv")

        if not entries:
            console.print("[yellow]No knowledge base entries found[/yellow]")
            return

        if category_filter:
            entries = [e for e in entries if e.get('Category') == category_filter]

        entries = entries[-limit:]

        from rich.table import Table
        table = Table(title=f"Knowledge Base (showing {len(entries)})")
        table.add_column("KB ID", style="cyan")
        table.add_column("Category", style="magenta")
        table.add_column("Problem", style="white")
        table.add_column("Solution", style="green")

        for entry in entries:
            table.add_row(
                entry.get('KB_ID', ''),
                entry.get('Category', ''),
                entry.get('Problem', '')[:40] + "..." if len(entry.get('Problem', '')) > 40 else entry.get('Problem', ''),
                entry.get('Solution', '')[:40] + "..." if len(entry.get('Solution', '')) > 40 else entry.get('Solution', '')
            )

        console.print(table)

    except Exception as e:
        console.print(f"[red]Error listing knowledge base: {str(e)}[/red]")
        raise typer.Exit(code=1)


if __name__ == "__main__":
    app()
