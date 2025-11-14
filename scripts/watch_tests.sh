#!/usr/bin/env bash
# Watch mode for CredentialMate TDD cycles.
#
# Default behaviour:
#   * watches backend source + test directories
#   * re-runs pytest (with coverage) on change
# Optional flags:
#   --frontend      include frontend watch (runs `npm test -- --watch=false`)
#   --no-backend    skip backend watch entirely
#   --no-coverage   run pytest without coverage reporting (faster feedback)
#   --once          run tests a single time and exit (no watch loop)
#
# Requirements:
#   * fswatch (https://emcrisostomo.github.io/fswatch/) for change detection
#     - macOS: brew install fswatch
#     - Linux: sudo apt-get install fswatch
#     - Windows (WSL): sudo apt-get install fswatch
#
# If fswatch is unavailable the script exits with a helpful message instead
# of silently failing.

set -uo pipefail

BACKEND_ENABLED=1
FRONTEND_ENABLED=0
COVERAGE_ENABLED=1
RUN_ONCE=0

while [[ $# -gt 0 ]]; do
    case "$1" in
        --frontend)
            FRONTEND_ENABLED=1
            ;;
        --no-backend)
            BACKEND_ENABLED=0
            ;;
        --no-coverage)
            COVERAGE_ENABLED=0
            ;;
        --once)
            RUN_ONCE=1
            ;;
        -h|--help)
            cat <<'EOF'
CredentialMate TDD Watch Mode
Usage: scripts/watch_tests.sh [options]

Options:
  --frontend      Watch frontend files and run npm tests on change
  --no-backend    Do not watch backend files or run pytest
  --no-coverage   Run pytest without coverage (faster feedback)
  --once          Run selected test suites once and exit (no file watching)
  -h, --help      Show this help message
EOF
            exit 0
            ;;
        *)
            echo "Unknown option: $1" >&2
            exit 1
            ;;
    esac
    shift
done

if [[ "${BACKEND_ENABLED}" -eq 0 && "${FRONTEND_ENABLED}" -eq 0 ]]; then
    echo "Nothing to do: both backend and frontend watching are disabled."
    exit 0
fi

run_backend_tests() {
    if [[ "${BACKEND_ENABLED}" -eq 0 ]]; then
        return 0
    fi

    if [[ ! -d "backend/tests" && ! -d "backend/app" ]]; then
        echo "⚠️  Backend directories not found; skipping backend tests."
        return 0
    fi

    local -a cmd=("pytest" "backend/tests")
    if [[ "${COVERAGE_ENABLED}" -eq 1 ]]; then
        cmd+=("--cov=backend/app" "--cov-report=term-missing")
    fi

    echo "▶️  Running backend tests: ${cmd[*]}"
    "${cmd[@]}"
    local status=$?
    if [[ ${status} -ne 0 ]]; then
        echo "❌ Backend tests failed (exit ${status})."
    else
        echo "✅ Backend tests passed."
    fi
    return ${status}
}

run_frontend_tests() {
    if [[ "${FRONTEND_ENABLED}" -eq 0 ]]; then
        return 0
    fi

    if [[ ! -d "frontend" ]]; then
        echo "⚠️  Frontend directory not found; skipping frontend tests."
        return 0
    fi

    if ! command -v npm >/dev/null 2>&1; then
        echo "⚠️  npm not available; skipping frontend tests."
        return 0
    fi

    echo "▶️  Running frontend tests: npm test -- --watch=false"
    npm test -- --watch=false
    local status=$?
    if [[ ${status} -ne 0 ]]; then
        echo "❌ Frontend tests failed (exit ${status})."
    else
        echo "✅ Frontend tests passed."
    fi
    return ${status}
}

run_all_tests() {
    clear
    echo "🔄 Change detected at $(date '+%Y-%m-%d %H:%M:%S'). Running selected test suites..."
    local backend_status=0
    local frontend_status=0

    if [[ "${BACKEND_ENABLED}" -eq 1 ]]; then
        run_backend_tests || backend_status=$?
        echo ""
    fi

    if [[ "${FRONTEND_ENABLED}" -eq 1 ]]; then
        run_frontend_tests || frontend_status=$?
        echo ""
    fi

    if [[ ${backend_status} -eq 0 && ${frontend_status} -eq 0 ]]; then
        echo "✅ All selected test suites completed."
    else
        echo "❗ One or more test suites reported failures. Waiting for the next change..."
    fi
    echo ""
    echo "⏳ Waiting for file changes... (Press Ctrl+C to stop)"
}

prepare_watch_paths() {
    local -a paths=()
    if [[ "${BACKEND_ENABLED}" -eq 1 ]]; then
        [[ -d "backend/app" ]] && paths+=("backend/app")
        [[ -d "backend/tests" ]] && paths+=("backend/tests")
    fi
    if [[ "${FRONTEND_ENABLED}" -eq 1 ]]; then
        [[ -d "frontend/src" ]] && paths+=("frontend/src")
        [[ -d "frontend/tests" ]] && paths+=("frontend/tests")
    fi
    echo "${paths[@]}"
}

if [[ "${RUN_ONCE}" -eq 1 ]]; then
    run_all_tests
    exit 0
fi

if ! command -v fswatch >/dev/null 2>&1; then
    cat <<'EOF' >&2
fswatch is required for watch mode but was not found.

Install instructions:
  • macOS (Homebrew):   brew install fswatch
  • Debian/Ubuntu:      sudo apt-get install fswatch
  • Fedora:             sudo dnf install fswatch
  • WSL:                sudo apt-get install fswatch

Alternatively, run "scripts/watch_tests.sh --once" to execute tests without watching.
EOF
    exit 1
fi

WATCH_PATHS=($(prepare_watch_paths))
if [[ ${#WATCH_PATHS[@]} -eq 0 ]]; then
    echo "No watchable directories found. Run with --once to execute tests directly."
    exit 0
fi

run_all_tests

fswatch -o "${WATCH_PATHS[@]}" | while read -r _; do
    run_all_tests
done
