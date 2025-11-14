"""
Validation Commands
"""

import typer
from rich.console import Console
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))
from core.schema_validator import SchemaValidator
from core.csv_utils import CSVManager

app = typer.Typer(help="Validation commands")
console = Console()


@app.command()
def all():
    """Validate all CSV files against schemas"""
    try:
        console.print("[bold cyan]🔍 Validating all CSV files...[/bold cyan]\n")

        validator = SchemaValidator()

        # Define CSV files to validate
        csv_files = {
            "SESSIONS": ".orchestration/SESSIONS.csv",
            "PROJECT_PLAN": ".orchestration/PROJECT_PLAN.csv",
            "TASK_LOG": ".orchestration/TASK_LOG.csv",
            "ISSUES_LOG": ".orchestration/ISSUES_LOG.csv",
            "CHANGES_LOG": ".orchestration/CHANGES_LOG.csv",
            "KNOWLEDGE_BASE": ".orchestration/KNOWLEDGE_BASE.csv",
            "AUTOMATION_LOG": ".orchestration/AUTOMATION_LOG.csv"
        }

        results = {}
        total_errors = 0

        for schema_name, csv_file in csv_files.items():
            if not Path(csv_file).exists():
                console.print(f"[yellow]⚠ Skipping {csv_file} (file not found)[/yellow]")
                continue

            is_valid, errors = validator.validate_csv(csv_file, schema_name)
            results[csv_file] = (is_valid, errors)
            total_errors += len(errors)

        # Print report
        validator.print_validation_report(results)

        # Validate foreign keys
        console.print("\n[bold]Validating foreign key relationships...[/bold]")
        fk_valid, fk_errors = validator.validate_foreign_keys(csv_files)

        if fk_errors:
            console.print(f"[red]Foreign key errors: {len(fk_errors)}[/red]")
            for error in fk_errors:
                console.print(f"  • {error}")
            total_errors += len(fk_errors)
        else:
            console.print("[green]✓ All foreign key relationships valid[/green]")

        if total_errors == 0:
            console.print("\n[bold green]✓ All validations passed![/bold green]")
        else:
            console.print(f"\n[bold red]✗ Validation failed with {total_errors} total errors[/bold red]")
            raise typer.Exit(code=1)

    except Exception as e:
        console.print(f"[red]Error during validation: {str(e)}[/red]")
        raise typer.Exit(code=1)


@app.command()
def csv(
    file_path: str = typer.Argument(..., help="Path to CSV file"),
    schema_name: str = typer.Argument(..., help="Schema name to validate against")
):
    """Validate a specific CSV file"""
    try:
        console.print(f"[cyan]Validating {file_path} against {schema_name} schema...[/cyan]\n")

        validator = SchemaValidator()
        is_valid, errors = validator.validate_csv(file_path, schema_name)

        if is_valid:
            console.print(f"[green]✓ {file_path} is valid[/green]")
        else:
            console.print(f"[red]✗ {file_path} has {len(errors)} errors:[/red]")
            for error in errors:
                console.print(f"  • {error}")
            raise typer.Exit(code=1)

    except Exception as e:
        console.print(f"[red]Error: {str(e)}[/red]")
        raise typer.Exit(code=1)


@app.command()
def guardrails():
    """Validate agent governance rules"""
    try:
        console.print("[cyan]Validating guardrails and governance rules...[/cyan]\n")

        # Check if guardrail validation script exists
        guardrail_script = Path("scripts/validation/validate_guardrails.py")

        if not guardrail_script.exists():
            console.print("[yellow]Guardrail validation script not found[/yellow]")
            return

        import subprocess
        result = subprocess.run(
            [sys.executable, str(guardrail_script)],
            capture_output=True,
            text=True
        )

        console.print(result.stdout)

        if result.returncode != 0:
            console.print(result.stderr)
            raise typer.Exit(code=1)

        console.print("[green]✓ Guardrail validation passed[/green]")

    except Exception as e:
        console.print(f"[red]Error: {str(e)}[/red]")
        raise typer.Exit(code=1)


if __name__ == "__main__":
    app()
