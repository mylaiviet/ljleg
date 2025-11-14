"""
Rate limiting configuration for authentication endpoints.

Implements in-memory rate limiting using slowapi to prevent brute force attacks.
Suitable for <10 concurrent users (no Redis needed).

HIPAA Compliance: 164.308(a)(5)(ii)(D) - Password safeguarding procedures
OWASP: A7:2017 - Broken Authentication mitigation
"""

import os

# WORKAROUND: Prevent slowapi from reading .env file
# slowapi internally uses Starlette Config which tries to read .env
# This can cause UnicodeDecodeError on Windows with certain characters
# Set this env var BEFORE importing slowapi to disable .env reading
if not os.environ.get("ENV_FILE_READ"):
    os.environ["ENV_FILE_READ"] = "false"

from slowapi import Limiter
from slowapi.util import get_remote_address

# Create global limiter instance
# Rate limits are enforced per IP address
limiter = Limiter(
    key_func=get_remote_address,  # Rate limit by IP address
    default_limits=["100/minute"],  # Default: 100 requests per minute for all endpoints
    headers_enabled=True,  # Include rate limit headers in responses
    storage_uri="memory://",  # Use in-memory storage (no Redis needed for low traffic)
    enabled=True,  # Explicitly enable (default)
    swallow_errors=False,  # Raise exceptions for debugging
)

# Rate limit definitions (documented for reference)
# These are applied as decorators on specific endpoints:
#
# Login: 5/15minutes - Prevents brute force password attacks
# Register: 3/hour - Prevents spam account creation
# Refresh: 10/minute - Prevents token brute force attacks
#
# Note: In-memory rate limiting resets on server restart.
# For production with high traffic, consider Redis-backed storage.
