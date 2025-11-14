@echo off
echo ========================================
echo  CredentialMate - Nuke and Rebuild
echo ========================================
echo.

cd C:\credentialmate

echo [1/6] Stopping all Docker containers...
docker-compose down 2>nul
timeout /t 2 /nobreak >nul

echo [2/6] Removing PostgreSQL volume...
docker volume rm credentialmate-postgres-data 2>nul
echo.

echo [3/6] Removing all containers and networks...
docker-compose down -v 2>nul
timeout /t 2 /nobreak >nul

echo [4/6] Building and starting PostgreSQL container...
docker-compose up -d postgres
timeout /t 10 /nobreak >nul

echo [5/6] Checking PostgreSQL status...
docker ps | findstr postgres
echo.

echo [6/6] Testing port 5434...
netstat -ano | findstr ":5434"
echo.

echo ========================================
echo  Database Rebuilt!
echo ========================================
echo.
echo Next steps:
echo 1. Start backend: cd backend ^&^& .venv\Scripts\python.exe -m uvicorn main:app --reload
echo 2. Start frontend: cd frontend ^&^& npm run dev
echo.
pause
