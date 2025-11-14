"""
SQLAlchemy database models for CredentialMate.

Models to be created in Week 1:
- User: User authentication and profile (with NPI)
- License: Medical licenses (multi-state support)
- CMEActivity: CME activity tracking

All models use PostgreSQL (per ADR-002) and follow NPI-centric design (per ADR-006).

Author: Claude Code
Module: models
"""

from app.core.database import Base

# Week 1 MVP Models
from app.models.user import User, UserRole
from app.models.license import License, LicenseStatus
from app.models.cme_activity import CMEActivity
from app.models.document import Document, DocumentType, DocumentStatus

# HIPAA Compliance Models (Agent 3)
from app.models.audit_log import AuditLog
from app.models.token_blacklist import TokenBlacklist
from app.models.change_event import ChangeEvent
from app.models.keystroke_log import KeystrokeLog
from app.models.password_reset import PasswordResetToken

# CME Requirements Models
from app.models.cme_requirements import (
    StateCMEBaseRequirement,
    ContentSpecificCME,
    ExemptionEquivalent,
    SpecialPopulationRequirement,
    StateBoardContact
)

# Delegation and Notification Models
from app.models.delegation import Delegation
from app.models.notification_settings import NotificationSettings
from app.models.notification_queue import NotificationQueue, NotificationStatus, NotificationType

__all__ = [
    "Base",
    "User",
    "UserRole",
    "License",
    "LicenseStatus",
    "CMEActivity",
    "Document",
    "DocumentType",
    "DocumentStatus",
    "AuditLog",
    "TokenBlacklist",
    "ChangeEvent",
    "KeystrokeLog",
    "PasswordResetToken",
    "StateCMEBaseRequirement",
    "ContentSpecificCME",
    "ExemptionEquivalent",
    "SpecialPopulationRequirement",
    "StateBoardContact",
    "Delegation",
    "NotificationSettings",
    "NotificationQueue",
    "NotificationStatus",
    "NotificationType",
]
