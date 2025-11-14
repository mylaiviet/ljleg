#!/bin/bash

##############################################################################
# Daily Cleanup Script for Expired JWT Tokens (HIPAA-005)
#
# Purpose:
#   Remove expired tokens from the token_blacklist table to prevent
#   unbounded database growth. Tokens are only kept while they might
#   still be used. Once expired, they serve no purpose and can be deleted.
#
# Schedule:
#   Run daily via cron at 2:00 AM (low traffic time)
#   Cron: 0 2 * * * /path/to/cleanup-expired-tokens.sh
#
# HIPAA Compliance:
#   - HIPAA-005: Token Revocation & Session Timeout
#   - 45 CFR 164.308(a)(5)(ii)(D): Automatic Logoff
#   - Maintains blacklist performance (<5ms lookup requirement)
#
# Performance Impact:
#   - DELETE operation on indexed table
#   - Expected: <1 second for typical daily volume (hundreds of tokens)
#   - Uses WHERE clause on indexed expires_at column for efficiency
#
# Dependencies:
#   - PostgreSQL database with token_blacklist table
#   - psql command-line tool
#   - DATABASE_URL environment variable or .env file
#
# Exit Codes:
#   0 - Success
#   1 - Database connection failure
#   2 - Configuration error (missing DATABASE_URL)
#   3 - DELETE operation failed
#
# Author: Agent 3 (Audit & Security)
# Task: C2 - Token Revocation & Session Timeout
# Date: 2025-11-11
##############################################################################

set -e  # Exit on error
set -u  # Exit on undefined variable
set -o pipefail  # Exit on pipe failure

# Script directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

# Load environment variables
if [ -f "$PROJECT_ROOT/backend/.env" ]; then
    export $(grep -v '^#' "$PROJECT_ROOT/backend/.env" | xargs)
fi

# Configuration
DATABASE_URL="${DATABASE_URL:-}"
LOG_FILE="${LOG_FILE:-$PROJECT_ROOT/logs/token-cleanup.log}"
DRY_RUN="${DRY_RUN:-false}"  # Set to "true" for testing

# Logging functions
log() {
    echo "[$(date +'%Y-%m-%d %H:%M:%S')] $1" | tee -a "$LOG_FILE"
}

error() {
    echo "[$(date +'%Y-%m-%d %H:%M:%S')] ERROR: $1" | tee -a "$LOG_FILE" >&2
}

# Validate configuration
if [ -z "$DATABASE_URL" ]; then
    error "DATABASE_URL is not set. Please set it in .env file or environment."
    exit 2
fi

# Create log directory if it doesn't exist
mkdir -p "$(dirname "$LOG_FILE")"

log "========================================"
log "Token Blacklist Cleanup - Started"
log "========================================"

# Count expired tokens before cleanup
log "Counting expired tokens..."
EXPIRED_COUNT=$(psql "${DATABASE_URL}" -t -c "SELECT COUNT(*) FROM token_blacklist WHERE expires_at < NOW();" 2>&1)

if [ $? -ne 0 ]; then
    error "Failed to count expired tokens: $EXPIRED_COUNT"
    exit 1
fi

# Trim whitespace
EXPIRED_COUNT=$(echo "$EXPIRED_COUNT" | xargs)

log "Found $EXPIRED_COUNT expired tokens to delete"

if [ "$EXPIRED_COUNT" -eq 0 ]; then
    log "No expired tokens to clean up. Exiting."
    exit 0
fi

# Delete expired tokens
if [ "$DRY_RUN" = "true" ]; then
    log "DRY RUN: Would delete $EXPIRED_COUNT expired tokens"
    log "DRY RUN: SQL: DELETE FROM token_blacklist WHERE expires_at < NOW();"
else
    log "Deleting expired tokens..."

    DELETE_RESULT=$(psql "${DATABASE_URL}" -c "DELETE FROM token_blacklist WHERE expires_at < NOW();" 2>&1)

    if [ $? -ne 0 ]; then
        error "Failed to delete expired tokens: $DELETE_RESULT"
        exit 3
    fi

    log "Successfully deleted $EXPIRED_COUNT expired tokens"
fi

# Count remaining tokens
log "Counting remaining tokens..."
REMAINING_COUNT=$(psql "${DATABASE_URL}" -t -c "SELECT COUNT(*) FROM token_blacklist;" 2>&1)

if [ $? -ne 0 ]; then
    error "Failed to count remaining tokens: $REMAINING_COUNT"
    exit 1
fi

# Trim whitespace
REMAINING_COUNT=$(echo "$REMAINING_COUNT" | xargs)

log "Remaining tokens in blacklist: $REMAINING_COUNT"

# Analyze table for query optimization (PostgreSQL)
log "Analyzing token_blacklist table for query optimization..."
ANALYZE_RESULT=$(psql "${DATABASE_URL}" -c "ANALYZE token_blacklist;" 2>&1)

if [ $? -ne 0 ]; then
    error "Failed to analyze table: $ANALYZE_RESULT"
    # Non-fatal - continue
else
    log "Table analysis complete"
fi

# Performance check: Verify blacklist lookup is still fast
log "Performance check: Testing blacklist lookup speed..."
PERF_START=$(date +%s%3N)  # milliseconds
PERF_TEST=$(psql "${DATABASE_URL}" -t -c "SELECT COUNT(*) FROM token_blacklist WHERE token_jti = 'performance-test-jti';" 2>&1)
PERF_END=$(date +%s%3N)
PERF_DURATION=$((PERF_END - PERF_START))

if [ $? -ne 0 ]; then
    error "Performance test failed: $PERF_TEST"
else
    log "Blacklist lookup performance: ${PERF_DURATION}ms (target: <5ms)"

    if [ "$PERF_DURATION" -gt 5 ]; then
        log "WARNING: Blacklist lookup slower than target (5ms). Consider adding more indexes or scaling database."
    fi
fi

# Cleanup statistics
log "========================================"
log "Cleanup Summary:"
log "- Expired tokens deleted: $EXPIRED_COUNT"
log "- Remaining tokens: $REMAINING_COUNT"
log "- Blacklist lookup performance: ${PERF_DURATION}ms"
log "========================================"
log "Token Blacklist Cleanup - Completed Successfully"
log "========================================"

exit 0
