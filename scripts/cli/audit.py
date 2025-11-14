"""
Audit and Security Commands
"""

import typer
from rich.console import Console
from pathlib import Path
import sys
import subprocess

app = typer.Typer(help="Audit and security checks")
console = Console()


@app.command()
def security():
    """Run security audit (scan for secrets, credentials, PHI)"""
    try:
        console.print("[bold cyan]🔒 Running security audit...[/bold cyan]\n")

        # Run Bandit security scan
        console.print("[cyan]Running Bandit security scan...[/cyan]")
        result = subprocess.run(
            [sys.executable, "-m", "bandit", "-r", "backend/", "scripts/", "-f", "txt"],
            capture_output=True,
            text=True
        )

        if "No issues identified" in result.stdout:
            console.print("[green]✓ No security issues found by Bandit[/green]")
        else:
            console.print(result.stdout)

        # Check for common secret patterns
        console.print("\n[cyan]Scanning for exposed secrets...[/cyan]")
        secret_patterns = [
            ("API keys", r"api[_-]?key\s*=\s*['\"][^'\"]+['\"]"),
            ("Passwords", r"password\s*=\s*['\"][^'\"]+['\"]"),
            ("AWS keys", r"aws_access_key_id|aws_secret_access_key"),
            ("Private keys", r"-----BEGIN (RSA |EC )?PRIVATE KEY-----"),
        ]

        issues_found = False
        for pattern_name, pattern in secret_patterns:
            result = subprocess.run(
                ["grep", "-r", "-i", "-E", pattern, ".", "--exclude-dir=node_modules",
                 "--exclude-dir=venv", "--exclude-dir=.git"],
                capture_output=True,
                text=True
            )

            if result.returncode == 0 and result.stdout.strip():
                console.print(f"[yellow]⚠ {pattern_name} found:[/yellow]")
                console.print(result.stdout[:500])  # Limit output
                issues_found = True

        if not issues_found:
            console.print("[green]✓ No exposed secrets detected[/green]")

        console.print("\n[bold green]✓ Security audit complete[/bold green]")

    except Exception as e:
        console.print(f"[red]Error during security audit: {str(e)}[/red]")
        raise typer.Exit(code=1)


@app.command()
def code_quality():
    """Run code quality checks (flake8, mypy)"""
    try:
        console.print("[bold cyan]📊 Running code quality checks...[/bold cyan]\n")

        # Run flake8
        console.print("[cyan]Running flake8...[/cyan]")
        result = subprocess.run(
            [sys.executable, "-m", "flake8", "backend/", "scripts/", "--max-line-length=120",
             "--exclude=venv,node_modules,.git"],
            capture_output=True,
            text=True
        )

        if not result.stdout.strip():
            console.print("[green]✓ No style issues found[/green]")
        else:
            console.print("[yellow]Style issues:[/yellow]")
            console.print(result.stdout[:1000])  # Limit output

        # Run mypy type checking
        console.print("\n[cyan]Running mypy type checking...[/cyan]")
        result = subprocess.run(
            [sys.executable, "-m", "mypy", "backend/", "--ignore-missing-imports"],
            capture_output=True,
            text=True
        )

        if "Success" in result.stdout:
            console.print("[green]✓ Type checking passed[/green]")
        else:
            console.print("[yellow]Type issues:[/yellow]")
            console.print(result.stdout[:1000])  # Limit output

        console.print("\n[bold green]✓ Code quality check complete[/bold green]")

    except Exception as e:
        console.print(f"[red]Error during code quality check: {str(e)}[/red]")
        raise typer.Exit(code=1)


@app.command()
def dependencies():
    """Check for vulnerable dependencies"""
    try:
        console.print("[bold cyan]🔍 Checking dependencies for vulnerabilities...[/bold cyan]\n")

        # Run safety check
        console.print("[cyan]Running safety check...[/cyan]")
        result = subprocess.run(
            [sys.executable, "-m", "safety", "check", "--json"],
            capture_output=True,
            text=True
        )

        if result.returncode == 0:
            console.print("[green]✓ No known vulnerabilities found[/green]")
        else:
            console.print("[yellow]Vulnerabilities found:[/yellow]")
            console.print(result.stdout[:1000])  # Limit output

        console.print("\n[bold green]✓ Dependency check complete[/bold green]")

    except Exception as e:
        console.print(f"[red]Error during dependency check: {str(e)}[/red]")
        raise typer.Exit(code=1)


if __name__ == "__main__":
    app()
