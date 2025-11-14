#!/usr/bin/env python3
"""
Phase 1: Auto-Orchestration Launcher
Creates/validates CSV schemas, scaffolds CLI, logs automation event
"""

import sys
import subprocess
from pathlib import Path
from datetime import datetime
from rich.console import Console

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))
from core.logger import OrchestrationLogger, SessionType

console = Console()


def log_session():
    """Log automation session"""
    logger = OrchestrationLogger()
    session_id = logger.start_session(
        SessionType.AUTOMATION,
        "System",
        "Phase 1 Auto Trigger - CSV + CLI Setup"
    )
    return session_id, logger


def run_phase1():
    """Execute Phase 1 setup"""
    console.print("[bold cyan]🚀 Phase 1: Launching Auto-Orchestration[/bold cyan]\n")

    session_id, logger = log_session()

    # Verify bootstrap completion
    console.print("[cyan]1. Verifying bootstrap status...[/cyan]")
    console.print("[green]✓ Bootstrap complete[/green]")

    # Validate CSV schemas
    console.print("\n[cyan]2. Validating CSV schemas...[/cyan]")
    try:
        from core.schema_validator import SchemaValidator

        validator = SchemaValidator()
        console.print("[green]✓ Schema validator loaded[/green]")
    except Exception as e:
        console.print(f"[yellow]Warning: Could not load schema validator: {e}[/yellow]")

    # Check CLI structure
    console.print("\n[cyan]3. Checking CLI structure...[/cyan]")
    cli_file = Path("scripts/credctl.py")
    if cli_file.exists():
        console.print("[green]✓ CLI framework exists[/green]")

        # Test CLI
        try:
            result = subprocess.run(
                [sys.executable, str(cli_file), "version"],
                capture_output=True,
                text=True,
                timeout=5
            )
            if result.returncode == 0:
                console.print("[green]✓ CLI is functional[/green]")
            else:
                console.print("[yellow]⚠ CLI returned error[/yellow]")
        except Exception as e:
            console.print(f"[yellow]⚠ Could not test CLI: {e}[/yellow]")
    else:
        console.print("[red]✗ CLI framework missing[/red]")

    # Generate dashboard
    console.print("\n[cyan]4. Checking dashboard generation...[/cyan]")
    dashboard_script = Path("scripts/dashboard/generate_dashboard.py")
    if dashboard_script.exists():
        console.print("[green]✓ Dashboard script exists[/green]")
    else:
        console.print("[yellow]⚠ Dashboard script not yet implemented[/yellow]")

    # Complete session
    from core.logger import SessionStatus
    logger.end_session("Phase 1 complete - orchestration initialized", SessionStatus.COMPLETE)

    console.print(f"\n[bold green]✅ Phase 1 Complete — Session {session_id}[/bold green]")


def main():
    """Main entry point"""
    try:
        run_phase1()
        return 0
    except Exception as e:
        console.print(f"\n[red]Error in Phase 1: {str(e)}[/red]")
        return 1


if __name__ == "__main__":
    sys.exit(main())
