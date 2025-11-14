#!/bin/bash
# Pre-Build Validation Script for CredentialMate Docker Builds
# This script validates the environment before building Docker images to prevent common mistakes
# Usage: ./scripts/validate-docker-build.sh [local|production]

set -e  # Exit on error

# Color codes for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Counters
ERRORS=0
WARNINGS=0

# Determine build environment
BUILD_ENV="${1:-local}"
if [[ "$BUILD_ENV" != "local" && "$BUILD_ENV" != "production" ]]; then
    echo -e "${RED}❌ Invalid environment: $BUILD_ENV${NC}"
    echo "Usage: $0 [local|production]"
    exit 1
fi

echo -e "${BLUE}========================================${NC}"
echo -e "${BLUE}CredentialMate Pre-Build Validation${NC}"
echo -e "${BLUE}Environment: $BUILD_ENV${NC}"
echo -e "${BLUE}========================================${NC}\n"

# ==============================================================================
# 1. Check Docker and Docker Compose Versions
# ==============================================================================
echo -e "${BLUE}[1/8] Checking Docker installation...${NC}"

if ! command -v docker &> /dev/null; then
    echo -e "${RED}❌ Docker is not installed${NC}"
    ERRORS=$((ERRORS + 1))
else
    DOCKER_VERSION=$(docker --version | awk '{print $3}' | sed 's/,//')
    echo -e "${GREEN}✅ Docker version: $DOCKER_VERSION${NC}"

    # Check minimum version (20.10.0)
    DOCKER_MAJOR=$(echo $DOCKER_VERSION | cut -d. -f1)
    DOCKER_MINOR=$(echo $DOCKER_VERSION | cut -d. -f2)
    if [[ $DOCKER_MAJOR -lt 20 ]] || [[ $DOCKER_MAJOR -eq 20 && $DOCKER_MINOR -lt 10 ]]; then
        echo -e "${YELLOW}⚠️  Docker version should be >= 20.10.0${NC}"
        WARNINGS=$((WARNINGS + 1))
    fi
fi

if ! command -v docker-compose &> /dev/null && ! docker compose version &> /dev/null; then
    echo -e "${RED}❌ Docker Compose is not installed${NC}"
    ERRORS=$((ERRORS + 1))
else
    if docker compose version &> /dev/null; then
        COMPOSE_VERSION=$(docker compose version | awk '{print $4}' | sed 's/v//')
        echo -e "${GREEN}✅ Docker Compose (plugin) version: $COMPOSE_VERSION${NC}"
    else
        COMPOSE_VERSION=$(docker-compose --version | awk '{print $3}' | sed 's/,//')
        echo -e "${GREEN}✅ Docker Compose (standalone) version: $COMPOSE_VERSION${NC}"
    fi
fi

# ==============================================================================
# 2. Check Required Files Exist
# ==============================================================================
echo -e "\n${BLUE}[2/8] Checking required files...${NC}"

REQUIRED_FILES=(
    "backend/Dockerfile"
    "frontend/Dockerfile.prod"
    "docker-compose.prod.yml"
    "backend/requirements.txt"
    "frontend/package.json"
)

for file in "${REQUIRED_FILES[@]}"; do
    if [[ ! -f "$file" ]]; then
        echo -e "${RED}❌ Missing required file: $file${NC}"
        ERRORS=$((ERRORS + 1))
    else
        echo -e "${GREEN}✅ Found: $file${NC}"
    fi
done

# ==============================================================================
# 3. Validate Environment Files
# ==============================================================================
echo -e "\n${BLUE}[3/8] Validating environment configuration...${NC}"

