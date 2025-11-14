#!/bin/bash
# CredentialMate Dashboard Auto-Start Script for macOS
# This script launches the Streamlit dashboard on system startup

# IMMUTABLE CONFIGURATION - DO NOT MODIFY (except PROJECT_PATH for your system)
PROJECT_PATH="$HOME/CredentialMate/local_dashboard"
APP_FILE="app.py"
PORT=9501  # Permanent port for CredentialMate Dashboard - DO NOT CHANGE
LOG_DIR="$PROJECT_PATH/logs"
LOG_FILE="$LOG_DIR/dashboard_startup.log"

# Create log directory if it doesn't exist
mkdir -p "$LOG_DIR"

# Function to log messages
log_message() {
    echo "$(date '+%Y-%m-%d %H:%M:%S') - $1" >> "$LOG_FILE"
}

log_message "Starting CredentialMate Dashboard..."

# Change to project directory
cd "$PROJECT_PATH" || {
    log_message "ERROR: Project directory not found: $PROJECT_PATH"
    exit 1
}

# Check if Python 3 is installed
if ! command -v python3 &> /dev/null; then
    log_message "ERROR: Python 3 not found. Please install Python."
    exit 1
fi

PYTHON_VERSION=$(python3 --version)
log_message "Python detected: $PYTHON_VERSION"

# Check if virtual environment exists
VENV_PATH="$PROJECT_PATH/venv"
if [ -d "$VENV_PATH" ]; then
    log_message "Activating virtual environment..."
    source "$VENV_PATH/bin/activate"
else
    log_message "WARNING: Virtual environment not found. Using system Python."
fi

# Check if Streamlit is installed
if ! command -v streamlit &> /dev/null; then
    log_message "Streamlit not found. Installing dependencies..."
    pip3 install -r requirements.txt
fi

STREAMLIT_VERSION=$(streamlit --version 2>&1)
log_message "Streamlit detected: $STREAMLIT_VERSION"

# Kill any existing Streamlit processes on the same port
if lsof -Pi :$PORT -sTCP:LISTEN -t >/dev/null 2>&1; then
    log_message "Port $PORT is in use. Stopping existing process..."
    lsof -ti:$PORT | xargs kill -9 2>/dev/null
    sleep 2
fi

# Start Streamlit dashboard
log_message "Launching dashboard on port $PORT..."
nohup streamlit run "$APP_FILE" --server.port $PORT --server.headless true >> "$LOG_FILE" 2>&1 &

# Store the process ID
echo $! > "$PROJECT_PATH/dashboard.pid"

# Wait a moment and verify it's running
sleep 5
if lsof -Pi :$PORT -sTCP:LISTEN -t >/dev/null 2>&1; then
    log_message "Dashboard started successfully!"
    log_message "Access at: http://localhost:$PORT"
else
    log_message "WARNING: Dashboard may not have started correctly."
fi

log_message "Startup script completed."
