import sys
from pathlib import Path
backend_path = Path(__file__).parent.parent / "backend"
sys.path.insert(0, str(backend_path))

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.core.config import settings
from app.core.security import hash_password

# Create engine and session
engine = create_engine(settings.DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)
db = SessionLocal()

try:
    from app.models.user import User

    # Update both users with correct password hash
    password = "test1234"
    hashed = hash_password(password)

    print(f"Generated hash for '{password}': {hashed[:20]}...")

    # Update admin@test.com
    admin = db.query(User).filter(User.email == "admin@test.com").first()
    if admin:
        admin.hashed_password = hashed
        print(f"[OK] Updated admin@test.com")

    # Update provider@test.com
    provider = db.query(User).filter(User.email == "provider@test.com").first()
    if provider:
        provider.hashed_password = hashed
        print(f"[OK] Updated provider@test.com")

    db.commit()
    print(f"\n[SUCCESS] Passwords updated successfully!")
    print(f"Both users now have password: {password}")

except Exception as e:
    print(f"[ERROR] Error: {e}")
    db.rollback()
finally:
    db.close()
