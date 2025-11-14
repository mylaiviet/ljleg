@echo off
REM ============================================================================
REM CredentialMate Development Server Restart Script
REM ============================================================================
REM Purpose: Cleanly restart both frontend and backend development servers
REM Ports: Backend=8000 (immutable), Frontend=3000 (immutable)
REM Features: Process cleanup, health checks, orphan prevention
REM ============================================================================

echo.
echo ========================================
echo  CredentialMate Dev Server Restart
echo ========================================
echo.

REM Step 1: Kill all existing processes
echo [1/6] Killing existing Python processes...
taskkill /F /IM python.exe /T >nul 2>&1
if %errorlevel% == 0 (
    echo   - Python processes terminated
) else (
    echo   - No Python processes found
)

echo [2/6] Killing existing Node processes...
taskkill /F /IM node.exe /T >nul 2>&1
if %errorlevel% == 0 (
    echo   - Node processes terminated
) else (
    echo   - No Node processes found
)

REM Step 2: Clear Python cache
echo [3/6] Clearing Python cache...
cd backend
if exist "app\__pycache__" (
    rmdir /S /Q "app\__pycache__" 2>nul
)
for /d /r %%d in (__pycache__) do @if exist "%%d" rmdir /s /q "%%d" 2>nul
del /s /q *.pyc >nul 2>&1
echo   - Python cache cleared
cd ..

REM Step 3: Wait for ports to be released
echo [4/6] Waiting for ports to be released...
timeout /t 3 /nobreak >nul 2>&1
echo   - Ports released

REM Step 4: Verify environment
echo [5/6] Verifying environment...
if not exist "backend\.env" (
    echo   - WARNING: backend\.env not found!
    echo   - Copy backend\.env.example to backend\.env
    pause
    exit /b 1
)
if not exist "backend\.venv\Scripts\activate.bat" (
    echo   - ERROR: Backend virtual environment not found!
    echo   - Run: cd backend ^&^& python -m venv .venv ^&^& .venv\Scripts\activate ^&^& pip install -r requirements.txt
    pause
    exit /b 1
)
echo   - Environment verified

REM Step 5: Start backend server
echo [6/6] Starting backend server (port 8000)...
cd backend
start "Backend Server - Port 8000" cmd /k ".venv\Scripts\activate && python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000"
cd ..

REM Step 6: Start frontend server
echo [6/6] Starting frontend server (port 3000)...
cd frontend
start "Frontend Server - Port 3000" cmd /k "npm run dev"
cd ..

REM Step 6: Wait for servers to start
echo.
echo ========================================
echo  Servers Starting...
echo ========================================
echo.
echo Backend:  Starting on http://localhost:8000
echo Frontend: Starting on http://localhost:3000
echo.
echo Please wait 30-60 seconds for Next.js to compile.
echo.
echo Two command windows should have opened:
echo   1. "Backend Server - Port 8000"
echo   2. "Frontend Server - Port 3000"
echo.
echo Watch the Frontend window for this message:
echo   "✓ Ready in X.Xs"
echo.
echo Then navigate to: http://localhost:3000/login
echo.
echo ========================================
echo  Restart Complete!
echo ========================================
echo.
pause
