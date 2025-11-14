#!/bin/bash
# API Governance Checklist - Pre-commit validation
# Validates API contracts, census data, and governance compliance

set -e  # Exit on first error

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

echo "=========================================="
echo "API Governance Checklist"
echo "=========================================="
echo ""

# Colors for output
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

ERRORS=0

# Function to print success
print_success() {
    echo -e "${GREEN}[PASS]${NC} $1"
}

# Function to print error
print_error() {
    echo -e "${RED}[FAIL]${NC} $1"
    ((ERRORS++))
}

# Function to print warning
print_warning() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

# Check 1: Contracts directory exists
echo "1. Checking contracts directory..."
if [ -d "$PROJECT_ROOT/contracts" ]; then
    CONTRACT_COUNT=$(find "$PROJECT_ROOT/contracts" -name "*.yaml" | wc -l)
    if [ "$CONTRACT_COUNT" -ge 5 ]; then
        print_success "Found $CONTRACT_COUNT OpenAPI contracts across all services"
    else
        print_error "Only $CONTRACT_COUNT contracts found (minimum: 5)"
    fi
else
    print_error "Contracts directory not found"
fi

# Check 2: API Registry exists
echo "2. Checking API Registry..."
if [ -f "$PROJECT_ROOT/governance/API_REGISTRY.csv" ]; then
    REGISTRY_COUNT=$(tail -n +2 "$PROJECT_ROOT/governance/API_REGISTRY.csv" | wc -l)
    if [ "$REGISTRY_COUNT" -ge 5 ]; then
        print_success "API Registry has $REGISTRY_COUNT endpoints"
    else
        print_error "API Registry has only $REGISTRY_COUNT endpoints (minimum: 5)"
    fi
else
    print_error "API Registry not found at governance/API_REGISTRY.csv"
fi

# Check 3: Backend Census exists
echo "3. Checking Backend Census..."
if [ -f "$PROJECT_ROOT/governance/API_CENSUS_BACKEND.csv" ]; then
    BACKEND_COUNT=$(tail -n +2 "$PROJECT_ROOT/governance/API_CENSUS_BACKEND.csv" | wc -l)
    print_success "Backend census has $BACKEND_COUNT endpoints"
else
    print_warning "Backend census not found (run Phase 0 if needed)"
fi

# Check 4: Frontend Census exists
echo "4. Checking Frontend Census..."
if [ -f "$PROJECT_ROOT/governance/API_CENSUS_FRONTEND.csv" ]; then
    FRONTEND_COUNT=$(tail -n +2 "$PROJECT_ROOT/governance/API_CENSUS_FRONTEND.csv" | wc -l)
    print_success "Frontend census has $FRONTEND_COUNT API calls"
else
    print_warning "Frontend census not found (run Phase 0 if needed)"
fi

# Check 5: External Services Inventory exists
echo "5. Checking External Services Inventory..."
if [ -f "$PROJECT_ROOT/governance/EXTERNAL_SERVICES_INVENTORY.csv" ]; then
    SERVICES_COUNT=$(tail -n +2 "$PROJECT_ROOT/governance/EXTERNAL_SERVICES_INVENTORY.csv" | wc -l)
    print_success "External services inventory has $SERVICES_COUNT services"
else
    print_warning "External services inventory not found (run Phase 0 if needed)"
fi

# Check 6: Auth Map exists
echo "6. Checking Authentication Map..."
if [ -f "$PROJECT_ROOT/governance/AUTH_MAP.csv" ]; then
    AUTH_COUNT=$(tail -n +2 "$PROJECT_ROOT/governance/AUTH_MAP.csv" | wc -l)
    print_success "Auth map has $AUTH_COUNT mechanisms"
else
    print_warning "Auth map not found (run Phase 0 if needed)"
fi

# Check 7: Contract validation tests pass (if pytest available)
echo "7. Running contract validation tests..."
if command -v pytest &> /dev/null; then
    cd "$PROJECT_ROOT/backend"
    if pytest ../tests/test_phase1_api_contracts.py -q --tb=no 2>/dev/null; then
        print_success "Contract validation tests passed"
    else
        print_error "Contract validation tests failed"
    fi
    cd "$PROJECT_ROOT"
else
    print_warning "pytest not available, skipping test validation"
fi

# Check 8: YAML syntax validation for contracts
echo "8. Validating contract YAML syntax..."
if command -v python &> /dev/null; then
    cd "$PROJECT_ROOT"
    if python -c "import yaml; from pathlib import Path; [yaml.safe_load(open(f)) for f in Path('contracts/governance').rglob('*.yaml')]" 2>/dev/null; then
        YAML_COUNT=$(find contracts/governance -name "*.yaml" | wc -l)
        print_success "All $YAML_COUNT contract YAML files are valid"
    else
        print_error "YAML validation failed"
    fi
else
    print_warning "Python not available, skipping YAML validation"
fi
# Summary
echo ""
echo "=========================================="
echo "Governance Checklist Summary"
echo "=========================================="

if [ $ERRORS -eq 0 ]; then
    echo -e "${GREEN}All checks passed!${NC}"
    echo ""
    echo "Compliance Status:"
    echo "  - HIPAA 45 CFR 164.312(b): DOCUMENTED"
    echo "  - SOC2 CC6.6: DOCUMENTED"
    echo "  - SOC2 CC7.2: DOCUMENTED"
    exit 0
else
    echo -e "${RED}$ERRORS check(s) failed${NC}"
    echo ""
    echo "Please fix the errors above before committing."
    exit 1
fi
