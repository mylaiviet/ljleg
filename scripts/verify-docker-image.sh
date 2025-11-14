#!/bin/bash
# Post-Build Docker Image Verification Script for CredentialMate
# This script validates that Docker images are correctly configured before deployment
# Usage: ./scripts/verify-docker-image.sh <image:tag> [local|production]

set -e

# Color codes
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

# Arguments
IMAGE_NAME="${1}"
BUILD_ENV="${2:-production}"

if [[ -z "$IMAGE_NAME" ]]; then
    echo -e "${RED}❌ Usage: $0 <image:tag> [local|production]${NC}"
    exit 1
fi

# Counters
ERRORS=0
WARNINGS=0

echo -e "${BLUE}========================================${NC}"
echo -e "${BLUE}Docker Image Verification${NC}"
echo -e "${BLUE}Image: $IMAGE_NAME${NC}"
echo -e "${BLUE}Environment: $BUILD_ENV${NC}"
echo -e "${BLUE}========================================${NC}\n"

# ==============================================================================
# 1. Check Image Exists
# ==============================================================================
echo -e "${BLUE}[1/7] Checking image exists...${NC}"

if ! docker image inspect "$IMAGE_NAME" &>/dev/null; then
    echo -e "${RED}❌ Image not found: $IMAGE_NAME${NC}"
    exit 1
fi

IMAGE_ID=$(docker image inspect "$IMAGE_NAME" --format='{{.Id}}')
IMAGE_SIZE=$(docker image inspect "$IMAGE_NAME" --format='{{.Size}}' | awk '{print int($1/1024/1024)}')
IMAGE_CREATED=$(docker image inspect "$IMAGE_NAME" --format='{{.Created}}')

echo -e "${GREEN}✅ Image found${NC}"
echo -e "${GREEN}   ID: $IMAGE_ID${NC}"
echo -e "${GREEN}   Size: ${IMAGE_SIZE}MB${NC}"
echo -e "${GREEN}   Created: $IMAGE_CREATED${NC}\n"

# ==============================================================================
# 2. Test Image Can Start
# ==============================================================================
echo -e "${BLUE}[2/7] Testing image can start...${NC}"

CONTAINER_NAME="verify-${IMAGE_NAME##*/}-$$"

# Start container in background
if docker run --rm -d \
    --name "$CONTAINER_NAME" \
    "$IMAGE_NAME" &>/dev/null; then
    echo -e "${GREEN}✅ Container started successfully${NC}"

    # Wait a few seconds for startup
    sleep 3

    # Check if still running
    if docker ps | grep -q "$CONTAINER_NAME"; then
        echo -e "${GREEN}✅ Container is running${NC}"
        CONTAINER_RUNNING=true
    else
        echo -e "${RED}❌ Container stopped unexpectedly${NC}"
        docker logs "$CONTAINER_NAME" 2>&1 | tail -20
        ERRORS=$((ERRORS + 1))
        CONTAINER_RUNNING=false
    fi
else
    echo -e "${RED}❌ Failed to start container${NC}"
    ERRORS=$((ERRORS + 1))
    CONTAINER_RUNNING=false
fi

echo ""

