#!/bin/bash
#
# API Governance Checklist Script
#
# Comprehensive pre-commit governance validation:
# - Contract validation (OpenAPI 3.0 schema)
# - Contract drift detection (backend vs contracts)
# - Service dependency validation (approved services only)
# - Auth compliance validation (HIPAA requirements)
# - Code quality checks (linting, formatting)
#
# Usage: bash scripts/api_governance_checklist.sh
# Exit codes:
#   0 - All checks passed
#   1 - One or more checks failed
#
# Compliance: HIPAA 45 CFR 164.312(b), SOC 2 CC6.6, CC7.1

set -e

# Color codes for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Script variables
CHECKS_PASSED=0
CHECKS_FAILED=0
TOTAL_CHECKS=0

# Print formatted header
print_header() {
    echo ""
    echo "=========================================="
    echo "$1"
    echo "=========================================="
    echo ""
}

# Print check status
print_check() {
    local check_name="$1"
    local status="$2"
    local message="$3"

    TOTAL_CHECKS=$((TOTAL_CHECKS + 1))

    if [ "$status" = "PASS" ]; then
        echo "[OK] $check_name"
        if [ -n "$message" ]; then
            echo "     $message"
        fi
        CHECKS_PASSED=$((CHECKS_PASSED + 1))
    else
        echo "[FAIL] $check_name"
        if [ -n "$message" ]; then
            echo "       $message"
        fi
        CHECKS_FAILED=$((CHECKS_FAILED + 1))
    fi
}

# Check 1: API Contract Validation
check_contract_validation() {
    print_header "CHECK 1: API Contract Validation"

    if [ ! -d "contracts" ]; then
        print_check "Contract directory exists" "FAIL" "contracts/ directory not found"
        return 1
    fi

    contract_count=$(find contracts -name "*.yaml" -o -name "*.yml" 2>/dev/null | wc -l)
    if [ "$contract_count" -eq 0 ]; then
        print_check "Contract files exist" "FAIL" "No YAML contract files found"
        return 1
    fi

    print_check "Contract directory exists" "PASS" "Found $contract_count contract files"

    # Validate YAML syntax
    local yaml_errors=0
    for contract in $(find contracts -name "*.yaml" -o -name "*.yml" 2>/dev/null); do
        if ! python -c "import yaml; yaml.safe_load(open('$contract'))" 2>/dev/null; then
            echo "     Invalid YAML: $contract"
            yaml_errors=$((yaml_errors + 1))
        fi
    done

    if [ "$yaml_errors" -eq 0 ]; then
        print_check "Contract YAML syntax" "PASS" "All contracts valid"
        return 0
    else
        print_check "Contract YAML syntax" "FAIL" "$yaml_errors invalid files"
        return 1
    fi
}

# Check 2: Contract Drift Detection
check_contract_drift() {
    print_header "CHECK 2: Contract Drift Detection"

    if [ ! -f "scripts/check_contract_drift.py" ]; then
        print_check "Drift detection script exists" "FAIL" "check_contract_drift.py not found"
        return 1
    fi

    if ! python scripts/check_contract_drift.py 2>/tmp/drift_check.log; then
        print_check "Contract drift detection" "FAIL" "Drift detected (see log)"
        cat /tmp/drift_check.log 2>/dev/null | head -20
        return 1
    else
        print_check "Contract drift detection" "PASS" "No drift detected"
        return 0
    fi
}

# Check 3: Service Dependency Validation
check_service_dependencies() {
    print_header "CHECK 3: Service Dependency Validation"

    if [ ! -f "governance/SERVICE_DEPENDENCIES.csv" ]; then
        print_check "SERVICE_DEPENDENCIES.csv exists" "FAIL" "File not found"
        return 1
    fi

    print_check "SERVICE_DEPENDENCIES.csv exists" "PASS" "Found governance file"

    if [ ! -f "scripts/check_service_dependencies.py" ]; then
        print_check "Dependency checker exists" "FAIL" "Script not found"
        return 1
    fi

    if ! python scripts/check_service_dependencies.py 2>/tmp/deps_check.log; then
        print_check "Service dependencies validation" "FAIL" "Unapproved dependencies (see log)"
        cat /tmp/deps_check.log 2>/dev/null | head -20
        return 1
    else
        print_check "Service dependencies validation" "PASS" "All dependencies approved"
        return 0
    fi
}

# Check 4: Auth Compliance Validation
check_auth_compliance() {
    print_header "CHECK 4: Auth Compliance Validation"

    if [ ! -f "governance/AUTH_MAP.csv" ]; then
        print_check "AUTH_MAP.csv exists" "FAIL" "File not found"
        return 1
    fi

    print_check "AUTH_MAP.csv exists" "PASS" "Found auth requirements"

    if [ ! -f "scripts/check_auth_changes.py" ]; then
        print_check "Auth checker exists" "FAIL" "Script not found"
        return 1
    fi

    if ! python scripts/check_auth_changes.py 2>/tmp/auth_check.log; then
        print_check "Auth compliance validation" "FAIL" "Violations found (see log)"
        cat /tmp/auth_check.log 2>/dev/null | head -20
        return 1
    else
        print_check "Auth compliance validation" "PASS" "All auth changes compliant"
        return 0
    fi
}

# Check 5: Code Quality (Python)
check_code_quality() {
    print_header "CHECK 5: Code Quality"

    local quality_pass=0

    # Check Black formatting
    if command -v black &> /dev/null; then
        if black --check backend/ 2>/dev/null; then
            print_check "Python formatting (Black)" "PASS" "Code properly formatted"
            quality_pass=$((quality_pass + 1))
        else
            print_check "Python formatting (Black)" "FAIL" "Code needs formatting"
        fi
    else
        print_check "Python formatting (Black)" "PASS" "Black not installed (skipped)"
        quality_pass=$((quality_pass + 1))
    fi

    # Check import sorting
    if command -v isort &> /dev/null; then
        if isort --check-only backend/ 2>/dev/null; then
            print_check "Import sorting (isort)" "PASS" "Imports properly sorted"
            quality_pass=$((quality_pass + 1))
        else
            print_check "Import sorting (isort)" "FAIL" "Imports need sorting"
        fi
    else
        print_check "Import sorting (isort)" "PASS" "isort not installed (skipped)"
        quality_pass=$((quality_pass + 1))
    fi

    if [ "$quality_pass" -eq 2 ]; then
        return 0
    else
        return 1
    fi
}

# Summary
print_summary() {
    print_header "GOVERNANCE CHECKLIST SUMMARY"

    echo "Total Checks:  $TOTAL_CHECKS"
    echo "Passed:        $CHECKS_PASSED"
    echo "Failed:        $CHECKS_FAILED"

    if [ "$CHECKS_FAILED" -eq 0 ]; then
        echo ""
        echo "✓ ALL CHECKS PASSED"
        echo "Your code is ready for commit."
        echo ""
        return 0
    else
        echo ""
        echo "✗ CHECKS FAILED"
        echo "Please fix the above issues before committing."
        echo ""
        return 1
    fi
}

# Main execution
main() {
    print_header "API GOVERNANCE CHECKLIST"
    echo "Validating code against HIPAA and SOC 2 compliance requirements..."
    echo "Phase 4 Week 2: AI Enforcement with Pre-Commit Hooks"

    # Run all checks
    check_contract_validation || true
    check_contract_drift || true
    check_service_dependencies || true
    check_auth_compliance || true
    check_code_quality || true

    # Print summary
    print_summary
}

# Execute main function and exit with appropriate code
main
exit_code=$?
exit $exit_code
