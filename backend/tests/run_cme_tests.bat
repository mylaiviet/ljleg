@echo off
REM Quick test runner for CME Requirements API tests (Windows)
REM Usage: run_cme_tests.bat [options]

echo ==========================================
echo CME Requirements API Test Suite
echo ==========================================
echo.

if "%1"=="" (
    echo Running all CME requirements tests...
    pytest tests\test_cme_requirements_api.py -v --tb=short
    goto :end
)

if "%1"=="smoke" (
    echo Running smoke tests only...
    pytest tests\test_cme_requirements_api.py -k "success or list_all" -v
    goto :end
)

if "%1"=="endpoints" (
    echo Running endpoint tests...
    pytest tests\test_cme_requirements_api.py::TestListStatesEndpoint -v
    pytest tests\test_cme_requirements_api.py::TestGetStateDetailsEndpoint -v
    pytest tests\test_cme_requirements_api.py::TestContentRequirementsEndpoint -v
    pytest tests\test_cme_requirements_api.py::TestExemptionsEndpoint -v
    pytest tests\test_cme_requirements_api.py::TestSpecialRequirementsEndpoint -v
    pytest tests\test_cme_requirements_api.py::TestBoardContactsEndpoint -v
    pytest tests\test_cme_requirements_api.py::TestStatisticsEndpoint -v
    goto :end
)

if "%1"=="csv" (
    echo Running CSV export tests...
    pytest tests\test_cme_requirements_api.py::TestCSVExports -v
    goto :end
)

if "%1"=="performance" (
    echo Running performance tests...
    pytest tests\test_cme_requirements_api.py::TestPerformance -v
    goto :end
)

if "%1"=="coverage" (
    echo Running with coverage report...
    pytest tests\test_cme_requirements_api.py --cov=app.routers.cme_requirements --cov-report=html --cov-report=term -v
    echo.
    echo Coverage report generated in htmlcov\index.html
    goto :end
)

if "%1"=="fast" (
    echo Running fast tests only (no performance)...
    pytest tests\test_cme_requirements_api.py -v --tb=short -k "not performance"
    goto :end
)

echo Unknown option: %1
echo.
echo Available options:
echo   (none)       - Run all tests
echo   smoke        - Run smoke tests only
echo   endpoints    - Run all endpoint tests
echo   csv          - Run CSV export tests
echo   performance  - Run performance benchmarks
echo   coverage     - Run with coverage report
echo   fast         - Run all except performance tests
exit /b 1

:end
echo.
echo ==========================================
echo Test run complete
echo ==========================================
