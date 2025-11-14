# Phase 1.3 Manual Steps - EC2 IAM Role Configuration
**Session**: 20251112-DEPLOY-A
**Blocker**: IAM user lacks `iam:CreatePolicy` permission

---

## Blocker Identified

Current IAM user `credentialmate-bedrock` has:
- ✅ `IAMReadOnlyAccess` (can read)
- ❌ Cannot create policies (`iam:CreatePolicy`)

**Resolution**: You need to perform this step manually in AWS Console OR grant `IAMFullAccess` to the user.

---

## Option 1: Manual Steps in AWS Console (5 minutes)

### Step 1: Create IAM Policy

1. **Log into AWS Console** → IAM → Policies → Create policy
2. **Switch to JSON tab** and paste:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "secretsmanager:GetSecretValue",
        "secretsmanager:DescribeSecret"
      ],
      "Resource": "arn:aws:secretsmanager:us-east-1:051826703172:secret:credentialmate/production/secrets-*"
    },
    {
      "Effect": "Allow",
      "Action": [
        "kms:Decrypt"
      ],
      "Resource": "*",
      "Condition": {
        "StringEquals": {
          "kms:ViaService": "secretsmanager.us-east-1.amazonaws.com"
        }
      }
    }
  ]
}
```

3. **Click "Next"**
4. **Policy name**: `CredentialMateSecretsManagerAccess`
5. **Description**: `Allow EC2 to read CredentialMate production secrets`
6. **Tags** (optional):
   - Application: CredentialMate
   - Session: 20251112-DEPLOY-A
7. **Click "Create policy"**

### Step 2: Attach Policy to EC2 Role

1. **IAM** → Roles → Search for `credentialmate-ec2-role`
2. **Click the role name**
3. **Permissions tab** → Click "Attach policies"
4. **Search**: `CredentialMateSecretsManagerAccess`
5. **Check the box** next to the policy
6. **Click "Attach policies"**

### Step 3: Verify

1. **Confirm policy is listed** under "Permissions policies"
2. **✅ Done!** EC2 can now access Secrets Manager

---

## Option 2: Grant IAM Write Permission to credentialmate-bedrock (Recommended)

### Quick Fix:
1. **AWS Console** → IAM → Users → credentialmate-bedrock
2. **Add permissions** → Attach policies
3. **Search and attach**: `IAMFullAccess`
4. **Then re-run** the Python script: `python configure_ec2_iam_role_tdd.py`

---

## Option 3: Use AWS CLI with Admin Credentials

If you have admin credentials:

```bash
# Create policy
aws iam create-policy \
  --policy-name CredentialMateSecretsManagerAccess \
  --policy-document file://secrets-manager-policy.json \
  --description "Allow EC2 to read CredentialMate production secrets"

# Attach to role
aws iam attach-role-policy \
  --role-name credentialmate-ec2-role \
  --policy-arn arn:aws:iam::051826703172:policy/CredentialMateSecretsManagerAccess
```

---

## After Completing Manual Steps

**Let me know when done**, and I'll verify with:

```python
python verify_ec2_secrets_access.py
```

This will test that EC2 can actually retrieve the secret (from EC2 itself via SSH).

---

## Current Status

- ✅ Phase 1.1: Encryption key generated
- ✅ Phase 1.2: Secret created in Secrets Manager
- ⏳ Phase 1.3: EC2 IAM role configuration (MANUAL STEP REQUIRED)

**After this**: We proceed to Phase 2 (AWS SES) with full TDD automation!

---

**Which option do you prefer?**
1. Manual in AWS Console (Option 1) - 5 minutes
2. Grant IAMFullAccess permission (Option 2) - then I automate
3. Use admin CLI credentials (Option 3) - provide credentials

