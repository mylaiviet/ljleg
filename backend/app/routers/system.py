"""
System information and health check endpoints.

Provides endpoints for system status, environment information,
and mock data detection.

Author: Claude Code
Module: routers
"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import text
from typing import Dict, Any

from app.core.database import get_db
from app.core.config import settings

router = APIRouter(prefix="/api/system", tags=["system"])


@router.get("/info")
async def get_system_info(db: Session = Depends(get_db)) -> Dict[str, Any]:
    """
    Get system information including environment and mock data status.

    Returns:
        Dict containing:
        - environment: Current environment (development, staging, production)
        - has_mock_data: Boolean indicating if test/mock data exists
        - mock_data_details: Details about mock users if found
    """
    # Check for test/mock users in database
    has_mock_data = False
    mock_user_count = 0
    mock_domains = []

    try:
        # Check for @test.com users
        result = db.execute(
            text("SELECT COUNT(*) FROM users WHERE email LIKE '%@test.com'")
        )
        test_users = result.scalar() or 0

        # Check for @example.com users
        result = db.execute(
            text("SELECT COUNT(*) FROM users WHERE email LIKE '%@example.com'")
        )
        example_users = result.scalar() or 0

        mock_user_count = test_users + example_users
        has_mock_data = mock_user_count > 0

        if test_users > 0:
            mock_domains.append("@test.com")
        if example_users > 0:
            mock_domains.append("@example.com")

    except Exception as e:
        # If we can't check, assume no mock data
        print(f"Error checking for mock data: {e}")

    return {
        "environment": settings.ENVIRONMENT,
        "app_name": settings.APP_NAME,
        "app_version": settings.APP_VERSION,
        "has_mock_data": has_mock_data,
        "show_mock_data_warning": settings.SHOW_MOCK_DATA_WARNING,
        "mock_data_details": {
            "user_count": mock_user_count,
            "domains": mock_domains
        } if has_mock_data else None
    }


@router.get("/health")
async def health_check(db: Session = Depends(get_db)) -> Dict[str, str]:
    """
    Basic health check endpoint.

    Returns:
        Dict with status "healthy" if database is accessible
    """
    try:
        # Test database connection
        db.execute(text("SELECT 1"))
        return {"status": "healthy"}
    except Exception as e:
        return {"status": "unhealthy", "error": str(e)}
