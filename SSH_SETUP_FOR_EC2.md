# Setting Up SSH Access to EC2 for Database Seeding

**Goal**: Connect to EC2 from your local Windows machine using SSH (instead of typing in browser terminal)

**Benefits**:
- Full copy-paste support
- Proper terminal with autocomplete
- Run long commands easily
- Use your local tools to manage the connection

---

## Step 1: Download Existing SSH Key Pair from AWS Console

Good news! The key pair `credentialmate-key` already exists in your AWS account. We just need to download it:

1. Go to AWS Console: https://console.aws.amazon.com/ec2/
2. Navigate to **EC2 Dashboard** → **Key Pairs** (left sidebar)
3. You should see `credentialmate-key` (RSA type) in the list
4. Click on `credentialmate-key` to select it
5. Look for a download button or right-click → **Download key pair**
6. Your browser will download `credentialmate-key.pem` to your Downloads folder
7. **Move it to your credentialmate project**:
   ```
   Move: C:\Users\YourUsername\Downloads\credentialmate-key.pem
   To:   C:\credentialmate\infrastructure\terraform\credentialmate-key.pem
   ```

**Note**: If you previously downloaded this key, you may already have it. Check your Downloads folder first.

---

## Step 2: Fix SSH Key Permissions (Windows)

SSH requires the private key to have restricted permissions:

### Option A: Using Windows Explorer (Easiest)
1. Right-click `C:\credentialmate\infrastructure\terraform\credentialmate-key.pem`
2. Select **Properties** → **Security** tab
3. Click **Advanced** → **Disable Inheritance** → **Remove all**
4. Click **Add** → **Select a Principal** → type your username → check permissions
5. Give yourself **Full Control**
6. Click OK and Apply

### Option B: Using PowerShell
```powershell
# Run as Administrator
$keyPath = "C:\credentialmate\infrastructure\terraform\credentialmate-key.pem"
icacls $keyPath /reset /grant:r "$env:username`:F" /inheritance:r
```

---

## Step 3: Connect via SSH from Your Local Machine

### Using PowerShell (Built-in)
```powershell
# Navigate to your project directory
cd C:\credentialmate

# Connect to EC2
ssh -i infrastructure/terraform/credentialmate-key.pem ubuntu@[REDACTED-PUBLIC-IP]
```

### Using Git Bash (If you have Git installed)
```bash
cd /c/credentialmate
ssh -i infrastructure/terraform/credentialmate-key.pem ubuntu@[REDACTED-PUBLIC-IP]
```

**Expected Output**:
```
The authenticity of host '[REDACTED-PUBLIC-IP] ([REDACTED-PUBLIC-IP])' can't be established.
ECDSA key fingerprint is SHA256:xxxxx
Are you sure you want to continue connecting (yes/no/fingerprint)? yes

Welcome to Ubuntu 22.04 LTS
ubuntu@credentialmate:~$
```

---

## Step 4: Run the Database Seeding Command

Once connected via SSH, execute the seeding inside Docker:

```bash
# You'll be in /home/ubuntu
# No need to navigate - run this command directly

docker exec credentialmate-backend-prod python3 << 'EOF'
import os
import sys
import json
from pathlib import Path

# Set up paths
os.environ['PYTHONPATH'] = '/app'
sys.path.insert(0, '/app')

# Get database credentials from environment
db_url = os.getenv('DATABASE_URL')
print(f"[1/4] Connecting to: {db_url.split('@')[1] if '@' in db_url else 'unknown'}")

# Import ORM
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.models.user import User, UserRole
from app.core.security import hash_password
import uuid

# Test users to seed
test_users = [
    {
        "email": "admin@test.com",
        "password": "test1234",
        "first_name": "Admin",
        "last_name": "User",
        "npi": "1234567890",
        "role": "admin"
    },
    {
        "email": "provider@test.com",
        "password": "test1234",
        "first_name": "Provider",
        "last_name": "User",
        "npi": "0987654321",
        "role": "provider"
    }
]

