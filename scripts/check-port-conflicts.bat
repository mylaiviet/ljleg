@echo off
REM CredentialMate Port Conflict Detection Script
REM Checks for conflicting services on PostgreSQL port 5432
REM Author: Claude Code (Sonnet 4.5)
REM Date: 2025-11-10
REM Related: ISSUE-025, KB-039

echo ========================================
echo CredentialMate Port Conflict Checker
echo ========================================
echo.

echo Checking for services on port 5432...
echo.

REM Get all processes listening on port 5432
netstat -ano | findstr :5432 > temp_ports.txt

REM Count how many lines (each line = one connection/process)
for /f %%a in ('type temp_ports.txt ^| find /c /v ""') do set COUNT=%%a

if %COUNT% EQU 0 (
    echo [OK] No services detected on port 5432
    echo.
    del temp_ports.txt
    exit /b 0
)

echo [WARNING] Detected services on port 5432:
type temp_ports.txt
echo.

REM Extract unique PIDs
echo Identifying processes:
for /f "tokens=5" %%a in ('type temp_ports.txt') do (
    tasklist /FI "PID eq %%a" 2>nul | find "postgres.exe" >nul
    if not errorlevel 1 (
        echo [CONFLICT] Native Windows PostgreSQL detected ^(PID: %%a^)
        echo.
        echo This will cause Docker PostgreSQL connection failures!
        echo.
        echo SOLUTION:
        echo 1. Open Windows Services ^(services.msc^)
        echo 2. Find 'postgresql-x64-17' service
        echo 3. Right-click -^> Properties -^> Startup type: Manual
        echo 4. Click Stop
        echo 5. Restart this script to verify
        echo.
        del temp_ports.txt
        exit /b 1
    )

    tasklist /FI "PID eq %%a" 2>nul | find "docker" >nul
    if not errorlevel 1 (
        echo [OK] Docker PostgreSQL container detected ^(PID: %%a^)
    )
)

del temp_ports.txt
echo.
echo ========================================
exit /b 0
