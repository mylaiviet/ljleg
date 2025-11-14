"""
Database connection and session management.

Uses SQLAlchemy with PostgreSQL (per ADR-002).
Provides async database session management for FastAPI.

Author: Claude Code
Module: core
"""

from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from typing import Generator
import logging
from pathlib import Path

# Load .env file BEFORE importing settings to ensure DATABASE_URL is loaded
from dotenv import load_dotenv
_env_file = Path(__file__).parent.parent.parent / "backend" / ".env"
load_dotenv(_env_file)

from app.core.config import settings

logger = logging.getLogger(__name__)

# Create SQLAlchemy engine
# Note: Using standard sync engine for now, can migrate to async later if needed
engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True,  # Verify connections before using
    pool_size=10,  # Connection pool size
    max_overflow=20,  # Max overflow connections
    echo=settings.DEBUG,  # Log SQL queries in debug mode
)

# Session factory
SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)

# Base class for all models
Base = declarative_base()


def get_db() -> Generator[Session, None, None]:
    """
    Dependency function to get database session.

    Yields:
        Database session

    Usage:
        @app.get("/items")
        def get_items(db: Session = Depends(get_db)):
            return db.query(Item).all()
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """
    Initialize database by creating all tables.

    Note: In production, use Alembic migrations instead of this function.
    This is primarily for development and testing.
    """
    logger.info("Initializing database...")
    Base.metadata.create_all(bind=engine)
    logger.info("Database initialized successfully")


def check_db_connection() -> bool:
    """
    Check if database connection is working.

    Returns:
        True if connection successful, False otherwise
    """
    try:
        db = SessionLocal()
        db.execute("SELECT 1")
        db.close()
        logger.info("Database connection successful")
        return True
    except Exception as e:
        logger.error(f"Database connection failed: {e}")
        return False
