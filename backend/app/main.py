"""
CredentialMate FastAPI Application

This is the main entry point for the CredentialMate backend API.
It initializes the FastAPI application and registers all routers.
"""

import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from app.core.config import settings
from app.core.database import engine, Base
from app.core.rate_limit import limiter
from app.middleware.metrics import PrometheusMetricsMiddleware, get_metrics_response, app_info
from app.middleware.security_headers import SecurityHeadersMiddleware
from app.services.notification_scheduler import get_scheduler
# Import all models to register them with SQLAlchemy Base before create_all()
from app.models import (
    User, UserRole, License, LicenseStatus, CMEActivity, Document,
    DocumentType, DocumentStatus, AuditLog, TokenBlacklist, ChangeEvent,
    KeystrokeLog, PasswordResetToken, StateCMEBaseRequirement,
    ContentSpecificCME, ExemptionEquivalent, SpecialPopulationRequirement,
    StateBoardContact, Delegation, NotificationSettings, NotificationQueue,
    NotificationStatus, NotificationType
)

logger = logging.getLogger(__name__)
from app.routers import (
    auth,
    password_reset,
    licenses,
    cme_activities,
    cme_requirements,
    governance,
    compliance,
    admin,
    delegation,
    notification_settings,
    notifications,
    upload,
    documents,
    system,
    webhooks,
)

# Create database tables
logger.info(f"Database tables to create: {list(Base.metadata.tables.keys())}")
Base.metadata.create_all(bind=engine)
logger.info("Database initialization complete")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Lifespan event handler for FastAPI application.

    Manages startup and shutdown of background services:
    - Notification scheduler (APScheduler)

    Initiative: NOTIF-001 Phase 3
    """
    # Startup: Start notification scheduler
    logger.info("Starting notification scheduler...")
    scheduler = get_scheduler()
    scheduler.start()
    logger.info("Notification scheduler started successfully")

    yield

    # Shutdown: Stop notification scheduler gracefully
    logger.info("Stopping notification scheduler...")
    scheduler.stop(wait=True)
    logger.info("Notification scheduler stopped successfully")


# Initialize FastAPI app
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="CredentialMate - Healthcare Credential Management System",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
    lifespan=lifespan,
)

# Register rate limiter (HIPAA-002)
# Prevents brute force attacks on authentication endpoints
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# Configure CORS (HIPAA-014)
# Remove wildcard methods for production security
# Origins are configured in settings (env-specific)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,  # Required for httpOnly cookies
    allow_methods=["GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS"],  # OPTIONS required for CORS preflight
    allow_headers=["*"],  # Headers can stay wildcard (less risky)
    expose_headers=["X-Total-Count", "X-Page-Size", "X-Request-ID"],  # Expose pagination/request headers
    max_age=3600,  # Cache preflight requests for 1 hour (reduces OPTIONS calls)
)

# Add security headers middleware (HIPAA-006)
# Must be added AFTER CORS to avoid header conflicts
app.add_middleware(SecurityHeadersMiddleware)

# Add Prometheus metrics middleware
app.add_middleware(PrometheusMetricsMiddleware)

# Add audit logging middleware (HIPAA-001 - Phase 1)
# CRITICAL: Must be added AFTER authentication middleware would set request.state.user
# This middleware automatically logs all PHI access for HIPAA compliance
from app.middleware.audit_middleware import AuditLoggingMiddleware
app.add_middleware(AuditLoggingMiddleware)

# Set application info metric
app_info.labels(
    version=settings.APP_VERSION,
    environment=settings.ENVIRONMENT
).set(1)

# Register routers
# Note: Routers define their own prefixes, so we don't add prefixes here
app.include_router(auth.router, tags=["Authentication"])
app.include_router(password_reset.router, tags=["Password Reset"])
app.include_router(licenses.router, tags=["Licenses"])
app.include_router(cme_activities.router, tags=["CME Activities"])
app.include_router(cme_requirements.router, tags=["CME Requirements"])
app.include_router(governance.router, tags=["Governance"])
app.include_router(compliance.router, tags=["Compliance"])
app.include_router(admin.router, tags=["Admin"])
app.include_router(delegation.router, tags=["Delegation"])
app.include_router(notification_settings.router, tags=["Notifications"])
app.include_router(notifications.router, tags=["Notifications Admin"])
app.include_router(upload.router, tags=["Document Upload"])
app.include_router(documents.router, tags=["Documents"])
app.include_router(system.router, tags=["System"])
app.include_router(webhooks.router, tags=["Webhooks"])


@app.get("/")
async def root():
    """Root endpoint - Health check"""
    return {
        "message": "CredentialMate API",
        "version": settings.APP_VERSION,
        "status": "operational",
    }


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy"}


@app.get("/healthz")
async def healthz():
    """
    Enhanced health check endpoint with database connectivity and process info.

    Returns:
        dict: Health status with database connectivity and PID
    """
    import os
    from sqlalchemy import text
    from app.core.database import SessionLocal

    try:
        db = SessionLocal()
        try:
            # Test database connectivity
            db.execute(text("SELECT 1"))
            db_status = "connected"
        finally:
            db.close()
    except Exception as e:
        return {
            "status": "error",
            "pid": os.getpid(),
            "database": "disconnected",
            "error": str(e),
            "version": settings.APP_VERSION,
            "environment": settings.ENVIRONMENT
        }

    return {
        "status": "ok",
        "pid": os.getpid(),
        "database": db_status,
        "version": settings.APP_VERSION,
        "environment": settings.ENVIRONMENT
    }


@app.get("/metrics")
async def metrics():
    """
    Prometheus metrics endpoint.

    Returns metrics in Prometheus text format for scraping.
    """
    return get_metrics_response()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
    )
