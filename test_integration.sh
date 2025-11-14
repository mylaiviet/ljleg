#!/bin/bash
# Integration test script for CredentialMate API

BASE_URL="http://localhost:8000"

echo "==================================="
echo "CredentialMate Integration Tests"
echo "==================================="
echo ""

# Test 1: Health check
echo "1. Testing health endpoint..."
curl -s $BASE_URL/health | python -m json.tool
echo ""

# Test 2: Register user
echo "2. Registering test user..."
REGISTER_RESPONSE=$(curl -s -X POST $BASE_URL/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "email": "integration_test@example.com",
    "password": "TestPass123!",
    "first_name": "Integration",
    "last_name": "Test",
    "npi": "9999999999",
    "role": "provider"
  }')
echo $REGISTER_RESPONSE | python -m json.tool
ACCESS_TOKEN=$(echo $REGISTER_RESPONSE | python -c "import sys, json; print(json.load(sys.stdin).get('access_token', ''))")
echo "Access Token: ${ACCESS_TOKEN:0:20}..."
echo ""

# Test 3: Login
echo "3. Testing login..."
LOGIN_RESPONSE=$(curl -s -X POST $BASE_URL/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "integration_test@example.com",
    "password": "TestPass123!"
  }')
echo $LOGIN_RESPONSE | python -m json.tool
ACCESS_TOKEN=$(echo $LOGIN_RESPONSE | python -c "import sys, json; print(json.load(sys.stdin).get('access_token', ''))")
echo ""

# Test 4: Create License
echo "4. Creating license..."
LICENSE_RESPONSE=$(curl -s -L -X POST $BASE_URL/api/licenses/ \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $ACCESS_TOKEN" \
  -d '{
    "state": "CA",
    "license_number": "A12345",
    "license_type": "MD",
    "issue_date": "2024-01-01",
    "expiration_date": "2025-12-31",
    "status": "active",
    "renewal_cycle_months": 24
  }')
echo $LICENSE_RESPONSE | python -m json.tool
LICENSE_ID=$(echo $LICENSE_RESPONSE | python -c "import sys, json; print(json.load(sys.stdin).get('id', ''))")
echo ""

# Test 5: Get Licenses
echo "5. Fetching licenses..."
curl -s -L -X GET $BASE_URL/api/licenses/ \
  -H "Authorization: Bearer $ACCESS_TOKEN" | python -m json.tool
echo ""

# Test 6: Create CME Activity
echo "6. Creating CME activity..."
CME_RESPONSE=$(curl -s -L -X POST $BASE_URL/api/cme-activities/ \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $ACCESS_TOKEN" \
  -d '{
    "title": "Pain Management Course",
    "credits": 10.5,
    "completion_date": "2024-11-01",
    "state": "CA",
    "provider": "AMA",
    "activity_type": "Course",
    "category": "Pain Management"
  }')
echo $CME_RESPONSE | python -m json.tool
CME_ID=$(echo $CME_RESPONSE | python -c "import sys, json; print(json.load(sys.stdin).get('id', ''))")
echo ""

# Test 7: Get CME Activities
echo "7. Fetching CME activities..."
curl -s -L -X GET $BASE_URL/api/cme-activities/ \
  -H "Authorization: Bearer $ACCESS_TOKEN" | python -m json.tool
echo ""

echo "==================================="
echo "Integration Tests Complete!"
echo "==================================="
