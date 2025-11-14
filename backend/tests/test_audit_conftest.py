"""
Minimal pytest configuration for audit logging tests.
Avoids loading the full app to prevent encoding issues.
"""

import pytest
import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Import models
import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app.core.database import Base

# Use test database
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://credentialmate:credentialmate_dev_pwd@localhost:5432/credentialmate")
test_db_url = DATABASE_URL.rsplit("/", 1)[0] + "/credentialmate_test"

engine = create_engine(
    test_db_url,
    pool_pre_ping=True,
    pool_size=5,
    max_overflow=10,
)

TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(scope="function")
def db_session():
    """
    Create a fresh database session for each test.
    """
    # Drop all tables first
    Base.metadata.drop_all(bind=engine)

    # Create tables
    Base.metadata.create_all(bind=engine)

    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        # Drop all tables after test
        Base.metadata.drop_all(bind=engine)