try:
    print("[2/4] Creating database connection...")
    engine = create_engine(db_url, future=True)
    SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    session = SessionLocal()

    print("[3/4] Seeding users to database...")
    seeded = 0
    for user_data in test_users:
        existing = session.query(User).filter(User.email == user_data['email']).first()
        if not existing:
            user = User(
                id=uuid.uuid4(),
                email=user_data['email'],
                hashed_password=hash_password(user_data['password']),
                first_name=user_data['first_name'],
                last_name=user_data['last_name'],
                npi=user_data['npi'],
                role=UserRole(user_data['role']),
                is_active=True,
                is_verified=True
            )
            session.add(user)
            seeded += 1

    session.commit()
    session.close()
    print(f"[4/4] Successfully seeded {seeded} users")
    print("\n[OK] DATABASE SEEDING COMPLETE")
    print("\nTest these credentials at: https://credentialmate.com/login")
    print("  Email: admin@test.com")
    print("  Password: test1234")

except Exception as e:
    print(f"[ERROR] {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
EOF
```

---

## Step 5: Verify the Fix Works

After seeding completes, test the login:

```bash
# Test backend health
curl https://credentialmate.com/api/health

# Test login with curl
curl -X POST https://credentialmate.com/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@test.com","password":"test1234"}'

# Expected: Should return a response with "access_token" field
```

Or simply navigate in your browser:
- **URL**: https://credentialmate.com/login
- **Email**: admin@test.com
- **Password**: test1234
- **Expected**: Should redirect to dashboard successfully

---

## SSH Connection Tips

### Reusing the Connection
After your first SSH login, you can reuse it without typing the password:

```bash
# Connection is cached, just press Enter
ssh -i infrastructure/terraform/credentialmate-key.pem ubuntu@[REDACTED-PUBLIC-IP]
```

### Running Commands Remotely (Without Interactive Session)
If you want to seed without staying connected:

```powershell
ssh -i infrastructure/terraform/credentialmate-key.pem ubuntu@[REDACTED-PUBLIC-IP] 'docker exec credentialmate-backend-prod python3 -c "import subprocess; subprocess.run([...])"'
```

### Troubleshooting SSH Connection

**Error: "Permission denied (publickey)"**
- Check key file permissions (see Step 2)
- Verify the key is in the correct location
- Confirm EC2 instance security group allows SSH (port 22)

**Error: "Connection timed out"**
- EC2 instance may not be running
- Check AWS Console: EC2 → Instances
- Check security group allows SSH from your IP

**Error: "ssh: command not found"**
- SSH is built into PowerShell on Windows 10+
- Or use Git Bash: https://git-scm.com/download/win

---

## Why This Approach is Better

| Aspect | Browser Terminal | SSH from Local |
|--------|------------------|-----------------|
| Copy-paste | ❌ Not supported | ✅ Full support |
| Terminal features | Limited | ✅ Full bash features |
| Autocomplete | ❌ No | ✅ Yes |
| Long commands | ❌ Hard to type | ✅ Easy |
| Multiple windows | ❌ Single tab | ✅ Multiple terminals |
| Local tools | ❌ Limited | ✅ Full access |

---

## Next Steps

1. Create key pair in AWS Console (5 minutes)
2. Download and move key to `infrastructure/terraform/credentialmate-key.pem`
3. Fix permissions on the key file
4. Connect via SSH: `ssh -i infrastructure/terraform/credentialmate-key.pem ubuntu@[REDACTED-PUBLIC-IP]`
5. Run the seeding command (copy-paste from Step 4)
6. Verify login works at https://credentialmate.com/login

**Total time**: ~10-15 minutes

---

## Questions?

If you get stuck:
1. Check AWS Console that instance is running
2. Verify key file is in correct location
3. Check that key file permissions are restricted (no world read)
4. Verify security group allows SSH inbound on port 22