if [[ "$BUILD_ENV" == "production" ]]; then
    # Production build should NOT use .env.local
    if grep -q "COPY.*\.env\.local" frontend/Dockerfile.prod 2>/dev/null; then
        echo -e "${RED}❌ CRITICAL: frontend/Dockerfile.prod copies .env.local${NC}"
        echo -e "${RED}   This will bake localhost URLs into production build!${NC}"
        ERRORS=$((ERRORS + 1))
    else
        echo -e "${GREEN}✅ Dockerfile does not copy .env.local${NC}"
    fi

    # Check for ARG NEXT_PUBLIC_API_URL in Dockerfile
    if grep -q "ARG NEXT_PUBLIC_API_URL" frontend/Dockerfile.prod; then
        API_URL_DEFAULT=$(grep "ARG NEXT_PUBLIC_API_URL" frontend/Dockerfile.prod | cut -d= -f2)
        echo -e "${GREEN}✅ Found build arg: NEXT_PUBLIC_API_URL=$API_URL_DEFAULT${NC}"

        # Verify it's not localhost
        if echo "$API_URL_DEFAULT" | grep -q "localhost"; then
            echo -e "${RED}❌ CRITICAL: Default API URL contains localhost in production Dockerfile${NC}"
            ERRORS=$((ERRORS + 1))
        fi
    else
        echo -e "${RED}❌ CRITICAL: Missing ARG NEXT_PUBLIC_API_URL in frontend/Dockerfile.prod${NC}"
        ERRORS=$((ERRORS + 1))
    fi

    # Check .dockerignore excludes .env files
    if [[ -f "frontend/.dockerignore" ]]; then
        if grep -q "\.env" frontend/.dockerignore; then
            echo -e "${GREEN}✅ .dockerignore excludes .env files${NC}"
        else
            echo -e "${YELLOW}⚠️  .dockerignore doesn't exclude .env files${NC}"
            WARNINGS=$((WARNINGS + 1))
        fi
    else
        echo -e "${YELLOW}⚠️  Missing frontend/.dockerignore${NC}"
        WARNINGS=$((WARNINGS + 1))
    fi

else
    # Local development - check .env.local exists
    if [[ ! -f "frontend/.env.local" ]]; then
        echo -e "${YELLOW}⚠️  Missing frontend/.env.local for local development${NC}"
        WARNINGS=$((WARNINGS + 1))
    else
        echo -e "${GREEN}✅ Found frontend/.env.local${NC}"

        # Verify it has localhost for local dev
        if grep -q "NEXT_PUBLIC_API_URL" frontend/.env.local; then
            LOCAL_API_URL=$(grep "NEXT_PUBLIC_API_URL" frontend/.env.local | cut -d= -f2)
            echo -e "${GREEN}✅ API URL: $LOCAL_API_URL${NC}"
        fi
    fi
fi

# ==============================================================================
# 4. Check for Localhost in Production Configs
# ==============================================================================
echo -e "\n${BLUE}[4/8] Scanning for localhost references...${NC}"

if [[ "$BUILD_ENV" == "production" ]]; then
    # Check docker-compose.prod.yml for localhost references
    if grep -i "localhost" docker-compose.prod.yml 2>/dev/null; then
        echo -e "${YELLOW}⚠️  Found localhost references in docker-compose.prod.yml${NC}"
        grep -n "localhost" docker-compose.prod.yml
        WARNINGS=$((WARNINGS + 1))
    else
        echo -e "${GREEN}✅ No localhost references in docker-compose.prod.yml${NC}"
    fi

    # Check backend config
    if [[ -f "backend/.env.production" ]]; then
        if grep -i "localhost" backend/.env.production; then
            echo -e "${RED}❌ CRITICAL: Found localhost in backend/.env.production${NC}"
            ERRORS=$((ERRORS + 1))
        fi
    fi
fi

# ==============================================================================
# 5. Verify Port Configuration
# ==============================================================================
echo -e "\n${BLUE}[5/8] Checking port configuration...${NC}"

if [[ -f "docker-compose.prod.yml" ]]; then
    BACKEND_PORT=$(grep -A 2 "backend:" docker-compose.prod.yml | grep "ports:" -A 1 | grep -oE "[0-9]+:[0-9]+" | cut -d: -f1 || echo "")
    FRONTEND_PORT=$(grep -A 2 "frontend:" docker-compose.prod.yml | grep "ports:" -A 1 | grep -oE "[0-9]+:[0-9]+" | cut -d: -f1 || echo "")

    if [[ -n "$BACKEND_PORT" ]]; then
        echo -e "${GREEN}✅ Backend port: $BACKEND_PORT${NC}"

        # Warn if using default ports when other apps might conflict
        if [[ "$BACKEND_PORT" == "8000" ]]; then
            echo -e "${YELLOW}⚠️  Backend using port 8000 - ensure no conflicts with other apps (e.g., KareMatch)${NC}"
            WARNINGS=$((WARNINGS + 1))
        fi
    fi

    if [[ -n "$FRONTEND_PORT" ]]; then
        echo -e "${GREEN}✅ Frontend port: $FRONTEND_PORT${NC}"
    fi
