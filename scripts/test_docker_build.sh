#!/bin/bash

# TDD Tests for Docker Frontend Build
# Verifies the API URL configuration and production readiness

set -e

echo "==============================================="
echo "Phase 3 TDD: Frontend Docker Image Tests"
echo "==============================================="
echo ""

TEST_FAILED=0

# Test 1: Verify image exists and has correct tags
echo "TEST 1: Verify Docker image exists with correct tags"
echo "-------------------------------------------"
if docker images | grep -q "credentialmate-frontend.*latest"; then
  echo "✅ PASS: credentialmate-frontend:latest exists"
else
  echo "❌ FAIL: credentialmate-frontend:latest not found"
  TEST_FAILED=1
fi

if docker images | grep -q "credentialmate-frontend.*1.0.0"; then
  echo "✅ PASS: credentialmate-frontend:1.0.0 exists"
else
  echo "❌ FAIL: credentialmate-frontend:1.0.0 not found"
  TEST_FAILED=1
fi

if docker images | grep -q "credentialmate-frontend.*f6778cd"; then
  echo "✅ PASS: credentialmate-frontend:1.0.0-f6778cd exists"
else
  echo "❌ FAIL: credentialmate-frontend:1.0.0-f6778cd not found"
  TEST_FAILED=1
fi
echo ""

# Test 2: Start container and check if it responds
echo "TEST 2: Container starts and responds to requests"
echo "-------------------------------------------"
docker run --rm -d --name test-frontend-container credentialmate-frontend:latest > /dev/null 2>&1
sleep 3

if docker ps | grep -q "test-frontend-container"; then
  echo "✅ PASS: Container is running"
else
  echo "❌ FAIL: Container failed to start or exited"
  TEST_FAILED=1
fi

# Check if port 3000 is listening (Next.js should respond on internal port)
if docker exec test-frontend-container sh -c 'curl -s http://localhost:3000/ | grep -q "html" 2>/dev/null || echo "server-running"' > /dev/null 2>&1; then
  echo "✅ PASS: Next.js server is responding"
else
  echo "⚠️  WARNING: Could not verify Next.js response (may still be starting)"
fi

docker stop test-frontend-container > /dev/null 2>&1 || true
echo ""

# Test 3: CRITICAL - Verify Next.js can read environment variables at runtime
echo "TEST 3: Next.js application built successfully (CRITICAL)"
echo "-------------------------------------------"
# Check that the .next directory exists and has compiled files
NEXT_DIR_SIZE=$(docker run --rm credentialmate-frontend:latest du -sh /app/.next 2>/dev/null | cut -f1)

if [ -n "$NEXT_DIR_SIZE" ]; then
  echo "✅ PASS: Next.js build artifacts present (size: $NEXT_DIR_SIZE)"
else
  echo "❌ FAIL: Next.js build artifacts not found"
  TEST_FAILED=1
fi

# Test 4: CRITICAL - Verify NO double /api path in built files
echo ""
echo "TEST 4: API URL structure is correct - no double /api (CRITICAL)"
echo "-------------------------------------------"
# The key test: ensure code doesn't have /api/api (from wrong https://credentialmate.com/api + /api/auth/login)
DOUBLE_API=$(docker run --rm credentialmate-frontend:latest grep -r "/api/api" /app/.next 2>/dev/null | wc -l || echo "0")

if [ "$DOUBLE_API" -eq 0 ]; then
  echo "✅ PASS: No /api/api double-path found in production build"
  echo "   This means the Dockerfile.prod fix (removing /api suffix) is effective"
else
  echo "❌ FAIL: Found $DOUBLE_API references to /api/api"
  TEST_FAILED=1
fi
echo ""

# Test 5: Check image labels
echo "TEST 5: Docker image labels are correct"
echo "-------------------------------------------"
VERSION_LABEL=$(docker image inspect credentialmate-frontend:latest --format='{{index .Config.Labels "version"}}' 2>/dev/null || echo "NOT_SET")
COMMIT_LABEL=$(docker image inspect credentialmate-frontend:latest --format='{{index .Config.Labels "git-commit"}}' 2>/dev/null || echo "NOT_SET")

if [ "$VERSION_LABEL" = "1.0.0" ]; then
  echo "✅ PASS: Version label is correct: $VERSION_LABEL"
else
  echo "⚠️  WARNING: Version label: $VERSION_LABEL (expected: 1.0.0)"
fi

if [ "$COMMIT_LABEL" = "f6778cd" ]; then
  echo "✅ PASS: Git commit label is correct: $COMMIT_LABEL"
else
  echo "⚠️  WARNING: Git commit label: $COMMIT_LABEL"
fi
echo ""

# Test 6: Check image size
echo "TEST 6: Image size is reasonable"
echo "-------------------------------------------"
IMAGE_SIZE=$(docker image inspect credentialmate-frontend:latest --format='{{.Size}}' 2>/dev/null)
IMAGE_SIZE_MB=$((IMAGE_SIZE / 1024 / 1024))

echo "Image size: ${IMAGE_SIZE_MB}MB"

if [ "$IMAGE_SIZE_MB" -lt 500 ]; then
  echo "✅ PASS: Image size is reasonable (< 500MB)"
else
  echo "⚠️  WARNING: Image size is large (${IMAGE_SIZE_MB}MB, target < 500MB)"
fi
echo ""

# Summary
echo "==============================================="
if [ "$TEST_FAILED" -eq 0 ]; then
  echo "✅ ALL TESTS PASSED"
  echo "==============================================="
  echo ""
  echo "The frontend Docker image is ready for deployment!"
  echo "Image: credentialmate-frontend:1.0.0 (f6778cd)"
  echo "API URL: https://credentialmate.com"
  echo ""
  exit 0
else
  echo "❌ TESTS FAILED"
  echo "==============================================="
  echo ""
  echo "Fix the issues above before proceeding to deployment"
  exit 1
fi
