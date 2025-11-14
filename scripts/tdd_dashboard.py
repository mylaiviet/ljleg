#!/usr/bin/env python3
"""
CredentialMate TDD Dashboard

Generates an HTML snapshot summarising backend and frontend test runs to
support the Red → Green → Refactor cycle.

Features:
- Executes backend pytest suite with optional JSON + coverage parsing
- Executes frontend tests when the project and npm tooling are available
- Detects the likely TDD phase from aggregated pass/fail counts
- Tracks time spent in the current phase across invocations
- Produces a self-contained HTML report for quick sharing

The dashboard is intentionally resilient: when test commands, plugins, or
report files are unavailable it degrades gracefully and records the error
context in the output rather than aborting.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import textwrap
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Tuple

REPO_ROOT = Path(__file__).resolve().parent.parent
BACKEND_DIR = REPO_ROOT / "backend"
FRONTEND_DIR = REPO_ROOT / "frontend"
ARTIFACT_DIR = REPO_ROOT / ".tdd_reports"
STATE_FILE = ARTIFACT_DIR / "tdd_phase_state.json"
DEFAULT_OUTPUT = REPO_ROOT / "tdd_dashboard.html"


@dataclass
class SuiteResult:
    """Structured representation of an individual test suite execution."""

    name: str
    command: List[str]
    cwd: Optional[Path]
    status: str  # passed | failed | error | skipped
    passed: int = 0
    failed: int = 0
    skipped: int = 0
    total: int = 0
    duration_seconds: Optional[float] = None
    coverage: Optional[float] = None
    notes: Optional[str] = None

    @property
    def summary(self) -> Dict[str, Optional[str]]:
        return {
            "name": self.name,
            "status": self.status,
            "passed": self.passed,
            "failed": self.failed,
            "skipped": self.skipped,
            "total": self.total,
            "coverage": f"{self.coverage:.1f}%" if self.coverage is not None else "—",
            "duration_seconds": f"{self.duration_seconds:.2f}" if self.duration_seconds is not None else "—",
            "notes": self.notes or "",
        }


def run_command(command: List[str], cwd: Optional[Path] = None) -> Tuple[subprocess.CompletedProcess, Optional[str]]:
    """Execute a command and return the completed process and captured error message."""
    try:
        completed = subprocess.run(
            command,
            cwd=str(cwd) if cwd else None,
            capture_output=True,
            text=True,
            check=False,
        )
    except FileNotFoundError as exc:
        return (
            subprocess.CompletedProcess(command, returncode=127, stdout="", stderr=str(exc)),
            f"Command not found: {command[0]}",
        )

    stderr = completed.stderr.strip()
    return completed, stderr or None


def ensure_artifact_dir() -> None:
    ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)


def parse_pytest_json(report_path: Path) -> Dict[str, int]:
    """Extract summary fields from pytest-json-report output."""
    if not report_path.exists():
        return {}

    with report_path.open(encoding="utf-8") as handle:
        data = json.load(handle)

    summary = data.get("summary", {})
    result = {
        "passed": int(summary.get("passed", 0)),
        "failed": int(summary.get("failed", 0)),
        "skipped": int(summary.get("skipped", 0)),
        "total": int(summary.get("total", 0)),
    }
    return result


def parse_coverage_json(coverage_path: Path) -> Optional[float]:
    """Return overall coverage percentage from a coverage.py JSON report."""
    if not coverage_path.exists():
        return None

    with coverage_path.open(encoding="utf-8") as handle:
        data = json.load(handle)

    totals = data.get("totals", {})
    percent = totals.get("percent_covered")
    if percent is None:
        return None
    try:
        return float(percent)
    except (TypeError, ValueError):
        return None


def run_backend_tests() -> SuiteResult:
    """Execute backend pytest suite with best-effort JSON + coverage support."""
    if not BACKEND_DIR.exists():
        return SuiteResult(
            name="Backend Tests",
            command=[],
            cwd=None,
            status="skipped",
            notes="Backend directory not found; skipping backend tests.",
        )

    ensure_artifact_dir()
    json_report = ARTIFACT_DIR / "backend-pytest-report.json"
    coverage_report = ARTIFACT_DIR / "backend-coverage.json"

    base_command = [
        "pytest",
        "tests" if (BACKEND_DIR / "tests").exists() else ".",
        "--maxfail=1",
        "--disable-warnings",
    ]

    json_enabled_command = base_command + [
        f"--json-report-file={json_report}",
        "--json-report",
        "--cov=backend/app",
        f"--cov-report=json:{coverage_report}",
    ]

    completed, stderr_message = run_command(json_enabled_command, cwd=BACKEND_DIR)

    if completed.returncode != 0 and stderr_message and "--json-report" in stderr_message:
        # Retry without JSON options when plugin missing.
        json_report.unlink(missing_ok=True)
        coverage_report.unlink(missing_ok=True)
        fallback_command = base_command + ["--cov=backend/app", "--cov-report=term-missing"]
        completed, stderr_message = run_command(fallback_command, cwd=BACKEND_DIR)

    notes = []
    if stderr_message:
        notes.append(stderr_message)
    if completed.stdout:
        notes.append("\n".join(completed.stdout.strip().splitlines()[-5:]))

    summary = parse_pytest_json(json_report)
    if not summary:
        summary = {"passed": 1 if completed.returncode == 0 else 0, "failed": 1 if completed.returncode != 0 else 0, "skipped": 0, "total": 1}
    status = "passed" if completed.returncode == 0 else "failed"
    if completed.returncode == 127:
        status = "error"
    coverage = parse_coverage_json(coverage_report)

    return SuiteResult(
        name="Backend Tests",
        command=completed.args if isinstance(completed.args, list) else json_enabled_command,
        cwd=BACKEND_DIR,
        status=status,
        passed=summary.get("passed", 0),
        failed=summary.get("failed", 0),
        skipped=summary.get("skipped", 0),
        total=summary.get("total", 0),
        coverage=coverage,
        notes="\n".join(notes).strip() or None,
    )


def run_frontend_tests() -> SuiteResult:
    """Execute frontend tests using npm when available."""
    if not FRONTEND_DIR.exists():
        return SuiteResult(
            name="Frontend Tests",
            command=[],
            cwd=None,
            status="skipped",
            notes="Frontend directory not found; skipping frontend tests.",
        )

    if shutil.which("npm") is None:
        return SuiteResult(
            name="Frontend Tests",
            command=["npm", "test"],
            cwd=FRONTEND_DIR,
            status="error",
            notes="npm command not available. Install Node.js to enable frontend testing.",
        )

    ensure_artifact_dir()
    jest_report = ARTIFACT_DIR / "frontend-test-report.json"
    jest_report.unlink(missing_ok=True)

    command = ["npm", "test", "--", "--watch=false", "--json", f"--outputFile={jest_report}"]
    completed, stderr_message = run_command(command, cwd=FRONTEND_DIR)

    notes_lines: List[str] = []
    if stderr_message:
        notes_lines.append(stderr_message)
    stdout = completed.stdout.strip()
    if stdout:
        notes_lines.append("\n".join(stdout.splitlines()[-5:]))

    status = "passed" if completed.returncode == 0 else "failed"
    passed = failed = skipped = total = 0
    coverage = None

    if jest_report.exists():
        try:
            with jest_report.open(encoding="utf-8") as handle:
                data = json.load(handle)
            test_results = data.get("numPassedTests"), data.get("numFailedTests"), data.get("numPendingTests")
            passed = int(test_results[0] or 0)
            failed = int(test_results[1] or 0)
            skipped = int(test_results[2] or 0)
            total = passed + failed + skipped
            coverage_map = data.get("coverageMap")
            if coverage_map:
                totals = coverage_map.get("totals")
                if totals and "lines" in totals and "pct" in totals["lines"]:
                    coverage = float(totals["lines"]["pct"])
        except (ValueError, TypeError, json.JSONDecodeError) as exc:
            notes_lines.append(f"Failed to parse Jest JSON output: {exc}")

    if completed.returncode == 127:
        status = "error"

    if total == 0:
        if status == "passed":
            passed = 1
            total = 1
        elif status in {"failed", "error"} and failed == 0:
            failed = 1
            total = 1

    return SuiteResult(
        name="Frontend Tests",
        command=completed.args if isinstance(completed.args, list) else command,
        cwd=FRONTEND_DIR,
        status=status,
        passed=passed,
        failed=failed,
        skipped=skipped,
        total=total,
        coverage=coverage,
        notes="\n".join(notes_lines).strip() or None,
    )


def detect_phase(results: List[SuiteResult]) -> str:
    """Determine current TDD phase using combined suite outcomes."""
    total_passed = sum(result.passed for result in results)
    total_failed = sum(result.failed for result in results if result.status in {"failed", "error"})

    if total_failed > 0 and total_passed == 0:
        return "🔴 RED – Capturing failing tests"
    if total_failed == 0 and total_passed > 0:
        return "🟢 GREEN – Tests passing"
    if total_failed == 0 and total_passed == 0:
        return "⚪️ WAITING – No tests discovered yet"
    return "🔵 REFACTOR – Iterating with passing tests"


def update_phase_timer(phase: str) -> str:
    """Track time spent in the current phase by persisting state to disk."""
    ensure_artifact_dir()
    now = datetime.now(timezone.utc)
    state_data = {"phase": phase, "timestamp": now.isoformat()}

    if STATE_FILE.exists():
        try:
            with STATE_FILE.open(encoding="utf-8") as handle:
                previous = json.load(handle)
            if previous.get("phase") == phase and previous.get("timestamp"):
                previous_time = datetime.fromisoformat(previous["timestamp"])
                delta = now - previous_time
                human = humanise_timedelta(delta)
                # Persist updated timestamp to keep accumulating time.
                with STATE_FILE.open("w", encoding="utf-8") as handle:
                    json.dump(state_data, handle, indent=2)
                return human
        except (ValueError, TypeError, json.JSONDecodeError):
            pass

    with STATE_FILE.open("w", encoding="utf-8") as handle:
        json.dump(state_data, handle, indent=2)
    return "00h 00m"


def humanise_timedelta(delta) -> str:
    """Return a human-friendly HHh MMm duration string."""
    total_seconds = int(delta.total_seconds())
    hours, remainder = divmod(total_seconds, 3600)
    minutes, _ = divmod(remainder, 60)
    return f"{hours:02d}h {minutes:02d}m"


def render_dashboard(output_path: Path, phase: str, phase_duration: str, results: List[SuiteResult]) -> None:
    """Write the HTML dashboard to disk."""
    rows = []
    for result in results:
        summary = result.summary
        notes = (summary["notes"] or "").replace("\n", "<br/>")
        rows.append(
            f"""
            <tr>
                <td>{summary['name']}</td>
                <td>{summary['status']}</td>
                <td>{summary['passed']}</td>
                <td>{summary['failed']}</td>
                <td>{summary['skipped']}</td>
                <td>{summary['total']}</td>
                <td>{summary['coverage']}</td>
                <td>{summary['duration_seconds']}</td>
                <td class="notes">{notes}</td>
            </tr>
            """
        )

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="utf-8" />
    <title>CredentialMate – TDD Dashboard</title>
    <style>
        body {{
            font-family: Arial, sans-serif;
            background-color: #f5f7fb;
            color: #1f2933;
            margin: 0;
            padding: 24px;
        }}
        header {{
            margin-bottom: 24px;
        }}
        .phase {{
            font-size: 1.6rem;
            margin: 0;
        }}
        .timestamp {{
            color: #64748b;
            margin: 4px 0 0;
        }}
        table {{
            width: 100%;
            border-collapse: collapse;
            background: #fff;
            box-shadow: 0 2px 8px rgba(15, 23, 42, 0.1);
            border-radius: 8px;
            overflow: hidden;
        }}
        th, td {{
            padding: 12px 16px;
            text-align: left;
            border-bottom: 1px solid #e2e8f0;
        }}
        th {{
            background-color: #1f2933;
            color: #f8fafc;
            text-transform: uppercase;
            letter-spacing: 0.05em;
            font-size: 0.8rem;
        }}
        tr:last-child td {{
            border-bottom: none;
        }}
        .notes {{
            max-width: 320px;
            font-size: 0.85rem;
            color: #475569;
        }}
        footer {{
            margin-top: 24px;
            font-size: 0.85rem;
            color: #64748b;
        }}
        code {{
            background: #e2e8f0;
            padding: 2px 6px;
            border-radius: 4px;
        }}
    </style>
</head>
<body>
    <header>
        <h1>CredentialMate TDD Dashboard</h1>
        <p class="phase">{phase}</p>
        <p class="timestamp">Time in phase: {phase_duration} • Last updated: {datetime.now(timezone.utc).isoformat()}</p>
    </header>
    <table>
        <thead>
            <tr>
                <th>Suite</th>
                <th>Status</th>
                <th>Passed</th>
                <th>Failed</th>
                <th>Skipped</th>
                <th>Total</th>
                <th>Coverage</th>
                <th>Duration (s)</th>
                <th>Notes</th>
            </tr>
        </thead>
        <tbody>
            {''.join(rows)}
        </tbody>
    </table>
    <footer>
        <p>Generated by <code>scripts/tdd_dashboard.py</code>. Re-run the script after each Red/Green/Refactor iteration to refresh.</p>
    </footer>
</body>
</html>
"""

    output_path.write_text(textwrap.dedent(html), encoding="utf-8")


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate CredentialMate TDD dashboard.")
    parser.add_argument(
        "--skip-frontend",
        action="store_true",
        help="Skip running frontend tests (useful when frontend project is unavailable).",
    )
    parser.add_argument(
        "--skip-backend",
        action="store_true",
        help="Skip running backend tests.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help=f"Destination HTML file (default: {DEFAULT_OUTPUT})",
    )
    parser.add_argument(
        "--open",
        action="store_true",
        help="Attempt to open the generated dashboard in the default web browser.",
    )
    return parser.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> int:
    args = parse_args(argv)

    results: List[SuiteResult] = []
    if args.skip_backend:
        results.append(
            SuiteResult(
                name="Backend Tests",
                command=[],
                cwd=None,
                status="skipped",
                notes="Backend suite skipped per CLI flag.",
            )
        )
    else:
        results.append(run_backend_tests())

    if args.skip_frontend:
        results.append(
            SuiteResult(
                name="Frontend Tests",
                command=[],
                cwd=None,
                status="skipped",
                notes="Frontend suite skipped per CLI flag.",
            )
        )
    else:
        results.append(run_frontend_tests())

    phase = detect_phase(results)
    phase_duration = update_phase_timer(phase)
    render_dashboard(args.output, phase, phase_duration, results)

    print(f"✅ Dashboard generated at {args.output}")
    if args.open:
        import webbrowser

        try:
            webbrowser.open(args.output.resolve().as_uri())
        except Exception as exc:  # pragma: no cover - best effort for CLI convenience
            print(f"⚠️  Unable to open browser automatically: {exc}")

    # Return non-zero if any suite failed to keep CI honest.
    if any(result.status in {"failed", "error"} for result in results):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