# ==============================================================================
# 3. Check Environment Variables (for frontend images)
# ==============================================================================
if [[ "$IMAGE_NAME" == *"frontend"* ]]; then
    echo -e "${BLUE}[3/7] Checking frontend environment variables...${NC}"

    if [[ "$CONTAINER_RUNNING" == true ]]; then
        # Check NEXT_PUBLIC_API_URL
        API_URL=$(docker exec "$CONTAINER_NAME" sh -c 'echo $NEXT_PUBLIC_API_URL' 2>/dev/null || echo "")

        if [[ -n "$API_URL" ]]; then
            echo -e "${GREEN}✅ NEXT_PUBLIC_API_URL: $API_URL${NC}"

            # Verify it's the correct URL for the environment
            if [[ "$BUILD_ENV" == "production" ]]; then
                if echo "$API_URL" | grep -q "localhost"; then
                    echo -e "${RED}❌ CRITICAL: Production image contains localhost API URL!${NC}"
                    echo -e "${RED}   Expected: https://credentialmate.com/api${NC}"
                    echo -e "${RED}   Got: $API_URL${NC}"
                    ERRORS=$((ERRORS + 1))
                elif [[ "$API_URL" != "https://credentialmate.com/api" ]]; then
                    echo -e "${YELLOW}⚠️  Unexpected API URL for production${NC}"
                    echo -e "${YELLOW}   Expected: https://credentialmate.com/api${NC}"
                    echo -e "${YELLOW}   Got: $API_URL${NC}"
                    WARNINGS=$((WARNINGS + 1))
                fi
            elif [[ "$BUILD_ENV" == "local" ]]; then
                if ! echo "$API_URL" | grep -q "localhost"; then
                    echo -e "${YELLOW}⚠️  Local image doesn't use localhost API URL${NC}"
                    WARNINGS=$((WARNINGS + 1))
                fi
            fi
        else
            echo -e "${RED}❌ NEXT_PUBLIC_API_URL not set${NC}"
            ERRORS=$((ERRORS + 1))
        fi
    else
        echo -e "${YELLOW}⚠️  Skipping - container not running${NC}"
    fi

    echo ""
fi

# ==============================================================================
# 4. Check for Localhost References in Built Files (Production Only)
# ==============================================================================
if [[ "$BUILD_ENV" == "production" ]] && [[ "$IMAGE_NAME" == *"frontend"* ]]; then
    echo -e "${BLUE}[4/7] Scanning for localhost references in build...${NC}"

    if [[ "$CONTAINER_RUNNING" == true ]]; then
        # Check .next directory for localhost references
        LOCALHOST_REFS=$(docker exec "$CONTAINER_NAME" sh -c 'grep -r "localhost:8000" /app/.next 2>/dev/null | wc -l' || echo "0")

        if [[ "$LOCALHOST_REFS" -gt 0 ]]; then
            echo -e "${RED}❌ CRITICAL: Found $LOCALHOST_REFS localhost:8000 references in build files!${NC}"
            echo -e "${RED}   This will cause CORS errors in production${NC}"
            docker exec "$CONTAINER_NAME" sh -c 'grep -r "localhost:8000" /app/.next 2>/dev/null | head -5'
            ERRORS=$((ERRORS + 1))
        else
            echo -e "${GREEN}✅ No localhost references found in build files${NC}"
        fi
    else
        echo -e "${YELLOW}⚠️  Skipping - container not running${NC}"
    fi

    echo ""
else
    echo -e "${BLUE}[4/7] Skipping localhost scan (not production frontend)${NC}\n"
fi

# ==============================================================================
# 5. Check Health Endpoint (if applicable)
# ==============================================================================
echo -e "${BLUE}[5/7] Testing health endpoint...${NC}"

if [[ "$CONTAINER_RUNNING" == true ]]; then
    # Get container port
    if [[ "$IMAGE_NAME" == *"backend"* ]]; then
        CONTAINER_PORT=8000
        HEALTH_PATH="/health"
    elif [[ "$IMAGE_NAME" == *"frontend"* ]]; then
        CONTAINER_PORT=3000
        HEALTH_PATH="/"
    else
        CONTAINER_PORT=""
    fi

    if [[ -n "$CONTAINER_PORT" ]]; then
        # Try to curl the health endpoint
        sleep 2  # Give it time to be ready

        if docker exec "$CONTAINER_NAME" sh -c "command -v curl &>/dev/null"; then
            HEALTH_RESPONSE=$(docker exec "$CONTAINER_NAME" curl -sf "http://localhost:${CONTAINER_PORT}${HEALTH_PATH}" 2>&1 || echo "FAILED")

            if [[ "$HEALTH_RESPONSE" != "FAILED" ]]; then
                echo -e "${GREEN}✅ Health check passed${NC}"
                echo -e "${GREEN}   Response: ${HEALTH_RESPONSE:0:100}${NC}"
            else
                echo -e "${YELLOW}⚠️  Health check failed (may need time to start)${NC}"
                WARNINGS=$((WARNINGS + 1))
            fi
        else
            echo -e "${YELLOW}⚠️  curl not available in container${NC}"
        fi
    else
        echo -e "${YELLOW}⚠️  Unknown image type, skipping${NC}"
    fi
