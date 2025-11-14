"""
Configuration management for CredentialMate backend.

Loads environment variables and provides application-wide configuration.
Per ADR-002, PostgreSQL is REQUIRED (no SQLite fallback).

Environment Variables Required:
- DATABASE_URL: PostgreSQL connection string
- SECRET_KEY: JWT signing key
- ENVIRONMENT: dev, staging, or production

Author: Claude Code
Module: core
"""

import os
from typing import List, Optional
from pathlib import Path
from pydantic_settings import BaseSettings
from pydantic import field_validator, ValidationInfo

# Load .env file explicitly before anything else
from dotenv import load_dotenv
_env_file = Path(__file__).parent.parent.parent / "backend" / ".env"
load_dotenv(_env_file)


class Settings(BaseSettings):
    """
    Application settings loaded from environment variables.

    All settings have defaults for development, but production
    requires explicit configuration.
    """

    # Application
    APP_NAME: str = "CredentialMate"
    APP_VERSION: str = "0.1.0"
    ENVIRONMENT: str = "development"
    DEBUG: bool = False
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    RELOAD: bool = True

    # Database (PostgreSQL ONLY - per ADR-002)
    DATABASE_URL: str = ""
    TEST_DATABASE_URL: Optional[str] = None

    # Security
    SECRET_KEY: str = ""
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # Encryption (HIPAA-007)
    ENCRYPTION_KEY: str = ""

    # CORS (HIPAA-014)
    # Development: localhost origins
    # Production: Set in .env as comma-separated list (e.g., "https://credentialmate.com,https://www.credentialmate.com")
    CORS_ORIGINS: str = "http://localhost:3000,http://localhost:3001,http://127.0.0.1:3000,http://127.0.0.1:3001"

    # AWS (for AI document upload feature)
    AWS_REGION: str = "us-east-1"
    AWS_ACCESS_KEY_ID: Optional[str] = None
    AWS_SECRET_ACCESS_KEY: Optional[str] = None
    AWS_S3_BUCKET: Optional[str] = None
    AWS_BEDROCK_MODEL: str = "anthropic.claude-3-sonnet-20240229-v1:0"
    AWS_SQS_QUEUE_URL: Optional[str] = None  # SQS queue URL for async jobs
    USE_MOCK_DOCUMENT_PARSER: bool = False

    # File Storage (DOC-001)
    FILE_STORAGE_TYPE: str = "local"  # "local" or "s3"
    FILE_STORAGE_LOCAL_PATH: str = "./uploads"
    S3_ENABLE_VERSIONING: bool = True
    S3_ENCRYPTION_TYPE: str = "AES256"

    # Document parsing hybrid approach
    ENABLE_CONVERSATIONAL_PARSING: bool = True  # Enable conversational fallback
    CONVERSATIONAL_CONFIDENCE_THRESHOLD_HIGH: float = 0.90  # Use rigid schema above this
    CONVERSATIONAL_CONFIDENCE_THRESHOLD_LOW: float = 0.70   # Use conversational below this

    # HIPAA Compliance
    AUDIT_LOG_ENABLED: bool = True
    ENCRYPTION_AT_REST: bool = True
    PHI_LOGGING_DISABLED: bool = True

    # Debug and Logging
    AUTH_DEBUG: bool = False
    LOG_LEVEL: str = "INFO"

    # Mock Data Configuration
    SHOW_MOCK_DATA_WARNING: bool = True  # Set to False to hide mock data warnings

    # AWS SES Configuration (NOTIF-001)
    AWS_SES_REGION: str = "us-east-1"
    AWS_SES_FROM_EMAIL: str = "noreply@credentialmate.com"
    AWS_SES_FROM_NAME: str = "CredentialMate"
    AWS_SES_REPLY_TO: str = "support@credentialmate.com"
    AWS_SES_CONFIGURATION_SET: Optional[str] = None
    AWS_SES_RATE_LIMIT: int = 14  # Messages per second (SES default)

    # Email Feature Flags (NOTIF-001)
    EMAIL_ENABLED: bool = True
    EMAIL_PROVIDER: str = "aws_ses"  # aws_ses, sendgrid, mock
    EMAIL_RETRY_ATTEMPTS: int = 3
    EMAIL_RETRY_DELAY_SECONDS: int = 60
    EMAIL_MAX_SIZE_MB: int = 10  # AWS SES limit

    @field_validator("DATABASE_URL")
    @classmethod
    def validate_database_url(cls, v: str) -> str:
        """
        Validate DATABASE_URL is set and is PostgreSQL.

        Per ADR-002: No SQLite fallback allowed.

        Args:
            v: DATABASE_URL value

        Returns:
            Validated DATABASE_URL

        Raises:
            ValueError: If DATABASE_URL is missing or not PostgreSQL
        """
        if not v:
            raise ValueError(
                "DATABASE_URL environment variable is required. "
                "No SQLite fallback is supported. "
                "Please set DATABASE_URL to a PostgreSQL connection string."
            )

        if not v.startswith("postgresql"):
            raise ValueError(
                f"Only PostgreSQL is supported (got: {v[:20]}...). "
                "Per ADR-002, SQLite is not allowed to prevent environment drift."
            )

        return v

    @field_validator("SECRET_KEY")
    @classmethod
    def validate_secret_key(cls, v: str, info: ValidationInfo) -> str:
        """
        Validate SECRET_KEY is set in non-development environments.

        Args:
            v: SECRET_KEY value
            info: Validation context with other field values

        Returns:
            Validated SECRET_KEY

        Raises:
            ValueError: If SECRET_KEY is missing in production
        """
        environment = info.data.get("ENVIRONMENT", "development")

        if not v and environment != "development":
            raise ValueError(
                "SECRET_KEY environment variable is required in non-development environments. "
                "Generate a secure key using: openssl rand -hex 32"
            )

        if not v:
            # Default for development only
            print("WARNING: Using default SECRET_KEY for development. DO NOT USE IN PRODUCTION.")
            return "development-secret-key-change-in-production"

        if len(v) < 32:
            raise ValueError("SECRET_KEY must be at least 32 characters long")

        return v

    def __init__(self, **kwargs):
        """
        Initialize settings with AWS Secrets Manager integration for production.

        In production environments, sensitive configuration is loaded from
        AWS Secrets Manager instead of .env files for HIPAA compliance.

        HIPAA-004: AWS Secrets Manager Integration
        """
        super().__init__(**kwargs)

        # Load from AWS Secrets Manager in production only
        if self.ENVIRONMENT == "production":
            try:
                from app.services.secrets_manager import get_secrets_manager
                sm = get_secrets_manager()

                # Database credentials
                db_creds = sm.get_database_credentials()
                self.DATABASE_URL = db_creds['connection_string']

                # JWT secret
                self.SECRET_KEY = sm.get_jwt_secret()

                # Encryption key (for field-level encryption)
                self.ENCRYPTION_KEY = sm.get_encryption_key()

                # AWS configuration
                aws_config = sm.get_aws_config()
                self.AWS_S3_BUCKET = aws_config['s3_bucket']
                self.AWS_REGION = aws_config.get('region', 'us-east-1')

                print("✓ Successfully loaded secrets from AWS Secrets Manager")

            except Exception as e:
                print(f"ERROR: Failed to load secrets from AWS Secrets Manager: {e}")
                print("Ensure AWS credentials are configured and IAM permissions are correct.")
                raise

    @field_validator("CORS_ORIGINS")
    @classmethod
    def parse_cors_origins(cls, v) -> List[str]:
        """
        Parse CORS_ORIGINS from comma-separated string.

        Args:
            v: CORS_ORIGINS value (comma-separated string)

        Returns:
            List of origin URLs
        """
        if isinstance(v, str):
            return [origin.strip() for origin in v.split(",")]
        if isinstance(v, list):
            return v
        return [v]

    class Config:
        env_file = ".env"
        case_sensitive = True


# Global settings instance
settings = Settings()

# Validate critical settings on startup
def validate_production_settings() -> None:
    """
    Validate all critical settings for production environment.

    Raises:
        ValueError: If any critical production setting is misconfigured
    """
    if settings.ENVIRONMENT == "production":
        errors = []

        if settings.DEBUG:
            errors.append("DEBUG must be False in production")

        if settings.SECRET_KEY == "development-secret-key-change-in-production":
            errors.append("SECRET_KEY must be changed in production")

        if not settings.AUDIT_LOG_ENABLED:
            errors.append("AUDIT_LOG_ENABLED must be True for HIPAA compliance")

        if not settings.ENCRYPTION_AT_REST:
            errors.append("ENCRYPTION_AT_REST must be True for HIPAA compliance")

        if not settings.PHI_LOGGING_DISABLED:
            errors.append("PHI_LOGGING_DISABLED must be True for HIPAA compliance")

        if errors:
            raise ValueError(
                f"Production configuration errors:\n" + "\n".join(f"- {err}" for err in errors)
            )


# Run validation on import if in production
if settings.ENVIRONMENT == "production":
    validate_production_settings()
