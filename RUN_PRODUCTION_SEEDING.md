# Manual Production Database Seeding Instructions

**Status**: Production database is ready to be seeded
**Test Status**: Tests written and failing (as expected)
**Time Required**: 5 minutes

---

## Quick Start

You need to execute the seeding script on the EC2 instance. Choose one of these methods:

### **Method 1: SSH with Private Key (RECOMMENDED)**

**Prerequisites:**
- SSH private key file: `infrastructure/terraform/credentialmate-key.pem`
- SSH access to EC2

**Steps:**

```bash
# 1. SSH to EC2 instance
ssh -i infrastructure/terraform/credentialmate-key.pem ubuntu@[REDACTED-PUBLIC-IP]

# 2. Navigate to project directory
cd /home/ubuntu/credentialmate

# 3. Run the seeding script
bash scripts/seed_production_database.sh

# 4. Exit SSH
exit
```

**Expected Output:**
```
==========================================
Production Database Seeding
==========================================

[1/4] Loading environment variables...
[2/4] Getting database password from AWS Secrets Manager...
   Host: credentialmate-db...
   User: credentialmate

[3/4] Testing database connection...
[OK] Connected to: PostgreSQL 15...

[4/4] Seeding users to production database...
[OK] Seeded 14 users into postgresql://...

==========================================
[OK] DATABASE SEEDING SUCCESSFUL
==========================================

Test users have been seeded to production:
  - admin@test.com / test1234
  - provider@test.com / test1234
```

---

### **Method 2: AWS EC2 Console**

**If you don't have the private key:**

1. Go to AWS EC2 Console
2. Click on instance `i-02ae4cfb1f840c55f`
3. Click "Connect" button
4. Use "EC2 Instance Connect" tab (browser-based SSH)
5. Run these commands:

```bash
cd /home/ubuntu/credentialmate
bash scripts/seed_production_database.sh
```

---

### **Method 3: AWS Systems Manager Session Manager**

**If EC2 has SSM agent enabled:**

```bash
aws ssm start-session --target i-02ae4cfb1f840c55f --region us-east-1

# Then in the session:
cd /home/ubuntu/credentialmate
bash scripts/seed_production_database.sh
exit
```

---

## Verify the Fix Works

After seeding, run the tests to confirm:

```bash
# Test that database was seeded successfully
pytest backend/tests/test_production_login.py -v

# Expected: All tests PASS
# test_production_backend_health_check PASSED
# test_production_admin_login_should_succeed PASSED
# test_production_provider_login_should_succeed PASSED
```

Or test in browser:
1. Navigate to: `https://credentialmate.com/login`
2. Email: `admin@test.com`
3. Password: `test1234`
4. Should successfully login and redirect to dashboard

---

## What Will Be Seeded

**Test Users** (for immediate use):
- **admin@test.com** / `test1234` (admin role)
- **provider@test.com** / `test1234` (provider role)

**Additional Test Data** (14 total users with password `TestPass123!`):
- 12 provider accounts (various medical specialties)
- 2 admin accounts
- All with state licenses, CME activities, and compliance data

See: `scripts/data_generators/default_payloads.py`

---

## Troubleshooting

### "Connection refused" when SSHing
- Verify EC2 instance is running: `aws ec2 describe-instances --instance-ids i-02ae4cfb1f840c55f`
- Verify security group allows SSH (port 22) from your IP
- Check that private key file has correct permissions: `chmod 600 infrastructure/terraform/credentialmate-key.pem`

### "scripts/seed_production_database.sh: command not found"
- Make sure you're in the correct directory: `/home/ubuntu/credentialmate`
- File path must be relative: `bash scripts/seed_production_database.sh` (NOT absolute path)

### "AWS credentials not found"
- EC2 instance has IAM role with necessary permissions (configured in Terraform)
- If getting "credentials not found" error, the IAM role attachment may have failed

### Database seeding fails with "Invalid database connection"
- RDS security group may be blocking - verify EC2 is in the allowed security group
- RDS may not be running - check AWS Console

### "psql: command not found"
- PostgreSQL client isn't installed on EC2 - not required, Python will handle it

---

## Files Involved

### Created for This Fix
- `backend/tests/test_production_login.py` - Tests that verify the fix
- `scripts/seed_production_database.sh` - Script to run on EC2
- `scripts/seed_production_direct.py` - Alternative (requires network access to RDS)
- `scripts/run_ssm_seed_production.py` - Alternative (requires SSM agent)

### Modified
- `scripts/seed_users.py` - Fixed import path
- `backend/pytest.ini` - Added pytest markers

---

## Timeline

1. **Write Tests** ✅ - Identify and document the problem
2. **Create Seeding Script** ✅ - Script to apply the fix
3. **Execute on EC2** ⏳ - Run the fix (you are here)
4. **Verify with Tests** ⏳ - Confirm the fix works
5. **Commit & Document** ⏳ - Track the change

---

## Architecture Notes

**Why RDS is inaccessible from local machine:**
- RDS is in VPC private subnets with restrictive security groups
- Only EC2 instance in the same VPC can connect to RDS
- This is intentional for security (HIPAA compliance)

**Why SSM didn't work:**
- EC2 instance doesn't have SSM agent installed
- Would need to deploy agent separately

**Recommended approach for future:**
- Add seeding to EC2 deployment script
- Run automatically after RDS provisioning
- Include in Terraform infrastructure-as-code

---

## Next Steps

After seeding completes successfully:

1. Run tests to verify:
   ```bash
   pytest backend/tests/test_production_login.py -v
   ```

2. Test login in browser:
   ```
   https://credentialmate.com/login
   admin@test.com / test1234
   ```

3. Create commit to track the fix:
   ```bash
   git add scripts/seed_users.py scripts/run_ssm_seed_production.py scripts/seed_production_direct.py
   git commit -m "[ISSUE-029] Execute production database seeding on EC2"
   ```

---

## Contact

If you get stuck:
1. Check the seeding script output for specific errors
2. Review AWS RDS console to verify database state
3. Check EC2 instance logs: `/var/log/cloud-init-output.log`
4. Verify IAM role permissions for the EC2 instance

---

**Created**: 2025-11-10
**Status**: Ready for manual execution
**Issue**: ISSUE-029 - Missing Test Users in Production Database