else
    echo -e "${YELLOW}⚠️  Skipping - container not running${NC}"
fi

echo ""

# ==============================================================================
# 6. Check Image Metadata
# ==============================================================================
echo -e "${BLUE}[6/7] Checking image metadata...${NC}"

# Check for build labels
GIT_COMMIT=$(docker image inspect "$IMAGE_NAME" --format='{{index .Config.Labels "git.commit"}}' 2>/dev/null || echo "")
BUILD_DATE=$(docker image inspect "$IMAGE_NAME" --format='{{index .Config.Labels "build.date"}}' 2>/dev/null || echo "")

if [[ -n "$GIT_COMMIT" ]]; then
    echo -e "${GREEN}✅ Git commit: $GIT_COMMIT${NC}"
else
    echo -e "${YELLOW}⚠️  No git commit label${NC}"
    WARNINGS=$((WARNINGS + 1))
fi

if [[ -n "$BUILD_DATE" ]]; then
    echo -e "${GREEN}✅ Build date: $BUILD_DATE${NC}"
else
    echo -e "${YELLOW}⚠️  No build date label${NC}"
    WARNINGS=$((WARNINGS + 1))
fi

echo ""

# ==============================================================================
# 7. Check Image Layers for Sensitive Data
# ==============================================================================
echo -e "${BLUE}[7/7] Checking for sensitive data...${NC}"

# Check history for .env references
if docker history "$IMAGE_NAME" 2>/dev/null | grep -i "\.env" | grep -v "\.env\.example"; then
    echo -e "${RED}❌ WARNING: Found .env references in image history${NC}"
    echo -e "${RED}   This might indicate secrets in the image${NC}"
    ERRORS=$((ERRORS + 1))
else
    echo -e "${GREEN}✅ No .env references in image history${NC}"
fi

# Check for common secret patterns (if container is running)
if [[ "$CONTAINER_RUNNING" == true ]]; then
    # Check for common secret files
    SECRET_FILES=$(docker exec "$CONTAINER_NAME" sh -c 'find /app -name "*.env" -o -name "*.pem" -o -name "*.key" 2>/dev/null | grep -v node_modules | wc -l' || echo "0")

    if [[ "$SECRET_FILES" -gt 0 ]]; then
        echo -e "${YELLOW}⚠️  Found $SECRET_FILES potential secret files${NC}"
        docker exec "$CONTAINER_NAME" sh -c 'find /app -name "*.env" -o -name "*.pem" -o -name "*.key" 2>/dev/null | grep -v node_modules'
        WARNINGS=$((WARNINGS + 1))
    else
        echo -e "${GREEN}✅ No secret files found${NC}"
    fi
fi

echo ""

# ==============================================================================
# Cleanup
# ==============================================================================
if [[ "$CONTAINER_RUNNING" == true ]]; then
    echo -e "${BLUE}Cleaning up test container...${NC}"
    docker stop "$CONTAINER_NAME" &>/dev/null
    echo -e "${GREEN}✅ Container stopped${NC}\n"
fi

# ==============================================================================
# Summary
# ==============================================================================
echo -e "${BLUE}========================================${NC}"
echo -e "${BLUE}Verification Summary${NC}"
echo -e "${BLUE}========================================${NC}"

if [[ $ERRORS -gt 0 ]]; then
    echo -e "${RED}❌ Found $ERRORS critical error(s)${NC}"
fi

if [[ $WARNINGS -gt 0 ]]; then
    echo -e "${YELLOW}⚠️  Found $WARNINGS warning(s)${NC}"
fi

if [[ $ERRORS -eq 0 && $WARNINGS -eq 0 ]]; then
    echo -e "${GREEN}✅ All verifications passed!${NC}"
    echo -e "${GREEN}✅ Image is ready for deployment${NC}"
    exit 0
elif [[ $ERRORS -eq 0 ]]; then
    echo -e "${YELLOW}⚠️  Verification passed with warnings${NC}"
    echo -e "${YELLOW}   Review warnings above before deployment${NC}"
    exit 0
else
    echo -e "${RED}❌ Verification failed!${NC}"
    echo -e "${RED}   Fix critical errors before deploying this image${NC}"
    exit 1
fi
