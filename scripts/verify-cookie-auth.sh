#!/bin/bash

#
# Pre-commit hook: Verify Cookie-Based Authentication Pattern
#
# This script enforces secure httpOnly cookie-based authentication
# and prevents accidental regressions to Bearer token anti-patterns.
#
# It checks for:
# 1. No "Authorization: Bearer" patterns in frontend code
# 2. No "localStorage.getItem('access_token')" patterns
# 3. All fetch calls include "credentials: 'include'"
# 4. No hardcoded API URLs (should use env variables)
#
# Author: Claude Code
# Session: 20251112-120000
# Task: UPLOAD-AUTH-005 (Permanent Guardrail)
# HIPAA Compliance: 45 CFR 164.312(e)(1) - Secure authentication patterns
#

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

# Color codes for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Flags to track violations
VIOLATIONS=0

echo "🔐 Verifying Cookie-Based Authentication Pattern..."
echo "=================================================="

# ============================================================================
# CHECK 1: No Bearer tokens in frontend code
# ============================================================================
echo ""
echo "📋 CHECK 1: Scanning for Bearer token anti-patterns..."

BEARER_FILES=$(find "$PROJECT_ROOT/frontend" \
  -type f \( -name "*.ts" -o -name "*.tsx" -o -name "*.js" -o -name "*.jsx" \) \
  ! -path "*/node_modules/*" \
  ! -path "*/.next/*" \
  ! -path "*/dist/*" \
  -exec grep -l "Authorization.*Bearer\|Authorization: \`Bearer" {} \; 2>/dev/null || true)

if [ -n "$BEARER_FILES" ]; then
  echo -e "${RED}✗ VIOLATION: Found Bearer token patterns in frontend code:${NC}"
  echo "$BEARER_FILES" | while read -r file; do
    echo "  - $file"
    grep -n "Authorization.*Bearer" "$file" | head -3
  done
  ((VIOLATIONS++))
else
  echo -e "${GREEN}✓ PASS: No Bearer token patterns found${NC}"
fi

# ============================================================================
# CHECK 2: No localStorage access token retrieval
# ============================================================================
echo ""
echo "📋 CHECK 2: Scanning for localStorage token access..."

LOCALSTORAGE_FILES=$(find "$PROJECT_ROOT/frontend" \
  -type f \( -name "*.ts" -o -name "*.tsx" \) \
  ! -path "*/node_modules/*" \
  ! -path "*/.next/*" \
  ! -path "*/__tests__/*" \
  -exec grep -l "localStorage.*access_token\|getItem.*access_token" {} \; 2>/dev/null || true)

if [ -n "$LOCALSTORAGE_FILES" ]; then
  echo -e "${RED}✗ VIOLATION: Found localStorage access_token retrieval:${NC}"
  echo "$LOCALSTORAGE_FILES" | while read -r file; do
    echo "  - $file"
    grep -n "localStorage.*access_token" "$file" | head -2
  done
  ((VIOLATIONS++))
else
  echo -e "${GREEN}✓ PASS: No localStorage token access found${NC}"
fi

# ============================================================================
# CHECK 3: Verify fetch calls include credentials
# ============================================================================
echo ""
echo "📋 CHECK 3: Verifying authenticated fetch calls use credentials..."

# This is a soft check - we look for fetch calls that might need credentials
FETCH_FILES=$(find "$PROJECT_ROOT/frontend/hooks" "$PROJECT_ROOT/frontend/lib" \
  -type f \( -name "*.ts" -o -name "*.tsx" \) \
  ! -path "*/node_modules/*" \
  ! -path "*/__tests__/*" \
  -exec grep -l "await fetch\|fetch(" {} \; 2>/dev/null || true)

MISSING_CREDENTIALS=0
if [ -n "$FETCH_FILES" ]; then
  while read -r file; do
    # Check if file has fetch without credentials in same scope
    if grep -q "await fetch\|fetch(" "$file"; then
      # Extract fetch calls and check if credentials: 'include' is present nearby
      if ! grep -A2 "fetch(" "$file" | grep -q "credentials.*include"; then
        # Check if this is a test file (test files might not need it)
        if [[ "$file" != *"test"* ]] && [[ "$file" != *"spec"* ]]; then
          # Check if it's using alternative auth like Bearer (which we already checked)
          if ! grep -B2 -A2 "fetch(" "$file" | grep -q "Authorization"; then
            echo -e "${YELLOW}⚠ WARNING: Potential fetch without credentials in $file${NC}"
            ((MISSING_CREDENTIALS++))
          fi
        fi
      fi
    fi
  done <<< "$FETCH_FILES"

  if [ $MISSING_CREDENTIALS -eq 0 ]; then
    echo -e "${GREEN}✓ PASS: Authenticated fetch calls appear to use credentials${NC}"
  else
    echo -e "${YELLOW}⚠ WARNING: Found $MISSING_CREDENTIALS potential issues. Please review.${NC}"
    echo "  Note: If these are public endpoints, you can ignore this warning."
  fi
fi

# ============================================================================
# CHECK 4: No hardcoded API URLs (should use env variables)
# ============================================================================
echo ""
echo "📋 CHECK 4: Scanning for hardcoded API URLs..."

HARDCODED_URLS=$(find "$PROJECT_ROOT/frontend/app" \
  -type f \( -name "*.ts" -o -name "*.tsx" \) \
  ! -path "*/node_modules/*" \
  ! -path "*/.next/*" \
  -exec grep -l 'localhost:8000\|"http://\|"https://' {} \; 2>/dev/null || true)

HARDCODED_COUNT=0
if [ -n "$HARDCODED_URLS" ]; then
  while read -r file; do
    # Check for hardcoded URLs in API calls (not imports or comments)
    if grep -E "fetch\(.*localhost|fetch\(.*\"http" "$file" | grep -qv "NEXT_PUBLIC_API_URL"; then
      echo -e "${YELLOW}⚠ WARNING: Hardcoded URL in $file${NC}"
      grep -n "localhost:8000\|fetch.*\"http" "$file" | head -2
      ((HARDCODED_COUNT++))
    fi
  done <<< "$HARDCODED_URLS"

  if [ $HARDCODED_COUNT -gt 0 ]; then
    echo -e "${RED}✗ VIOLATION: Found $HARDCODED_COUNT files with hardcoded API URLs${NC}"
    ((VIOLATIONS++))
  fi
fi

# ============================================================================
# SUMMARY
# ============================================================================
echo ""
echo "=================================================="
echo ""

if [ $VIOLATIONS -eq 0 ]; then
  echo -e "${GREEN}✓ All authentication pattern checks PASSED${NC}"
  echo ""
  echo "Summary:"
  echo "  ✓ No Bearer token anti-patterns"
  echo "  ✓ No localStorage token access"
  echo "  ✓ Fetch calls use secure patterns"
  echo "  ✓ No hardcoded API URLs"
  echo ""
  exit 0
else
  echo -e "${RED}✗ FAILED: Found $VIOLATIONS critical violation(s)${NC}"
  echo ""
  echo "Fix these issues before committing:"
  echo "  1. Use credentials: 'include' instead of Authorization headers"
  echo "  2. Don't access tokens from localStorage"
  echo "  3. Use environment variables for API URLs"
  echo "  4. Follow HIPAA-008 secure authentication pattern"
  echo ""
  echo "For more information, see: docs/HIPAA-008-SECURITY.md"
  echo ""
  exit 1
fi
