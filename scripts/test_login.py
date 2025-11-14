import sys
from pathlib import Path
backend_path = Path(__file__).parent.parent / "backend"
sys.path.insert(0, str(backend_path))

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.core.config import settings
from app.core.security import verify_password, hash_password

# Create engine and session
engine = create_engine(settings.DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)
db = SessionLocal()

try:
    # Get admin user
    from app.models.user import User
    user = db.query(User).filter(User.email == "admin@test.com").first()

    if not user:
        print("❌ User admin@test.com not found")
        sys.exit(1)

    print(f"User found: {user.email}")
    print(f"Stored hash: {user.hashed_password}")
    print(f"Hash length: {len(user.hashed_password)}")

    # Test passwords
    passwords_to_test = ["test123", "test1234", "admin1234"]

    for pwd in passwords_to_test:
        result = verify_password(pwd, user.hashed_password)
        print(f"\nTesting '{pwd}': {'MATCH' if result else 'NO MATCH'}")

    # Generate a new hash for test1234 and show it
    new_hash = hash_password("test1234")
    print(f"\n\nNew hash for 'test1234': {new_hash}")
    print(f"Verify new hash with 'test1234': {verify_password('test1234', new_hash)}")

finally:
    db.close()
