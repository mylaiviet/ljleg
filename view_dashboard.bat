@echo off
REM Quick script to open the latest dashboard in your browser

set DASHBOARD_DIR=docs\reports\metrics
set LATEST_DASHBOARD=

REM Find the latest HTML file
for /f "delims=" %%a in ('dir /b /od "%DASHBOARD_DIR%\*.html" 2^>nul') do set LATEST_DASHBOARD=%%a

if "%LATEST_DASHBOARD%"=="" (
    echo No dashboard found. Generating new one...
    python generate_dashboard.py
    for /f "delims=" %%a in ('dir /b /od "%DASHBOARD_DIR%\*.html" 2^>nul') do set LATEST_DASHBOARD=%%a
)

if not "%LATEST_DASHBOARD%"=="" (
    echo Opening dashboard: %LATEST_DASHBOARD%
    start "" "%DASHBOARD_DIR%\%LATEST_DASHBOARD%"
) else (
    echo Could not find or generate dashboard.
    pause
)
