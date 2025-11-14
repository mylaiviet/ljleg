@echo off
REM CredentialMate Dashboard Quick Start Script for Windows

echo Starting CredentialMate Dashboard...
echo.

cd /d "%~dp0"

REM Activate virtual environment if it exists
if exist "venv\Scripts\activate.bat" (
    call venv\Scripts\activate.bat
) else (
    echo WARNING: Virtual environment not found. Using system Python.
)

REM Start Streamlit on permanent port 9501
echo Dashboard starting at http://localhost:9501
echo.
echo Press Ctrl+C to stop the dashboard
echo.

streamlit run app.py --server.port 9501

pause
