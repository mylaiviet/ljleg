#!/usr/bin/env python3
"""
CredentialMate PHASE RUNNER
Master automation controller that sequentially executes all repository phases (0–6)
Logs results to AUTOMATION_LOG.csv
"""

import subprocess
import sys
import os
import json
import time
from datetime import datetime
from pathlib import Path
from termcolor import colored

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

try:
    from core.logger import OrchestrationLogger
    LOGGER_AVAILABLE = True
except ImportError:
    LOGGER_AVAILABLE = False
    print("[WARNING] Logger not available, will use basic logging")


# Phase definitions: (phase_number, script_path, phase_name)
PHASES = [
    (0, 'scripts/bootstrap/validate_structure.py', 'Bootstrap Validator'),
    (1, 'scripts/bootstrap/launch_phase1.py', 'Auto-Orchestration Launcher'),
    (2, 'scripts/maintenance/cleanup_docs.py', 'Documentation Cleanup'),
    (3, 'scripts/maintenance/archive_old_entries.py', 'Archive & Compression'),
    (4, 'scripts/qa/run_code_audit.py', 'Code & Quality Audit'),
    (5, 'scripts/maintenance/restructure_workspace.py', 'Workspace Restructuring'),
    (6, 'scripts/dashboard/generate_dashboard.py', 'Dashboard & Observability')
]


def log_event(phase, name, status, duration, message):
    """
    Log automation event to AUTOMATION_LOG.csv

    Args:
        phase: Phase number (0-6)
        name: Phase name
        status: Execution status (SUCCESS, FAIL, ERROR)
        duration: Duration in seconds
        message: Additional details
    """
    timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    event_id = f'{phase}-{int(time.time())}'

    if LOGGER_AVAILABLE:
        try:
            logger = OrchestrationLogger()
            logger.log_automation_event(phase, name, status, duration, message)
            return
        except Exception as e:
            print(f"[WARNING] Could not use logger: {e}")

    # Fallback: direct CSV append
    import csv
    log_path = Path('.orchestration/AUTOMATION_LOG.csv')

    row = {
        'Event_ID': event_id,
        'Timestamp': timestamp,
        'Phase': phase,
        'Name': name,
        'Status': status,
        'Duration_sec': round(duration, 2),
        'Details': message[:500] if message else '',
        'Triggered_By': 'PHASE_RUNNER'
    }

    file_exists = log_path.exists()

    with open(log_path, 'a', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=row.keys())
        if not file_exists:
            writer.writeheader()
        writer.writerow(row)

    # Print colored output
    status_color = 'green' if status == 'SUCCESS' else 'red'
    print(colored(f'[{timestamp}] Phase {phase} — {name}: {status} ({duration:.2f}s)', status_color))


def run_phase(phase, script, name):
    """
    Execute a single phase

    Args:
        phase: Phase number
        script: Path to phase script
        name: Phase name

    Raises:
        RuntimeError: If phase fails
    """
    start = time.time()

    try:
        # Check if script exists
        script_path = Path(script)
        if not script_path.exists():
            duration = time.time() - start
            message = f"Script not found: {script}"
            log_event(phase, name, 'ERROR', duration, message)
            raise RuntimeError(message)

        # Execute script
        result = subprocess.run(
            [sys.executable, script],
            capture_output=True,
            text=True,
            timeout=300  # 5 minute timeout per phase
        )

        duration = time.time() - start

        if result.returncode == 0:
            log_event(phase, name, 'SUCCESS', duration, result.stdout.strip()[:250])
        else:
            log_event(phase, name, 'FAIL', duration, result.stderr.strip()[:250])
            raise RuntimeError(f'Phase {phase} failed: {name}\\n{result.stderr}')

    except subprocess.TimeoutExpired:
        duration = time.time() - start
        log_event(phase, name, 'ERROR', duration, 'Phase execution timed out')
        raise RuntimeError(f'Phase {phase} timed out: {name}')

    except Exception as e:
        duration = time.time() - start
        log_event(phase, name, 'ERROR', duration, str(e))
        raise


def main(from_phase=0, to_phase=6):
    """
    Main orchestration function

    Args:
        from_phase: Starting phase (0-6)
        to_phase: Ending phase (0-6)
    """
    print(colored(f'\\n🚀 Starting CredentialMate PHASE RUNNER (Phases {from_phase}→{to_phase})\\n', 'cyan'))

    summary = []
    total_start = time.time()

    try:
        for phase, script, name in PHASES:
            if phase < from_phase or phase > to_phase:
                continue

            print(colored(f'→ Executing Phase {phase}: {name}', 'yellow'))
            phase_start = time.time()

            try:
                run_phase(phase, script, name)
                phase_duration = time.time() - phase_start
                summary.append({
                    'phase': phase,
                    'name': name,
                    'status': 'completed',
                    'duration': round(phase_duration, 2)
                })
            except Exception as e:
                phase_duration = time.time() - phase_start
                summary.append({
                    'phase': phase,
                    'name': name,
                    'status': 'failed',
                    'duration': round(phase_duration, 2),
                    'error': str(e)
                })
                print(colored(f'\\n✗ Phase {phase} failed: {str(e)}', 'red'))
                print(colored('\\nAborting remaining phases...', 'red'))
                raise

        total_duration = time.time() - total_start

        print(colored('\\n✅ All selected phases executed successfully.\\n', 'green'))
        print(colored(f'Total execution time: {total_duration:.2f}s\\n', 'cyan'))
        print(json.dumps(summary, indent=2))

        return 0

    except Exception as e:
        total_duration = time.time() - total_start
        print(colored(f'\\n✗ Phase execution failed after {total_duration:.2f}s', 'red'))
        print(json.dumps(summary, indent=2))
        return 1


if __name__ == '__main__':
    from_phase, to_phase = 0, 6

    # Parse command-line arguments
    if '--from-phase' in sys.argv:
        try:
            from_phase = int(sys.argv[sys.argv.index('--from-phase') + 1])
        except (ValueError, IndexError):
            print(colored('Error: --from-phase requires an integer argument (0-6)', 'red'))
            sys.exit(1)

    if '--to-phase' in sys.argv:
        try:
            to_phase = int(sys.argv[sys.argv.index('--to-phase') + 1])
        except (ValueError, IndexError):
            print(colored('Error: --to-phase requires an integer argument (0-6)', 'red'))
            sys.exit(1)

    # Validate phase range
    if from_phase < 0 or from_phase > 6:
        print(colored('Error: --from-phase must be between 0 and 6', 'red'))
        sys.exit(1)

    if to_phase < 0 or to_phase > 6:
        print(colored('Error: --to-phase must be between 0 and 6', 'red'))
        sys.exit(1)

    if from_phase > to_phase:
        print(colored('Error: --from-phase must be less than or equal to --to-phase', 'red'))
        sys.exit(1)

    # Run phases
    exit_code = main(from_phase, to_phase)
    sys.exit(exit_code)
