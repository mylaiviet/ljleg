# QUICK FIX: Seed Production Database NOW

## Problem
- Backend is running ✅
- Database exists ✅
- **Test users NOT seeded** ❌

## Solution: Use EC2 Instance Connect (Browser - No SSH Key Needed)

### Step 1: Open Browser Terminal
1. Go to: https://console.aws.amazon.com/ec2/
2. Click **Instances**
3. Find **credentialmate-production** (i-02ae4cfb1f840c55f)
4. Click it → Click **Connect** button
5. Select **EC2 Instance Connect** tab
6. Click **Connect** button

### Step 2: Copy & Paste This Entire Block

```bash
docker exec credentialmate-backend-prod python3 << 'PYEOF'
import os, sys, uuid
sys.path.insert(0, '/app')
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.models.user import User, UserRole
from app.core.security import hash_password

print("[1/4] Connecting to database...")
db_url = os.getenv('DATABASE_URL')
engine = create_engine(db_url, future=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
session = SessionLocal()

print("[2/4] Seeding users...")
users = [
  {"email": "admin@test.com", "password": "test1234", "first": "Admin", "last": "User", "npi": "1234567890", "role": "admin"},
  {"email": "provider@test.com", "password": "test1234", "first": "Provider", "last": "User", "npi": "0987654321", "role": "provider"}
]

seeded = 0
for u in users:
  existing = session.query(User).filter(User.email == u["email"]).first()
  if not existing:
    user = User(
      id=uuid.uuid4(),
      email=u["email"],
      hashed_password=hash_password(u["password"]),
      first_name=u["first"],
      last_name=u["last"],
      npi=u["npi"],
      role=UserRole(u["role"]),
      is_active=True,
      is_verified=True
    )
    session.add(user)
    seeded += 1

print(f"[3/4] Committing {seeded} users...")
session.commit()
session.close()

print("[4/4] ✅ SUCCESS")
print("\nTest users created:")
print("  - admin@test.com / test1234")
print("  - provider@test.com / test1234")
PYEOF
```

### Step 3: Press Enter

You should see:
```
[1/4] Connecting to database...
[2/4] Seeding users...
[3/4] Committing 2 users...
[4/4] ✅ SUCCESS

Test users created:
  - admin@test.com / test1234
  - provider@test.com / test1234
```

### Step 4: Test Login

Open: https://credentialmate.com/login

Login with:
- Email: **admin@test.com**
- Password: **test1234**

---

**This is the fastest way. It takes 2 minutes and requires no SSH setup.**
