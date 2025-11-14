# CredentialMate Dashboard Auto-Start Script for Windows
# This script launches the Streamlit dashboard on system startup

# IMMUTABLE CONFIGURATION - DO NOT MODIFY
$ProjectPath = "C:\Users\mylai\OneDrive - Delightful Healthcare\CredentialMate\local_dashboard"
$AppFile = "app.py"
$Port = 9501  # Permanent port for CredentialMate Dashboard - DO NOT CHANGE

# Change to project directory
Set-Location -Path $ProjectPath

# Log file
$LogFile = Join-Path $ProjectPath "logs\dashboard_startup.log"
$LogDir = Split-Path $LogFile -Parent
if (-not (Test-Path $LogDir)) {
    New-Item -ItemType Directory -Path $LogDir -Force | Out-Null
}

# Function to log messages
function Write-Log {
    param($Message)
    $Timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    "$Timestamp - $Message" | Out-File -FilePath $LogFile -Append
}

Write-Log "Starting CredentialMate Dashboard..."

# Check if Python is installed
try {
    $PythonVersion = python --version 2>&1
    Write-Log "Python detected: $PythonVersion"
} catch {
    Write-Log "ERROR: Python not found. Please install Python."
    exit 1
}

# Check if virtual environment exists
$VenvPath = Join-Path $ProjectPath "venv"
if (Test-Path $VenvPath) {
    Write-Log "Activating virtual environment..."
    & "$VenvPath\Scripts\Activate.ps1"
} else {
    Write-Log "WARNING: Virtual environment not found. Using system Python."
}

# Check if Streamlit is installed
try {
    $StreamlitVersion = streamlit --version 2>&1
    Write-Log "Streamlit detected: $StreamlitVersion"
} catch {
    Write-Log "ERROR: Streamlit not found. Installing dependencies..."
    pip install -r requirements.txt
}

# Kill any existing Streamlit processes on the same port
$ExistingProcess = Get-NetTCPConnection -LocalPort $Port -ErrorAction SilentlyContinue
if ($ExistingProcess) {
    Write-Log "Port $Port is in use. Stopping existing process..."
    Stop-Process -Id $ExistingProcess.OwningProcess -Force -ErrorAction SilentlyContinue
    Start-Sleep -Seconds 2
}

# Start Streamlit dashboard
Write-Log "Launching dashboard on port $Port..."
try {
    Start-Process -FilePath "streamlit" -ArgumentList "run", $AppFile, "--server.port", $Port, "--server.headless", "true" -WindowStyle Hidden -WorkingDirectory $ProjectPath
    Write-Log "Dashboard started successfully!"
    Write-Log "Access at: http://localhost:$Port"
} catch {
    Write-Log "ERROR: Failed to start dashboard: $_"
    exit 1
}

# Wait a moment and verify it's running
Start-Sleep -Seconds 5
$Running = Get-NetTCPConnection -LocalPort $Port -ErrorAction SilentlyContinue
if ($Running) {
    Write-Log "Dashboard is running and accessible."
} else {
    Write-Log "WARNING: Dashboard may not have started correctly."
}
