#!/bin/bash
# Production Docker Image Build Script for CredentialMate
# This script builds, tags, and validates Docker images for production deployment
# Usage: ./scripts/build-production-images.sh [--skip-validation] [--skip-tests] [--push]

set -e  # Exit on error

# Color codes
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
NC='\033[0m'

# Configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
BUILD_TIMESTAMP=$(date +%Y%m%d-%H%M%S)
GIT_COMMIT=$(git rev-parse --short HEAD 2>/dev/null || echo "unknown")
GIT_BRANCH=$(git rev-parse --abbrev-ref HEAD 2>/dev/null || echo "unknown")

# Parse arguments
SKIP_VALIDATION=false
SKIP_TESTS=false
PUSH_IMAGES=false
REGISTRY=""

while [[ $# -gt 0 ]]; do
    case $1 in
        --skip-validation)
            SKIP_VALIDATION=true
            shift
            ;;
        --skip-tests)
            SKIP_TESTS=true
            shift
            ;;
        --push)
            PUSH_IMAGES=true
            shift
            ;;
        --registry)
            REGISTRY="$2"
            shift 2
            ;;
        *)
            echo "Unknown option: $1"
            echo "Usage: $0 [--skip-validation] [--skip-tests] [--push] [--registry <registry-url>]"
            exit 1
            ;;
    esac
done

# Image names
BACKEND_IMAGE="credentialmate-backend"
FRONTEND_IMAGE="credentialmate-frontend"

# Tags
TAG_LATEST="latest"
TAG_TIMESTAMP="${BUILD_TIMESTAMP}"
TAG_GIT="${GIT_COMMIT}"

if [[ -n "$REGISTRY" ]]; then
    BACKEND_IMAGE="${REGISTRY}/${BACKEND_IMAGE}"
    FRONTEND_IMAGE="${REGISTRY}/${FRONTEND_IMAGE}"
fi

echo -e "${CYAN}========================================${NC}"
echo -e "${CYAN}CredentialMate Production Build${NC}"
echo -e "${CYAN}========================================${NC}"
echo -e "${BLUE}Timestamp: ${BUILD_TIMESTAMP}${NC}"
echo -e "${BLUE}Git Commit: ${GIT_COMMIT}${NC}"
echo -e "${BLUE}Git Branch: ${GIT_BRANCH}${NC}"
echo -e "${BLUE}Backend Image: ${BACKEND_IMAGE}${NC}"
echo -e "${BLUE}Frontend Image: ${FRONTEND_IMAGE}${NC}"
echo -e "${CYAN}========================================${NC}\n"

# ==============================================================================
# 1. Pre-Build Validation
# ==============================================================================
if [[ "$SKIP_VALIDATION" == false ]]; then
    echo -e "${BLUE}[1/6] Running pre-build validation...${NC}\n"

    if [[ -f "$SCRIPT_DIR/validate-docker-build.sh" ]]; then
        bash "$SCRIPT_DIR/validate-docker-build.sh" production
        if [[ $? -ne 0 ]]; then
            echo -e "${RED}❌ Pre-build validation failed!${NC}"
            exit 1
        fi
    else
        echo -e "${YELLOW}⚠️  Pre-build validation script not found, skipping...${NC}"
    fi

    echo ""
else
    echo -e "${YELLOW}⚠️  Skipping pre-build validation (--skip-validation)${NC}\n"
fi

# ==============================================================================
# 2. Build Backend Image
# ==============================================================================
echo -e "${BLUE}[2/6] Building backend image...${NC}\n"

cd "$PROJECT_ROOT"

echo -e "${CYAN}Building: ${BACKEND_IMAGE}:${TAG_LATEST}${NC}"

docker build \
    --file backend/Dockerfile \
    --tag "${BACKEND_IMAGE}:${TAG_LATEST}" \
    --tag "${BACKEND_IMAGE}:${TAG_TIMESTAMP}" \
    --tag "${BACKEND_IMAGE}:${TAG_GIT}" \
    --build-arg BUILD_DATE="${BUILD_TIMESTAMP}" \
    --build-arg GIT_COMMIT="${GIT_COMMIT}" \
    --build-arg GIT_BRANCH="${GIT_BRANCH}" \
    backend/

