# AWS Secrets Manager Setup Guide

**Task:** HIPAA-004 - AWS Secrets Manager Integration
**Agent:** Agent 2 (Secrets & Encryption Specialist)
**Date:** 2025-11-11

## Overview

This guide covers the complete setup of AWS Secrets Manager for CredentialMate, replacing insecure .env file storage with HIPAA-compliant secrets management.

**HIPAA Compliance:**
- 45 CFR 164.312(a)(2)(iv): Encryption and Decryption
- NIST 800-53 SC-12: Cryptographic Key Establishment and Management

**Cost:** $1.60/month (4 secrets × $0.40/month per secret)

---

## Prerequisites

1. AWS CLI installed and configured:
   ```bash
   aws --version
   aws configure  # Set up credentials
   ```

2. Python 3.11+ with required packages:
   ```bash
   pip install boto3 cryptography
   ```

3. IAM permissions to create and access secrets

---

## Step 1: Generate Strong Secrets

Before creating secrets in AWS, generate strong random values:

### 1.1 Database Password (32 characters)
```bash
openssl rand -base64 32
```
Example output: `5K8xJ9mN2pQ4rT6vU7wX8yZ9aB1cD2eF3gH4iJ5kL6==`

### 1.2 JWT Secret Key (32+ characters)
```bash
openssl rand -hex 32
```
Example output: `a1b2c3d4e5f6g7h8i9j0k1l2m3n4o5p6q7r8s9t0u1v2w3x4y5z6a7b8c9d0e1f2`

### 1.3 Fernet Encryption Key (for field-level encryption)
```bash
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```
Example output: `gAAAAABhK3JZQwX8Y9v7V5t3R1p9N7m5K3j1H9f7E5d3C1b9A7z8Y6x4W2v0==`

**IMPORTANT:** Save these values securely. You'll use them in Step 2.

---

## Step 2: Create Secrets in AWS

### 2.1 Database Credentials Secret

```bash
aws secretsmanager create-secret \
  --name credentialmate/prod/database \
  --description "PostgreSQL database credentials for CredentialMate production" \
  --secret-string '{
    "username": "credentialmate",
    "password": "PASTE_DATABASE_PASSWORD_FROM_STEP_1.1",
    "host": "credentialmate-db.xxxxx.us-east-1.rds.amazonaws.com",
    "port": 5432,
    "database": "credentialmate",
    "connection_string": "postgresql://credentialmate:PASSWORD@HOST:5432/credentialmate"
  }' \
  --region us-east-1
```

**Note:** Replace:
- `PASTE_DATABASE_PASSWORD_FROM_STEP_1.1` with the password from Step 1.1
- `credentialmate-db.xxxxx.us-east-1.rds.amazonaws.com` with your actual RDS endpoint
- Update the `connection_string` with the actual password and host

### 2.2 JWT Secret

```bash
aws secretsmanager create-secret \
  --name credentialmate/prod/jwt \
  --description "JWT signing secret for CredentialMate authentication" \
  --secret-string '{
    "secret_key": "PASTE_JWT_SECRET_FROM_STEP_1.2"
  }' \
  --region us-east-1
```

### 2.3 Encryption Key (for field-level encryption)

```bash
aws secretsmanager create-secret \
  --name credentialmate/prod/encryption \
  --description "Fernet encryption key for PHI field-level encryption" \
  --secret-string '{
    "key": "PASTE_FERNET_KEY_FROM_STEP_1.3"
  }' \
  --region us-east-1
```

### 2.4 AWS Configuration

```bash
aws secretsmanager create-secret \
  --name credentialmate/prod/aws \
  --description "AWS S3 and service configuration" \
  --secret-string '{
    "s3_bucket": "credentialmate-documents",
    "region": "us-east-1"
  }' \
  --region us-east-1
```

---

## Step 3: Configure Automatic Rotation

### 3.1 Database Password Rotation (90 days)

```bash
aws secretsmanager rotate-secret \
  --secret-id credentialmate/prod/database \
  --rotation-rules AutomaticallyAfterDays=90 \
  --region us-east-1
```

**Note:** For full rotation support, you'll need to:
1. Create a Lambda function to handle rotation
2. Update the RDS password when rotation occurs
3. Test rotation in staging first

See: https://docs.aws.amazon.com/secretsmanager/latest/userguide/rotating-secrets.html

### 3.2 JWT Secret Rotation (180 days)

