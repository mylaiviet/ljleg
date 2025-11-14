#!/bin/bash
# Quick test runner for CME Requirements API tests
# Usage: ./run_cme_tests.sh [options]

echo "=========================================="
echo "CME Requirements API Test Suite"
echo "=========================================="
echo ""

# Default: Run all tests
if [ -z "$1" ]; then
    echo "Running all CME requirements tests..."
    pytest tests/test_cme_requirements_api.py -v --tb=short
else
    case "$1" in
        "smoke")
            echo "Running smoke tests only..."
            pytest tests/test_cme_requirements_api.py -k "success or list_all" -v
            ;;
        "endpoints")
            echo "Running endpoint tests..."
            pytest tests/test_cme_requirements_api.py::TestListStatesEndpoint -v
            pytest tests/test_cme_requirements_api.py::TestGetStateDetailsEndpoint -v
            pytest tests/test_cme_requirements_api.py::TestContentRequirementsEndpoint -v
            pytest tests/test_cme_requirements_api.py::TestExemptionsEndpoint -v
            pytest tests/test_cme_requirements_api.py::TestSpecialRequirementsEndpoint -v
            pytest tests/test_cme_requirements_api.py::TestBoardContactsEndpoint -v
            pytest tests/test_cme_requirements_api.py::TestStatisticsEndpoint -v
            ;;
        "csv")
            echo "Running CSV export tests..."
            pytest tests/test_cme_requirements_api.py::TestCSVExports -v
            ;;
        "performance")
            echo "Running performance tests..."
            pytest tests/test_cme_requirements_api.py::TestPerformance -v
            ;;
        "coverage")
            echo "Running with coverage report..."
            pytest tests/test_cme_requirements_api.py \
                --cov=app.routers.cme_requirements \
                --cov-report=html \
                --cov-report=term \
                -v
            echo ""
            echo "Coverage report generated in htmlcov/index.html"
            ;;
        "fast")
            echo "Running fast tests only (no performance)..."
            pytest tests/test_cme_requirements_api.py \
                -v --tb=short \
                -k "not performance"
            ;;
        *)
            echo "Unknown option: $1"
            echo ""
            echo "Available options:"
            echo "  (none)       - Run all tests"
            echo "  smoke        - Run smoke tests only"
            echo "  endpoints    - Run all endpoint tests"
            echo "  csv          - Run CSV export tests"
            echo "  performance  - Run performance benchmarks"
            echo "  coverage     - Run with coverage report"
            echo "  fast         - Run all except performance tests"
            exit 1
            ;;
    esac
fi

echo ""
echo "=========================================="
echo "Test run complete"
echo "=========================================="
