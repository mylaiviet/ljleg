@echo off
echo Starting PostgreSQL database only...
cd C:\credentialmate
docker-compose up -d postgres
timeout /t 5 /nobreak >nul
docker ps | findstr postgres
echo.
echo Testing database connection on port 5434...
netstat -ano | findstr ":5434"
echo.
echo If you see port 5434 LISTENING above, database is ready!
pause