if [[ $? -eq 0 ]]; then
    echo -e "${GREEN}✅ Backend image built successfully${NC}\n"
else
    echo -e "${RED}❌ Backend build failed${NC}"
    exit 1
fi

# ==============================================================================
# 3. Build Frontend Image
# ==============================================================================
echo -e "${BLUE}[3/6] Building frontend image...${NC}\n"

# CRITICAL: Set the production API URL
PROD_API_URL="https://credentialmate.com/api"

echo -e "${CYAN}Building: ${FRONTEND_IMAGE}:${TAG_LATEST}${NC}"
echo -e "${CYAN}API URL: ${PROD_API_URL}${NC}"

docker build \
    --file frontend/Dockerfile.prod \
    --tag "${FRONTEND_IMAGE}:${TAG_LATEST}" \
    --tag "${FRONTEND_IMAGE}:${TAG_TIMESTAMP}" \
    --tag "${FRONTEND_IMAGE}:${TAG_GIT}" \
    --build-arg NEXT_PUBLIC_API_URL="${PROD_API_URL}" \
    --build-arg BUILD_DATE="${BUILD_TIMESTAMP}" \
    --build-arg GIT_COMMIT="${GIT_COMMIT}" \
    --build-arg GIT_BRANCH="${GIT_BRANCH}" \
    frontend/

if [[ $? -eq 0 ]]; then
    echo -e "${GREEN}✅ Frontend image built successfully${NC}\n"
else
    echo -e "${RED}❌ Frontend build failed${NC}"
    exit 1
fi

# ==============================================================================
# 4. Post-Build Verification
# ==============================================================================
echo -e "${BLUE}[4/6] Verifying built images...${NC}\n"

# Verify images exist
if docker image inspect "${BACKEND_IMAGE}:${TAG_LATEST}" &>/dev/null; then
    BACKEND_SIZE=$(docker image inspect "${BACKEND_IMAGE}:${TAG_LATEST}" --format='{{.Size}}' | awk '{print int($1/1024/1024)}')
    echo -e "${GREEN}✅ Backend image: ${BACKEND_SIZE}MB${NC}"
else
    echo -e "${RED}❌ Backend image not found${NC}"
    exit 1
fi

if docker image inspect "${FRONTEND_IMAGE}:${TAG_LATEST}" &>/dev/null; then
    FRONTEND_SIZE=$(docker image inspect "${FRONTEND_IMAGE}:${TAG_LATEST}" --format='{{.Size}}' | awk '{print int($1/1024/1024)}')
    echo -e "${GREEN}✅ Frontend image: ${FRONTEND_SIZE}MB${NC}"
else
    echo -e "${RED}❌ Frontend image not found${NC}"
    exit 1
fi

# Run verification script if available
if [[ -f "$SCRIPT_DIR/verify-docker-image.sh" ]] && [[ "$SKIP_TESTS" == false ]]; then
    echo -e "\n${CYAN}Running image verification tests...${NC}\n"

    bash "$SCRIPT_DIR/verify-docker-image.sh" "${FRONTEND_IMAGE}:${TAG_LATEST}" production
    if [[ $? -ne 0 ]]; then
        echo -e "${RED}❌ Frontend image verification failed!${NC}"
        exit 1
    fi

    echo -e "${GREEN}✅ Image verification passed${NC}\n"
else
    if [[ "$SKIP_TESTS" == true ]]; then
        echo -e "${YELLOW}⚠️  Skipping image verification (--skip-tests)${NC}\n"
    else
        echo -e "${YELLOW}⚠️  Image verification script not found, skipping...${NC}\n"
    fi
fi

# ==============================================================================
# 5. Generate Build Report
# ==============================================================================
echo -e "${BLUE}[5/6] Generating build report...${NC}\n"

BUILD_REPORT_DIR="$PROJECT_ROOT/build-reports"
mkdir -p "$BUILD_REPORT_DIR"
BUILD_REPORT="$BUILD_REPORT_DIR/build-${BUILD_TIMESTAMP}.txt"

