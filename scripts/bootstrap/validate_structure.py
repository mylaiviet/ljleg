#!/usr/bin/env python3
"""
Phase 0: Bootstrap Structure Validator
Validates repository structure and required files before proceeding
"""

import sys
import subprocess
from pathlib import Path
from rich.console import Console

console = Console()


def validate_structure():
    """Validate repository structure"""
    console.print("[bold cyan]🔍 Phase 0: Validating Repository Structure[/bold cyan]\n")

    errors = []

    # Check required directories
    required_dirs = [
        ".orchestration",
        "operations/orchestration",
        "scripts/core",
        "scripts/cli",
        "scripts/bootstrap",
        "scripts/orchestration",
        "backend",
        "frontend",
        "governance"
    ]

    console.print("[cyan]Checking directories...[/cyan]")
    for dir_path in required_dirs:
        if not Path(dir_path).exists():
            errors.append(f"Missing directory: {dir_path}")
            console.print(f"[red]✗[/red] {dir_path}")
        else:
            console.print(f"[green]✓[/green] {dir_path}")

    # Check required CSV files
    console.print("\n[cyan]Checking CSV files...[/cyan]")
    required_csvs = [
        ".orchestration/SESSIONS.csv",
        ".orchestration/PROJECT_PLAN.csv",
        ".orchestration/TASK_LOG.csv",
        ".orchestration/ISSUES_LOG.csv",
        ".orchestration/CHANGES_LOG.csv",
        ".orchestration/KNOWLEDGE_BASE.csv",
        ".orchestration/AUTOMATION_LOG.csv"
    ]

    for csv_file in required_csvs:
        if not Path(csv_file).exists():
            errors.append(f"Missing CSV file: {csv_file}")
            console.print(f"[red]✗[/red] {csv_file}")
        else:
            console.print(f"[green]✓[/green] {csv_file}")

    # Check schema definitions
    console.print("\n[cyan]Checking schema definitions...[/cyan]")
    schema_file = Path("operations/orchestration/SCHEMA_DEFINITIONS.yaml")
    if not schema_file.exists():
        errors.append("Missing SCHEMA_DEFINITIONS.yaml")
        console.print("[red]✗[/red] SCHEMA_DEFINITIONS.yaml")
    else:
        console.print("[green]✓[/green] SCHEMA_DEFINITIONS.yaml")

    # Check core modules
    console.print("\n[cyan]Checking core modules...[/cyan]")
    core_modules = [
        "scripts/core/csv_utils.py",
        "scripts/core/logger.py",
        "scripts/core/schema_validator.py",
        "scripts/core/validation.py"
    ]

    for module in core_modules:
        if not Path(module).exists():
            errors.append(f"Missing core module: {module}")
            console.print(f"[red]✗[/red] {module}")
        else:
            console.print(f"[green]✓[/green] {module}")

    # Summary
    console.print("\n[bold]Validation Summary:[/bold]")
    if errors:
        console.print(f"[red]✗ Found {len(errors)} errors:[/red]")
        for error in errors:
            console.print(f"  • {error}")
        return False
    else:
        console.print("[green]✓ All structure checks passed![/green]")
        return True


def main():
    """Main entry point"""
    try:
        if validate_structure():
            console.print("\n[bold green]⚙️ Bootstrap validation complete - triggering Phase 1...[/bold green]")

            # Auto-launch Phase 1 if validation passes
            phase1_script = Path("scripts/bootstrap/launch_phase1.py")
            if phase1_script.exists():
                subprocess.run([sys.executable, str(phase1_script)])
            else:
                console.print("[yellow]Warning: Phase 1 script not found, skipping auto-launch[/yellow]")

            return 0
        else:
            console.print("\n[red]✗ Bootstrap validation failed[/red]")
            return 1

    except Exception as e:
        console.print(f"\n[red]Error during validation: {str(e)}[/red]")
        return 1


if __name__ == "__main__":
    sys.exit(main())
