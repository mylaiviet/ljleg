"""
CredentialMate Backend API

FastAPI application for HIPAA-compliant physician credentialing and CME tracking.

Author: Claude Code
Module: backend
Status: Week 1 MVP Development
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import os
from typing import Dict

# Import routers
from app.routers import governance, auth, licenses, cme_activities, compliance, admin, upload, delegation, notification_settings, documents

# Import middleware
from app.middleware.audit_middleware import AuditLoggingMiddleware

# Application metadata
APP_VERSION = "0.1.0"
APP_NAME = "CredentialMate API"
APP_DESCRIPTION = "HIPAA-Compliant Physician Credentialing & CME Tracking Platform"

# Initialize FastAPI app
app = FastAPI(
    title=APP_NAME,
    description=APP_DESCRIPTION,
    version=APP_VERSION,
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
)

# CORS Configuration
# TODO: Restrict origins in production
CORS_ORIGINS = os.getenv("CORS_ORIGINS", "http://localhost:3000,http://localhost:3001").split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Add audit logging middleware (HIPAA 45 CFR 164.312(b))
# CRITICAL: Must be registered AFTER CORS to ensure all PHI access is logged
app.add_middleware(AuditLoggingMiddleware)

# Include routers
app.include_router(auth.router)
app.include_router(licenses.router)
app.include_router(cme_activities.router)
app.include_router(compliance.router)
app.include_router(compliance.provider_router)  # Provider dashboard endpoints
app.include_router(admin.router)
app.include_router(upload.router)
app.include_router(documents.router)
app.include_router(delegation.router)
app.include_router(notification_settings.router)
app.include_router(governance.router, tags=["Governance"])

# Health check endpoint
@app.get("/health", tags=["System"])
async def health_check() -> Dict[str, str]:
    """
    Health check endpoint for monitoring.

    Returns:
        Status information about the API
    """
    return {
        "status": "healthy",
        "version": APP_VERSION,
        "service": APP_NAME,
    }

# Root endpoint
@app.get("/", tags=["System"])
async def root() -> Dict[str, str]:
    """
    Root endpoint with API information.

    Returns:
        Welcome message and API details
    """
    return {
        "message": "Welcome to CredentialMate API",
        "version": APP_VERSION,
        "docs": "/api/docs",
        "health": "/health",
    }

# Global exception handler
@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """
    Global exception handler for unhandled errors.

    Args:
        request: The request that caused the error
        exc: The exception that was raised

    Returns:
        JSON error response
    """
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal Server Error",
            "message": str(exc),
            "detail": "An unexpected error occurred. Please contact support if this persists.",
        },
    )

if __name__ == "__main__":
    import uvicorn

    # Development server configuration
    port = int(os.getenv("PORT", "8000"))
    host = os.getenv("HOST", "0.0.0.0")
    reload = os.getenv("RELOAD", "true").lower() == "true"

    uvicorn.run(
        "main:app",
        host=host,
        port=port,
        reload=reload,
        log_level="info",
    )
