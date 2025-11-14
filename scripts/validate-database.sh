#!/bin/bash
# Database Schema Validation Script
# Session: 20251113-030517
# Validates Alembic version and schema integrity

echo "🔍 Validating CredentialMate Database..."
echo ""

ERRORS=0

# Check Alembic version
echo "📌 Checking Alembic version..."
CURRENT_VERSION=$(docker exec credentialmate-backend alembic current 2>&1 | grep -o '[a-f0-9]\{12\}' | head -1)
EXPECTED_VERSION="7f8a1c2d3e4f"

if [ "$CURRENT_VERSION" = "$EXPECTED_VERSION" ]; then
    echo "✅ Alembic version correct: $CURRENT_VERSION"
else
    echo "❌ Alembic version incorrect!"
    echo "   Current: $CURRENT_VERSION"
    echo "   Expected: $EXPECTED_VERSION"
    ERRORS=$((ERRORS + 1))
fi

# Check table count
echo ""
echo "📊 Checking database tables..."
TABLE_COUNT=$(docker exec credentialmate-postgres psql -U credentialmate -d credentialmate_dev -t -c "SELECT COUNT(*) FROM information_schema.tables WHERE table_schema = 'public' AND table_type = 'BASE TABLE';" | tr -d ' ')

if [ "$TABLE_COUNT" = "18" ]; then
    echo "✅ Table count correct: 18 tables"
else
    echo "❌ Table count incorrect: $TABLE_COUNT (expected 18)"
    ERRORS=$((ERRORS + 1))
fi

# Run Alembic check
echo ""
echo "🔍 Running Alembic schema check..."
docker exec credentialmate-backend alembic check > /dev/null 2>&1
if [ $? -eq 0 ]; then
    echo "✅ Alembic check passed - no schema drift"
else
    echo "❌ Alembic check failed - schema drift detected"
    ERRORS=$((ERRORS + 1))
fi

echo ""
if [ $ERRORS -eq 0 ]; then
    echo "✅ Database validation complete - all checks passed!"
    exit 0
else
    echo "❌ Found $ERRORS error(s)"
    exit 1
fi
