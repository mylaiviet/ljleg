#!/usr/bin/env python3
"""
Master test orchestration script for CredentialMate.

Responsibilities:
    * Perform pre-flight checks (environment variables, PostgreSQL availability, test DB presence)
    * Execute backend pytest suite with coverage reporting
    * Execute frontend tests (unit + E2E) when the frontend project is available
    * Aggregate results into a console summary and structured report
    * Persist detailed logs for each stage under test_results/

Exit codes:
    0 - All executed tests passed (skipped stages do not count as failures)
    1 - At least one test stage failed
    2 - Infrastructure error (pre-flight failure, missing dependencies, etc.)

Author: ChatGPT Codex
Module: scripts/test_orchestration
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import textwrap
import time
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Dict, List, Optional
from urllib.parse import urlparse


REPO_ROOT = Path(__file__).resolve().parent.parent
BACKEND_DIR = REPO_ROOT / "backend"
FRONTEND_DIR = REPO_ROOT / "frontend"
RESULTS_DIR = REPO_ROOT / "test_results"

REQUIRED_ENV_VARS = ["DATABASE_URL", "SECRET_KEY"]
DEFAULT_TEST_DB_SUFFIX = "_test"


class PreflightError(RuntimeError):
    """Raised when infrastructure or configuration prerequisites are not met."""


@dataclass
class StageResult:
    """Container for individual test stage outcomes."""

    name: str
    command: List[str]
    cwd: Path
    status: str = "skipped"  # passed|failed|skipped|error
    returncode: Optional[int] = None
    duration_seconds: float = 0.0
    log_path: Optional[Path] = None
    output_excerpt: Optional[str] = None
    metrics: Dict[str, Optional[str]] = field(default_factory=dict)
    error_message: Optional[str] = None

    def summary_dict(self) -> Dict[str, Optional[str]]:
        return {
            "name": self.name,
            "status": self.status,
            "returncode": self.returncode,
            "duration_seconds": round(self.duration_seconds, 2),
            "log_path": str(self.log_path) if self.log_path else None,
            "metrics": self.metrics,
            "error_message": self.error_message,
        }


def log(msg: str) -> None:
    """Simple stdout logger."""
    print(msg, flush=True)


def ensure_directory(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)


def timestamp() -> str:
    return datetime.now(UTC).strftime("%Y%m%d_%H%M%S")


def require_command(cmd: str) -> None:
    if shutil.which(cmd) is None:
        raise PreflightError(f"Required command '{cmd}' was not found in PATH.")


def parse_database_url(url: str) -> Dict[str, Optional[str]]:
    parsed = urlparse(url)
    if parsed.scheme not in {"postgres", "postgresql"}:
        raise PreflightError(f"Unsupported database scheme '{parsed.scheme}'. Only PostgreSQL URLs are allowed.")

    if not parsed.hostname:
        raise PreflightError("DATABASE_URL must include a hostname.")

    db_name = parsed.path.lstrip("/")
    if not db_name:
        raise PreflightError("DATABASE_URL must include a database name.")

    return {
        "user": parsed.username or os.environ.get("POSTGRES_USER", "postgres"),
        "password": parsed.password,
        "host": parsed.hostname,
        "port": str(parsed.port or 5432),
        "database": db_name,
    }


def determine_test_database_info(db_info: Dict[str, Optional[str]]) -> Dict[str, Optional[str]]:
    test_database_url = os.environ.get("TEST_DATABASE_URL")
    if test_database_url:
        parsed = parse_database_url(test_database_url)
        parsed["url"] = test_database_url
        return parsed

    base_name = db_info["database"] or "credentialmate"
    if base_name.endswith(DEFAULT_TEST_DB_SUFFIX):
        test_name = base_name
    else:
        test_name = f"{base_name}{DEFAULT_TEST_DB_SUFFIX}"

    url = (
        f"postgresql://{db_info['user']}"
        f"{':' + db_info['password'] if db_info['password'] else ''}"
        f"@{db_info['host']}:{db_info['port']}/{test_name}"
    )
    return {
        **db_info,
        "database": test_name,
        "url": url,
    }


def run_subprocess(
    command: List[str],
    cwd: Path,
    log_file: Path,
    env: Optional[Dict[str, str]] = None,
) -> subprocess.CompletedProcess[str]:
    ensure_directory(log_file.parent)
    start = time.perf_counter()
    completed = subprocess.run(
        command,
        cwd=str(cwd),
        text=True,
        capture_output=True,
        env=env,
    )
    end = time.perf_counter()

    with log_file.open("w", encoding="utf-8") as handle:
        handle.write("Command: " + " ".join(command) + "\n")
        handle.write(f"Working directory: {cwd}\n")
        handle.write(f"Exit code: {completed.returncode}\n")
        handle.write("=" * 80 + "\n\n")
        handle.write(completed.stdout)
        if completed.stderr:
            handle.write("\n" + "=" * 80 + "\nSTDERR:\n")
            handle.write(completed.stderr)

    completed.execution_time = end - start  # type: ignore[attr-defined]
    return completed


def check_postgres_running(db_info: Dict[str, Optional[str]]) -> None:
    env = os.environ.copy()
    if db_info.get("password"):
        env["PGPASSWORD"] = db_info["password"]  # psql secure usage

    # Prefer pg_isready when available
    if shutil.which("pg_isready"):
        command = [
            "pg_isready",
            "-h",
            db_info["host"] or "localhost",
            "-p",
            db_info["port"] or "5432",
            "-U",
            db_info["user"] or "postgres",
        ]
        proc = subprocess.run(command, env=env, capture_output=True, text=True)
        if proc.returncode != 0:
            raise PreflightError(
                "PostgreSQL is not reachable. Ensure the server is running and credentials are correct.\n"
                f"Details: {proc.stderr.strip() or proc.stdout.strip()}"
            )
        return

    # Fallback to simple SELECT using psql
    require_command("psql")
    command = [
        "psql",
        "-h",
        db_info["host"] or "localhost",
        "-p",
        db_info["port"] or "5432",
        "-U",
        db_info["user"] or "postgres",
        "-d",
        "postgres",
        "-c",
        "SELECT 1;",
    ]
    proc = subprocess.run(command, env=env, capture_output=True, text=True)
    if proc.returncode != 0:
        raise PreflightError(
            "PostgreSQL connection check failed. Ensure the server is running and credentials are correct.\n"
            f"Details: {proc.stderr.strip() or proc.stdout.strip()}"
        )


def check_test_database_exists(test_info: Dict[str, Optional[str]]) -> None:
    env = os.environ.copy()
    if test_info.get("password"):
        env["PGPASSWORD"] = test_info["password"]

    require_command("psql")
    sql = f"SELECT 1 FROM pg_database WHERE datname = '{test_info['database']}';"
    command = [
        "psql",
        "-h",
        test_info["host"] or "localhost",
        "-p",
        test_info["port"] or "5432",
        "-U",
        test_info["user"] or "postgres",
        "-d",
        "postgres",
        "-tAc",
        sql,
    ]
    proc = subprocess.run(command, env=env, capture_output=True, text=True)
    if proc.returncode != 0:
        raise PreflightError(
            "Unable to verify test database existence. Ensure the PostgreSQL credentials are valid.\n"
            f"Details: {proc.stderr.strip() or proc.stdout.strip()}"
        )

    if not proc.stdout.strip():
        raise PreflightError(
            textwrap.dedent(
                f"""
                Test database '{test_info['database']}' does not exist.
                Please create it first (e.g., run backend/tests/setup_test_db.sh or setup_test_db.ps1).
                """
            ).strip()
        )


def parse_pytest_metrics(output: str) -> Dict[str, Optional[str]]:
    metrics: Dict[str, Optional[str]] = {}

    summary_match = re.search(r"=+\s*(.+?)\s*=+$", output, re.MULTILINE)
    if summary_match:
        metrics["summary"] = summary_match.group(1).strip()
    else:
        metrics["summary"] = None

    coverage_match = re.search(r"TOTAL\s+\d+\s+\d+\s+(\d+)%", output)
    if coverage_match:
        metrics["coverage"] = coverage_match.group(1) + "%"
    else:
        # Alternative coverage summary format
        alt_cov = re.search(r"coverage:\s+.*?(\d+%)", output)
        metrics["coverage"] = alt_cov.group(1) if alt_cov else None

    return metrics


def run_backend_tests(timestamp_str: str) -> StageResult:
    stage = StageResult(
        name="Backend Tests",
        command=["pytest", "-v", "--cov=app", "--cov-report=term", "--cov-report=html"],
        cwd=BACKEND_DIR,
    )
    log_file = RESULTS_DIR / f"backend_{timestamp_str}.log"

    try:
        completed = run_subprocess(stage.command, stage.cwd, log_file)
        stage.log_path = log_file
        stage.duration_seconds = completed.execution_time  # type: ignore[attr-defined]
        stage.returncode = completed.returncode
        combined_output = completed.stdout + ("\n" + completed.stderr if completed.stderr else "")
        stage.output_excerpt = "\n".join(combined_output.strip().splitlines()[-15:])
        stage.metrics = parse_pytest_metrics(combined_output)
        stage.status = "passed" if completed.returncode == 0 else "failed"
        if stage.status == "failed":
            stage.error_message = "Pytest reported failures. See log for details."
    except FileNotFoundError:
        stage.status = "error"
        stage.error_message = "pytest command not found. Ensure backend virtual environment is activated."
    except Exception as exc:  # pragma: no cover - unexpected errors logged
        stage.status = "error"
        stage.error_message = str(exc)

    return stage


def run_frontend_tests(timestamp_str: str) -> List[StageResult]:
    results: List[StageResult] = []
    if not FRONTEND_DIR.exists():
        stage = StageResult(
            name="Frontend Tests",
            command=[],
            cwd=FRONTEND_DIR,
            status="skipped",
            error_message="Frontend directory not found; skipping all frontend tests.",
        )
        results.append(stage)
        return results

    package_json = FRONTEND_DIR / "package.json"
    if not package_json.exists():
        stage = StageResult(
            name="Frontend Tests",
            command=[],
            cwd=FRONTEND_DIR,
            status="skipped",
            error_message="package.json missing; frontend project not yet initialized.",
        )
        results.append(stage)
        return results

    ensure_directory(RESULTS_DIR)

    unit_stage = StageResult(
        name="Frontend Unit Tests",
        command=["npm", "test"],
        cwd=FRONTEND_DIR,
    )
    unit_log = RESULTS_DIR / f"frontend_unit_{timestamp_str}.log"
    try:
        completed = run_subprocess(unit_stage.command, unit_stage.cwd, unit_log)
        unit_stage.log_path = unit_log
        unit_stage.duration_seconds = completed.execution_time  # type: ignore[attr-defined]
        unit_stage.returncode = completed.returncode
        unit_stage.output_excerpt = "\n".join((completed.stdout + completed.stderr).strip().splitlines()[-15:])
        unit_stage.status = "passed" if completed.returncode == 0 else "failed"
        if unit_stage.status == "failed":
            unit_stage.error_message = "npm test reported failures. See log for details."
    except FileNotFoundError:
        unit_stage.status = "error"
        unit_stage.error_message = "npm command not found. Ensure Node.js is installed."
    except Exception as exc:
        unit_stage.status = "error"
        unit_stage.error_message = str(exc)
    results.append(unit_stage)

    e2e_stage = StageResult(
        name="Frontend E2E Tests",
        command=["npm", "run", "test:e2e"],
        cwd=FRONTEND_DIR,
    )
    e2e_log = RESULTS_DIR / f"frontend_e2e_{timestamp_str}.log"
    try:
        completed = run_subprocess(e2e_stage.command, e2e_stage.cwd, e2e_log)
        e2e_stage.log_path = e2e_log
        e2e_stage.duration_seconds = completed.execution_time  # type: ignore[attr-defined]
        e2e_stage.returncode = completed.returncode
        e2e_stage.output_excerpt = "\n".join((completed.stdout + completed.stderr).strip().splitlines()[-15:])
        e2e_stage.status = "passed" if completed.returncode == 0 else "failed"
        if e2e_stage.status == "failed":
            e2e_stage.error_message = "npm run test:e2e reported failures. See log for details."
    except FileNotFoundError:
        e2e_stage.status = "error"
        e2e_stage.error_message = "npm command not found. Ensure Node.js is installed."
    except Exception as exc:
        e2e_stage.status = "error"
        e2e_stage.error_message = str(exc)
    results.append(e2e_stage)

    return results


def perform_preflight_checks() -> Dict[str, Dict[str, Optional[str]]]:
    for env_var in REQUIRED_ENV_VARS:
        if not os.environ.get(env_var):
            raise PreflightError(
                f"Environment variable {env_var} is required. "
                "Set it before running the test orchestrator."
            )

    if not BACKEND_DIR.exists():
        raise PreflightError("Backend directory not found. Cannot execute backend tests.")

    require_command("psql")

    db_info = parse_database_url(os.environ["DATABASE_URL"])
    test_db_info = determine_test_database_info(db_info)

    check_postgres_running(db_info)
    check_test_database_exists(test_db_info)

    return {
        "database": db_info,
        "test_database": test_db_info,
    }


def write_summary(timestamp_str: str, stages: List[StageResult], metadata: Dict[str, Dict[str, Optional[str]]]) -> Path:
    ensure_directory(RESULTS_DIR)
    summary_path = RESULTS_DIR / f"test_summary_{timestamp_str}.json"
    summary_content = {
        "timestamp_utc": timestamp_str,
        "database": metadata.get("database"),
        "test_database": metadata.get("test_database"),
        "stages": [stage.summary_dict() for stage in stages],
    }
    summary_path.write_text(json.dumps(summary_content, indent=2), encoding="utf-8")

    # Also write a human-readable companion file
    human_path = RESULTS_DIR / f"test_summary_{timestamp_str}.txt"
    with human_path.open("w", encoding="utf-8") as handle:
        handle.write(f"CredentialMate Test Summary ({timestamp_str} UTC)\n")
        handle.write("=" * 60 + "\n\n")
        for stage in stages:
            handle.write(f"{stage.name} - {stage.status.upper()}\n")
            handle.write(f"  Command : {' '.join(stage.command) if stage.command else 'N/A'}\n")
            handle.write(f"  Duration: {round(stage.duration_seconds, 2)}s\n")
            if stage.metrics:
                for key, value in stage.metrics.items():
                    if value:
                        handle.write(f"  {key.capitalize()}: {value}\n")
            if stage.log_path:
                handle.write(f"  Log     : {stage.log_path}\n")
            if stage.error_message:
                handle.write(f"  Note    : {stage.error_message}\n")
            handle.write("\n")
    return summary_path


def print_console_summary(timestamp_str: str, stages: List[StageResult]) -> None:
    log("")
    log("=" * 70)
    log(f" CredentialMate Test Summary ({timestamp_str} UTC)")
    log("=" * 70)
    for stage in stages:
        line = f"- {stage.name}: {stage.status.upper()}"
        if stage.metrics.get("summary"):
            line += f" | {stage.metrics['summary']}"
        if stage.metrics.get("coverage"):
            line += f" | Coverage: {stage.metrics['coverage']}"
        log(line)
        if stage.log_path:
            log(f"    Log: {stage.log_path}")
        if stage.error_message:
            log(f"    Note: {stage.error_message}")
    log("=" * 70)
    log("")


def determine_exit_code(stages: List[StageResult]) -> int:
    any_error = any(stage.status == "error" for stage in stages if stage.command or stage.status != "skipped")
    any_failure = any(stage.status == "failed" for stage in stages)
    if any_error:
        return 2
    if any_failure:
        return 1
    return 0


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="CredentialMate unified test runner.")
    parser.add_argument(
        "--skip-backend",
        action="store_true",
        help="Skip running backend tests and database preflight checks.",
    )
    parser.add_argument(
        "--skip-frontend",
        action="store_true",
        help="Skip running frontend tests.",
    )
    parser.add_argument(
        "--allow-partial",
        action="store_true",
        help="Continue with remaining test stages when preflight checks fail.",
    )
    parser.add_argument(
        "--summary-dir",
        type=Path,
        default=RESULTS_DIR,
        help="Directory to store test logs and summaries (default: test_results/).",
    )
    return parser.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> int:
    args = parse_args(argv)
    ts = timestamp()

    global RESULTS_DIR  # allow override via CLI flag
    RESULTS_DIR = args.summary_dir.resolve()

    metadata: Dict[str, Dict[str, Optional[str]]] = {}
    preflight_error: Optional[str] = None

    if args.skip_backend:
        log("⏭️  Backend tests skipped via CLI flag; pre-flight checks bypassed.")
    else:
        try:
            metadata = perform_preflight_checks()
            log("✅ Pre-flight checks passed.")
        except PreflightError as exc:
            preflight_error = str(exc)
            log("❌ Pre-flight checks failed.")
            log(preflight_error)
            if not args.allow_partial:
                return 2

    stages: List[StageResult] = []

    if args.skip_backend:
        stages.append(
            StageResult(
                name="Backend Tests",
                command=[],
                cwd=BACKEND_DIR,
                status="skipped",
                error_message="Backend suite skipped via CLI flag.",
            )
        )
    elif preflight_error:
        stages.append(
            StageResult(
                name="Backend Tests",
                command=[],
                cwd=BACKEND_DIR,
                status="error",
                error_message=f"Pre-flight checks failed: {preflight_error}",
            )
        )
    else:
        log("Running backend tests...")
        backend_result = run_backend_tests(ts)
        stages.append(backend_result)

    if args.skip_frontend:
        stages.append(
            StageResult(
                name="Frontend Tests",
                command=[],
                cwd=FRONTEND_DIR,
                status="skipped",
                error_message="Frontend suite skipped via CLI flag.",
            )
        )
    else:
        log("Running frontend tests (if available)...")
        stages.extend(run_frontend_tests(ts))

    summary_path = write_summary(ts, stages, metadata)
    print_console_summary(ts, stages)
    log(f"Detailed summary saved to: {summary_path}")

    exit_code = determine_exit_code(stages)
    status_msg = {
        0: "All available tests passed.",
        1: "One or more test suites reported failures.",
        2: "Infrastructure error encountered (see notes above).",
    }[exit_code]
    log(status_msg)
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
