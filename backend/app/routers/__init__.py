"""
API routers for CredentialMate.

Routers define API endpoints and handle HTTP requests/responses.

Existing routers:
- governance: Governance dashboard API (Phase 1B)

Routers to be created in Week 1:
- auth: Authentication (login, register, refresh token)
- users: User management
- licenses: License CRUD operations
- cme_activities: CME activity tracking
- dashboard: Compliance dashboard API

Author: Claude Code
Module: routers
"""

# Routers will be imported here as they are created
from app.routers import governance
from app.routers import cme_requirements

# from app.routers import auth
# from app.routers import users
# from app.routers import licenses
# from app.routers import cme_activities
# from app.routers import dashboard
