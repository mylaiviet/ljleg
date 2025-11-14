#!/bin/bash
# CredentialMate Dashboard Quick Start Script for Unix/Linux/macOS

echo "Starting CredentialMate Dashboard..."
echo ""

# Get script directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# Activate virtual environment if it exists
if [ -d "venv" ]; then
    source venv/bin/activate
else
    echo "WARNING: Virtual environment not found. Using system Python."
fi

# Start Streamlit on permanent port 9501
echo "Dashboard starting at http://localhost:9501"
echo ""
echo "Press Ctrl+C to stop the dashboard"
echo ""

streamlit run app.py --server.port 9501
