# AWS IAM Permissions Report
**Date**: 2025-11-12
**Session**: 20251112-DEPLOY-A
**Current IAM User**: `credentialmate-bedrock`
**Account**: 051826703172

---

## Current Permissions Status

### ✅ What Works:
- **STS (Security Token Service)**: ✅ Can get caller identity
- **Bedrock**: ✅ Can list foundation models (Claude access confirmed)

### ❌ What's Blocked:

| Service | Action Tested | Status | Error |
|---------|---------------|--------|-------|
| **IAM** | GetUser | ❌ BLOCKED | No iam:GetUser permission |
| **IAM** | ListAttachedUserPolicies | ❌ BLOCKED | No iam:ListAttachedUserPolicies permission |
| **IAM** | ListUserPolicies | ❌ BLOCKED | No iam:ListUserPolicies permission |
| **EC2** | DescribeInstances | ❌ BLOCKED | No ec2:DescribeInstances permission |
| **RDS** | DescribeDBInstances | ❌ BLOCKED | No rds:DescribeDBInstances permission |
| **S3** | ListAllMyBuckets | ❌ BLOCKED | No s3:ListAllMyBuckets permission |
| **SES** | ListIdentities | ❌ BLOCKED | No ses:ListIdentities permission |
| **Secrets Manager** | ListSecrets | ❌ BLOCKED | No secretsmanager:ListSecrets permission |

---

## Analysis

### Current User Profile:
```
User: arn:aws:iam::051826703172:user/credentialmate-bedrock
Account: 051826703172
UserId: AIDAQYEI4XNCM37XPDDDF
```

### Apparent Policy:
The user appears to have **very limited permissions**:
- ✅ Bedrock access only (AI model inference)
- ❌ No IAM permissions (can't even view own policies)
- ❌ No EC2 permissions
- ❌ No RDS permissions
- ❌ No S3 permissions
- ❌ No SES permissions
- ❌ No Secrets Manager permissions

This is **NOT admin access** - this is a heavily restricted IAM user, likely created only for Bedrock API access.

---

## Required Permissions for Deployment

To proceed with **Option A (Full Deployment)**, the IAM user needs these permissions:

### 1. AWS Secrets Manager (CRITICAL)
```json
{
  "Effect": "Allow",
  "Action": [
    "secretsmanager:CreateSecret",
    "secretsmanager:GetSecretValue",
    "secretsmanager:PutSecretValue",
    "secretsmanager:DescribeSecret",
    "secretsmanager:UpdateSecret",
    "secretsmanager:ListSecrets"
  ],
  "Resource": "*"
}
```

### 2. AWS SES (CRITICAL)
```json
{
  "Effect": "Allow",
  "Action": [
    "ses:VerifyDomainIdentity",
    "ses:VerifyDomainDkim",
    "ses:GetIdentityVerificationAttributes",
    "ses:ListIdentities",
    "ses:SendEmail",
    "ses:SendRawEmail",
    "ses:CreateConfigurationSet",
    "ses:DescribeConfigurationSet"
  ],
  "Resource": "*"
}
```

### 3. IAM (for policy management)
```json
{
  "Effect": "Allow",
  "Action": [
    "iam:GetUser",
    "iam:GetRole",
    "iam:ListAttachedUserPolicies",
    "iam:ListAttachedRolePolicies",
    "iam:CreatePolicy",
    "iam:AttachRolePolicy",
    "iam:GetInstanceProfile"
  ],
  "Resource": "*"
}
```

### 4. EC2 (for deployment)
```json
{
  "Effect": "Allow",
  "Action": [
    "ec2:DescribeInstances",
    "ec2:DescribeInstanceStatus",
    "ec2:DescribeSecurityGroups",
    "ec2:DescribeSubnets",
    "ec2:DescribeVpcs"
  ],
  "Resource": "*"
}
```

### 5. RDS (for database management)
```json
{
  "Effect": "Allow",
  "Action": [
    "rds:DescribeDBInstances",
    "rds:CreateDBSnapshot",
    "rds:DescribeDBSnapshots",
    "rds:ListTagsForResource"
  ],
  "Resource": "*"
}
```

### 6. S3 (for document storage)
```json
{
  "Effect": "Allow",
  "Action": [
    "s3:ListAllMyBuckets",
    "s3:ListBucket",
    "s3:GetObject",
    "s3:PutObject",
    "s3:DeleteObject"
  ],
  "Resource": [
    "arn:aws:s3:::credentialmate-*",
    "arn:aws:s3:::credentialmate-*/*"
  ]
}
```

---

## Recommendation

### Option 1: Grant Required Permissions (Recommended)
You need to log into AWS Console as an admin and attach these policies to the `credentialmate-bedrock` user:

**Quick Fix - Attach Managed Policies:**
1. Go to AWS Console → IAM → Users → credentialmate-bedrock
2. Attach these managed policies:
   - `SecretsManagerReadWrite` (for Secrets Manager)
   - `AmazonSESFullAccess` (for email service)
   - `AmazonEC2ReadOnlyAccess` (for EC2 info)
   - `AmazonRDSReadOnlyAccess` (for RDS info)
   - `IAMReadOnlyAccess` (to view policies)
   - `AmazonS3FullAccess` (for document storage)

**OR create a custom policy with the JSON above for principle of least privilege**

### Option 2: Use Different IAM Credentials
If you have admin credentials available, provide them via:
```bash
aws configure --profile admin
# Then use: aws --profile admin <command>
```

### Option 3: Switch to Option B (Partial Deployment)
We can still deploy **without** setting up Secrets Manager and SES:
- ✅ Use plain .env files (less secure but works)
- ✅ Disable email features (EMAIL_ENABLED=false)
- ✅ Deploy all other features (HIPAA, CME, password reset)
- ⏳ Add Secrets Manager + SES later when permissions granted

---

## What Can We Do Right Now?

With current permissions, I can:
1. ✅ Help you prepare deployment locally (build Docker images)
2. ✅ Generate encryption keys and secret values
3. ✅ Create IAM policy JSON files for you to apply
4. ✅ Commit local changes with governance
5. ⏳ **Cannot** create AWS resources (Secrets Manager, SES, IAM policies)

**You'll need to either:**
- Grant the IAM user permissions (via AWS Console as admin)
- Provide admin IAM credentials
- Or proceed with Option B (skip Secrets Manager/SES setup)

---

## Next Steps

**What would you like to do?**

1. **Grant permissions to credentialmate-bedrock user**
   - I'll provide exact steps to do in AWS Console
   - Takes 5 minutes
   - Then we can proceed with Option A

2. **Provide admin credentials**
   - Run: `aws configure --profile admin`
   - I'll use admin profile for infrastructure setup
   - Proceed with Option A

3. **Switch to Option B (Partial Deployment)**
   - Skip Secrets Manager/SES setup
   - Deploy with .env files
   - Add secure config later
   - Deploy in 2-3 hours

**Your choice?**