fi

# ==============================================================================
# 6. Check Git Status
# ==============================================================================
echo -e "\n${BLUE}[6/8] Checking git status...${NC}"

if ! git rev-parse --git-dir > /dev/null 2>&1; then
    echo -e "${YELLOW}⚠️  Not a git repository${NC}"
    WARNINGS=$((WARNINGS + 1))
else
    # Check for uncommitted changes
    if [[ -n $(git status --porcelain) ]]; then
        echo -e "${YELLOW}⚠️  You have uncommitted changes:${NC}"
        git status --short
        echo -e "${YELLOW}   Consider committing before building production images${NC}"
        WARNINGS=$((WARNINGS + 1))
    else
        echo -e "${GREEN}✅ Working directory clean${NC}"
    fi

    # Get current branch and commit
    CURRENT_BRANCH=$(git rev-parse --abbrev-ref HEAD)
    CURRENT_COMMIT=$(git rev-parse --short HEAD)
    echo -e "${GREEN}✅ Branch: $CURRENT_BRANCH${NC}"
    echo -e "${GREEN}✅ Commit: $CURRENT_COMMIT${NC}"
fi

# ==============================================================================
# 7. Validate TypeScript/ESLint Configuration
# ==============================================================================
echo -e "\n${BLUE}[7/8] Checking frontend build configuration...${NC}"

if [[ -f "frontend/next.config.js" ]]; then
    if grep -q "ignoreBuildErrors.*true" frontend/next.config.js; then
        echo -e "${YELLOW}⚠️  TypeScript errors are ignored in next.config.js${NC}"
        echo -e "${YELLOW}   Consider running 'npm run type-check' manually${NC}"
        WARNINGS=$((WARNINGS + 1))
    else
        echo -e "${GREEN}✅ TypeScript errors will fail the build${NC}"
    fi

    if grep -q "ignoreDuringBuilds.*true" frontend/next.config.js; then
        echo -e "${YELLOW}⚠️  ESLint errors are ignored in next.config.js${NC}"
        WARNINGS=$((WARNINGS + 1))
    fi
fi

# ==============================================================================
# 8. Check Disk Space (if building on same machine)
# ==============================================================================
echo -e "\n${BLUE}[8/8] Checking disk space...${NC}"

if command -v df &> /dev/null; then
    AVAILABLE_GB=$(df -BG . | tail -1 | awk '{print $4}' | sed 's/G//')
    echo -e "${GREEN}✅ Available disk space: ${AVAILABLE_GB}GB${NC}"

    if [[ $AVAILABLE_GB -lt 5 ]]; then
        echo -e "${RED}❌ Less than 5GB available - may not be enough for Docker build${NC}"
        echo -e "${RED}   Run: docker system prune -af${NC}"
        ERRORS=$((ERRORS + 1))
    elif [[ $AVAILABLE_GB -lt 10 ]]; then
        echo -e "${YELLOW}⚠️  Less than 10GB available - consider cleaning up${NC}"
        WARNINGS=$((WARNINGS + 1))
    fi
fi

# ==============================================================================
# Summary
# ==============================================================================
echo -e "\n${BLUE}========================================${NC}"
echo -e "${BLUE}Validation Summary${NC}"
echo -e "${BLUE}========================================${NC}"

if [[ $ERRORS -gt 0 ]]; then
    echo -e "${RED}❌ Found $ERRORS error(s)${NC}"
fi

if [[ $WARNINGS -gt 0 ]]; then
    echo -e "${YELLOW}⚠️  Found $WARNINGS warning(s)${NC}"
fi

if [[ $ERRORS -eq 0 && $WARNINGS -eq 0 ]]; then
    echo -e "${GREEN}✅ All validations passed!${NC}"
    echo -e "${GREEN}✅ Safe to proceed with Docker build${NC}"
    exit 0
elif [[ $ERRORS -eq 0 ]]; then
    echo -e "${YELLOW}⚠️  Validations passed with warnings${NC}"
    echo -e "${YELLOW}   Review warnings above before proceeding${NC}"
    exit 0
else
    echo -e "${RED}❌ Validation failed!${NC}"
    echo -e "${RED}   Fix errors above before building Docker images${NC}"
    exit 1
fi
