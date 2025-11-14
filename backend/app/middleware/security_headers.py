"""
HIPAA-compliant security headers middleware for CredentialMate.

Implements comprehensive security headers following OWASP best practices
and HIPAA security requirements (45 CFR 164.312).

Security Headers Implemented:
- X-Content-Type-Options: Prevents MIME-sniffing attacks
- X-Frame-Options: Prevents clickjacking attacks
- X-XSS-Protection: Enables browser XSS protection
- Strict-Transport-Security: Enforces HTTPS connections
- Content-Security-Policy: Restricts resource loading
- Referrer-Policy: Controls referrer information
- Permissions-Policy: Restricts browser features

Related: HIPAA-006, OWASP A6:2017 Security Misconfiguration

Author: Agent 1 (Backend - Security & Headers)
Session: 20251111-181858
"""

from starlette.middleware.base import BaseHTTPMiddleware
from fastapi import Request, Response
from typing import Callable


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """
    Middleware to add HIPAA-compliant security headers to all HTTP responses.

    This middleware adds comprehensive security headers to protect against
    common web vulnerabilities including XSS, clickjacking, MIME-sniffing,
    and insecure connections.

    Usage:
        app.add_middleware(SecurityHeadersMiddleware)

    Headers Added:
        - X-Content-Type-Options: nosniff
        - X-Frame-Options: DENY
        - X-XSS-Protection: 1; mode=block
        - Strict-Transport-Security: max-age=31536000; includeSubDomains
        - Content-Security-Policy: default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'
        - Referrer-Policy: strict-origin-when-cross-origin
        - Permissions-Policy: geolocation=(), microphone=(), camera=()
    """

    async def dispatch(
        self, request: Request, call_next: Callable
    ) -> Response:
        """
        Process request and add security headers to response.

        Args:
            request: Incoming HTTP request
            call_next: Next middleware/handler in chain

        Returns:
            Response with security headers added
        """
        # Process request through rest of middleware chain
        response = await call_next(request)

        # Add security headers to response

        # Prevent MIME-sniffing attacks
        # Ensures browsers respect Content-Type header
        response.headers["X-Content-Type-Options"] = "nosniff"

        # Prevent clickjacking attacks
        # Prevents page from being embedded in iframes
        response.headers["X-Frame-Options"] = "DENY"

        # Enable XSS protection in older browsers
        # Modern browsers have this enabled by default
        response.headers["X-XSS-Protection"] = "1; mode=block"

        # Enforce HTTPS connections (HSTS)
        # Forces browser to use HTTPS for 1 year, including all subdomains
        # CRITICAL for HIPAA - prevents downgrade attacks
        response.headers["Strict-Transport-Security"] = (
            "max-age=31536000; includeSubDomains"
        )

        # Content Security Policy (CSP)
        # Restricts what resources can be loaded
        # 'unsafe-inline' needed for some React/Next.js functionality
        # TODO: Tighten CSP once frontend is fully audited
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; "
            "script-src 'self' 'unsafe-inline'; "
            "style-src 'self' 'unsafe-inline'"
        )

        # Control referrer information leakage
        # Sends full referrer for same-origin, only origin for cross-origin HTTPS
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"

        # Disable unnecessary browser features
        # Prevents access to geolocation, microphone, and camera
        # PHI protection - no need for these features in credential management
        response.headers["Permissions-Policy"] = (
            "geolocation=(), microphone=(), camera=()"
        )

        return response
