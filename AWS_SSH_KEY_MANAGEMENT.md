# AWS SSH Key Management - CredentialMate

**IMPORTANT: Use ONLY the official production key for all EC2 access**

## Official Production SSH Key

### Key Information
- **Key Name**: `credentialmate-prod-key-2025`
- **File Location**: `~/.ssh/credentialmate-prod-key-2025.pem` (`C:\Users\mylai\.ssh\credentialmate-prod-key-2025.pem`)
- **AWS Key Pair Name**: `credentialmate-prod-key-2025`
- **EC2 Instance**: i-0c0ab2d5900615cd6
- **Server IP**: 13.217.16.65
- **Server User**: ubuntu
- **Created**: 2025-11-11

### Usage
```bash
# Standard SSH connection
ssh -i ~/.ssh/credentialmate-prod-key-2025.pem ubuntu@13.217.16.65

# Or using domain name
ssh -i ~/.ssh/credentialmate-prod-key-2025.pem ubuntu@credentialmate.com

# SCP file transfer
scp -i ~/.ssh/credentialmate-prod-key-2025.pem <local-file> ubuntu@13.217.16.65:/path/
```

### SSH Config (Recommended)
Add this to `~/.ssh/config` for easier access:

```
Host credentialmate-prod
    HostName 13.217.16.65
    User ubuntu
    IdentityFile ~/.ssh/credentialmate-prod-key-2025.pem
    StrictHostKeyChecking no

Host credentialmate.com
    User ubuntu
    IdentityFile ~/.ssh/credentialmate-prod-key-2025.pem
    StrictHostKeyChecking no
```

Then you can simply use:
```bash
ssh credentialmate-prod
# or
ssh credentialmate.com
```

## Deprecated Keys (DO NOT USE)

### credentialmate-new-key-east.pem
- **Status**: ❌ DEPRECATED
- **Location**: `~/.ssh/credentialmate-new-key-east.pem`, `~/Downloads/credentialmate-new-key-east.pem`
- **Action**: Delete or move to archive folder
- **Reason**: Not associated with production EC2 instance

```bash
# Clean up deprecated keys
rm ~/.ssh/credentialmate-new-key-east.pem
rm ~/Downloads/credentialmate-new-key-east.pem
```

## Key Security Guidelines

### File Permissions
Ensure proper permissions (SSH will reject keys with wrong permissions):
```bash
# On Linux/Mac/Git Bash
chmod 600 ~/.ssh/credentialmate-prod-key-2025.pem

# On Windows (PowerShell)
icacls "C:\Users\mylai\.ssh\credentialmate-prod-key-2025.pem" /inheritance:r /grant:r "$($env:USERNAME):R"
```

### Key Backup
1. **AWS Secret Manager**: Key is NOT stored in AWS Secrets Manager (only downloaded once)
2. **Local Backup**: Keep one secure backup copy
3. **Team Access**: Store in shared secure location (1Password, AWS Secrets Manager, etc.)

### Key Rotation Policy
- Review and rotate keys every 6 months
- Update this document when rotating
- Test new key before removing old one

## Troubleshooting

### Permission Denied (publickey)
```bash
# Check you're using the correct key
ssh -v -i ~/.ssh/credentialmate-prod-key-2025.pem ubuntu@13.217.16.65

# Verify key permissions
ls -la ~/.ssh/credentialmate-prod-key-2025.pem
# Should show: -rw------- (600) or -rw-r--r-- (644)
```

### Connection Timeout
```bash
# Check security group allows SSH (port 22)
aws ec2 describe-security-groups --group-ids sg-04cdf2653ea2d9a22 --region us-east-1

# Check instance is running
aws ec2 describe-instances --instance-ids i-0c0ab2d5900615cd6 --region us-east-1 --query 'Reservations[0].Instances[0].State.Name'
```

### Wrong Key Error
If you accidentally use the wrong key:
1. Double-check the key file name
2. Verify it's the `credentialmate-prod-key-2025.pem` file
3. Use absolute path if needed: `ssh -i /c/Users/mylai/.ssh/credentialmate-prod-key-2025.pem ubuntu@13.217.16.65`

## Quick Reference

| Purpose | Command |
|---------|---------|
| SSH Login | `ssh -i ~/.ssh/credentialmate-prod-key-2025.pem ubuntu@13.217.16.65` |
| Copy to Server | `scp -i ~/.ssh/credentialmate-prod-key-2025.pem file.txt ubuntu@13.217.16.65:~/ ` |
| Copy from Server | `scp -i ~/.ssh/credentialmate-prod-key-2025.pem ubuntu@13.217.16.65:~/file.txt ./` |
| Run Remote Command | `ssh -i ~/.ssh/credentialmate-prod-key-2025.pem ubuntu@13.217.16.65 "docker ps"` |

---

**Last Updated**: 2025-11-11
**Maintainer**: DevOps Team
**Status**: Active
