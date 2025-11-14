#!/usr/bin/env python3
"""
CredentialMate CLI (credctl)
Unified command-line interface for orchestration, session management, and automation

Usage:
    credctl <command> [options]

Commands:
    session     - Session management (start, end, list)
    task        - Task logging and management
    issue       - Issue tracking
    knowledge   - Knowledge base operations
    validate    - Validation commands
    audit       - Audit and security checks
    health      - System health checks
    report      - Report generation
    runphases   - Run orchestration phases

Examples:
    credctl session start --type Development --agent "Claude Code" --summary "Implementing CLI"
    credctl task log --task-id CLI-001 --description "Create credctl framework"
    credctl validate all
    credctl runphases --from-phase 0 --to-phase 6
"""

import sys
from pathlib import Path

# Add scripts directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))

import typer
from rich.console import Console
from rich.table import Table
from typing import Optional

app = typer.Typer(
    name="credctl",
    help="CredentialMate Orchestration CLI",
    add_completion=True,
    rich_markup_mode="rich"
)

console = Console()

# Version info
__version__ = "1.0.0"
__author__ = "CredentialMate Team"


@app.command()
def version():
    """Display CLI version information"""
    console.print(f"[bold cyan]credctl[/bold cyan] version {__version__}")
    console.print(f"Author: {__author__}")
    console.print("\nCredentialMate Orchestration CLI")
    console.print("A unified interface for session management, task tracking, and automation")


@app.command()
def auto():
    """Run full bootstrap + Phase 1 automation"""
    import subprocess

    console.print("[bold cyan]🚀 Running full bootstrap + Phase 1 automation...[/bold cyan]\n")

    try:
        # Run bootstrap validator
        result = subprocess.run(
            [sys.executable, "scripts/bootstrap/validate_structure.py"],
            capture_output=True,
            text=True
        )

        if result.returncode == 0:
            console.print("[green]✓ Bootstrap validation complete[/green]")
            console.print(result.stdout)
        else:
            console.print("[red]✗ Bootstrap validation failed[/red]")
            console.print(result.stderr)
            raise typer.Exit(code=1)

    except FileNotFoundError:
        console.print("[yellow]Warning: Bootstrap script not found, skipping...[/yellow]")
    except Exception as e:
        console.print(f"[red]Error during automation: {str(e)}[/red]")
        raise typer.Exit(code=1)


@app.command()
def runphases(
    from_phase: int = typer.Option(0, "--from-phase", "-f", help="Starting phase (0-6)"),
    to_phase: int = typer.Option(6, "--to-phase", "-t", help="Ending phase (0-6)"),
    dry_run: bool = typer.Option(False, "--dry-run", "-d", help="Show what would be executed without running")
):
    """Run multiple orchestration phases sequentially (0-6)"""
    import subprocess

    if from_phase < 0 or from_phase > 6:
        console.print("[red]Error: from-phase must be between 0 and 6[/red]")
        raise typer.Exit(code=1)

    if to_phase < 0 or to_phase > 6:
        console.print("[red]Error: to-phase must be between 0 and 6[/red]")
        raise typer.Exit(code=1)

    if from_phase > to_phase:
        console.print("[red]Error: from-phase must be less than or equal to to-phase[/red]")
        raise typer.Exit(code=1)

    if dry_run:
        console.print(f"[yellow]DRY RUN: Would execute phases {from_phase} through {to_phase}[/yellow]")
        return

    console.print(f"[bold cyan]🚀 Running phases {from_phase} → {to_phase}...[/bold cyan]\n")

    try:
        result = subprocess.run(
            [
                sys.executable,
                "scripts/orchestration/PHASE_RUNNER.py",
                "--from-phase", str(from_phase),
                "--to-phase", str(to_phase)
            ],
            capture_output=False,  # Show output in real-time
            text=True
        )

        if result.returncode == 0:
            console.print("\n[green]✓ Phase execution complete[/green]")
        else:
            console.print("\n[red]✗ Phase execution failed[/red]")
            raise typer.Exit(code=1)

    except FileNotFoundError:
        console.print("[red]Error: PHASE_RUNNER.py not found at scripts/orchestration/PHASE_RUNNER.py[/red]")
        raise typer.Exit(code=1)
    except Exception as e:
        console.print(f"[red]Error running phases: {str(e)}[/red]")
        raise typer.Exit(code=1)


# Import and register subcommand modules
try:
    from cli import (
        sessions, tasks, issues, knowledge, validate, audit, health, reports, executive,
        trackers, compliance, risk, metrics, docs
    )

    # Register subcommands
    app.add_typer(sessions.app, name="session", help="Session management")
    app.add_typer(tasks.app, name="task", help="Task management")
    app.add_typer(issues.app, name="issue", help="Issue tracking")
    app.add_typer(knowledge.app, name="knowledge", help="Knowledge base operations")
    app.add_typer(validate.app, name="validate", help="Validation commands")
    app.add_typer(audit.app, name="audit", help="Audit and security checks")
    app.add_typer(health.app, name="health", help="System health checks")
    app.add_typer(reports.app, name="report", help="Report generation")
    app.add_typer(executive.app, name="executive", help="Executive reporting and metrics")

    # Enhanced governance commands
    app.add_typer(trackers.app, name="tracker", help="Tracker management with QA validation")
    app.add_typer(compliance.app, name="compliance", help="Compliance requirement management")
    app.add_typer(risk.app, name="risk", help="Risk register and tracking")
    app.add_typer(metrics.app, name="metrics", help="Metrics generation and observability")
    app.add_typer(docs.app, name="docs", help="Documentation sync and export")

except ImportError as e:
    # CLI submodules not yet implemented
    console.print(f"[yellow]Warning: Some CLI modules not found: {str(e)}[/yellow]")
    console.print("[yellow]Available commands: version, auto, runphases[/yellow]")


def main():
    """Main entry point"""
    try:
        app()
    except KeyboardInterrupt:
        console.print("\n[yellow]Operation cancelled by user[/yellow]")
        sys.exit(130)
    except Exception as e:
        console.print(f"\n[red]Unexpected error: {str(e)}[/red]")
        sys.exit(1)


if __name__ == "__main__":
    main()
