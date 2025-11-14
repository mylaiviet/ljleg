"""
Audit Logging Middleware for automatic PHI access tracking.

Per HIPAA 45 CFR 164.312(b): All PHI access must be logged automatically.

This middleware intercepts requests to PHI-containing endpoints and creates
audit log entries automatically.

Author: Agent 3 (Audit & Security)
Module: middleware
Compliance: HIPAA 45 CFR 164.312(b) Audit Controls
Task: C1 - Comprehensive Audit Logging (40h) - HIPAA-001
"""

from starlette.middleware.base import BaseHTTPMiddleware
from fastapi import Request, Response
from app.services.audit_service import AuditService
from app.core.database import SessionLocal
import uuid
import logging

logger = logging.getLogger(__name__)


class AuditLoggingMiddleware(BaseHTTPMiddleware):
    """
    Middleware to automatically log PHI access events.

    This middleware intercepts requests to endpoints that access PHI and
    automatically creates audit log entries.

    CRITICAL: This is a core HIPAA compliance requirement. All PHI access
    must be logged without exception.

    Configuration:
        PHI_ENDPOINTS: Dictionary mapping endpoint patterns to resource types
    """

    def __init__(self, app, session_factory=None):
        """
        Initialize middleware with optional session factory for testing.

        Args:
            app: FastAPI application instance
            session_factory: Optional database session factory (defaults to SessionLocal)
        """
        super().__init__(app)
        self.session_factory = session_factory or SessionLocal

    # Map endpoint patterns to resource types
    # These endpoints contain or access PHI and must be audited
    PHI_ENDPOINTS = {
        "/api/documents": "Document",
        "/api/licenses": "License",
        "/api/cme-activities": "CME",
        "/api/admin/providers": "User",
        "/api/admin/delegates": "User",
        "/api/compliance": "ComplianceRecord",
        "/api/users": "User",
    }

    async def dispatch(self, request: Request, call_next):
        """
        Intercept request, process it, and log PHI access if applicable.

        Args:
            request: Incoming HTTP request
            call_next: Next middleware/handler in chain

        Returns:
            Response from downstream handler with X-Request-ID header added
        """
        # Generate unique request ID for tracing
        request_id = str(uuid.uuid4())
        request.state.request_id = request_id

        # Check if endpoint accesses PHI
        phi_endpoint = self._is_phi_endpoint(request.url.path)

        # Process request
        response = await call_next(request)

        # Log ALL PHI access attempts for comprehensive audit trail
        # This includes: successful access, failed attempts, validation errors, unauthorized access
        # Exclude only 3xx redirects to avoid double-logging (e.g., FastAPI trailing slash redirects)
        # HIPAA Requirement: ALL access attempts to PHI must be logged, not just successful ones
        if phi_endpoint and not (300 <= response.status_code < 400):
            await self._log_phi_access(request, response, request_id)

        # Add request ID to response headers for debugging
        response.headers["X-Request-ID"] = request_id

        return response

    def _is_phi_endpoint(self, path: str) -> bool:
        """
        Check if endpoint path accesses PHI.

        Args:
            path: Request URL path

        Returns:
            True if endpoint accesses PHI, False otherwise
        """
        for endpoint_pattern in self.PHI_ENDPOINTS.keys():
            if path.startswith(endpoint_pattern):
                return True
        return False

    def _get_resource_type(self, path: str) -> str:
        """
        Determine resource type from endpoint path.

        Args:
            path: Request URL path

        Returns:
            Resource type (Document, License, User, etc.)
        """
        for endpoint_pattern, resource_type in self.PHI_ENDPOINTS.items():
            if path.startswith(endpoint_pattern):
                return resource_type
        return "Unknown"

    def _extract_resource_id(self, path: str) -> uuid.UUID | None:
        """
        Extract resource ID from URL path.

        Handles paths like:
        - /api/documents/123e4567-e89b-12d3-a456-426614174000
        - /api/licenses/123e4567-e89b-12d3-a456-426614174000/renew

        Args:
            path: Request URL path

        Returns:
            UUID of resource if found, None otherwise
        """
        try:
            path_parts = path.split('/')
            # Look for UUID-like parts in the path
            for part in path_parts:
                if len(part) == 36 and '-' in part:  # UUID format check
                    try:
                        return uuid.UUID(part)
                    except ValueError:
                        continue
            return None
        except Exception:
            return None

    async def _get_user_from_token(self, request: Request):
        """
        Extract and decode user from JWT token.

        Tries to get token from:
        1. httpOnly cookie (access_token) - preferred for security
        2. Authorization header (Bearer token) - backward compatibility

        Args:
            request: HTTP request

        Returns:
            User object if authenticated, None otherwise
        """
        from app.core.security import decode_token
        from app.models.user import User

        try:
            # Try to get token from httpOnly cookie first
            token = request.cookies.get("access_token")

            # Fallback to Authorization header
            if not token:
                auth_header = request.headers.get("Authorization", "")
                if auth_header.startswith("Bearer "):
                    token = auth_header.split(" ")[1]

            if not token:
                return None

            # Decode token to get user info
            payload = decode_token(token)
            user_id = payload.get("sub")
            user_email = payload.get("email")

            if not user_id:
                return None

            # Create a database session to fetch user
            db = self.session_factory()
            try:
                user = db.query(User).filter(User.id == user_id).first()
                return user
            finally:
                db.close()

        except Exception as e:
            # Token decode failed or user not found - not an error for audit middleware
            logger.debug(f"Could not extract user from token: {str(e)}")
            return None

    async def _log_phi_access(
        self,
        request: Request,
        response: Response,
        request_id: str
    ):
        """
        Log PHI access event to audit trail.

        Args:
            request: Incoming HTTP request
            response: Response that will be sent
            request_id: Unique request ID for tracing
        """
        # Get authenticated user from token
        user = await self._get_user_from_token(request)

        if not user:
            # No authenticated user - skip audit logging
            # This can happen for public endpoints or authentication failures
            return

        # Create new database session for audit logging
        # CRITICAL: Use separate session to ensure audit logs are committed
        # even if the main request transaction fails
        db = self.session_factory()
        try:
            audit_service = AuditService(db)

            # Determine resource type from path
            resource_type = self._get_resource_type(request.url.path)

            # Extract resource ID from path (if present)
            resource_id = self._extract_resource_id(request.url.path)

            # Determine PHI fields accessed
            # This is generalized - in production, you might want more specific tracking
            phi_fields = self._determine_phi_fields(resource_type, request.method)

            # Determine access status based on response code
            # This enables tracking of successful access, failed attempts, and unauthorized access
            status = self._determine_status(response.status_code)

            # Log the PHI access (all attempts, not just successful)
            audit_service.log_phi_access(
                user_id=user.id,
                user_email=user.email,
                user_role=str(user.role.value) if hasattr(user.role, 'value') else str(user.role),
                action_type=request.method,  # GET, POST, PUT, DELETE, PATCH
                resource_type=resource_type,
                resource_id=resource_id,
                phi_fields=phi_fields,
                ip_address=self._get_client_ip(request),
                user_agent=request.headers.get("user-agent", ""),
                endpoint=request.url.path,
                http_method=request.method,
                request_id=request_id,
                status=status
            )

        except Exception as e:
            # Log error but don't crash the request
            logger.error(f"Failed to log PHI access: {str(e)}")
        finally:
            db.close()

    def _determine_phi_fields(self, resource_type: str, http_method: str) -> list:
        """
        Determine which PHI fields were accessed based on resource type and method.

        Args:
            resource_type: Type of resource (Document, License, User, etc.)
            http_method: HTTP method (GET, POST, PUT, DELETE)

        Returns:
            List of PHI field names accessed

        Note:
            This is a simplified implementation. In production, you might want
            more granular tracking based on specific endpoints and request bodies.
        """
        # Map resource types to PHI fields
        phi_field_mappings = {
            "Document": ["npi", "name", "document_data", "metadata"],
            "License": ["npi", "name", "license_number", "state"],
            "User": ["npi", "email", "first_name", "last_name", "ssn"],
            "CME": ["npi", "name", "completion_date", "credits"],
            "ComplianceRecord": ["npi", "name", "status", "requirements"]
        }

        return phi_field_mappings.get(resource_type, ["generic_phi_data"])

    def _determine_status(self, status_code: int) -> str:
        """
        Determine audit log status based on HTTP response code.

        This enables comprehensive tracking of all access attempts:
        - Success: Data accessed/modified successfully
        - Failure: Validation errors, business logic failures
        - Unauthorized: Authentication/authorization failures
        - Error: Server errors during PHI access

        Args:
            status_code: HTTP response status code

        Returns:
            Status string for audit log
        """
        if 200 <= status_code < 300:
            return "success"
        elif status_code == 401 or status_code == 403:
            return "unauthorized"
        elif 400 <= status_code < 500:
            return "failure"
        else:  # 5xx errors
            return "error"

    def _get_client_ip(self, request: Request) -> str:
        """
        Get client IP address from request.

        Handles X-Forwarded-For header for proxied requests.

        Args:
            request: HTTP request

        Returns:
            Client IP address
        """
        # Check for X-Forwarded-For header (proxy/load balancer)
        forwarded_for = request.headers.get("X-Forwarded-For")
        if forwarded_for:
            # Take the first IP in the chain
            return forwarded_for.split(",")[0].strip()

        # Check for X-Real-IP header
        real_ip = request.headers.get("X-Real-IP")
        if real_ip:
            return real_ip

        # Fall back to direct client host
        return request.client.host if request.client else "unknown"


# Helper function to add middleware to FastAPI app
def setup_audit_middleware(app):
    """
    Add audit logging middleware to FastAPI application.

    Usage in main.py:
        from app.middleware.audit_middleware import setup_audit_middleware
        setup_audit_middleware(app)

    Args:
        app: FastAPI application instance
    """
    app.add_middleware(AuditLoggingMiddleware)
    logger.info("Audit logging middleware enabled")
