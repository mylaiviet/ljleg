#!/usr/bin/env python3
"""
CredentialMate Dashboard Monitor
Ensures the dashboard stays running and automatically restarts if it crashes
"""

import subprocess
import time
import requests
import os
import sys
from datetime import datetime
from pathlib import Path

# IMMUTABLE CONFIGURATION - DO NOT MODIFY
DASHBOARD_PORT = 9501  # Permanent port for CredentialMate Dashboard
DASHBOARD_URL = f"http://localhost:{DASHBOARD_PORT}"
CHECK_INTERVAL = 60  # seconds
MAX_RESTART_ATTEMPTS = 5
RESTART_COOLDOWN = 300  # 5 minutes

# Paths
SCRIPT_DIR = Path(__file__).parent
PROJECT_DIR = SCRIPT_DIR.parent
APP_FILE = PROJECT_DIR / "app.py"
LOG_DIR = PROJECT_DIR / "logs"
LOG_FILE = LOG_DIR / "monitor.log"
PID_FILE = PROJECT_DIR / "dashboard.pid"

# Create log directory
LOG_DIR.mkdir(exist_ok=True)

# Restart tracking
restart_count = 0
last_restart_time = None


def log_message(message):
    """Log a message with timestamp"""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    log_entry = f"{timestamp} - {message}"
    print(log_entry)

    try:
        with open(LOG_FILE, "a") as f:
            f.write(log_entry + "\n")
    except Exception as e:
        print(f"Error writing to log file: {e}")


def is_dashboard_running():
    """Check if the dashboard is running and accessible"""
    try:
        response = requests.get(DASHBOARD_URL, timeout=5)
        return response.status_code == 200
    except requests.exceptions.RequestException:
        return False


def get_dashboard_pid():
    """Get the PID of the running dashboard process"""
    if PID_FILE.exists():
        try:
            with open(PID_FILE, "r") as f:
                return int(f.read().strip())
        except Exception:
            return None
    return None


def kill_existing_process():
    """Kill any existing dashboard process"""
    pid = get_dashboard_pid()
    if pid:
        try:
            if sys.platform == "win32":
                subprocess.run(["taskkill", "/F", "/PID", str(pid)],
                             stderr=subprocess.DEVNULL, stdout=subprocess.DEVNULL)
            else:
                os.kill(pid, 9)
            log_message(f"Killed existing process (PID: {pid})")
        except Exception as e:
            log_message(f"Error killing process: {e}")


def start_dashboard():
    """Start the Streamlit dashboard"""
    global restart_count, last_restart_time

    # Check restart limits
    current_time = time.time()
    if last_restart_time:
        time_since_restart = current_time - last_restart_time
        if time_since_restart < RESTART_COOLDOWN:
            if restart_count >= MAX_RESTART_ATTEMPTS:
                log_message(f"ERROR: Max restart attempts ({MAX_RESTART_ATTEMPTS}) reached. Waiting {RESTART_COOLDOWN}s...")
                time.sleep(RESTART_COOLDOWN)
                restart_count = 0
        else:
            restart_count = 0

    # Kill any existing process
    kill_existing_process()

    # Start new process
    try:
        log_message("Starting dashboard...")

        if sys.platform == "win32":
            # Windows
            process = subprocess.Popen(
                ["streamlit", "run", str(APP_FILE), "--server.port", str(DASHBOARD_PORT), "--server.headless", "true"],
                cwd=str(PROJECT_DIR),
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=subprocess.CREATE_NEW_PROCESS_GROUP
            )
        else:
            # Linux/macOS
            process = subprocess.Popen(
                ["streamlit", "run", str(APP_FILE), "--server.port", str(DASHBOARD_PORT), "--server.headless", "true"],
                cwd=str(PROJECT_DIR),
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                preexec_fn=os.setpgrp
            )

        # Store PID
        with open(PID_FILE, "w") as f:
            f.write(str(process.pid))

        restart_count += 1
        last_restart_time = current_time

        log_message(f"Dashboard started (PID: {process.pid})")

        # Wait for it to start
        time.sleep(10)

        if is_dashboard_running():
            log_message("Dashboard is running and accessible")
            return True
        else:
            log_message("WARNING: Dashboard started but not accessible yet")
            return False

    except Exception as e:
        log_message(f"ERROR: Failed to start dashboard: {e}")
        return False


def main():
    """Main monitoring loop"""
    log_message("=" * 60)
    log_message("CredentialMate Dashboard Monitor Started")
    log_message("=" * 60)
    log_message(f"Monitoring: {DASHBOARD_URL}")
    log_message(f"Check interval: {CHECK_INTERVAL}s")
    log_message(f"Log file: {LOG_FILE}")
    log_message("")

    # Initial check - start if not running
    if not is_dashboard_running():
        log_message("Dashboard is not running. Starting...")
        start_dashboard()
    else:
        log_message("Dashboard is already running")

    # Monitoring loop
    consecutive_failures = 0

    try:
        while True:
            time.sleep(CHECK_INTERVAL)

            if is_dashboard_running():
                if consecutive_failures > 0:
                    log_message("Dashboard recovered")
                    consecutive_failures = 0
            else:
                consecutive_failures += 1
                log_message(f"WARNING: Dashboard is down (failure #{consecutive_failures})")

                # Restart after 2 consecutive failures
                if consecutive_failures >= 2:
                    log_message("Attempting to restart dashboard...")
                    if start_dashboard():
                        consecutive_failures = 0
                    else:
                        log_message("Restart failed. Will retry on next check.")

    except KeyboardInterrupt:
        log_message("")
        log_message("Monitor stopped by user")
        log_message("=" * 60)
        sys.exit(0)
    except Exception as e:
        log_message(f"CRITICAL ERROR: {e}")
        log_message("Monitor crashed. Please check logs.")
        sys.exit(1)


if __name__ == "__main__":
    main()
