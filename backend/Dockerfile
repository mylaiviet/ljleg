# ============================================================================
# CredentialMate Backend Production Dockerfile
# ============================================================================
# This Dockerfile builds the FastAPI backend for production deployment.
#
# CRITICAL CONFIGURATION NOTES:
# -----------------------------
# 1. NEVER copy .env files into this image - they contain secrets!
# 2. Environment variables should be provided at runtime via Docker Compose or K8s
# 3. Database credentials should use AWS Secrets Manager or similar in production
# 4. The .dockerignore file MUST exclude .env, .venv, and uploads/ directory
#
# Architecture Notes:
# -------------------
# - Per ADR-002: PostgreSQL only (no SQLite support)
# - Runs as non-root user (appuser) for security
# - Includes health check endpoint for container orchestration
# - Uses Python 3.11 slim base image for smaller size
#
# Required Environment Variables (Runtime):
# ------------------------------------------
# - DATABASE_URL: PostgreSQL connection string (required)
# - SECRET_KEY: JWT secret key (required for production)
# - AWS_ACCESS_KEY_ID: For S3 file uploads (optional, uses IAM role if on EC2)
# - AWS_SECRET_ACCESS_KEY: For S3 file uploads (optional)
# - AWS_REGION: AWS region (default: us-east-1)
# - S3_BUCKET_NAME: S3 bucket for file uploads
#
# Common Mistakes to Avoid:
# -------------------------
# ❌ WRONG: COPY .env .
# ✅ RIGHT: Provide env vars via docker-compose.yml or K8s ConfigMap
#
# ❌ WRONG: Hardcode DATABASE_URL in Dockerfile
# ✅ RIGHT: Pass via environment variable at runtime
#
# Build Instructions:
# -------------------
# For production:
#   docker build -f backend/Dockerfile \
#     --build-arg BUILD_DATE=$(date -u +'%Y-%m-%dT%H:%M:%SZ') \
#     --build-arg GIT_COMMIT=$(git rev-parse --short HEAD) \
#     -t credentialmate-backend:latest \
#     backend/
#
# Run Instructions:
# -----------------
# With Docker Compose (recommended):
#   docker-compose -f docker-compose.prod.yml up -d
#
# Standalone (requires environment variables):
#   docker run -d \
#     -e DATABASE_URL=postgresql://user:pass@host:5432/dbname \
#     -e SECRET_KEY=your-secret-key \
#     -p 8000:8000 \
#     credentialmate-backend:latest
#
# See: docs/checklists/DOCKER_REBUILD_CHECKLIST.md for full build process
# ============================================================================

FROM python:3.11-slim as base

# Set working directory
WORKDIR /app

# Build metadata (optional but recommended for tracking)
ARG BUILD_DATE
ARG GIT_COMMIT
ARG GIT_BRANCH
LABEL build.date="${BUILD_DATE}"
LABEL git.commit="${GIT_COMMIT}"
LABEL git.branch="${GIT_BRANCH}"
LABEL maintainer="CredentialMate Team"

# Install system dependencies
# - gcc: Required for building Python packages with C extensions
# - postgresql-client: For database migrations and debugging
# - curl: For health checks
# - libmupdf-dev: Required for PyMuPDF (PDF processing)
RUN apt-get update && apt-get install -y \
    gcc \
    postgresql-client \
    curl \
    libmupdf-dev \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first (for Docker layer caching)
# If requirements.txt doesn't change, this layer is cached
COPY requirements.txt .

# Install Python dependencies
# --no-cache-dir: Don't cache pip packages (reduces image size)
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
# NOTE: .dockerignore excludes .env, .venv, uploads/, __pycache__, etc.
COPY . .

# Create non-root user for security
# Running as non-root is a security best practice
RUN useradd -m -u 1000 appuser && chown -R appuser:appuser /app
USER appuser

# Expose port 8000 (FastAPI default)
# Note: This is the container port, not the host port
EXPOSE 8000

# Health check for container orchestration
# This allows Docker/K8s to detect if the application is healthy
# Checks /health endpoint every 30 seconds
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
  CMD curl -f http://localhost:8000/health || exit 1

# Run application
# main.py starts the Uvicorn server
CMD ["python", "main.py"]
