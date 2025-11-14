#!/usr/bin/env python3
"""Quick check of database seed data"""
import sys
sys.path.insert(0, 'backend')

from app.core.database import SessionLocal
from app.models.user import User

db = SessionLocal()
try:
    count = db.query(User).count()
    print(f"Total users: {count}")

    if count == 0:
        print("\n❌ No users found! Database needs seeding.")
        print("\nRun this command to seed:")
        print("  python scripts/seed_all.py")
    else:
        # Check for Lauren
        lauren = db.query(User).filter(User.email == "lauren.chen@example.com").first()
        if lauren:
            print(f"\n✅ Lauren Chen exists!")
            print(f"   Email: {lauren.email}")
            print(f"   Active: {lauren.is_active}")
            print(f"   Role: {lauren.role}")
        else:
            print(f"\n❌ Lauren Chen not found!")

        # Show all users
        print(f"\nAll users in database:")
        users = db.query(User).all()
        for user in users:
            print(f"  - {user.email} ({user.role}) - Active: {user.is_active}")

except Exception as e:
    print(f"❌ Error: {e}")
finally:
    db.close()
