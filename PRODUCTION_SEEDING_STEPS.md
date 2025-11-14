# Production Database Seeding - Step by Step

## Problem
Login not working on production because test users are not seeded in the database.

## Solution
Seed test users via the EC2 browser terminal (no SSH key needed).

## Steps

### 1. Open EC2 Instance Connect in Browser
- Go to: https://console.aws.amazon.com/ec2/
- Click **Instances** → Find **credentialmate-production**
- Click the instance → Click **Connect** button
- Select **EC2 Instance Connect** tab
- Click **Connect** (opens browser terminal)

### 2. Run This Command in the Browser Terminal

Copy and paste this entire block:

```bash
docker exec credentialmate-backend-prod python3 << 'EOF'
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
  if not session.query(User).filter(User.email == u["email"]).first():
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
print("\nTest users seeded:")
print("  Email: admin@test.com / Password: test1234")
print("  Email: provider@test.com / Password: test1234")
EOF
```

### 3. Expected Output

```
[1/4] Connecting to database...
[2/4] Seeding users...
[3/4] Committing 2 users...
[4/4] ✅ SUCCESS

Test users seeded:
  Email: admin@test.com / Password: test1234
  Email: provider@test.com / Password: test1234
```

### 4. Test Login

Open your browser and go to:
```
https://credentialmate.com/login
```

Login with:
- **Email**: admin@test.com
- **Password**: test1234

You should be redirected to the dashboard.

## Troubleshooting

### If command fails with "Module not found"
The Docker image might not have the required Python modules. Check the logs:
```bash
docker logs credentialmate-backend-prod --tail 50
```

### If connection error occurs
The database might not be accessible. Verify:
```bash
docker exec credentialmate-backend-prod curl http://localhost:8000/api/docs
```

This should return the Swagger API docs HTML.

### If users already exist
The script checks for existing users and skips if they're already seeded. If you want to reseed, delete the users from the database first via psql or the backend admin panel.

---

**Created**: 2025-11-11
**Status**: Ready to execute
