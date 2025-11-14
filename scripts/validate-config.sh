#!/bin/bash
# Configuration Validation Script
# Session: 20251113-030517
# Validates port consistency across all configuration files

echo "🔍 Validating CredentialMate Configuration..."
echo ""

ERRORS=0

# Expected values
EXPECTED_BACKEND_PORT="8001"
EXPECTED_DB_PORT="5435"

# Check docker-compose.yml backend port
BACKEND_PORT=$(grep -A 2 'container_name: credentialmate-backend' docker-compose.yml | grep 'ports:' -A 1 | grep -o '[0-9]*:8000' | cut -d: -f1)
echo "Backend port in docker-compose: $BACKEND_PORT"

# Check docker-compose.yml postgres port
POSTGRES_PORT=$(grep -A 2 'container_name: credentialmate-postgres' docker-compose.yml | grep 'ports:' -A 1 | grep -o '[0-9]*:5432' | cut -d: -f1)
echo "PostgreSQL port in docker-compose: $POSTGRES_PORT"

# Check docker-compose frontend env
COMPOSE_API_PORT=$(grep 'NEXT_PUBLIC_API_URL' docker-compose.yml | grep -o 'localhost:[0-9]*' | cut -d: -f2)
echo "Frontend API URL in docker-compose: $COMPOSE_API_PORT"

echo ""
if [ "$BACKEND_PORT" = "$EXPECTED_BACKEND_PORT" ] && [ "$COMPOSE_API_PORT" = "$EXPECTED_BACKEND_PORT" ]; then
    echo "✅ Backend ports match ($EXPECTED_BACKEND_PORT)"
else
    echo "❌ Backend port mismatch!"
    ERRORS=$((ERRORS + 1))
fi

if [ "$POSTGRES_PORT" = "$EXPECTED_DB_PORT" ]; then
    echo "✅ Database port correct ($EXPECTED_DB_PORT)"
else
    echo "❌ Database port mismatch!"
    ERRORS=$((ERRORS + 1))
fi

echo ""
if [ $ERRORS -eq 0 ]; then
    echo "✅ All configurations valid!"
    exit 0
else
    echo "❌ Found $ERRORS configuration error(s)"
    exit 1
fi
