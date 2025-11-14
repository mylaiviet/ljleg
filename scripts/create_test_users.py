"""
Create test users for development environment.
Creates:
1. admin@test.com (Admin role) - password: test123
2. provider@test.com (Provider role) - password: test123
"""

import sys
import os
from pathlib import Path

# Add backend to path
backend_path = Path(__file__).parent.parent / "backend"
sys.path.insert(0, str(backend_path))

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.models.user import User, UserRole
from app.core.security import get_password_hash
from app.core.config import settings

def create_test_users():
    """Create test users in the database."""
    print("Creating test users...")

    # Create engine and session
    engine = create_engine(settings.DATABASE_URL)
    SessionLocal = sessionmaker(bind=engine)
    db = SessionLocal()

    try:
        # Check if users already exist
        existing_admin = db.query(User).filter(User.email == "admin@test.com").first()
        existing_provider = db.query(User).filter(User.email == "provider@test.com").first()

        if existing_admin:
            print("❌ admin@test.com already exists - skipping")
        else:
            # Create admin user
            admin = User(
                email="admin@test.com",
                hashed_password=get_password_hash("test123"),
                role=UserRole.ADMIN,
                npi="1234567890",  # Required field
                first_name="Admin",
                last_name="User",
                is_active=True,
                email_verified=True
            )
            db.add(admin)
            db.commit()
            print("✅ Created admin@test.com (password: test123)")

        if existing_provider:
            print("❌ provider@test.com already exists - skipping")
        else:
            # Create provider user
            provider = User(
                email="provider@test.com",
                hashed_password=get_password_hash("test123"),
                role=UserRole.PROVIDER,
                npi="9876543210",  # Required field
                first_name="Provider",
                last_name="User",
                is_active=True,
                email_verified=True
            )
            db.add(provider)
            db.commit()
            print("✅ Created provider@test.com (password: test123)")

        print("\n✅ Test users created successfully!")
        print("\nLogin credentials:")
        print("Admin:    admin@test.com / test123")
        print("Provider: provider@test.com / test123")

    except Exception as e:
        print(f"❌ Error creating test users: {e}")
        db.rollback()
        raise
    finally:
        db.close()

if __name__ == "__main__":
    create_test_users()