cat > "$BUILD_REPORT" <<EOF
CredentialMate Production Build Report
========================================
Build Date: ${BUILD_TIMESTAMP}
Git Commit: ${GIT_COMMIT}
Git Branch: ${GIT_BRANCH}

Backend Image
-------------
Name: ${BACKEND_IMAGE}
Tags: ${TAG_LATEST}, ${TAG_TIMESTAMP}, ${TAG_GIT}
Size: ${BACKEND_SIZE}MB

Frontend Image
--------------
Name: ${FRONTEND_IMAGE}
Tags: ${TAG_LATEST}, ${TAG_TIMESTAMP}, ${TAG_GIT}
Size: ${FRONTEND_SIZE}MB
API URL: ${PROD_API_URL}

Build Configuration
-------------------
Skip Validation: ${SKIP_VALIDATION}
Skip Tests: ${SKIP_TESTS}
Push to Registry: ${PUSH_IMAGES}
Registry: ${REGISTRY:-"None"}

Images Built
------------
$(docker images | grep credentialmate | grep -E "${TAG_LATEST}|${TAG_TIMESTAMP}|${TAG_GIT}")

Build Status: SUCCESS
EOF

echo -e "${GREEN}✅ Build report saved: ${BUILD_REPORT}${NC}\n"
cat "$BUILD_REPORT"

# ==============================================================================
# 6. Push Images (Optional)
# ==============================================================================
if [[ "$PUSH_IMAGES" == true ]]; then
    echo -e "\n${BLUE}[6/6] Pushing images to registry...${NC}\n"

    if [[ -z "$REGISTRY" ]]; then
        echo -e "${RED}❌ No registry specified! Use --registry <url>${NC}"
        exit 1
    fi

    # Push backend
    echo -e "${CYAN}Pushing backend images...${NC}"
    docker push "${BACKEND_IMAGE}:${TAG_LATEST}"
    docker push "${BACKEND_IMAGE}:${TAG_TIMESTAMP}"
    docker push "${BACKEND_IMAGE}:${TAG_GIT}"
    echo -e "${GREEN}✅ Backend images pushed${NC}"

    # Push frontend
    echo -e "${CYAN}Pushing frontend images...${NC}"
    docker push "${FRONTEND_IMAGE}:${TAG_LATEST}"
    docker push "${FRONTEND_IMAGE}:${TAG_TIMESTAMP}"
    docker push "${FRONTEND_IMAGE}:${TAG_GIT}"
    echo -e "${GREEN}✅ Frontend images pushed${NC}"

    # Update build report
    echo -e "\nImages pushed to registry: ${REGISTRY}" >> "$BUILD_REPORT"
else
    echo -e "${YELLOW}⚠️  Skipping registry push (use --push to enable)${NC}\n"
fi

# ==============================================================================
# Summary
# ==============================================================================
echo -e "\n${CYAN}========================================${NC}"
echo -e "${CYAN}Build Complete!${NC}"
echo -e "${CYAN}========================================${NC}"
echo -e "${GREEN}✅ Backend: ${BACKEND_IMAGE}:${TAG_LATEST}${NC}"
echo -e "${GREEN}✅ Frontend: ${FRONTEND_IMAGE}:${TAG_LATEST}${NC}"
echo -e "${BLUE}📄 Build report: ${BUILD_REPORT}${NC}"

if [[ "$PUSH_IMAGES" == false ]]; then
    echo -e "\n${YELLOW}Next steps:${NC}"
    echo -e "${YELLOW}1. Test images locally: docker-compose -f docker-compose.prod.yml up${NC}"
    echo -e "${YELLOW}2. Push to registry: $0 --push --registry <url>${NC}"
    echo -e "${YELLOW}3. Deploy to production: See docs/runbooks/PRODUCTION_DEPLOYMENT.md${NC}"
fi

echo -e "${CYAN}========================================${NC}\n"

# Save latest build info for deployment scripts
echo "${BUILD_TIMESTAMP}" > "$PROJECT_ROOT/.last-build-timestamp"
echo "${GIT_COMMIT}" > "$PROJECT_ROOT/.last-build-commit"

exit 0