```bash
aws secretsmanager rotate-secret \
  --secret-id credentialmate/prod/jwt \
  --rotation-rules AutomaticallyAfterDays=180 \
  --region us-east-1
```

**Note:** JWT rotation requires:
1. Lambda function to generate new secret
2. Graceful token invalidation strategy
3. User re-authentication after rotation

---

## Step 4: IAM Permissions

### 4.1 Create IAM Policy

Create a file `credentialmate-secrets-policy.json`:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "AllowSecretsAccess",
      "Effect": "Allow",
      "Action": [
        "secretsmanager:GetSecretValue",
        "secretsmanager:DescribeSecret"
      ],
      "Resource": [
        "arn:aws:secretsmanager:us-east-1:ACCOUNT_ID:secret:credentialmate/prod/*"
      ]
    }
  ]
}
```

**Replace `ACCOUNT_ID`** with your AWS account ID:
```bash
aws sts get-caller-identity --query Account --output text
```

### 4.2 Create the Policy

```bash
aws iam create-policy \
  --policy-name CredentialMateSecretsPolicy \
  --policy-document file://credentialmate-secrets-policy.json \
  --description "Allows CredentialMate to read secrets from AWS Secrets Manager"
```

### 4.3 Attach Policy to EC2 Instance Role

If using EC2:
```bash
aws iam attach-role-policy \
  --role-name CredentialMateEC2Role \
  --policy-arn arn:aws:iam::ACCOUNT_ID:policy/CredentialMateSecretsPolicy
```

### 4.4 For Local Development

Create an IAM user for development:
```bash
aws iam create-user --user-name credentialmate-dev
aws iam attach-user-policy \
  --user-name credentialmate-dev \
  --policy-arn arn:aws:iam::ACCOUNT_ID:policy/CredentialMateSecretsPolicy
```

Create access keys:
```bash
aws iam create-access-key --user-name credentialmate-dev
```

Configure local AWS credentials:
```bash
aws configure
# Enter AWS Access Key ID
# Enter AWS Secret Access Key
# Default region: us-east-1
# Default output format: json
```

---

## Step 5: Verify Setup

### 5.1 Test Secret Retrieval

```bash
# Test database secret
aws secretsmanager get-secret-value \
  --secret-id credentialmate/prod/database \
  --region us-east-1

# Test JWT secret
aws secretsmanager get-secret-value \
  --secret-id credentialmate/prod/jwt \
  --region us-east-1

# Test encryption key
aws secretsmanager get-secret-value \
  --secret-id credentialmate/prod/encryption \
  --region us-east-1

# Test AWS config
aws secretsmanager get-secret-value \
  --secret-id credentialmate/prod/aws \
  --region us-east-1
```

### 5.2 Test Python Integration

```python
from app.services.secrets_manager import get_secrets_manager

# Create service instance
sm = get_secrets_manager()

# Test each secret
print("Testing database credentials...")
db_creds = sm.get_database_credentials()
print(f"  ✓ Username: {db_creds['username']}")
print(f"  ✓ Host: {db_creds['host']}")

print("\nTesting JWT secret...")
jwt_secret = sm.get_jwt_secret()
print(f"  ✓ Length: {len(jwt_secret)} characters")

print("\nTesting encryption key...")
encryption_key = sm.get_encryption_key()
print(f"  ✓ Length: {len(encryption_key)} characters")

print("\nTesting AWS config...")
aws_config = sm.get_aws_config()
print(f"  ✓ S3 Bucket: {aws_config['s3_bucket']}")

print("\n✅ All secrets retrieved successfully!")
```

### 5.3 Test Application Startup

```bash
# Set environment to production
export ENVIRONMENT=production

# Start the application
cd backend
uvicorn app.main:app --reload

# You should see:
# ✓ Successfully loaded secrets from AWS Secrets Manager
```

---

## Step 6: Update .env File

Update your `.env` file to remove sensitive values in production:

```bash
# .env (PRODUCTION)
ENVIRONMENT=production

# DO NOT set these in production - loaded from AWS Secrets Manager:
# DATABASE_URL=
# SECRET_KEY=
# ENCRYPTION_KEY=
# AWS_S3_BUCKET=

# Non-sensitive configuration
AWS_REGION=us-east-1
HOST=0.0.0.0
PORT=8000
DEBUG=False
```

**IMPORTANT:** Never commit real secrets to `.env` files in Git!

---

## Step 7: Security Best Practices

### 7.1 Enable CloudTrail Logging

Monitor secret access:
```bash
aws cloudtrail create-trail \
  --name credentialmate-secrets-audit \
  --s3-bucket-name credentialmate-audit-logs
