#!/bin/bash
# Integration Verification Script
# Session: 20251113-030517 (Phase 3)
# Verifies end-to-end connectivity and authentication

echo "=== CredentialMate Integration Verification ==="
echo ""

ERRORS=0

# Test 1: Backend health check
echo "1. Backend Health Check..."
HEALTH=$(docker exec credentialmate-backend curl -s http://localhost:8000/health 2>&1)
if echo "$HEALTH" | grep -q "healthy"; then
    echo "   ✅ Backend is healthy"
else
    echo "   ❌ Backend health check failed"
    ERRORS=$((ERRORS + 1))
fi

# Test 2: Frontend can reach backend via Docker network
echo "2. Frontend -> Backend Connectivity..."
FRONTEND_CONN=$(docker exec credentialmate-frontend wget -q -O- --timeout=5 http://credentialmate-backend:8000/health 2>&1)
if echo "$FRONTEND_CONN" | grep -q "healthy"; then
    echo "   ✅ Frontend can reach backend"
else
    echo "   ❌ Frontend cannot reach backend"
    ERRORS=$((ERRORS + 1))
fi

# Test 3: Backend can connect to database
echo "3. Backend -> Database Connectivity..."
DB_CONN=$(docker exec credentialmate-backend psql "postgresql://credentialmate:dev_password_123@credentialmate-postgres:5432/credentialmate_dev" -c "SELECT 1" 2>&1)
if echo "$DB_CONN" | grep -q "1 row"; then
    echo "   ✅ Backend can connect to database"
else
    echo "   ❌ Backend cannot connect to database"
    ERRORS=$((ERRORS + 1))
fi

# Test 4: Admin user exists in database
echo "4. Admin User Exists..."
ADMIN_CHECK=$(docker exec credentialmate-postgres psql -U credentialmate -d credentialmate_dev -t -c "SELECT COUNT(*) FROM users WHERE email = 'admin@example.com';" 2>&1)
ADMIN_COUNT=$(echo "$ADMIN_CHECK" | tr -d ' ')
if [ "$ADMIN_COUNT" = "1" ]; then
    echo "   ✅ Admin user exists: admin@example.com"
else
    echo "   ❌ Admin user not found"
    ERRORS=$((ERRORS + 1))
fi

# Test 5: All containers running
echo "5. Container Status..."
BACKEND_UP=$(docker ps --filter "name=credentialmate-backend" --filter "status=running" -q)
FRONTEND_UP=$(docker ps --filter "name=credentialmate-frontend" --filter "status=running" -q)
POSTGRES_UP=$(docker ps --filter "name=credentialmate-postgres" --filter "status=running" -q)

if [ -n "$BACKEND_UP" ] && [ -n "$FRONTEND_UP" ] && [ -n "$POSTGRES_UP" ]; then
    echo "   ✅ All containers are running"
else
    echo "   ❌ Some containers are not running"
    ERRORS=$((ERRORS + 1))
fi

# Test 6: Port mappings correct
echo "6. Port Mappings..."
BACKEND_PORT=$(docker port credentialmate-backend 8000 2>&1 | grep 8001)
POSTGRES_PORT=$(docker port credentialmate-postgres 5432 2>&1 | grep 5435)
FRONTEND_PORT=$(docker port credentialmate-frontend 3000 2>&1 | grep 3000)

if [ -n "$BACKEND_PORT" ] && [ -n "$POSTGRES_PORT" ] && [ -n "$FRONTEND_PORT" ]; then
    echo "   ✅ All port mappings correct"
else
    echo "   ❌ Port mappings incorrect"
    ERRORS=$((ERRORS + 1))
fi

echo ""
if [ $ERRORS -eq 0 ]; then
    echo "✅ All integration checks passed!"
    echo ""
    echo "System is ready for use:"
    echo "  - Frontend: http://localhost:3000"
    echo "  - Backend API: http://localhost:8001"
    echo "  - Database: localhost:5435"
    echo "  - Admin: admin@example.com / admin123"
    exit 0
else
    echo "❌ Found $ERRORS integration error(s)"
    exit 1
fi
