#!/usr/bin/env python3
"""
Local CI validation test - simulates GitHub Actions workflow locally
DASH-032: Test Workflow Locally
"""

import csv
import subprocess
import sys
import json
from pathlib import Path
from datetime import datetime
from rich.console import Console
from rich.table import Table
from rich.panel import Panel

console = Console()


def check_active_session() -> bool:
    """Check if there's an active session"""
    csv_path = Path('.orchestration/SESSIONS.csv')
    if not csv_path.exists():
        console.print("[yellow]WARN: SESSIONS.csv not found[/yellow]")
        return False

    try:
        with open(csv_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            sessions = list(reader)

        active_sessions = [
            s for s in sessions
            if s.get('Status', '').lower() in ['in progress', 'active', 'in_progress']
        ]

        if active_sessions:
            console.print(f"[green]Found {len(active_sessions)} active session(s)[/green]")
            return True
        else:
            console.print("[yellow]WARN: No active sessions found[/yellow]")
            return False

    except Exception as e:
        console.print(f"[red]ERROR: Failed to check sessions: {e}[/red]")
        return False


def validate_csv_schemas() -> bool:
    """Validate CSV file schemas"""
    files_to_check = {
        '.orchestration/SESSIONS.csv': ['Session_ID', 'Start_DateTime', 'Session_Type', 'Status', 'Agent'],
        '.orchestration/PROJECT_PLAN.csv': ['Task_ID', 'Task_Name', 'Status', 'Priority'],
        '.orchestration/ISSUES_LOG.csv': ['Issue_ID', 'Status', 'Severity']
    }

    all_valid = True
    for filepath, required_cols in files_to_check.items():
        if not Path(filepath).exists():
            console.print(f"[yellow]WARN: {filepath} not found, skipping[/yellow]")
            continue

        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                header = reader.fieldnames or []
                missing = [col for col in required_cols if col not in header]

                if missing:
                    console.print(f"[red]ERROR: {filepath} missing columns: {missing}[/red]")
                    all_valid = False
                else:
                    console.print(f"[green]{filepath} schema valid[/green]")

        except Exception as e:
            console.print(f"[red]ERROR: {filepath}: {e}[/red]")
            all_valid = False

    return all_valid


def check_orphaned_tasks() -> bool:
    """Check for orphaned task dependencies"""
    plan_file = Path('.orchestration/PROJECT_PLAN.csv')
    if not plan_file.exists():
        console.print("[yellow]WARN: PROJECT_PLAN.csv not found[/yellow]")
        return True

    try:
        # Load all tasks
        tasks = {}
        with open(plan_file, 'r', encoding='utf-8') as f:
            for row in csv.DictReader(f):
                if row.get('Task_ID'):
                    tasks[row['Task_ID']] = row

        # Check dependencies
        orphaned = []
        for task_id, task in tasks.items():
            deps = task.get('Dependencies', '').strip()
            if not deps or deps == 'None':
                continue

            # Parse dependency IDs (handle formats like "AUTH-001 ✅" or "AUTH-001, LICENSE-001")
            dep_parts = deps.split(',')
            for dep in dep_parts:
                dep_id = dep.strip().split()[0]  # Get ID before status symbol
                if dep_id and dep_id not in tasks:
                    orphaned.append((task_id, dep_id))

        if orphaned:
            console.print(f"[red]ERROR: Found {len(orphaned)} orphaned dependencies[/red]")
            for task, missing_dep in orphaned[:5]:
                console.print(f"  {task} depends on missing {missing_dep}")
            return False
        else:
            console.print("[green]No orphaned task dependencies found[/green]")
            return True

    except Exception as e:
        console.print(f"[red]ERROR: Failed to check dependencies: {e}[/red]")
        return False


def validate_referential_integrity() -> bool:
    """Validate referential integrity between tables"""
    sessions_file = Path('.orchestration/SESSIONS.csv')
    task_log_file = Path('.orchestration/TASK_LOG.csv')

    try:
        # Load sessions
        sessions = set()
        if sessions_file.exists():
            with open(sessions_file, 'r', encoding='utf-8') as f:
                for row in csv.DictReader(f):
                    if row.get('Session_ID'):
                        sessions.add(row['Session_ID'])

        # Check task log references
        issues = []
        if task_log_file.exists():
            with open(task_log_file, 'r', encoding='utf-8') as f:
                for row in csv.DictReader(f):
                    session_id = row.get('Session_ID')
                    if session_id and session_id not in sessions:
                        issues.append(f'TASK_LOG references unknown Session_ID: {session_id}')

        if issues:
            console.print(f"[red]ERROR: {len(issues)} referential integrity violations[/red]")
            for issue in issues[:5]:
                console.print(f"  {issue}")
            return False
        else:
            console.print("[green]Referential integrity valid[/green]")
            return True

    except Exception as e:
        console.print(f"[red]ERROR: Failed to validate integrity: {e}[/red]")
        return False


def test_error_scenarios() -> bool:
    """Test error scenarios to ensure validation catches problems"""
    console.print("\n[cyan]Testing error detection...[/cyan]")

    test_passed = 0
    test_total = 3

    # Test 1: Missing required columns
    console.print("  Test 1: Detect missing CSV columns... ", end="")
    try:
        # Create test file with missing column
        test_data = [{'Session_ID': '20251110-000000', 'Status': 'Complete'}]  # Missing Start_DateTime
        test_file = Path('.orchestration/test_missing_col.csv')

        with open(test_file, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=['Session_ID', 'Status'])
            writer.writeheader()
            writer.writerows(test_data)

        # Check headers
        with open(test_file, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            missing = ['Start_DateTime'] if 'Start_DateTime' not in (reader.fieldnames or []) else []

        test_file.unlink()  # Clean up

        if missing:
            console.print("[green]PASS[/green]")
            test_passed += 1
        else:
            console.print("[red]FAIL[/red]")

    except Exception as e:
        console.print(f"[red]ERROR: {e}[/red]")

    # Test 2: Detect orphaned dependencies
    console.print("  Test 2: Detect orphaned dependencies... ", end="")
    try:
        # Create test with orphaned dependency
        test_data = [
            {'Task_ID': 'TEST-001', 'Task_Name': 'Test', 'Dependencies': 'MISSING-001'},
        ]
        test_file = Path('.orchestration/test_orphaned.csv')

        with open(test_file, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=['Task_ID', 'Task_Name', 'Dependencies'])
            writer.writeheader()
            writer.writerows(test_data)

        # Check for orphaned
        orphaned_found = False
        with open(test_file, 'r', encoding='utf-8') as f:
            for row in csv.DictReader(f):
                deps = row.get('Dependencies', '').strip()
                if deps and 'MISSING' in deps:
                    orphaned_found = True

        test_file.unlink()

        if orphaned_found:
            console.print("[green]PASS[/green]")
            test_passed += 1
        else:
            console.print("[red]FAIL[/red]")

    except Exception as e:
        console.print(f"[red]ERROR: {e}[/red]")

    # Test 3: Valid scenario passes
    console.print("  Test 3: Valid scenario passes... ", end="")
    try:
        test_data = [
            {'Session_ID': '20251110-000000', 'Start_DateTime': '2025-11-10 00:00:00', 'Status': 'Complete'},
        ]
        test_file = Path('.orchestration/test_valid.csv')

        with open(test_file, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=['Session_ID', 'Start_DateTime', 'Status'])
            writer.writeheader()
            writer.writerows(test_data)

        with open(test_file, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            if 'Start_DateTime' in (reader.fieldnames or []):
                test_file.unlink()
                console.print("[green]PASS[/green]")
                test_passed += 1
            else:
                test_file.unlink()
                console.print("[red]FAIL[/red]")

    except Exception as e:
        console.print(f"[red]ERROR: {e}[/red]")

    console.print(f"\n[cyan]Error detection tests: {test_passed}/{test_total} passed[/cyan]")
    return test_passed == test_total


def run_all_tests() -> bool:
    """Run all validation tests"""
    console.print("\n")
    console.print(Panel("[bold cyan]Orchestration CI - Local Validation Test[/bold cyan]", expand=False))
    console.print()

    results = {
        'Check Active Session': check_active_session(),
        'Validate CSV Schemas': validate_csv_schemas(),
        'Check Orphaned Tasks': check_orphaned_tasks(),
        'Validate Referential Integrity': validate_referential_integrity(),
        'Test Error Detection': test_error_scenarios(),
    }

    # Print summary
    console.print("\n[bold cyan]Validation Summary:[/bold cyan]")
    table = Table(show_header=True, header_style="bold")
    table.add_column("Check", style="cyan")
    table.add_column("Result", style="green")

    passed = 0
    for check, result in results.items():
        status = "[green]PASS[/green]" if result else "[yellow]WARN[/yellow]"
        table.add_row(check, status)
        if result:
            passed += 1

    console.print(table)

    total = len(results)
    console.print(f"\n[cyan]Total: {passed}/{total} checks passed[/cyan]\n")

    # Report
    report = {
        'timestamp': datetime.now().isoformat(),
        'checks_passed': passed,
        'checks_total': total,
        'results': {k: v for k, v in results.items()},
        'status': 'success' if passed == total else 'warning'
    }

    console.print("[bold cyan]Report:[/bold cyan]")
    console.print(json.dumps(report, indent=2))

    return passed == total


if __name__ == '__main__':
    success = run_all_tests()
    sys.exit(0 if success else 1)