```

### 7.2 Enable Secret Versioning

Versioning is enabled by default. View versions:
```bash
aws secretsmanager list-secret-version-ids \
  --secret-id credentialmate/prod/database
```

### 7.3 Regular Rotation Schedule

| Secret | Rotation Period | Next Action |
|--------|----------------|-------------|
| Database password | 90 days | 2025-02-09 |
| JWT secret | 180 days | 2025-05-10 |
| Encryption key | Manual (180 days) | Use `rotate_encryption_key.py` |

### 7.4 Audit Checklist

- [ ] No secrets in `.env` files
- [ ] No secrets in Git history (`git log --all -p | grep -i password`)
- [ ] IAM permissions follow least privilege
- [ ] CloudTrail logging enabled
- [ ] Rotation configured and tested
- [ ] Backup of secrets in secure location (not Git)

---

## Troubleshooting

### Error: AccessDeniedException

**Cause:** IAM permissions missing or incorrect

**Solution:**
1. Verify IAM policy is attached:
   ```bash
   aws iam list-attached-role-policies --role-name CredentialMateEC2Role
   ```
2. Check policy ARN matches
3. Verify EC2 instance has correct IAM role

### Error: ResourceNotFoundException

**Cause:** Secret doesn't exist or wrong region

**Solution:**
1. List secrets:
   ```bash
   aws secretsmanager list-secrets --region us-east-1
   ```
2. Verify secret name matches exactly
3. Check region matches

### Error: InvalidRequestException

**Cause:** Secret value is not valid JSON

**Solution:**
1. Get current value:
   ```bash
   aws secretsmanager get-secret-value --secret-id credentialmate/prod/database
   ```
2. Verify JSON format is valid
3. Update secret with correct JSON

### Application won't start in production

**Symptoms:**
```
ERROR: Failed to load secrets from AWS Secrets Manager
```

**Debugging steps:**
1. Check AWS credentials:
   ```bash
   aws sts get-caller-identity
   ```
2. Test secret retrieval manually:
   ```bash
   aws secretsmanager get-secret-value --secret-id credentialmate/prod/database
   ```
3. Check application logs for specific error
4. Verify `ENVIRONMENT=production` is set

---

## Cost Breakdown

| Item | Cost | Notes |
|------|------|-------|
| Secret storage (4 secrets) | $1.60/month | $0.40 per secret |
| API calls (10,000/month) | $0.05/month | $0.05 per 10,000 calls |
| **Total** | **$1.65/month** | Negligible cost for HIPAA compliance |

---

## Rollback Plan

If something goes wrong:

### 1. Emergency Rollback to .env

```bash
# Set environment back to development
export ENVIRONMENT=development

# Application will use .env file instead of AWS
```

### 2. Restore Previous Secret Version

```bash
# List versions
aws secretsmanager list-secret-version-ids --secret-id credentialmate/prod/database

# Get previous version
aws secretsmanager get-secret-value \
  --secret-id credentialmate/prod/database \
  --version-id PREVIOUS_VERSION_ID
```

### 3. Delete and Recreate Secret

```bash
# Delete secret (30-day recovery window)
aws secretsmanager delete-secret \
  --secret-id credentialmate/prod/database \
  --recovery-window-in-days 30

# Recreate with correct value (see Step 2)
```

---

## Next Steps

After completing this setup:

1. ✅ Proceed to **Task B2: Field-Level Encryption** (HIPAA-007)
2. Test rotation in staging environment
3. Document rotation procedures in runbook
4. Set up monitoring for secret access (CloudWatch)
5. Schedule periodic security audits

---

## References

- [AWS Secrets Manager Documentation](https://docs.aws.amazon.com/secretsmanager/)
- [Rotating AWS Secrets Manager Secrets](https://docs.aws.amazon.com/secretsmanager/latest/userguide/rotating-secrets.html)
- [HIPAA Security Rule](https://www.hhs.gov/hipaa/for-professionals/security/index.html)
- [NIST 800-53 SC-12](https://nvd.nist.gov/800-53/Rev4/control/SC-12)

---

**Session:** 20251111-181937
**Commit:** [HIPAA-004] Migrate secrets to AWS Secrets Manager with automatic rotation
