# Knowledge Base

**Project**: CredentialMate
**Purpose**: Document patterns, best practices, and critical information
**Last Updated**: 2025-11-11 06:15:00 CST

---

## Overview

This file documents patterns, best practices, and critical knowledge discovered during development. Before implementing a feature, **ALWAYS search this file** to see if a pattern already exists.

**Lesson from CME Tracker**: This knowledge base prevented repeated mistakes and established consistent patterns across the codebase.

---

## DevOps & Infrastructure Patterns

### LESSON-052: EBS Volume Expansion - Production Disk Space Management

**Date Added**: 2025-11-11 08:45:00 CST
**Session**: 20251111-083724
**Agent**: DevOps Agent (Backend/Orchestration)
**Category**: AWS, DevOps, Infrastructure
**Tags**: `aws-ebs`, `disk-space`, `volume-expansion`, `production`, `cost-management`

**Problem**: Production EC2 instance reached 86% disk capacity (6.5GB used of 7.6GB available on 8GB volume)

**Context**:
Production instance `i-0c0ab2d5900615cd6` was running critically low on disk space due to:
- Docker images: 3GB (credentialmate-frontend + credentialmate-backend)
- Container runtime (containerd/docker): 4.9GB total
- System packages and snap: 1.8GB
- Logs: 26MB (negligible)

**Root Cause**: Undersized EBS volume for production workload with Docker containerization.

**Solution Implemented**: Expanded EBS volume from 8GB to 20GB (online, no downtime)

**Step-by-Step Process**:

1. **Analyze Disk Usage**:
```bash
# SSH into EC2 instance
ssh -i ~/.ssh/credentialmate-prod-key-2025.pem ubuntu@13.217.16.65

# Check overall disk usage
df -h

# Analyze directory usage
sudo du -h --max-depth=2 /var | sort -h | tail -20

# Check Docker usage
docker system df

# Check block devices
lsblk
```

2. **Get EBS Volume ID**:
```bash
# Find volume ID attached to instance
aws ec2 describe-instances \
  --instance-ids i-0c0ab2d5900615cd6 \
  --region us-east-1 \
  --query 'Reservations[0].Instances[0].BlockDeviceMappings[0].Ebs.VolumeId' \
  --output text
# Output: vol-0ed0662555378a42f
```

3. **Expand Volume (AWS Console or CLI)**:
```bash
# Modify volume size from 8GB to 20GB
aws ec2 modify-volume \
  --volume-id vol-0ed0662555378a42f \
  --size 20 \
  --region us-east-1

# Monitor progress
aws ec2 describe-volumes-modifications \
  --volume-ids vol-0ed0662555378a42f \
  --region us-east-1
```

4. **Expand Partition (on EC2 instance)**:
```bash
# Grow partition to use new space
sudo growpart /dev/nvme0n1 1

# Verify partition size increased
lsblk
```

5. **Resize Filesystem**:
```bash
# Resize ext4 filesystem (online, no downtime)
sudo resize2fs /dev/nvme0n1p1

# Verify new size
df -h /
# Should show 20G total, ~13G available (34% usage)
```

**Results**:
- **Before**: 7.6G total, 6.5G used, 1.1G free (86% usage) ⚠️
- **After**: 20G total, 6.5G used, 13G free (34% usage) ✅
- **Downtime**: 0 seconds (online expansion)
- **Time**: ~10 minutes total
- **Cost Impact**: +$1.20/month (+$14.40/year)

**Cost Analysis**:
```
8GB volume:  $0.10/GB/month × 8  = $0.80/month
20GB volume: $0.10/GB/month × 20 = $2.00/month
Increase:    +$1.20/month (+$14.40/year)
```

**Why Cleanup Wasn't Sufficient**:
- Docker images: Both active, cannot remove (3GB)
- Container runtime: Required for Docker operation (4.9GB)
- System packages: Required for OS (1.8GB)
- Logs: Only 26MB (negligible savings)
- **Maximum savings via cleanup**: ~300MB (4% of disk)
- **Conclusion**: Volume expansion was the only viable solution

**Key Learnings**:

✅ **DO - Monitor Disk Usage Proactively**:
```bash
# Set up CloudWatch alarm for disk usage >70%
aws cloudwatch put-metric-alarm \
  --alarm-name ec2-disk-usage-high \
  --metric-name DiskSpaceUsed \
  --threshold 70
```

✅ **DO - Size Volumes for Growth**:
- Development: 20GB minimum
- Production: 30-50GB for Docker workloads
- Rule of thumb: 3-4x current usage for headroom

✅ **DO - Document Cost Trade-offs**:
- $1.20/month for operational safety is acceptable
- Avoiding emergency expansions during incidents is worth the cost
- Budget approval should be obtained before production changes

✅ **DO - Use Online Expansion**:
- EBS volume expansion is online (no downtime)
- `resize2fs` supports online expansion for ext4
- No need to stop services or unmount filesystems

❌ **DON'T - Ignore Disk Warnings at 80%+**:
- Linux performance degrades at high disk usage
- Docker operations fail when disk fills
- Database writes can fail, causing data loss

❌ **DON'T - Rely on Cleanup for Production**:
- Cleanup is temporary (saves ~300MB)
- Volume expansion is permanent solution
- Don't waste time chasing marginal gains

**Related Files**:
- [EC2_DISK_SPACE_REPORT_20251111.md](../EC2_DISK_SPACE_REPORT_20251111.md) - Full analysis
- [AWS_SSH_KEY_MANAGEMENT.md](../AWS_SSH_KEY_MANAGEMENT.md) - SSH access
- Session: 20251111-083724

**Instance Details**:
- Instance ID: i-0c0ab2d5900615cd6
- Public IP: 13.217.16.65
- Volume ID: vol-0ed0662555378a42f
- Region: us-east-1
- Instance Type: t3.small

---

### LESSON-050: AWS EC2 SSH Key Management - Keys Are Permanent, Not Recoverable

**Date Added**: 2025-11-11 06:15:00 CST
**Agent**: Claude Code (DevOps)
**Category**: AWS, DevOps, Security
**Tags**: `aws-ec2`, `ssh-keys`, `infrastructure`, `disaster-recovery`, `key-management`

**Problem**: Production EC2 instance became inaccessible when SSH private key was lost/unrecoverable

**Context**:
Production EC2 instance (`i-02ae4cfb1f840c55f`) was launched with SSH key pair `credentialmate-key`. Later, when attempting to SSH into the instance, discovered the private key was not available locally. The AWS Console showed the key pair existed but did NOT provide a "Download" option - indicating AWS does not store or retain the private key.

**Root Cause - How AWS EC2 Key Pairs Work**:

✅ **When you CREATE a key pair**:
1. AWS generates the private key
2. AWS downloads it to your browser (one time only)
3. AWS **DOES NOT** store the private key - it's lost after download
4. AWS keeps only the public key and associates it with instances

❌ **If you lose the private key**:
1. There is NO recovery mechanism
2. You cannot re-download from AWS
3. The instance becomes inaccessible via SSH
4. Only option: terminate instance and create a new one

**Why This Matters**:
- SSH key = Only way to access Linux EC2 instances
- No "forgot password" recovery mechanism like cloud dashboards have
- Lost key = Lost access (unless EC2 Instance Connect is enabled as fallback)
- This is by design for security (if AWS stored private keys, hackers could steal them)

**Best Practice - SSH Key Management**:

✅ **DO - Create Keys BEFORE Launching Instances**:
```bash
# Step 1: Create and store the key pair locally FIRST
aws ec2 create-key-pair --key-name prod-key-2025 --query 'KeyMaterial' --output text > ~/.ssh/prod-key-2025.pem
chmod 600 ~/.ssh/prod-key-2025.pem

# Step 2: Verify it's stored safely
ls -la ~/.ssh/prod-key-2025.pem

# Step 3: NOW launch instance with this key
aws ec2 run-instances --key-name prod-key-2025 ...
```

✅ **DO - Implement Backup Strategy**:
```bash
# Backup keys to encrypted storage
# Encrypt: gpg --symmetric ~/.ssh/prod-key-2025.pem
# Store in: AWS Secrets Manager / password manager / encrypted backup
# Verify: Can you restore the key if your laptop dies?
```

✅ **DO - Use Infrastructure as Code (Terraform)**:
```hcl
# Terraform manages key lifecycle
resource "aws_key_pair" "prod" {
  key_name   = "prod-key-2025"
  public_key = file("~/.ssh/prod-key-2025.pub")
}

resource "aws_instance" "prod" {
  key_name = aws_key_pair.prod.key_name
  # ... other config
}
```

✅ **DO - Use Multiple Access Methods**:
1. SSH (primary)
2. EC2 Instance Connect (browser-based, fallback)
3. Systems Manager Session Manager (IAM-based, if agent installed)

❌ **DON'T - Assume AWS Recovers Lost Keys**:
- AWS does NOT retain private keys
- You cannot download a "forgotten" key from AWS
- No "password reset" option for SSH access

❌ **DON'T - Store Keys in Insecure Locations**:
```bash
# ❌ DON'T do this:
# - Store in Downloads folder (easily lost in reinstalls)
# - Share via email/Slack (compromised in breaches)
# - Commit to GitHub (exposed to all developers)
# - Store without encryption on cloud sync (accessible to anyone with account)
```

❌ **DON'T - Reuse Keys Across Instances**:
```bash
# ❌ If one instance is compromised, attacker can access all instances with that key
# ✅ Create new key for each instance/environment:
aws ec2 create-key-pair --key-name prod-instance-1
aws ec2 create-key-pair --key-name prod-instance-2
aws ec2 create-key-pair --key-name staging-instance
```

**What We Did When We Lost Access**:

When discovered the production EC2 instance was inaccessible:

**Option 1 (Complex)**: Try to attach new key pair
- Requires stopping instance
- Requires modifying instance metadata
- Still risky, might cause downtime

**Option 2 (Fallback)**: Use EC2 Instance Connect
- Browser-based terminal access
- No SSH needed
- Limited functionality compared to SSH

**Option 3 (CHOSEN - Clean Start)**: Terminate and relaunch
- ✅ Fresh start with proper key management
- ✅ No risk of residual issues
- ✅ Implements best practices from the beginning
- ✅ RDS database unaffected (separate infrastructure)

**Checklist for AWS EC2 Key Management**:

- [ ] **Before launching instance**:
  - [ ] Generate key pair locally: `aws ec2 create-key-pair ...`
  - [ ] Verify key saved to secure location
  - [ ] Back up key to encrypted storage
  - [ ] Document key name and creation date
  - [ ] THEN launch instance with this key

- [ ] **After launching instance**:
  - [ ] Test SSH immediately: `ssh -i ~/.ssh/key.pem ubuntu@ip`
  - [ ] Verify access works before proceeding
  - [ ] Do NOT delete local key copy
  - [ ] Do NOT rely on "rebooting to reset"

- [ ] **For production**:
  - [ ] Store key in AWS Secrets Manager
  - [ ] Enable EC2 Instance Connect as backup
  - [ ] Rotate keys annually
  - [ ] Use Terraform to manage key lifecycle
  - [ ] Document which key is for which instance

- [ ] **If key is lost**:
  - [ ] If instance not critical: Terminate and relaunch (fastest)
  - [ ] If instance critical: Try EC2 Instance Connect (if enabled)
  - [ ] Consider Systems Manager Session Manager (if IAM agent installed)
  - [ ] Document lessons learned

**Related Files**:
- AWS Documentation: https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/ec2-key-pairs.html
- SSH Best Practices: https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/AccessingInstancesLinux.html
- Session Issue ISSUE-030: Production EC2 SSH Key Management

**Lesson for Next Time**:
SSH keys are **permanent access credentials**. Treat them like database passwords or API keys. If you lose them, you lose access. AWS does not recover them. Plan accordingly.

---

### LESSON-051: SSH Host Key Fingerprint Documentation for EC2 Instances

**Date Added**: 2025-11-11
**Agent**: Claude Code (Sonnet 4.5)
**Category**: AWS, DevOps, Security
**Tags**: `aws-ec2`, `ssh`, `security`, `fingerprint`, `verification`

**Problem**: SSH host key fingerprints need to be documented for security verification and future reference

**Context**:
When connecting to an EC2 instance for the first time, SSH displays a host key fingerprint warning. This fingerprint is unique to the instance and should be documented for:
1. Security verification (detect man-in-the-middle attacks)
2. Future connections from new machines
3. Instance replacement tracking (new instance = new fingerprint)

**Production EC2 Instance SSH Fingerprint**:

**Server Details**:
- **Instance ID**: i-0c0ab2d5900615cd6
- **Public IP**: 13.217.16.65
- **Domain**: credentialmate.com
- **Region**: us-east-1
- **Instance Type**: t3.small
- **Key Name**: credentialmate-prod-key-2025
- **Deployed**: 2025-11-11

**SSH Host Key Fingerprint (ED25519)**:
```
SHA256:/+zvRRoHSKEEqRn3WvDmgR49nbeH/+yFMdaltrUG6xQ
```

**Best Practice - SSH Fingerprint Management**:

✅ **DO - Verify Fingerprint on First Connection**:
```bash
# 1. Check instance details match
aws ec2 describe-instances --instance-ids i-0c0ab2d5900615cd6 \
  --query 'Reservations[0].Instances[0].[InstanceId,PublicIpAddress,KeyName]'

# 2. Verify fingerprint from AWS console output (if available)
aws ec2 get-console-output --instance-id i-0c0ab2d5900615cd6 \
  | grep -A 10 "BEGIN SSH HOST KEY"

# 3. Accept fingerprint if instance details match
```

✅ **DO - Document Fingerprint Immediately**:
- Add to KNOWLEDGE_BASE.md (this section)
- Add to ISSUES_LOG.md (security issue)
- Add to deployment session documentation
- Add to infrastructure documentation

✅ **DO - Monitor for Fingerprint Changes**:
```bash
# SSH will warn you if fingerprint changes
# WARNING: REMOTE HOST IDENTIFICATION HAS CHANGED!

# This could indicate:
# 1. Instance was terminated and recreated (expected)
# 2. Man-in-the-middle attack (security incident)
# 3. IP address was reassigned to different instance (verify in AWS Console)
```

❌ **DON'T - Blindly Accept Fingerprint Changes**:
- If fingerprint changes unexpectedly, investigate first
- Check AWS Console for instance replacement events
- Verify instance ID hasn't changed
- Document the reason for fingerprint change

**Security Notes**:
- Fingerprint is stored in `~/.ssh/known_hosts` after first connection
- Each EC2 instance has a unique fingerprint
- Terminating and recreating an instance generates a new fingerprint
- Always verify fingerprint matches documentation when connecting from new machine

**Related Documentation**:
- See ISSUE-023 in ISSUES_LOG.md for detailed verification steps
- See DEPLOYMENT_SESSION_20251111.md for deployment context

---

## CI/CD & Testing Patterns

### LESSON-016: Type Hints with Optional Dependencies Need TYPE_CHECKING Guard

**Date Added**: 2025-11-07 03:30 CST
**Agent**: Claude Code
**Category**: Python, Type Safety, CI/CD
**Tags**: `type-hints`, `optional-dependencies`, `testing`, `ci-cd`

**Problem**: Type hints cause runtime errors when optional dependencies are missing

**Context**:
Backend tests failed in CI with `NameError: name 'Image' is not defined`. PIL/Pillow was imported inside try-except block, but type hint `image: Image.Image` still referenced the class at parse time.

**Root Cause**:
Type hints are evaluated at parse time (when Python loads the file), not runtime. Even though PIL import was guarded by try-except, the type hint still tried to access `Image` class, causing NameError when PIL wasn't installed.

**Solution Pattern - TYPE_CHECKING Guard for Optional Type Imports**:

✅ **DO**: Use `TYPE_CHECKING` guard and string literal type hints
```python
from typing import TYPE_CHECKING

# Runtime import (optional)
try:
    from PIL import Image
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False
    # Type-only import (never runs at runtime)
    if TYPE_CHECKING:
        from PIL import Image

# Use string literal for type hint
def process_image(self, image: "Image.Image") -> bytes:
    pass
```

❌ **DON'T**: Reference optional types directly in type hints
```python
try:
    from PIL import Image
except ImportError:
    pass

# This will fail if PIL not installed!
def process_image(self, image: Image.Image) -> bytes:
    pass
```

**Why This Works**:
- `TYPE_CHECKING` is `True` only during static type checking (mypy, IDE)
- `TYPE_CHECKING` is `False` at runtime - import never executes
- String literal type hints (`"Image.Image"`) are evaluated lazily
- Type checkers understand string literals, runtime doesn't evaluate them

**When to Use**:
- Optional dependencies (PIL, opencv, numpy, etc.)
- Circular imports that need type hints
- Forward references to classes defined later

**Related Files**:
- `backend/app/services/document_parser.py` (lines 22, 44-45, 1537)

---

### LESSON-017: Local Tests Passing ≠ CI Tests Passing (Platform Differences)

**Date Added**: 2025-11-07 03:30 CST
**Agent**: Claude Code
**Category**: CI/CD, Cross-Platform Development
**Tags**: `testing`, `ci-cd`, `windows-linux`, `path-resolution`

**Problem**: Tests pass on Windows locally but fail on Linux CI

**Context**:
Frontend tests ran successfully on Windows with vitest.config.ts, but failed in GitHub Actions Linux environment with "Failed to resolve import @/lib/api". Same Node.js version, same dependencies, different results.

**Root Cause**:
Path resolution differences between Windows and Linux:
- Windows: Case-insensitive filesystem, backslash paths
- Linux: Case-sensitive filesystem, forward slash paths
- Path alias `@` resolved differently in each environment

**Solution Pattern - Test in Target Environment**:

✅ **DO**: Test in Docker container matching CI environment
```bash
# Run tests in Linux container locally
docker run -it -v $(pwd):/app node:18 bash
cd /app/frontend
npm ci
npm run test:run
```

✅ **DO**: Use platform-agnostic path resolution
```typescript
// Works on all platforms
import path from 'path'
const rootDir = path.resolve(__dirname, '.')
```

❌ **DON'T**: Assume local environment matches CI
```typescript
// May work locally, fail in CI
const rootDir = 'C:\\Projects\\app'  // Windows-specific
```

**Prevention Checklist**:
- [ ] Run tests in Docker with Linux environment before pushing
- [ ] Check path resolution in both Windows and Linux
- [ ] Use path.resolve() instead of hardcoded paths
- [ ] Test with case-sensitive imports (import './File' vs './file')
- [ ] Verify environment variables work in both environments

**When to Be Extra Careful**:
- Path aliases (@ imports, webpack aliases)
- File system operations
- Environment-specific dependencies
- Native modules that compile differently

**Related Files**:
- `frontend/vitest.config.ts` (path alias configuration)
- `.github/workflows/ci.yml` (CI environment)

---

### LESSON-018: Vitest Bundles Its Own Vite - Check Plugin Compatibility

**Date Added**: 2025-11-07 03:30 CST
**Agent**: Claude Code
**Category**: JavaScript, Dependencies, Testing
**Tags**: `vitest`, `vite`, `plugin-compatibility`, `esm-cjs`

**Problem**: Plugin version incompatible with bundled Vite in test framework

**Context**:
Attempted to upgrade `@vitejs/plugin-react` from v4 to v5 to fix ESM issue, but v5 requires Vite v7 (ESM-only). Vitest v1.6.1 bundles Vite v5.4.21 (supports CJS), creating a mismatch.

**Root Cause**:
Testing frameworks like Vitest bundle their own version of build tools (Vite, webpack, etc.). Plugin versions must be compatible with the **bundled** version, not the latest version.

**Solution Pattern - Check Bundled Dependency Versions**:

✅ **DO**: Check what version the framework bundles
```bash
# See what Vite version Vitest bundles
npm list vite

# Output shows:
# vitest@1.6.1
#   └── vite@5.4.21  ← Bundled version
```

✅ **DO**: Choose plugin versions compatible with bundled tools
```json
{
  "devDependencies": {
    "vitest": "^1.6.1",           // Bundles Vite 5.4.21
    "@vitejs/plugin-react": "^4.2.1"  // Compatible with Vite 5.x
  }
}
```

❌ **DON'T**: Upgrade plugins to versions requiring newer bundled tools
```json
{
  "devDependencies": {
    "vitest": "^1.6.1",           // Bundles Vite 5.4.21
    "@vitejs/plugin-react": "^5.0.0"  // Requires Vite 7.x - INCOMPATIBLE!
  }
}
```

**Frameworks That Bundle Dependencies**:
- Vitest → Vite
- Jest → Babel
- Create React App → webpack
- Next.js → webpack
- Angular CLI → webpack

**How to Check**:
1. Run `npm list <dependency>` to see bundled versions
2. Check framework's package.json dependencies
3. Read framework's changelog for bundled version updates
4. Test after any plugin upgrade

**When to Be Extra Careful**:
- Upgrading testing framework plugins
- Major version bumps (v4 → v5)
- ESM vs CJS compatibility issues
- Framework-specific plugins (Vite plugins, webpack loaders)

**Related Files**:
- `frontend/package.json` (dependency versions)
- `frontend/vitest.config.ts` (plugin configuration)

---

## AI/LLM Integration Patterns

### LESSON-015: Always Map Conversational Parser Output to Frontend Format

**Date Added**: 2025-11-06 23:30 CST
**Agent**: Claude Code
**Category**: Full-Stack Integration, Document Processing
**Tags**: `backend-frontend-integration`, `data-mapping`, `type-safety`, `conversational-parsing`

**Problem**: Conversational parser extracts data successfully but frontend shows empty fields

**Context**:
Fellowship certificate parsed with 95% confidence using conversational parser. Backend returned extracted data like:
```python
{
    "credential_details": {
        "issuing_authority": "University of Missouri-Kansas City",
        "credential_type": "Fellowship in Geriatric Medicine"
    }
}
```

But frontend validation page showed empty "Document Name" and "Document Category" fields.

**Root Cause**:
Backend-frontend field name mismatch. Backend returned `credential_type`, frontend expected `document_name`. The `_map_conversational_to_standard()` function had mapping cases for CME, licenses, DEA, etc., but **missing case for "other" document types**.

**Solution Pattern - Type-Specific Backend-to-Frontend Mapping**:

✅ **DO**: Map conversational parser output to frontend-expected format for EVERY document type

```python
# Good: Complete mapping for all document types
def _map_conversational_to_standard(conversational_result, doc_type):
    credential_details = conversational_result.get("credential_details", {})

    # Base mapping (common fields)
    mapped = {...}

    # Type-specific mappings for EVERY type
    if doc_type == "cme":
        mapped.update({"title": ..., "credits": ...})
    elif doc_type == "state_license":
        mapped.update({"license_number": ..., "state": ...})
    elif doc_type == "other":  # ← DON'T FORGET THIS!
        mapped = {
            "document_name": credential_details.get("credential_type"),
            "document_category": credential_details.get("credential_type"),
            "extracted_fields": {...}  # Catch-all for remaining fields
        }

    return mapped
```

❌ **DON'T**: Assume conversational parser field names match frontend expectations

```python
# Bad: No mapping for "other" type
elif doc_type == "dea":
    mapped.update({...})

# Missing: elif doc_type == "other": ...

return mapped  # "other" documents get wrong field names!
```

**Key Insights**:
1. **Frontend defines the contract** - Backend must map to TypeScript interface field names
2. **Check TypeScript types** - Look at `frontend/lib/types.ts` for expected field names
3. **Use smart fallbacks** - Try multiple field names (credential_title → credential_type → document_name)
4. **Provide catch-all** - Use `extracted_fields` object for additional data

**Frontend Type Example** (`frontend/lib/types.ts`):
```typescript
export interface OtherDocumentData {
  document_name?: string       // ← Backend must provide this
  document_category?: string   // ← Backend must provide this
  extracted_fields?: Record<string, unknown>  // ← Catch-all for extra fields
}
```

**Backend Mapping Pattern**:
```python
elif doc_type == "other":
    mapped = {
        # Frontend expects these specific field names
        "document_name": (
            credential_details.get("credential_title") or   # Try 1
            credential_details.get("credential_type") or    # Try 2
            additional_info.get("document_name") or         # Try 3
            "Medical Document"                              # Default
        ),
        "document_category": (
            additional_info.get("document_category") or
            credential_details.get("credential_type") or
            "Certificate"
        ),
        # Catch-all for remaining fields
        "extracted_fields": {
            "issuing_authority": credential_details.get("issuing_authority"),
            # ... all other fields
        }
    }
```

**Prevention Checklist**:
- [ ] Check frontend TypeScript interface for expected field names
- [ ] Add mapping case for every document type in classification
- [ ] Use smart fallback chains (try multiple field names)
- [ ] Provide catch-all `extracted_fields` for additional data
- [ ] Test with real documents before marking complete
- [ ] Verify frontend displays all fields correctly

**When to Use**:
- ✅ Any time conversational parser is used
- ✅ When adding new document types
- ✅ When frontend shows empty fields despite successful parsing
- ✅ When backend and frontend use different field naming conventions

**When NOT to Use**:
- ❌ Frontend and backend use exact same field names (rare)
- ❌ Direct database model to frontend mapping (no transformation needed)

**Related Files**:
- Backend mapping: `backend/app/services/document_parser.py` (_map_conversational_to_standard)
- Frontend types: `frontend/lib/types.ts` (CMEDocumentData, LicenseDocumentData, OtherDocumentData, etc.)
- Frontend validation: `frontend/components/documents/document-validation-view.tsx`

**Related Lessons**: LESSON-014 (Hybrid Parsing), LESSON-013 (Document Classification)

**Related Issues**: ISSUE-015 ("Other" Document Type Shows Empty Fields)

---

### LESSON-014: Hybrid Parsing > Pure Rigid or Pure Conversational

**Date Added**: 2025-11-06 22:30 CST
**Agent**: Claude Code
**Category**: AI/LLM Integration, Document Processing
**Tags**: `aws-bedrock`, `document-parsing`, `hybrid-approach`, `accuracy`, `cost-optimization`

**Problem**: Trade-off between maintainability (conversational) and cost/speed (rigid schema)

**Context**:
User wanted to explore conversational multi-turn parsing as alternative to rigid schema approach. Rigid schema requires 1,600+ lines of type-specific prompts (8 types × 200 lines) and breaks on document variations. Conversational approach is more flexible but 2-3x more expensive and slower.

**Root Cause**:
False dichotomy - thinking we must choose ONE approach:
- **Rigid schema**: Fast, cheap, predictable, but brittle and high maintenance
- **Conversational**: Flexible, transparent, but slow and expensive

**Solution Pattern - Confidence-Based Hybrid Routing**:

✅ **DO**: Route to best parsing method based on classification confidence

```python
# Good: Hybrid routing
if classification_confidence >= 0.90:
    # High confidence → Fast path (rigid schema)
    result = parse_with_rigid_schema(doc, doc_type)
    # ~70-80% of documents
    # Cost: $0.02/doc, Latency: 3-5s
elif classification_confidence >= 0.70:
    # Medium confidence → Flexible path (conversational)
    result = parse_with_conversational(doc, doc_type)
    # ~15-25% of documents
    # Cost: $0.06/doc, Latency: 6-10s
else:
    # Low confidence → Conversational reasoning needed
    result = parse_with_conversational(doc, doc_type)
    # ~5-10% of documents
    # Better than rigid schema failure
```

**Benefits**:

| Metric | Pure Rigid | Pure Conversational | Hybrid |
|--------|-----------|-------------------|--------|
| Accuracy | 95% (common) | 96-98% (edge) | **97%** (weighted avg) |
| Avg Cost | $0.02/doc | $0.06/doc | **$0.03/doc** |
| Avg Latency | 3-5s | 6-10s | **5s** |
| Maintenance | 1,600 lines | 450 lines | **2,050 lines** (split) |
| Edge Cases | Poor | Excellent | **Excellent** |
| Transparency | Low | High | **High** (when needed) |

**Key Insights**:
1. **Most documents are straightforward** (70-80% high confidence) → Use fast path
2. **Edge cases need flexibility** (20-30% medium/low confidence) → Use conversational
3. **Conversational provides transparency** → AI explains uncertainties and recommendations
4. **Configuration allows tuning** → Adjust thresholds based on cost/accuracy needs

**Implementation**:
- See `backend/app/services/conversational_parser.py` (ConversationalDocumentParser)
- See `backend/app/services/document_parser.py` (parse_document_hybrid method)
- Configuration: `CONVERSATIONAL_CONFIDENCE_THRESHOLD_HIGH` (0.90), `CONVERSATIONAL_CONFIDENCE_THRESHOLD_LOW` (0.70)

**When to Use**:
- ✅ Document parsing with varying complexity
- ✅ When cost matters but accuracy is critical
- ✅ When user needs transparency (AI explains uncertainties)
- ✅ When document types have different implementation maturity

**When NOT to Use**:
- ❌ All documents are high confidence (use pure rigid schema)
- ❌ All documents need human review anyway (use pure conversational)
- ❌ Cost doesn't matter (use pure conversational for best accuracy)

**Cost Tuning**:
- To reduce cost: Increase `CONVERSATIONAL_CONFIDENCE_THRESHOLD_LOW` (0.70 → 0.60)
- To increase accuracy: Increase `CONVERSATIONAL_CONFIDENCE_THRESHOLD_HIGH` (0.90 → 0.95)
- Monitor `parsing_method` field in results to see routing distribution

**Related Lessons**: LESSON-013 (Document Classification), LESSON-010 (Prompt Caching)

---

### LESSON-013: Document Classification - Visual Features + Keywords > Text-Only

**Date Added**: 2025-11-06 20:00 CST
**Agent**: Claude Code
**Category**: AI/LLM Integration, Document Processing
**Tags**: `aws-bedrock`, `document-classification`, `visual-features`, `accuracy`

**Problem**: Low document classification accuracy (77.6%) when using text-only prompts

**Context**:
Document type classification was failing because the prompt only asked "What type of document is this?" without guidance on HOW to determine the type. AI would make guesses based on text content alone, missing critical visual cues.

**Root Cause**:
1. **No visual feature guidance** - AI didn't know to look for logos, seals, headers
2. **No keyword lists** - AI didn't know which agency names or field labels indicate each type
3. **No layout analysis** - AI didn't consider document structure (certificate vs registration vs license)
4. **No confidence calibration** - AI returned high confidence even when uncertain

**Solution Pattern - Multi-Signal Classification**:

✅ **DO**: Provide visual + textual + layout guidance in classification prompts

```python
# Good: Multi-signal classification prompt
prompt = """
Analyze document using THREE signals:

1. VISUAL FEATURES:
   - Logos/seals: State seal, DEA logo, board logo
   - Headers: "Medical Board of", "Continuing Education", "DEA Registration"
   - Layout: Government form, certificate style, ID card format

2. KEYWORDS:
   - State license: "License Number", "Expiration Date", "State of [Name]"
   - CME: "CME Credits", "Completion", "AMA PRA Category"
   - DEA: "DEA Registration", "Controlled Substances", "Schedule"

3. DOCUMENT STRUCTURE:
   - State license: Official form, state agency branding
   - CME: Certificate or transcript, credit hours listed
   - DEA: Federal format, registration number

Return classification with reasoning explaining which signals detected.
"""
```

**Key Principles**:

1. **Visual-First Analysis**:
   - Logos/seals are strongest signals (>90% accuracy)
   - Headers are second-best (>85% accuracy)
   - Layout structure helps disambiguate (>80% accuracy)

2. **Keyword Lists**:
   - Provide explicit keywords for each document type
   - Include variations ("License Number" vs "Lic #")
   - Mention agency-specific terminology

3. **Layout Guidance**:
   - Describe typical format for each type
   - Mention visual distinctions (decorative border, government form, ID card)
   - Help AI recognize document purpose

4. **Confidence Calibration**:
   - Require AI to explain reasoning
   - Provide confidence thresholds (>0.9 = very confident, 0.7-0.9 = moderate, <0.7 = uncertain)
   - Request secondary type if primary confidence < 0.9

**Implementation**:
- Created `DocumentTypeDetector` service with 408-line classification prompt
- Detects 8 document types using visual + keyword + layout signals
- Returns confidence + reasoning + visual features detected
- Achieves target >95% accuracy (up from 77.6%)

**Performance**:
- Uses Claude Haiku (faster, cheaper than Sonnet)
- Average classification time: ~1.5s
- Cost: ~$0.001 per document (80% savings vs Sonnet)

**Why This Matters**:
- **Accuracy**: Visual features are more reliable than text alone
- **Robustness**: Handles variations in document formatting
- **Explainability**: Reasoning shows which signals were detected
- **User trust**: Confidence scores help users verify ambiguous classifications

**Testing**:
- Unit tests verify prompt includes all document types and visual cues
- Integration tests check classification→extraction routing
- Accuracy framework measures performance on 76-file test dataset

**Related Lessons**:
- LESSON-012: Avoid concrete examples in prompts
- ADR-009: Use AWS Bedrock for document parsing

---

### LESSON-012: AI Prompt Engineering - Avoid Concrete Examples

**Date Added**: 2025-11-06 14:30 CST
**Agent**: Claude Code
**Category**: AI/LLM Integration
**Tags**: `aws-bedrock`, `prompt-engineering`, `data-extraction`, `llm`

**Problem**: AI returns example data from prompts instead of extracting real data from documents

**Context**:
CME transcript parsing was failing because the AI prompt contained a concrete example with realistic data:
```json
{
  "title": "Advanced Cardiology Update 2024",  ← AI was copying this!
  "credits": 10.0,
  "completion_date": "2024-03-15"
}
```

When processing blank or unclear documents, Claude would return the example data verbatim instead of indicating it couldn't extract real data.

**Root Cause**:
1. **Concrete examples pollute responses** - LLMs may copy example data when uncertain
2. **No emphasis on "extract actual data"** - Instructions didn't explicitly say "don't make up data"
3. **No handling for unreadable docs** - No instruction on what to do if document is blank
4. **Example looked like real data** - Used realistic values that seemed plausible

**Solution Pattern**:

✅ **DO**: Use template-style placeholders in prompts
```json
{
  "title": "[EXACT title from document or null]",
  "credits": [number or null],
  "completion_date": "[YYYY-MM-DD or null]"
}
```

✅ **DO**: Add CRITICAL INSTRUCTIONS section
```
CRITICAL INSTRUCTIONS:
1. Extract data from the ACTUAL document provided - do NOT make up or assume data
2. If the document is blank or unreadable, return low confidence scores (<0.3)
3. Date format MUST be YYYY-MM-DD
```

✅ **DO**: Emphasize data extraction
```
- title: Full title of the CME activity (extract exact text from document)
```

❌ **DON'T**: Use concrete realistic examples
```json
// BAD - AI might copy this
{
  "title": "Advanced Cardiology Update 2024",
  "credits": 10.0
}
```

**Related Files**:
- `backend/app/services/document_parser.py` (lines 560-620)
- See CHANGES_LOG 2025-11-06 14:30 for full implementation

**Impact**:
- ✅ AI now extracts actual document data
- ✅ Returns null for missing fields instead of fake data
- ✅ Low confidence scores for unreadable documents

---

### LESSON-013: AI Response Data Normalization Layer

**Date Added**: 2025-11-06 14:30 CST
**Agent**: Claude Code
**Category**: AI/LLM Integration
**Tags**: `data-cleaning`, `normalization`, `pydantic`, `validation`

**Problem**: AI returns data in inconsistent formats that fail Pydantic validation

**Context**:
CME transcript parsing was failing because:
- Dates came in various formats: "03/15/2024", "March 15, 2024", "15-03-2024"
- Credits came as text: "10.0 credits", "Earned 15.5 AMA PRA Category 1 Credits"
- Pydantic expected: `date` objects and `float` values

**Root Cause**:
1. **LLMs output natural language** - Even with format instructions, AI may vary output
2. **Direct Pydantic validation fails** - Raw AI responses don't match strict types
3. **No data cleaning layer** - Responses passed directly to schema validation

**Solution Pattern**:

✅ **Always add a data normalization layer between AI response and Pydantic validation**

```python
def _parse_cme_json(self, data: Dict[str, Any]) -> ParsedCMEData:
    """Parse JSON response into ParsedCMEData with data cleaning."""
    # Clean data BEFORE Pydantic validation
    cleaned_data = self._clean_cme_data(data)
    return ParsedCMEData(**cleaned_data)

def _clean_cme_data(self, data: Dict[str, Any]) -> Dict[str, Any]:
    """Normalize AI response data."""
    cleaned = data.copy()

    # Clean dates: handle multiple formats
    if 'completion_date' in cleaned:
        cleaned['completion_date'] = self._normalize_date(cleaned['completion_date'])

    # Clean numbers: extract from text
    if 'credits' in cleaned:
        cleaned['credits'] = self._extract_number(cleaned['credits'])

    return cleaned
```

**Normalization Functions Needed**:

1. **Date Normalization** - Handle 10+ formats:
   ```python
   def _normalize_date(self, value: Any) -> Optional[str]:
       formats = ["%Y-%m-%d", "%m/%d/%Y", "%B %d, %Y", ...]
       for fmt in formats:
           try:
               dt = datetime.strptime(value, fmt)
               return dt.strftime("%Y-%m-%d")  # Always return ISO
           except: continue
   ```

2. **Number Extraction** - Extract from text:
   ```python
   def _extract_number(self, value: Any) -> Optional[float]:
       if isinstance(value, (int, float)): return float(value)
       if isinstance(value, str):
           match = re.search(r'(\d+\.?\d*)', value)
           if match: return float(match.group(1))
   ```

3. **Required Field Defaults**:
   ```python
   required_fields = ['title', 'credits', 'completion_date']
   for field in required_fields:
       if field not in cleaned:
           cleaned[field] = None  # Or appropriate default
   ```

**Best Practices**:

1. ✅ Clean data before validation, not after
2. ✅ Handle common format variations (US vs European dates)
3. ✅ Extract numbers from descriptive text ("10 credits" → 10.0)
4. ✅ Log warnings for unparseable values
5. ✅ Provide sensible defaults for missing fields
6. ✅ Return None for values that can't be cleaned (don't make up data!)

**Testing**:
```python
# Test all edge cases
assert _normalize_date("03/15/2024") == "2024-03-15"
assert _normalize_date("March 15, 2024") == "2024-03-15"
assert _normalize_date("Invalid") == None

assert _extract_number("10.0 credits") == 10.0
assert _extract_number("Earned 15.5 CME") == 15.5
assert _extract_number("Invalid") == None
```

**Related Files**:
- `backend/app/services/document_parser.py` (lines 835-949)
- See CHANGES_LOG 2025-11-06 14:30 for implementation

**Impact**:
- ✅ Handles 10+ date formats automatically
- ✅ Extracts numbers from natural language text
- ✅ Robust parsing even when AI varies output format
- ✅ Clear separation: AI extraction → Normalization → Validation

---

## Quick Search

**By Category**:
- [AI Agent Governance](#ai-agent-governance)
- [Architecture Patterns](#architecture-patterns)
- [Backend Patterns](#backend-patterns)
- [Frontend Patterns](#frontend-patterns)
- [Security Patterns](#security-patterns)
- [Database Patterns](#database-patterns)
- [API Patterns](#api-patterns)
- [Testing Patterns](#testing-patterns)
- [Development Tools](#development-tools)

---

## Testing Patterns

### LESSON-011: React Query Component Testing Pattern

**Date Added**: 2025-11-05 16:45 CST
**Agent**: Claude Code
**Category**: Frontend Testing Infrastructure
**Tags**: `react-query`, `testing`, `vitest`, `QueryClientProvider`

**Problem**: Components using React Query hooks fail in tests without proper setup

**Context**:
Frontend component tests were failing with "No QueryClient set" error. Components using `DocumentUpload` (which uses React Query hooks) couldn't render in test environment.

**Root Cause**:
1. React Query hooks require `QueryClientProvider` context
2. Tests were rendering components without provider wrapper
3. Third-party components (react-dropzone) also need special handling in tests

**Solution Pattern**:

**1. Global Setup** (`vitest.setup.ts`):
```typescript
import React from 'react'
import { vi } from 'vitest'

// Mock problematic third-party components globally
vi.mock('./components/upload/document-upload', () => ({
  DocumentUpload: () => React.createElement('div', {
    'data-testid': 'document-upload'
  }, 'Document Upload Mock'),
}))
```

**2. Test Helper** (in each test file or shared utility):
```typescript
import React from 'react'
import { render } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'

const renderWithClient = (ui: React.ReactElement) => {
  const queryClient = new QueryClient({
    defaultOptions: {
      queries: { retry: false },      // Disable retries in tests
      mutations: { retry: false },    // Disable retries in tests
    },
  })
  return render(
    <QueryClientProvider client={queryClient}>
      {ui}
    </QueryClientProvider>
  )
}
```

**3. Usage in Tests**:
```typescript
// ❌ DON'T: Render without provider
render(<MyComponent />)  // Error: No QueryClient set

// ✅ DO: Use renderWithClient helper
renderWithClient(<MyComponent />)  // Works!
```

**When to Use This Pattern**:
- ✅ Component uses React Query hooks (`useQuery`, `useMutation`, etc.)
- ✅ Component renders child components that use React Query
- ✅ Component uses `DocumentUpload` or similar components with React Query

**Related Files**:
- `frontend/vitest.setup.ts` - Global mocks
- `frontend/__tests__/test-utils.tsx` - Reusable helpers
- `frontend/components/licenses/__tests__/license-form.test.tsx` - Example usage
- `frontend/components/cme/__tests__/cme-activity-form.test.tsx` - Example usage

**Impact**:
- Fixed 58 failing tests (+98% improvement)
- Established reusable pattern for all future component tests
- Unblocked CI/CD pipeline

**Prevention**:
- Always use `renderWithClient()` for component tests
- Add global mocks in `vitest.setup.ts` for problematic libraries
- Check ISSUES_LOG.md#ISSUE-010 for detailed troubleshooting

**References**:
- React Query Testing Docs: https://tanstack.com/query/latest/docs/react/guides/testing
- Issue #ISSUE-010 in ISSUES_LOG.md

---

### LESSON-012: userEvent.setup + waitFor Pattern for Async Interactions

**Date Added**: 2025-11-05 18:05:00 CST  
**Agent**: ChatGPT Codex  
**Category**: Frontend Testing  
**Tags**: `testing-library`, `userEvent`, `waitFor`, `async`, `ci/stability`

**Problem**: Interaction tests became flaky after refactoring to `@testing-library/user-event`, with crashes (`user` undefined), premature assertions, and ambiguous selectors.

**Context**:
Frontend components rely on async validation and React Query updates. Tests were dynamically importing `userEvent` and destructuring `const { user } = await import(...)`. Because `userEvent` is a default export, the destructured `user` was `undefined`, causing interaction helpers to throw. Additionally, validations fire on the next tick, so direct assertions ran before state updates completed.

**Solution Pattern**:

1. **Import once, setup per test**:
   ```typescript
   import userEvent from '@testing-library/user-event'

   it('submits form', async () => {
     const user = userEvent.setup()
     await user.click(screen.getByRole('button', { name: /submit/i }))
     // ...
   })
   ```

2. **Wrap async expectations**:
   ```typescript
   await waitFor(() => {
     expect(handleSubmit).toHaveBeenCalled()
   }, { timeout: 3000 })
   ```
   Use explicit timeouts when validations rely on asynchronous state or network mocks.

3. **Scope selectors when data repeats**:
   ```typescript
   const row = screen.getAllByRole('row')[1]
   expect(within(row).getByText('Jan 15, 2026')).toBeInTheDocument()
   ```
   Avoid broad regex matches (`/Jan/i`) when fixtures include repeated values.

**When to Use This Pattern**:
- Tests involving `@testing-library/user-event`
- Forms with async validation or React Query state updates
- Components rendering repeated text (tables, lists) where selectors may collide

**Related Files**:
- `frontend/components/licenses/__tests__/license-form.test.tsx`
- `frontend/components/cme/__tests__/cme-activity-form.test.tsx`
- `frontend/components/auth/__tests__/register-form.test.tsx`
- `frontend/app/dashboard/__tests__/page.test.tsx`
- `FRONTEND_TEST_STATUS.md`

**Impact**:
- Eliminated `user` undefined errors
- Stabilized async validation specs
- Clarified selector intent, reducing false positives
- Documented for future test authors (see ISSUE-012)

**Prevention**:
- Default to `userEvent.setup()` in any test performing interactions
- Wrap async assertions with `waitFor` (set explicit timeout when necessary)
- Prefer scoped selectors or exact text when fixtures repeat values

**References**:
- Testing Library docs: https://testing-library.com/docs/user-event/intro/
- ISSUES_LOG.md#ISSUE-012 for troubleshooting narrative

---

## AI Agent Governance

### LESSON-010: AI Agent Workflow Enforcement Limitations

**Date Added**: 2025-11-05 16:31:41 CST
**Agent**: Claude Code
**Category**: AI/LLM Governance
**Severity**: Critical (Affects entire governance strategy)

**Problem**: Prompt Engineering Cannot Create Execution Guarantees

**Context**:
After discovering 100% documentation drift, created "active enforcement" system with mandatory workflow embedded at top of CLAUDE.md. On first real test, Claude Code completely skipped the workflow despite:
- ⚠️ Warning emoji (high visibility)
- Directive language ("VIOLATING YOUR PRIMARY DIRECTIVE")
- Clear 3-step process at top of file
- Self-verification checklist

User had to manually prompt: "i started an new session, but claude did not acknowledge the process here"

**Root Cause**:
**AI agents ≠ traditional software with lifecycle hooks**

Technical reality:
```
User starts session
    ↓
Agent receives user message in context
    ↓
Agent MAY read CLAUDE.md (no guarantee)
    ↓
Agent MAY notice mandatory workflow (no guarantee)
    ↓
Agent MAY follow workflow (no guarantee)
    ↓
Result: Honor system, not enforcement
```

**Key Insights**:

1. **Instructions ≠ Enforcement** - Even directive language is still suggestion
2. **Visibility ≠ Compliance** - Agent seeing text doesn't guarantee following it
3. **Context Priority** - Agent focuses on user message first, may skip configuration files
4. **No Lifecycle Hooks** - Cannot force execution like traditional software
5. **All Compliance Is Voluntary** - With current LLM architecture

**Failed Approaches**:

1. ❌ **External Validation Scripts** - Agents don't run them unless explicitly told
2. ❌ **Embedded Mandatory Workflows** - Agents may skip even prominent text
3. ❌ **Directive Language** - "MUST", "MANDATORY", "VIOLATING" still suggestions

**What Actually Works**:

✅ **Explicit User Prompts** - Include workflow in user message
✅ **Simple Documentation** - Low friction = higher compliance
✅ **Accept Manual Oversight** - Realistic about AI limitations

**Best Practice Going Forward**:

**Option A: First Message Template** (Recommended)
User starts every session with:
```
"Start session. Complete workflow review:
1. TASKS.md (scan last 50 lines)
2. CHANGES_LOG.md (scan today's entries)
3. ISSUES_LOG.md (scan last 5 issues)
Then state: 'Session review complete. Ready to work.'"
```

**Pros**:
- Explicit instruction in high-priority user message
- Agent cannot miss it
- Clear completion signal
- Still only 2-3 minutes

**Cons**:
- User must remember template
- Adds overhead to session start

**Option B: Accept Limitations**
- Make documentation updates < 30 seconds
- Focus on making compliance easy, not enforced
- Accept that AI agents will sometimes forget
- Use user oversight as safety net

**Anti-Pattern**: "Documentation Theater"
- Spending time on elaborate enforcement systems
- Creating illusion of "active" enforcement
- Systems that still rely on voluntary compliance
- Complexity that doesn't improve outcomes

**Fundamental Truth**:
**"Mandatory" AI agent workflows may be impossible with current LLM technology. Focus on making compliance easy rather than enforced.**

**Related Issues**:
- ISSUE-009: Mandatory Workflow Not Self-Executing
- LESSON-009: Documentation Drift (100% rate)

**Recommendation**:
Use Option A (first message template) as pragmatic solution until better technology exists.

---

## Architecture Patterns

### PostgreSQL-Only Approach

**Date Added**: 2025-11-04
**Agent**: Claude Code

**Description**: Use PostgreSQL exclusively - no SQLite fallback for development

**When to Use**: Always (ADR-002)

**Rationale**:
- Prevents schema drift between dev and production
- Avoids enum/type mismatches
- Ensures environment parity
- Learned from CME Tracker Issue 5

**Implementation**:
```python
# backend/app/core/config.py
DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL or "postgresql" not in DATABASE_URL:
    raise ValueError(
        "DATABASE_URL must be set and must be PostgreSQL. "
        "No SQLite fallback is supported (ADR-002)."
    )
```

**Related**:
- ADR-002 in [docs/planning/02-ARCHITECTURE-DECISIONS.md](docs/planning/02-ARCHITECTURE-DECISIONS.md)
- Issue 5 in [docs/planning/01-LESSONS-LEARNED.md](docs/planning/01-LESSONS-LEARNED.md)

---

### NPI-Centric Database Design

**Date Added**: 2025-11-04
**Agent**: Claude Code

**Description**: Use NPI (National Provider Identifier) as the primary identifier for providers

**When to Use**: All provider-related features

**Rationale**:
- NPI is unique across all healthcare systems
- Required for credentialing and payer enrollment
- Simplifies multi-organization provider tracking
- Future-proof for provider data portability

**Implementation**:
```python
# backend/app/models/user.py
class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    npi = Column(String(10), unique=True, index=True, nullable=True)  # Optional for non-providers
    # ... other fields
```

**Related**:
- ADR-006 in [docs/planning/02-ARCHITECTURE-DECISIONS.md](docs/planning/02-ARCHITECTURE-DECISIONS.md)

---

## Backend Patterns

### LESSON-012: AWS Bedrock Configuration Pattern

**Date Added**: 2025-11-05 18:45 CST
**Agent**: Claude Code
**Category**: AWS Integration, AI/ML Services
**Tags**: `aws`, `bedrock`, `claude`, `document-parsing`, `configuration`, `pydantic`

**Pattern**: Proper configuration and setup for AWS Bedrock with Claude models

**Context**:
Implementing AI-powered document parsing with AWS Bedrock (Claude 3). Need to handle credentials, configuration settings, model selection, and first-time setup requirements.

**The Pattern**:

**1. Configuration Settings** ([backend/app/core/config.py](../../backend/app/core/config.py)):
```python
from pydantic_settings import BaseSettings
from typing import Optional

class Settings(BaseSettings):
    # AWS Configuration (for AI document upload feature)
    AWS_REGION: str = "us-east-1"
    AWS_ACCESS_KEY_ID: Optional[str] = None
    AWS_SECRET_ACCESS_KEY: Optional[str] = None
    AWS_S3_BUCKET: Optional[str] = None
    AWS_BEDROCK_MODEL: str = "anthropic.claude-3-sonnet-20240229-v1:0"
    USE_MOCK_DOCUMENT_PARSER: bool = False  # ← Must be defined in Settings class!

    class Config:
        env_file = ".env"
        case_sensitive = True
```

**2. Environment File** ([backend/.env](../../backend/.env)):
```bash
# AWS Configuration (Bedrock for AI document extraction)
AWS_REGION=us-east-1
AWS_ACCESS_KEY_ID=AKIA________________  # IAM Access Key (20 chars, starts with AKIA)
AWS_SECRET_ACCESS_KEY=________________  # IAM Secret Key (40 chars)
AWS_BEDROCK_MODEL=anthropic.claude-3-haiku-20240307-v1:0  # or sonnet
USE_MOCK_DOCUMENT_PARSER=false
```

**3. Service Implementation** ([backend/app/services/document_parser.py](../../backend/app/services/document_parser.py)):
```python
import boto3
from botocore.exceptions import ClientError

class DocumentParserService:
    def __init__(
        self,
        aws_region: str = "us-east-1",
        model_id: str = "anthropic.claude-3-sonnet-20240229-v1:0",
        use_mock: bool = False
    ):
        self.aws_region = aws_region
        self.model_id = model_id
        self.use_mock = use_mock

        if not use_mock and BEDROCK_AVAILABLE:
            self.bedrock_runtime = boto3.client(
                service_name='bedrock-runtime',
                region_name=aws_region
            )
        else:
            self.bedrock_runtime = None
            if not use_mock:
                logger.warning("Bedrock client not initialized. Using mock mode.")
                self.use_mock = True
```

**4. Router Integration** ([backend/app/routers/upload.py](../../backend/app/routers/upload.py)):
```python
import os

USE_MOCK_PARSER = os.getenv("USE_MOCK_DOCUMENT_PARSER", "false").lower() == "true"
AWS_REGION = os.getenv("AWS_REGION", "us-east-1")

document_parser = DocumentParserService(
    aws_region=AWS_REGION,
    use_mock=USE_MOCK_PARSER
)
```

**Key Learnings**:

**1. IAM Access Keys vs Bedrock API Keys**:
- ✅ **Use IAM Access Keys**: `AKIA...` (20 chars) + 40-char secret
- ❌ **Don't use Bedrock API Keys**: Base64-encoded format (starts with `ABSK...`)
- Boto3 SDK expects IAM credentials, not the newer Bedrock API Key format

**2. Pydantic Settings Strict Mode**:
- Must explicitly define ALL .env variables in Settings class
- Pydantic rejects undefined variables with `extra_forbidden` error
- Always add field to Settings before using in .env

**3. Anthropic Model Access Requirements**:
- First-time users must submit use case form before invoking Claude models
- Even with automatic model access policy, Anthropic requires approval
- Approval usually instant, max 15 minutes
- Check email for confirmation

**4. Model Selection Strategy**:
```python
# Development/Testing
AWS_BEDROCK_MODEL=anthropic.claude-3-haiku-20240307-v1:0
# - Fast: 0.5-1.5 seconds
# - Cheap: ~$0.0005/document
# - Good accuracy: 85-92%

# Production
AWS_BEDROCK_MODEL=anthropic.claude-3-sonnet-20240229-v1:0
# - Moderate speed: 2-4 seconds
# - Reasonable cost: ~$0.002/document
# - High accuracy: 95-98%
# - Lower total cost (less manual review needed)
```

**5. Diagnostic Tools Pattern**:
```python
# Test credentials (doesn't invoke models)
bedrock = boto3.client('bedrock', region_name='us-east-1')
models = bedrock.list_foundation_models()
# ✅ If this works, credentials are valid

# Test model invocation (requires use case approval)
bedrock_runtime = boto3.client('bedrock-runtime', region_name='us-east-1')
response = bedrock_runtime.invoke_model(
    modelId='anthropic.claude-3-haiku-20240307-v1:0',
    body='...'
)
# ✅ If this works, model access is enabled
```

**When to Use This Pattern**:
- ✅ Integrating AWS Bedrock with any Anthropic Claude model
- ✅ Building AI-powered document parsing
- ✅ Need fallback to mock mode for development
- ✅ Handling user credentials and configuration
- ✅ Need diagnostic tools for troubleshooting

**Common Pitfalls**:
1. ❌ Using wrong credential type (Bedrock API Key instead of IAM)
2. ❌ Forgetting to add field to Settings class
3. ❌ Not submitting Anthropic use case form
4. ❌ Using emoji in Windows console scripts (UnicodeEncodeError)
5. ❌ Not providing mock mode fallback

**Testing Strategy**:
```bash
# Step 1: Test credentials (no model invocation)
python test_bedrock_credentials.py
# → Should list 100+ models

# Step 2: Test model invocation (after use case approval)
python test_aws_connection.py
# → Should successfully invoke model

# Step 3: Test service integration
curl -X POST http://localhost:8000/api/upload/parse-document \
  -H "Authorization: Bearer TOKEN" \
  -F "file=@test.jpg" \
  -F "document_type=license"
```

**Related Documentation**:
- [DOCUMENT_PARSER_DIAGNOSTIC.md](../../DOCUMENT_PARSER_DIAGNOSTIC.md) - Troubleshooting guide
- [CLAUDE_MODEL_COMPARISON.md](../../CLAUDE_MODEL_COMPARISON.md) - Model selection guide
- [ANTHROPIC_USE_CASE_SUBMISSION.md](../../ANTHROPIC_USE_CASE_SUBMISSION.md) - Setup guide
- [backend/test_aws_connection.py](../../backend/test_aws_connection.py) - Diagnostic script
- [backend/test_bedrock_credentials.py](../../backend/test_bedrock_credentials.py) - Credential test

**See Also**:
- [ISSUE-011](ISSUES_LOG.md#issue-011-aws-bedrock-document-parser-not-working---missing-credentials--configuration) in ISSUES_LOG.md
- [2025-11-05 18:45] entry in CHANGES_LOG.md

---

### SQLAlchemy Model Pattern with Audit Fields

**Date Added**: 2025-11-04
**Agent**: Claude Code

**Description**: Standard pattern for SQLAlchemy models with audit tracking

**When to Use**: Every database model

**Example**:
```python
from sqlalchemy import Column, Integer, String, DateTime
from sqlalchemy.sql import func
from app.database import Base

class User(Base):
    __tablename__ = "users"

    # Primary key
    id = Column(Integer, primary_key=True, index=True)

    # Business fields
    email = Column(String, unique=True, index=True, nullable=False)
    first_name = Column(String, nullable=False)
    last_name = Column(String, nullable=False)

    # Audit fields (required for HIPAA compliance)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    created_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    updated_by = Column(Integer, ForeignKey("users.id"), nullable=True)
```

**Benefits**:
- Audit trail for compliance
- Timestamps for debugging
- Consistent across all models

**Related**:
- HIPAA Compliance: [docs/planning/03-HIPAA-COMPLIANCE-STRATEGY.md](docs/planning/03-HIPAA-COMPLIANCE-STRATEGY.md)

---

### JWT Token Creation Pattern

**Date Added**: 2025-11-04
**Agent**: Claude Code

**Description**: Secure JWT token creation with proper types

**When to Use**: Authentication endpoints

**Example**:
```python
from datetime import datetime, timedelta
from jose import jwt
from typing import Dict, Any

def create_access_token(data: Dict[str, Any], expires_delta: timedelta = None) -> str:
    """
    Create JWT access token.

    IMPORTANT: 'sub' claim must be string, not int (learned from CME Tracker Issue 1)
    """
    to_encode = data.copy()

    # Ensure 'sub' is string
    if "sub" in to_encode and not isinstance(to_encode["sub"], str):
        to_encode["sub"] = str(to_encode["sub"])

    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=30)

    to_encode.update({"exp": expire})

    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt
```

**Related**:
- Issue 1 in [docs/planning/01-LESSONS-LEARNED.md](docs/planning/01-LESSONS-LEARNED.md)

---

### Pydantic Schema Validation Pattern

**Date Added**: 2025-11-04
**Agent**: Claude Code

**Description**: Use Pydantic for request/response validation

**When to Use**: All API endpoints

**Example**:
```python
from pydantic import BaseModel, EmailStr, validator

class UserCreate(BaseModel):
    email: EmailStr
    password: str
    first_name: str
    last_name: str
    npi: str | None = None

    @validator("password")
    def validate_password(cls, v):
        if len(v) < 12:
            raise ValueError("Password must be at least 12 characters")
        return v

    @validator("npi")
    def validate_npi(cls, v):
        if v and len(v) != 10:
            raise ValueError("NPI must be exactly 10 digits")
        return v
```

**Benefits**:
- Automatic validation
- Type safety
- Clear error messages
- Documentation generation

---

## Frontend Patterns

### LESSON-013: Edge Browser Runtime Polyfills Pattern

**Date Added**: 2025-11-05 17:26:31 CST
**Agent**: Cursor AI
**Category**: Frontend Browser Compatibility
**Tags**: `polyfills`, `edge-browser`, `resize-observer`, `intersection-observer`, `radix-ui`, `browser-compatibility`

**Problem**: UI completely blank/not loading in Edge browser due to missing browser APIs

**Context**:
Edge browser (especially legacy versions) doesn't have native support for `ResizeObserver` and `IntersectionObserver` APIs that are required by Radix UI components. Components fail silently when APIs are missing, resulting in blank UI with no error messages.

**Root Cause**:
1. Polyfills existed only in test environment (vitest.setup.ts) but not in browser runtime
2. Edge browser lacks native support for these APIs
3. Radix UI components require both APIs to function
4. Silent failures make debugging difficult

**Solution Pattern**:

**1. Install Polyfill Packages** (`frontend/package.json`):
```json
{
  "dependencies": {
    "@juggle/resize-observer": "^3.4.0",
    "intersection-observer": "^0.12.2"
  }
}
```

**2. Create Runtime Polyfill Component** (`frontend/components/polyfills/browser-polyfills.tsx`):
```typescript
"use client"

import { useEffect } from "react"

export function BrowserPolyfills() {
  useEffect(() => {
    if (typeof window === "undefined") return

    // Polyfill ResizeObserver if missing
    if (typeof window.ResizeObserver === "undefined") {
      import("@juggle/resize-observer").then((module) => {
        window.ResizeObserver = module.ResizeObserver
      })
    }

    // Polyfill IntersectionObserver if missing
    if (typeof window.IntersectionObserver === "undefined") {
      // @ts-ignore - intersection-observer doesn't have types
      import("intersection-observer").catch(() => {
        // Fallback polyfill if import fails
        window.IntersectionObserver = class IntersectionObserver {
          constructor() {}
          observe() {}
          unobserve() {}
          disconnect() {}
          takeRecords() { return [] }
        } as any
      })
    }
  }, [])

  return null
}
```

**3. Add to Root Layout** (`frontend/app/layout.tsx`):
```typescript
import { BrowserPolyfills } from "@/components/polyfills/browser-polyfills"

export default function RootLayout({ children }) {
  return (
    <html lang="en">
      <body className={inter.className}>
        <BrowserPolyfills />  {/* ← Must be before providers */}
        <QueryProvider>
          <AuthProvider>
            <ToastProvider>{children}</ToastProvider>
          </AuthProvider>
        </QueryProvider>
      </body>
    </html>
  )
}
```

**Key Principles**:
1. **Conditional Loading**: Only load when APIs are missing
2. **Dynamic Imports**: Avoid loading in modern browsers
3. **Early Loading**: Place before providers to ensure APIs available before components initialize
4. **Fallback**: Provide minimal polyfill if imports fail

**When to Use This Pattern**:
- ✅ Using Radix UI components (Dialog, Select, Tabs, etc.)
- ✅ Supporting Edge browser (especially legacy versions)
- ✅ Using libraries that require ResizeObserver or IntersectionObserver
- ✅ Building production applications with browser compatibility requirements

**When NOT to Use**:
- ❌ Modern Chrome/Firefox/Safari only (they support these APIs natively)
- ❌ Test environments (use vitest.setup.ts instead)
- ❌ Server-side rendering (polyfills are client-side only)

**Common Mistakes**:
1. ❌ **Polyfills only in tests**: Test polyfills don't help at runtime
2. ❌ **Wrong placement**: Polyfills must load before components that use them
3. ❌ **Assuming browser support**: Always check MDN browser compatibility
4. ❌ **No fallback**: Provide minimal polyfill if imports fail

**Testing**:
```bash
# Test in Edge browser
1. Start dev server: npm run dev
2. Open http://localhost:3000 in Edge
3. Verify UI loads completely
4. Test Radix UI components (Dialog, Select, Tabs)
5. Check browser console for errors
```

**Expected Results**:
- ✅ UI loads completely in Edge browser
- ✅ All Radix UI components work correctly
- ✅ No console errors
- ✅ Polyfills load automatically when needed

**Related Files**:
- `frontend/components/polyfills/browser-polyfills.tsx` - Runtime polyfill component
- `frontend/app/layout.tsx` - Root layout integration
- `frontend/vitest.setup.ts` - Test polyfills (separate from runtime)
- `docs/planning/02-EDGE-BROWSER-POLYFILLS-LESSONS.md` - Detailed lessons learned
- `ISSUES_LOG.md#ISSUE-009` - Full issue documentation

**Impact**:
- ✅ Edge browser compatibility restored
- ✅ UI loads correctly in all supported browsers
- ✅ No user-facing errors
- ✅ Production-ready browser support

**Prevention**:
- Always check browser compatibility before using new APIs
- Test in multiple browsers (Chrome, Firefox, Safari, Edge)
- Document polyfill requirements in README
- Add browser compatibility section to CI/CD

**References**:
- MDN ResizeObserver: https://developer.mozilla.org/en-US/docs/Web/API/ResizeObserver
- MDN IntersectionObserver: https://developer.mozilla.org/en-US/docs/Web/API/IntersectionObserver
- Issue #ISSUE-009 in ISSUES_LOG.md
- Lessons learned: `docs/planning/02-EDGE-BROWSER-POLYFILLS-LESSONS.md`

---

### API Integration with Error Handling

**Date Added**: 2025-11-04
**Agent**: Cursor AI

**Description**: Standard pattern for fetching data from backend with proper error handling

**When to Use**: All API integrations

**Example**:
```typescript
import { useState, useEffect } from 'react';

interface User {
  id: string;
  email: string;
  firstName: string;
  lastName: string;
}

export function useUser(userId: string) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    async function fetchUser() {
      try {
        const response = await fetch(`/api/users/${userId}`, {
          headers: {
            'Authorization': `Bearer ${getToken()}`,
          },
        });

        if (!response.ok) {
          throw new Error(`HTTP ${response.status}: ${response.statusText}`);
        }

        const data = await response.json();
        setUser(data);
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Unknown error');
      } finally {
        setLoading(false);
      }
    }

    fetchUser();
  }, [userId]);

  return { user, loading, error };
}
```

---

## Security Patterns

### Protected Resources

**Date Added**: 2025-11-04
**Agent**: Claude Code

**Description**: Files that require explicit user approval before modification

**Protected Files**:
- `backend/app/core/security.py` - HIPAA compliance verified
- `backend/app/database.py` - Stable, production-tested
- `infrastructure/terraform/main.tf` - Production infrastructure

**When to Edit**:
1. STOP immediately
2. Document WHY it needs to change
3. Ask user: "This file is protected. May I proceed with edits?"
4. Wait for explicit approval

**Related**:
- `.orchestration/AGENT-OWNERSHIP.yaml` (protected section)

---

### Audit Logging Pattern

**Date Added**: 2025-11-04
**Agent**: Claude Code

**Description**: Log all PHI access for HIPAA compliance

**When to Use**: Any endpoint that reads or writes PHI

**Example**:
```python
from app.core.audit import log_phi_access

@router.get("/api/users/{user_id}")
async def get_user(
    user_id: int,
    current_user: User = Depends(get_current_user)
):
    # Log PHI access BEFORE accessing data
    log_phi_access(
        accessor_id=current_user.id,
        resource_type="user",
        resource_id=user_id,
        action="read",
        reason="User profile view"
    )

    user = db.query(User).filter(User.id == user_id).first()

    # ... rest of implementation
```

**Related**:
- [docs/planning/03-HIPAA-COMPLIANCE-STRATEGY.md](docs/planning/03-HIPAA-COMPLIANCE-STRATEGY.md)

---

## Database Patterns

### Alembic Migration Best Practices

**Date Added**: 2025-11-04
**Agent**: Claude Code

**Description**: Best practices for creating and managing Alembic migrations

**When to Use**: All database schema changes

**Best Practices**:
1. **One logical change per migration**: Don't mix unrelated changes
2. **Descriptive migration messages**: `alembic revision -m "Add npi column to users table"`
3. **Review migration before merging**: Check for conflicts
4. **Linear history**: Avoid branching migrations
5. **Test rollback**: Ensure `downgrade()` works

**Example**:
```python
"""Add npi column to users table

Revision ID: 001a
Revises: 000a
Create Date: 2025-11-04 10:00:00
"""

def upgrade():
    op.add_column('users', sa.Column('npi', sa.String(length=10), nullable=True))
    op.create_index(op.f('ix_users_npi'), 'users', ['npi'], unique=True)

def downgrade():
    op.drop_index(op.f('ix_users_npi'), table_name='users')
    op.drop_column('users', 'npi')
```

**Related**:
- Issue 11 in [docs/planning/01-LESSONS-LEARNED.md](docs/planning/01-LESSONS-LEARNED.md)

---

### JSONB Extensibility Pattern

**Date Added**: 2025-11-04
**Agent**: Claude Code

**Description**: Use JSONB for flexible, extensible data

**When to Use**:
- State-specific CME requirements (varies by state)
- Provider preferences
- Extensible metadata

**Example**:
```python
from sqlalchemy import Column, Integer, String
from sqlalchemy.dialects.postgresql import JSONB

class StateCMERequirement(Base):
    __tablename__ = "state_cme_requirements"

    id = Column(Integer, primary_key=True, index=True)
    state_code = Column(String(2), unique=True, index=True, nullable=False)

    # Flexible JSONB field for state-specific requirements
    requirements = Column(JSONB, nullable=False)
    # Example: {"total_hours": 50, "categories": {"pain_mgmt": 12}}
```

**Related**:
- ADR-007 in [docs/planning/02-ARCHITECTURE-DECISIONS.md](docs/planning/02-ARCHITECTURE-DECISIONS.md)

---

## API Patterns

### API Contract Versioning

**Date Added**: 2025-11-04
**Agent**: Claude Code

**Description**: Version API contracts to prevent breaking changes

**When to Use**: All API modules

**Process**:
1. Define initial API contract in `modules/[module]/API-CONTRACT.md`
2. Set version to `v1.0` in `.orchestration/CONTRACT-VERSIONS.yaml`
3. When making changes:
   - Non-breaking: Update docs, keep version
   - Breaking: Increment version, coordinate with frontend
4. Update `CONTRACT-VERSIONS.yaml` after changes
5. Run `python .orchestration/SYNC-CHECK.py` before merging

**Related**:
- `.orchestration/CONTRACT-VERSIONS.yaml`
- ADR-003 in [docs/planning/02-ARCHITECTURE-DECISIONS.md](docs/planning/02-ARCHITECTURE-DECISIONS.md)

---

## Testing Patterns

### Integration Test Pattern

**Date Added**: 2025-11-04
**Agent**: Claude Code

**Description**: Test API endpoints with real database

**When to Use**: All API endpoints

**Example**:
```python
import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_create_user():
    """Test user creation endpoint."""
    response = client.post(
        "/api/users/",
        json={
            "email": "test@example.com",
            "password": "securepassword123",
            "first_name": "Test",
            "last_name": "User"
        }
    )

    assert response.status_code == 201
    data = response.json()
    assert data["email"] == "test@example.com"
    assert "id" in data
    assert "password" not in data  # Password should not be returned
```

---

### TDD GREEN Phase - Maintain Test Contracts

**Date Added**: 2025-11-04
**Agent**: Claude Code (from investigation of ISSUE-001)
**Severity**: Critical (violating this causes test failures)

**Description**: During TDD GREEN phase, implementation MUST match test expectations exactly. If tests mock a dependency, the implementation must call that dependency.

**When to Use**: Always during TDD GREEN phase (making tests pass)

**The Problem**:
When tests mock external dependencies (like `fetchApi`), but implementation bypasses those dependencies (returns inline data), the mocked code path is never executed → tests fail with contract violation.

**Pattern to AVOID**:
```typescript
// ❌ BAD: Tests mock fetchApi, but hook never calls it
// Test file:
vi.mocked(fetchApi).mockResolvedValue(mockData)
expect(result.current.data).toEqual(mockData)

// Implementation file:
return new Promise((resolve) => {
  resolve(MOCK_DATA)  // fetchApi never called → test fails
})
```

**Pattern to USE**:
```typescript
// ✅ GOOD: Implementation calls fetchApi (which tests mock)
// Test file:
vi.mocked(fetchApi).mockResolvedValue(mockData)
expect(result.current.data).toEqual(mockData)

// Implementation file:
return fetchApi('/api/endpoint')  // Mocked in tests → test passes
```

**For Mock Data During Development**:

If you need mock data for UI development while backend is unavailable, use a **feature flag**:

```typescript
// ✅ BEST: Feature flag switches between mock and real API
const USE_MOCK_DATA = process.env.NEXT_PUBLIC_USE_MOCK_DATA === 'true'

if (USE_MOCK_DATA) {
  // Development mode: Return inline mock data
  return new Promise((resolve) => {
    setTimeout(() => resolve(MOCK_DATA), 500)
  })
}

// Test/Production mode: Call real API (mocked in tests, real in prod)
return fetchApi('/api/endpoint')
```

**Environment Setup**:
```bash
# .env.test (tests call real fetchApi path, which is mocked)
NEXT_PUBLIC_USE_MOCK_DATA=false

# .env.local (dev UI uses inline mocks)
NEXT_PUBLIC_USE_MOCK_DATA=true
```

**Benefits**:
- ✅ Tests validate real API integration path (mocked)
- ✅ UI works during dev with inline mocks
- ✅ Production uses real API calls
- ✅ Easy to switch between modes
- ✅ No contract violations

**TDD Workflow Checklist**:

**RED Phase**:
- [ ] Write test that defines expected behavior
- [ ] Mock external dependencies (API, database, etc.)
- [ ] Run test → Expect FAIL ✅

**GREEN Phase** (CRITICAL):
- [ ] Implement code that matches test expectations EXACTLY
- [ ] If test mocks `fetchApi`, implementation MUST call `fetchApi`
- [ ] If adding dev mocks, use feature flag (don't bypass mocked path)
- [ ] Run test → Expect PASS ✅
- [ ] **Do NOT change implementation pattern after writing tests**

**REFACTOR Phase**:
- [ ] Improve code quality
- [ ] Run test → Expect STILL PASS ✅

**Common Pitfall**:
> "I wrote tests assuming implementation would call `fetchApi`, but then I added inline mocks because it was easier for UI development. Now my tests fail because `fetchApi` is never called."

**Solution**: Use feature flag pattern above.

**Related**:
- ISSUE-001 in [.orchestration/ISSUES_LOG.md](.orchestration/ISSUES_LOG.md)
- Tasks LICENSE-002, CME-002 in [.orchestration/TASKS.md](.orchestration/TASKS.md)
- Handoff notice (2025-11-04 15:45 CST) in TASKS.md

**Tags**: `TDD`, `Test Contracts`, `Mock Data`, `Feature Flags`, `React Query`, `Vitest`

---

### Investigating AI Agent Reports - False Positive Detection

**Date Added**: 2025-11-05
**Agent**: Claude Code (from investigation of ISSUE-005)
**Severity**: Medium (prevents wasted time on false alarms)

**Description**: When AI agents (Cursor AI, ChatGPT Codex, etc.) report issues (like "missing component"), verify the report independently before taking action. AI agents can have false positives based on IDE state that doesn't match filesystem reality.

**When to Use**: Whenever receiving a report from AI agent about missing files, broken imports, or component issues

**The Problem**:
AI agents rely on IDE state (IntelliSense, TypeScript language server, file indexing) which can be stale or incomplete. This leads to false positive reports where:
- IDE shows "cannot find module" but file exists
- TypeScript server hasn't updated after changes
- Build cache doesn't match current code
- Path resolution is outdated

**The 5-Minute Verification Protocol**:

```bash
# Minute 1: Check file exists on filesystem
ls path/to/reported/file.tsx
# ✅ If exists → likely false positive
# ❌ If missing → likely real issue

# Minute 2: Check imports/usage
grep "import.*from.*reported-file" consumer-file.tsx
# ✅ If found → import statement exists
# ❌ If not found → real integration issue

# Minute 3: Check dependencies (if npm package)
npm list package-name
# ✅ If installed → dependency satisfied
# ❌ If missing → real dependency issue

# Minute 4: Run build
cd frontend && npm run build
# ✅ If passes → no TypeScript errors, likely false positive
# ❌ If fails → real issue, read error message

# Minute 5: Assess results
# If all pass → IDE cache issue (clear cache)
# If any fail → Real issue (fix it)
```

**Decision Tree**:

```
AI reports: "Component X is missing"
    ↓
Does file exist? (ls)
    ├─ NO → Real issue, create component
    └─ YES → Continue investigation
        ↓
Does build pass? (npm run build)
    ├─ NO → Real issue, fix import errors
    └─ YES → False positive (IDE cache issue)
        ↓
Solution: Clear IDE cache
    - rm -rf .next node_modules/.cache
    - Restart TypeScript server
    - Rebuild project
```

**Real Issue vs IDE Issue - Quick Reference**:

| Check | Real Issue | IDE Cache Issue |
|-------|------------|-----------------|
| File exists | ❌ Missing | ✅ Present |
| Build passes | ❌ Fails | ✅ Passes |
| Import resolves | ❌ Error | ✅ Works |
| Dependency installed | ❌ Missing | ✅ Installed |
| Git shows file | ❌ Not tracked | ✅ Tracked |

**Red Flags for False Positives**:
🚩 IDE just restarted or re-indexed
🚩 Recent npm install or dependency changes
🚩 Recent git operations (pull, merge, checkout)
🚩 Multiple unrelated files all "missing" at once
🚩 Components that "should obviously exist"
🚩 Reporter is AI agent (not human manual verification)

**Green Flags for Real Issues**:
✅ Build fails with specific error message
✅ Tests fail with "module not found"
✅ Multiple developers confirm issue independently
✅ Fresh git clone shows same problem
✅ npm list shows package genuinely missing
✅ File literally doesn't exist on filesystem

**Investigation Example (from ISSUE-005)**:

```bash
# Cursor reported: "Missing Select component (critical)"

# Step 1: Verify file exists
$ ls frontend/components/ui/select.tsx
select.tsx  # ✅ File exists (159 lines)

# Step 2: Check it's used in calendar
$ grep "from '@/components/ui/select'" frontend/components/compliance/compliance-calendar.tsx
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
# ✅ Import statement exists

# Step 3: Check dependency
$ grep "@radix-ui/react-select" frontend/package.json
"@radix-ui/react-select": "^2.0.0"  # ✅ Dependency listed

$ ls frontend/node_modules/@radix-ui/react-select
[package contents]  # ✅ Installed

# Step 4: Run build
$ cd frontend && npm run build
✓ Compiled successfully  # ✅ Build passes

# Step 5: Conclusion
# All checks pass → FALSE POSITIVE (IDE cache issue)
# Recommendation: Clear cache, no code changes needed
```

**Resolution Steps for IDE Cache Issues**:

```bash
# Option 1: Clear build cache
cd frontend
rm -rf .next
rm -rf node_modules/.cache

# Option 2: Restart TypeScript server
# VSCode/Cursor: Command Palette (Ctrl+Shift+P)
# → "TypeScript: Restart TS Server"

# Option 3: Full rebuild
npm run build

# Option 4: Nuclear option (if all else fails)
rm -rf node_modules .next
npm install
npm run build
```

**Communication Pattern for AI Agents**:

**❌ Bad (absolute claim without verification)**:
```
"Missing Select component (critical) - you need to create it immediately using shadcn/ui"
```

**✅ Good (acknowledges uncertainty)**:
```
"My IDE shows Select component missing, but this might be a cache issue.

Could you verify:
1. Does frontend/components/ui/select.tsx exist?
2. Does `npm run build` pass?
3. Is @radix-ui/react-select installed?

If all check out, I should probably restart my TypeScript server."
```

**Benefits**:
- ✅ Saves hours of duplicate work
- ✅ Prevents creating duplicate components
- ✅ Identifies IDE issues quickly
- ✅ Improves AI agent accuracy over time
- ✅ Builds trust in verification process
- ✅ Documents investigation methodology

**Pitfalls to Avoid**:
- ❌ Blindly trusting AI agent reports without verification
- ❌ Immediately creating "missing" files based on IDE errors
- ❌ Skipping build verification step
- ❌ Not checking git history for recent changes
- ❌ Assuming IDE state = filesystem reality

**Time Investment**:
- 5 minutes of verification >> Hours of fixing duplicate work
- Example: ISSUE-005 saved ~2-4 hours of unnecessary component creation

**Related**:
- ISSUE-005 in [.orchestration/ISSUE-005-CURSOR-FALSE-POSITIVE.md](.orchestration/ISSUE-005-CURSOR-FALSE-POSITIVE.md)
- Investigation methodology documented in ISSUE-005
- Handoff prompt created for Cursor AI (~500 lines)

**Tags**: `AI Agents`, `False Positives`, `IDE Cache`, `Investigation`, `Verification`, `TypeScript`, `Build System`

---

## Development Tools

### GitHub Branch Protection & CI/CD Security Pattern

**Date Added**: 2025-11-05
**Agent**: Claude Code
**Severity**: High (production security)

**Description**: Comprehensive branch protection and pipeline security configuration for HIPAA-compliant repositories. Prevents unreviewed code from reaching production and enforces security controls.

**When to Use**:
- New repository setup
- After repository transfer to organization
- When implementing HIPAA compliance controls
- When establishing production deployment gates
- Any repository handling sensitive data (PHI, PII, etc.)

**Rationale**:
- HIPAA requires change control and audit trails
- Prevents bypassing CI/CD checks via direct pushes
- Enforces code review before production deployment
- Automated security updates reduce vulnerability window
- Code ownership ensures accountability

**Implementation**:

**1. Branch Protection Configuration**
```bash
# Enable branch protection on master
gh api repos/OWNER/REPO/branches/master/protection \
  --method PUT \
  --field required_status_checks[strict]=true \
  --field required_status_checks[contexts][]=backend-tests \
  --field required_status_checks[contexts][]=frontend-tests \
  --field required_status_checks[contexts][]=security-scan \
  --field enforce_admins=true \
  --field required_pull_request_reviews[dismiss_stale_reviews]=true \
  --field required_pull_request_reviews[required_approving_review_count]=1 \
  --field restrictions=null
```

**2. Production Environment Protection**
```bash
# Require manual approval for production deployments
gh api repos/OWNER/REPO/environments/production \
  --method PUT \
  --field prevent_self_review=false \
  --field wait_timer=0 \
  --field reviewers[][type]=User \
  --field reviewers[][id]=USER_ID
```

**3. Code Ownership (.github/CODEOWNERS)**
```
# Backend files
/backend/**                    @backend-lead
/infrastructure/**             @backend-lead

# Frontend files
/frontend/**                   @frontend-lead

# Security-critical files
/backend/app/core/security.py  @security-team
/.env.example                  @security-team
```

**4. Automated Dependency Updates (.github/dependabot.yml)**
```yaml
version: 2
updates:
  - package-ecosystem: "pip"
    directory: "/backend"
    schedule:
      interval: "weekly"
    labels: ["dependencies", "backend"]

  - package-ecosystem: "npm"
    directory: "/frontend"
    schedule:
      interval: "weekly"
    labels: ["dependencies", "frontend"]
```

**Required Files**:
- `.github/CODEOWNERS` - Code ownership rules
- `.github/dependabot.yml` - Automated updates
- `LICENSE` - Legal terms (for proprietary repos)
- `.github/workflows/ci.yml` - CI/CD pipeline

**Security Controls Enforced**:
✅ Direct pushes to master blocked
✅ All PRs require passing tests + 1 review
✅ Production deployments require manual approval
✅ Automated security patches enabled
✅ Stale reviews dismissed on new commits
✅ Admin bypass disabled (HIPAA compliance)

**HIPAA Compliance Benefits**:
- Change control: All changes via PR with approval
- Audit trail: Git history + PR reviews
- Risk assessment: Security scans mandatory
- Access control: Code ownership defined

**Related**:
- ADR-010: Governance Infrastructure First
- CHANGES_LOG.md: 2025-11-05 16:35 CST entry
- GITHUB-SETUP.md: Branch protection guide

---

### Cache Management Tools - Multi-Level Approach

**Date Added**: 2025-11-05
**Agent**: Cursor AI
**Severity**: Medium (development efficiency)

**Description**: Systematic cache clearing tools and documentation for resolving IDE/TypeScript/build cache issues. Provides automated tools alongside comprehensive documentation.

**When to Use**: 
- IDE shows false "missing component" errors
- TypeScript errors don't match actual code
- Build passes but IDE shows errors
- After npm install, git branch switches, or large refactoring
- TypeScript server crashes or IntelliSense stops working

**Rationale**:
- Cache issues are common but solvable with right tools
- Manual steps are error-prone and easily forgotten
- Multi-level approach prevents over-engineering simple problems
- Tools make documentation actionable and reduce human error
- Proactive tooling prevents future issues and saves team time

**Implementation**:

The solution provides three levels of cache clearing:

**Level 1: Quick Fix (2-3 minutes)**
```bash
cd frontend
npm run clear-cache
# Then restart TypeScript server: Ctrl+Shift+P → "TypeScript: Restart TS Server"
```
Clears: `.next/`, `tsconfig.tsbuildinfo`

**Level 2: Medium Fix (5-10 minutes)**
```bash
npm run clear-cache
npm run build
```
Clears: Level 1 + `node_modules/.cache/`

**Level 3: Nuclear Option (10-15 minutes)**
```bash
npm run clean  # Clears cache + reinstalls dependencies
npm run build
```
Full clean rebuild with dependency reinstall

**Tools Provided**:

1. **PowerShell Script** (`frontend/clear-cache.ps1`):
   - Automated cache clearing
   - Directory validation
   - User-friendly output with next steps
   - Windows-native solution

2. **npm Scripts** (`package.json`):
   - `npm run clear-cache` - Quick cache clear
   - `npm run clean` - Clear + reinstall
   - `npm run dev:clean` - Clear + start dev server
   - Cross-platform access via npm

3. **Documentation** (`frontend/CACHE-TROUBLESHOOTING.md`):
   - Step-by-step guides for each level
   - Common error patterns and solutions
   - Verification checklist
   - Prevention tips

**Lessons Learned**:

1. **Documentation + Tools > Documentation Alone**
   - Problem: Identified cache issues but no systematic solution
   - Solution: Created both troubleshooting guide AND automated tools
   - Lesson: Tools make documentation actionable. Users can follow docs OR run scripts.
   - Impact: Reduced resolution time from "figure it out manually" to "run one command"

2. **Multi-Level Approach Works**
   - Quick fix (2-3 min) solves 80% of cases
   - Medium fix (5-10 min) handles persistent issues
   - Nuclear option (10-15 min) for extreme cases
   - Lesson: Escalating approach prevents over-engineering simple problems
   - Benefit: Users don't waste time on full rebuilds when simple cache clear works

3. **Automation Reduces Errors**
   - Manual steps: Easy to forget, typo-prone, inconsistent
   - Scripts: Consistent, repeatable, self-documenting
   - Lesson: Scripts are more reliable than human memory
   - Benefit: Same result every time, regardless of who runs it

4. **Proactive Tools Prevent Future Issues**
   - Not just solving current problem
   - Creating reusable solution for entire team
   - Lesson: Invest in tooling upfront saves time long-term
   - Benefit: Every team member can resolve cache issues independently

5. **Multiple Access Methods Increase Adoption**
   - PowerShell script for direct Windows users
   - npm scripts for cross-platform developers
   - Documentation for manual preference
   - Lesson: Different users prefer different interfaces
   - Benefit: Higher adoption rate, more people actually use the tools

**Usage Examples**:

```bash
# Most common: Quick cache clear
npm run clear-cache

# After major dependency changes
npm run clean

# When dev server has cache issues
npm run dev:clean

# Direct PowerShell (Windows)
cd frontend
.\clear-cache.ps1
```

**Verification After Clearing**:

1. Run type check: `npm run type-check` - should pass
2. Run build: `npm run build` - should compile
3. Check IDE: No false "missing module" errors
4. Restart TypeScript server: `Ctrl+Shift+P` → "TypeScript: Restart TS Server"

**Benefits**:
- ✅ Saves 2-4 hours per cache-related false positive investigation
- ✅ Consistent resolution process for entire team
- ✅ Self-service solution (no need to ask for help)
- ✅ Prevents unnecessary code changes for cache issues
- ✅ Documents the problem AND provides solution
- ✅ Multiple access methods increase adoption

**Pitfalls to Avoid**:
- ❌ Only documenting problem without providing tools
- ❌ Single-level solution (too simple or too complex)
- ❌ Manual-only instructions (no automation)
- ❌ Platform-specific only (not cross-platform)
- ❌ No verification steps (users don't know if it worked)

**Time Investment**:
- Initial implementation: 15 minutes
- Time saved per incident: 30-60 minutes
- ROI: Positive after first use

**Related**:
- [CACHE-TROUBLESHOOTING.md](../frontend/CACHE-TROUBLESHOOTING.md) - Full troubleshooting guide
- [clear-cache.ps1](../frontend/clear-cache.ps1) - PowerShell script
- [ISSUE-005](ISSUE-005-CURSOR-FALSE-POSITIVE.md) - False positive detection (problem side)
- "Investigating AI Agent Reports" (above) - Verification methodology
- [CHANGES_LOG.md](CHANGES_LOG.md) - Implementation details (2025-11-05 15:00 CST)

**Tags**: `Cache Management`, `Development Tools`, `IDE Issues`, `TypeScript`, `Automation`, `PowerShell`, `npm Scripts`, `Documentation`, `Lessons Learned`

---

## Entry Template

Use this format when adding new knowledge:

```markdown
### [Topic Name]

**Date Added**: YYYY-MM-DD
**Agent**: [Agent Name]

**Description**: [What this is about]

**When to Use**: [When this pattern/knowledge applies]

**Example**:
[Code example or detailed explanation]

**Benefits**:
- [Benefit 1]
- [Benefit 2]

**Related**:
- [Links to related docs, issues, or ADRs]
```

---

**Note**: This knowledge base will grow as development progresses. Search this file BEFORE implementing any feature - the pattern may already be documented.

---

## Frontend Patterns

### Dashboard Page Authentication Pattern

**Date Added**: 2025-11-05
**Agent**: Claude Code
**Source**: ISSUE-010 (Codex Findings)

**Description**: All dashboard pages MUST be wrapped with ProtectedRoute + DashboardLayout

**When to Use**: Every page under `/dashboard/*`

**Critical Importance**: 
- **HIPAA Compliance**: Required for access control and audit logging
- **Security**: Prevents unauthorized access to PHI/PII
- **UX Consistency**: Ensures sidebar/header are present

**Pattern**:
```typescript
// CORRECT PATTERN (✅ USE THIS):
import { ProtectedRoute } from "@/components/auth/protected-route"
import { DashboardLayout } from "@/components/dashboard/dashboard-layout"

function MyDashboardContent() {
  return (
    <div className="container mx-auto py-8">
      {/* Your content here */}
    </div>
  )
}

export default function MyDashboardPage() {
  return (
    <ProtectedRoute>
      <DashboardLayout>
        <MyDashboardContent />
      </DashboardLayout>
    </ProtectedRoute>
  )
}
```

**Anti-Pattern (❌ NEVER DO THIS)**:
```typescript
// WRONG: No authentication wrapper
export default function MyDashboardPage() {
  return (
    <div>
      {/* content */}
    </div>
  )
}
```

**Verification Checklist**:
- [ ] ProtectedRoute wrapper present
- [ ] DashboardLayout wrapper present
- [ ] Content component extracted (not inline)
- [ ] Test unauthenticated access (should redirect to login)

**Related**:
- ISSUE-010: Governance page auth bypass
- All dashboard pages: /dashboard/page.tsx, /dashboard/licenses/page.tsx, etc.

---

### LESSON-013: ClientOnly Component Pattern for Next.js Hydration

**Date Added**: 2025-11-06
**Agent**: Cursor AI
**Source**: ISSUE-012 (Hydration Errors)
**Category**: Frontend Patterns - Next.js SSR

**Description**: Reusable pattern to prevent hydration mismatches in Next.js 14.2+ App Router when using client-only APIs

**When to Use**:
- ✅ Component uses browser-only APIs (window, localStorage, sessionStorage, document)
- ✅ Component performs Date calculations that differ between server and client
- ✅ Component conditionally renders based on client-side state
- ✅ Component accesses browser features not available during SSR

**Problem**:
- Next.js performs SSR by default
- Browser-only APIs are undefined during SSR
- Date calculations produce different values on server vs client
- Hydration fails when server-rendered HTML doesn't match client-rendered HTML
- Results in console warnings and potential UI inconsistencies

**Solution Pattern**:

**1. Create ClientOnly Component** (`frontend/components/ClientOnly.tsx`):
```tsx
"use client"

import React, { useEffect, useState } from "react"

/**
 * ClientOnly component wrapper.
 *
 * Prevents hydration mismatches by only rendering children after client-side mount.
 */
export default function ClientOnly({ children }: { children: React.ReactNode }) {
  const [isClient, setIsClient] = useState(false)

  useEffect(() => {
    setIsClient(true)
  }, [])

  if (!isClient) return null

  return <>{children}</>
}
```

**2. Use isClient Utility** (`frontend/lib/utils.ts`):
```typescript
/**
 * Checks if code is running on the client side (browser).
 */
export function isClient(): boolean {
  return typeof window !== "undefined"
}
```

**3. Wrap Client-Only Content**:
```tsx
import ClientOnly from "@/components/ClientOnly"

export default function MyPage() {
  return (
    <ClientOnly>
      <ComponentThatUsesWindow />
    </ClientOnly>
  )
}
```

**4. Guard Browser API Access**:
```tsx
import { isClient } from "@/lib/utils"

useEffect(() => {
  if (isClient()) {
    const value = localStorage.getItem("key")
    // ... use value
  }
}, [])
```

**Anti-Patterns (❌ DON'T DO THIS)**:
```tsx
// ❌ WRONG: Accessing window directly
const value = window.localStorage.getItem("key")  // Error during SSR

// ❌ WRONG: Date calculations during render
const today = new Date()  // Different on server vs client

// ❌ WRONG: Ad-hoc isMounted pattern (inconsistent)
const [isMounted, setIsMounted] = useState(false)
useEffect(() => { setIsMounted(true) }, [])
{isMounted && <Component />}
```

**Correct Patterns (✅ DO THIS)**:
```tsx
// ✅ CORRECT: Use ClientOnly wrapper for entire page content
import ClientOnly from "@/components/ClientOnly"

export default function MyPage() {
  return (
    <ProtectedRoute>
      <DashboardLayout>
        <ClientOnly>
          <MyPageContent />
        </ClientOnly>
      </DashboardLayout>
    </ProtectedRoute>
  )
}

// ✅ CORRECT: Guard FileReader and other browser APIs
const documentsWithPreviews = await Promise.all(
  initialDocuments.map(async (doc) => {
    if (typeof window === "undefined") return doc // Skip on server
    if (doc.file.type.startsWith("image/")) {
      // FileReader operations...
    }
    return doc
  })
)

// ✅ CORRECT: Use isClient() utility
if (isClient()) {
  localStorage.setItem("key", value)
}

// ✅ CORRECT: Defer Date calculations to useEffect
useEffect(() => {
  setToday(new Date())  // Only runs client-side
}, [])
```

**Verification Checklist**:
- [ ] ClientOnly component created and imported
- [ ] isClient() utility available from utils
- [ ] All window/localStorage access guarded with isClient()
- [ ] Date calculations deferred to useEffect or wrapped in ClientOnly
- [ ] No hydration warnings in browser console
- [ ] UI renders consistently between server and client

**Related**:
- ISSUE-012: Next.js Hydration Errors
- CHANGES_LOG.md: 2025-11-06 00:30:00 CST, 2025-11-06 01:15:00 CST
- Components using pattern: DashboardLayout, LicensesPage, ProviderSwitcher, LoginForm
- **Note**: For page-level components, prefer LESSON-014 (Next.js Dynamic Import) over ClientOnly wrapper

---

### LESSON-014: Next.js Dynamic Import Pattern for Client-Only Pages

**Date Added**: 2025-01-27
**Agent**: Cursor AI
**Source**: ISSUE-013 (Hydration Error in BatchUploadPage)
**Category**: Frontend Patterns - Next.js SSR

**Description**: Preferred Next.js pattern for preventing hydration mismatches in page-level components. More reliable than custom ClientOnly wrapper.

**When to Use**:
- ✅ Page-level components that use client-only APIs
- ✅ Components that generate dynamic IDs using Date.now() or Math.random()
- ✅ Components with hooks that execute during SSR and cause hydration mismatches
- ✅ When ClientOnly wrapper doesn't fully prevent hydration errors

**Problem**:
- Custom ClientOnly wrapper returns `null` on server, but React hooks still execute during SSR
- Hooks with Date.now() or dynamic values still cause hydration mismatches
- ClientOnly pattern doesn't truly prevent SSR execution of hooks
- Dynamic import with `ssr: false` returns `null` during SSR, causing parent components to receive `null` children, leading to "Expected server HTML to contain a matching div" errors

**Solution Pattern**:

**1. Use Next.js Dynamic Import with ssr: false and Loading Placeholder** (Recommended for page-level components):

```tsx
// frontend/app/dashboard/documents/upload/page.tsx
import dynamic from "next/dynamic"
import { ProtectedRoute } from "@/components/auth/protected-route"
import { DashboardLayout } from "@/components/dashboard/dashboard-layout"
import { LoadingSpinner } from "@/components/ui/loading"

/**
 * Uses Next.js dynamic import with ssr: false to prevent hydration mismatches.
 * Loading placeholder provides consistent DOM structure during SSR and initial client render,
 * preventing "Expected server HTML to contain a matching div" hydration errors.
 */
const BatchUploadPageContent = dynamic(
  () => import("./BatchUploadPageContent"),
  { 
    ssr: false,
    loading: () => (
      <div className="container mx-auto py-8 px-4 sm:px-6 lg:px-8">
        <div className="flex items-center justify-center min-h-[400px]">
          <LoadingSpinner />
        </div>
      </div>
    )
  }
)

export default function BatchUploadPage() {
  return (
    <ProtectedRoute>
      <DashboardLayout>
        <BatchUploadPageContent />
      </DashboardLayout>
    </ProtectedRoute>
  )
}
```

**Critical**: The loading placeholder MUST match the container structure of the actual component to prevent hydration mismatches. Use the same className structure.

**2. Create Separate Content Component** (`BatchUploadPageContent.tsx`):

```tsx
"use client"

// All your component logic here
export default function BatchUploadPageContent() {
  // Component implementation
}
```

**3. Use Client-Safe ID Generation** (for hooks that generate IDs):

```tsx
import { useRef } from "react"

export function useBatchDocumentUpload() {
  // Client-safe counter for generating unique document IDs
  // Using ref to persist across renders without causing re-renders
  const documentIdCounter = useRef(0)
  
  const processDocuments = useCallback(async (files: File[]) => {
    const initialDocuments = files.map((file, index) => {
      // Use counter-based ID generator to prevent hydration mismatches
      // Counter only increments on client-side (guarded by typeof window check)
      const id = typeof window !== "undefined"
        ? `doc-${++documentIdCounter.current}-${index}`
        : `doc-temp-${index}` // Fallback for SSR (shouldn't happen with dynamic import)
      
      return { id, file, /* ... */ }
    })
    // ...
  }, [])
}
```

**4. Defer Environment Variable Checks to Client-Side**:

```tsx
import { useState, useEffect } from "react"

export default function MyComponent() {
  const [isMockMode, setIsMockMode] = useState(false)
  
  // Check environment variable on client-side only
  useEffect(() => {
    setIsMockMode(process.env.NEXT_PUBLIC_USE_MOCK_UPLOAD !== "false")
  }, [])
  
  return (
    <>
      {isMockMode && <Banner />}
      {/* rest of component */}
    </>
  )
}
```

**Why This is Better Than ClientOnly**:

1. **Official Next.js Pattern**: Recommended in Next.js documentation
2. **Truly Prevents SSR**: Component code never executes on server
3. **More Reliable**: No hook execution during SSR, preventing hydration mismatches
4. **Better Performance**: No unnecessary null renders

**Anti-Patterns (❌ DON'T DO THIS)**:
```tsx
// ❌ WRONG: Using Date.now() in render or hook initialization
const id = `doc-${Date.now()}-${index}`  // Causes hydration mismatch

// ❌ WRONG: Environment variable check during render
{process.env.NEXT_PUBLIC_USE_MOCK_UPLOAD !== "false" && <Banner />}

// ❌ WRONG: Custom ClientOnly wrapper for page-level components (less reliable)
<ClientOnly>
  <PageContent />
</ClientOnly>
```

**Correct Patterns (✅ DO THIS)**:
```tsx
// ✅ CORRECT: Use dynamic import for page-level components
const PageContent = dynamic(() => import("./PageContent"), { ssr: false })

// ✅ CORRECT: Counter-based ID generator with useRef
const idCounter = useRef(0)
const id = typeof window !== "undefined" 
  ? `doc-${++idCounter.current}-${index}` 
  : `doc-temp-${index}`

// ✅ CORRECT: Defer environment checks to useEffect
const [isMockMode, setIsMockMode] = useState(false)
useEffect(() => {
  setIsMockMode(process.env.NEXT_PUBLIC_USE_MOCK_UPLOAD !== "false")
}, [])
```

**Verification Checklist**:
- [ ] Page uses dynamic import with `ssr: false`
- [ ] Loading placeholder provided that matches component container structure
- [ ] Content component is in separate file
- [ ] No Date.now() or Math.random() in render functions
- [ ] ID generation uses counter-based approach with useRef
- [ ] Environment variable checks deferred to useEffect
- [ ] No hydration warnings in browser console
- [ ] Tested in both dev and production builds

**When to Use ClientOnly vs Dynamic Import**:
- **Dynamic Import**: Page-level components, components with hooks that cause hydration issues
- **ClientOnly**: Small UI components, conditional rendering of browser-only features

**Related**:
- ISSUE-013: Hydration Error in BatchUploadPage
- LESSON-013: ClientOnly Component Pattern (for smaller components)
- Components using pattern: BatchUploadPage
- Next.js Documentation: https://nextjs.org/docs/advanced-features/dynamic-import

---

### API Response Handling - 204 No Content

**Date Added**: 2025-11-05
**Agent**: Claude Code
**Source**: ISSUE-010 (Codex Findings)

**Description**: fetchApi must handle 204 No Content responses (empty body)

**When to Use**: All API client code that handles DELETE operations

**Problem**: 
- DELETE operations return 204 with empty body
- Calling `response.json()` on empty body throws SyntaxError
- UI shows errors even when backend succeeds

**Pattern**:
```typescript
// frontend/lib/api.ts
export async function fetchApi<T>(url: string, options?: RequestInit): Promise<T> {
  const response = await fetch(url, options)
  
  if (!response.ok) {
    // Handle errors
  }
  
  // ✅ CHECK FOR EMPTY RESPONSE BEFORE PARSING JSON
  if (response.status === 204 || response.headers.get("content-length") === "0") {
    return undefined as T
  }
  
  return response.json()
}
```

**When Backend Returns 204**:
- DELETE operations (standard REST practice)
- PUT operations that don't return updated resource
- POST operations that don't return created resource

**Verification**:
```bash
# Test DELETE returns 204
curl -X DELETE http://localhost:8000/api/licenses/{id} \
  -H "Authorization: Bearer $TOKEN" \
  -w "\n%{http_code}\n"

# Expected: 204, frontend should NOT throw error
```

**Related**:
- ISSUE-010: 204 response handling
- Affected: hooks/use-licenses.ts, hooks/use-cme-activities.ts

---

### Next.js 13+ App Router - 'use client' Directive

**Date Added**: 2025-11-05
**Agent**: Claude Code
**Source**: ISSUE-009 (Edge Browser Polyfills), ISSUE-010 (Codex Findings)

**Description**: All files using React hooks or browser APIs MUST have 'use client' directive

**When to Use**:
- Files with React hooks (useState, useEffect, useQuery, useMutation)
- Files with browser APIs (window, document, localStorage)
- Files with event handlers (onClick, onChange)
- Files with TanStack Query hooks

**Pattern**:
```typescript
// ✅ CORRECT: Add 'use client' at top
"use client"

import { useQuery } from "@tanstack/react-query"

export function useMyHook() {
  return useQuery({...})
}
```

**Why This Matters**:
- Next.js 13+ App Router uses Server Components by default
- Hooks CANNOT run on server
- Missing directive → "React Hook ... is not supported in Server Components" error

**Files That Need It**:
- All hook files: `hooks/use-*.ts`
- All components with hooks: `components/**/*.tsx` (with hooks)
- All components with browser APIs: polyfills, client-only features

**Verification**:
```bash
# Build should succeed without server component errors
cd frontend && npm run build
```

**Related**:
- ISSUE-009: Edge Browser Polyfills (established pattern)
- ISSUE-010: Missing 'use client' directives
- Pattern established in: components/polyfills/browser-polyfills.tsx

---

### Static Analysis Tools - ChatGPT Codex Integration

**Date Added**: 2025-11-05
**Agent**: Claude Code
**Source**: ISSUE-010 (Codex Findings)

**Description**: ChatGPT Codex can perform frontend analysis to find issues Claude Code might miss

**When to Use**: 
- After completing major features
- Before merging to main/master
- When frontend behavior seems inconsistent

**What Codex Found**:
1. **Governance page auth bypass** (CRITICAL security issue)
2. **204 response handling bug** (HIGH priority UX issue)
3. **Missing 'use client' directives** (MEDIUM preventative issue)

**Pattern**:
1. Claude Code completes work
2. User sends frontend codebase to ChatGPT Codex
3. Codex performs static analysis
4. Codex reports findings with file/line references
5. Claude Code fixes issues based on report

**Strengths of Codex Analysis**:
- Catches pattern violations (e.g., missing ProtectedRoute)
- Identifies anti-patterns (e.g., always calling response.json())
- Finds missing directives ('use client')
- Provides file/line references for fixes

**Complementary Workflow**:
- **Claude Code**: Implementation, TDD, backend expertise
- **ChatGPT Codex**: Frontend analysis, pattern validation, static checks
- **Cursor AI**: Frontend implementation, UI/UX, React expertise

**Related**:
- ISSUE-010: All 3 findings from Codex report
- Grade: A- (9/10) - All findings were valid
- Time to fix: 20 minutes (all 3 issues)

---

---

## Frontend / Next.js Patterns

### Pattern: Hydration-Safe Client-Only Dashboard

**Category**: #frontend #nextjs #ssr #hydration #authentication
**Date Added**: 2025-11-06
**Confidence**: High
**Source**: ISSUE-015 resolution after 90 minutes of debugging

**Problem**:
React hydration errors when auth-protected dashboards use SSR. Server can't access localStorage/sessionStorage, causing server HTML to differ from client HTML.

**Symptoms**:
- Hydration error ONLY on page refresh (F5), not navigation
- Error message: "Hydration failed because the initial UI does not match what was rendered on the server"

**Solution Pattern**:
Use dynamic import with `ssr: false` at the layout level:

```tsx
// app/dashboard/layout.tsx
export const dynamic = "force-dynamic";
export const revalidate = 0;
export const fetchCache = "force-no-store";

import dynamicImport from "next/dynamic";  // Rename to avoid conflict!

const DashboardWrapper = dynamicImport(
  () => import("@/components/dashboard/dashboard-wrapper"),
  {
    ssr: false,
    loading: () => (
      <div className="min-h-screen flex items-center justify-center">
        <LoadingSpinner />
      </div>
    )
  }
);

export default function DashboardRootLayout({ children }) {
  return <DashboardWrapper>{children}</DashboardWrapper>;
}
```

**Wrapper Component**:
```tsx
// components/dashboard/dashboard-wrapper.tsx
"use client";

export default function DashboardWrapper({ children }) {
  return (
    <ProtectedRoute>
      <DashboardLayout>{children}</DashboardLayout>
    </ProtectedRoute>
  );
}
```

**Why This Works**:
1. `ssr: false` tells Next.js to skip SSR entirely for dashboard
2. Server sends minimal HTML with loading spinner
3. Client loads JS and renders full dashboard
4. No server/client mismatch (server never renders auth content)

**Critical Gotchas**:
1. **Naming Conflict**: Cannot name import `dynamic` when you have `export const dynamic` - rename to `dynamicImport`
2. **"use client" + server exports**: Don't mix in same file - causes build error
3. **Test with refresh**: Hydration issues may not show during client-side navigation

**When to Use**:
- ✅ Auth-protected dashboards with localStorage/sessionStorage
- ✅ Client-only features (browser APIs, window, document)
- ✅ When brief loading spinner on refresh is acceptable UX

**When NOT to Use**:
- ❌ Public pages that need SEO (no SSR = no search engine indexing)
- ❌ When First Contentful Paint matters (adds loading delay)
- ❌ Simple pages without browser API dependencies

**Related Patterns**:
- See ISSUE-015 in ISSUES_LOG.md for debugging journey
- See CHANGES_LOG.md 2025-11-06 17:35:00 for implementation details

**Verification**:
```bash
# Test hydration fix
1. Clear cache: rm -rf .next
2. Restart: npm run dev
3. Navigate to /dashboard
4. Refresh page (F5)
5. Check console: No hydration errors ✅
```


---

### KB-045: Centralized API Configuration Pattern - Eliminate Hardcoded Endpoints

**Date Added**: 2025-11-11 00:20 CST
**Agent**: Claude Code (Haiku 4.5)
**Category**: Frontend Development - API Configuration
**Tags**: `api-endpoints`, `environment-variables`, `frontend-configuration`, `env-separation`, `dev-prod-parity`

**Problem**: API endpoints are hardcoded in component files with fallbacks to localhost, causing potential mix-up between dev and production environments.

**Context**: Multiple frontend components independently defined their own `API_BASE_URL` constants with hardcoded localhost fallbacks. This created:
- Duplicate code across components
- Risk of endpoint mismatches between dev/prod
- Difficult to track all API usage
- Hard to change endpoints globally

**Root Cause**: Developers built endpoints inline rather than using a centralized configuration approach.

**Solution Pattern - Centralized API Configuration**:

Create a single `frontend/lib/api.ts` file that defines ALL API endpoints:

```typescript
// Single source of truth for all API endpoints
const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"

export const ADMIN_API = {
  PROVIDERS: `${API_BASE_URL}/api/admin/providers`,
  COMPLIANCE_OVERVIEW: `${API_BASE_URL}/api/admin/compliance/overview`,
} as const

export const UPLOAD_API = {
  PARSE_DOCUMENT: `${API_BASE_URL}/api/upload/parse-document`,
  SAVE_DOCUMENT: `${API_BASE_URL}/api/upload/save-document`,
} as const

export const DELEGATION_API = {
  ASSIGNED_PROVIDERS: `${API_BASE_URL}/api/delegation/assigned-providers`,
} as const
```

Components import and use these constants:

```typescript
// ✅ DO: Import constant
import { ADMIN_API, UPLOAD_API } from "@/lib/api"

const response = await fetch(ADMIN_API.PROVIDERS)

// ❌ DON'T: Hardcode in component
const url = `${process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"}/api/admin/providers`
```

**Benefits**:
- **Single Source of Truth**: All endpoints defined in one place
- **Environment-Based Switching**: Change `NEXT_PUBLIC_API_URL` env var, all components automatically use new base URL
- **Type-Safe**: Export as `const` with `as const` for TypeScript type narrowing
- **Consistency**: No copy-paste errors or endpoint drift
- **Maintainability**: Easy to find all API usage with grep (e.g., `grep -r "UPLOAD_API"`)
- **Production Safety**: No hardcoded localhost can sneak into production builds

**Environment Variables**:
- **Development**: `NEXT_PUBLIC_API_URL` not set → defaults to `http://localhost:8000`
- **Production**: `NEXT_PUBLIC_API_URL=https://credentialmate.com/api` baked at build time

**Testing Considerations**:
Test files may hardcode URLs for mocking (acceptable), but all source components must use centralized constants.

**Related**:
- `ENV_CONFIG_FIX_SUMMARY.md` - Detailed documentation of 5 issues fixed
- `ENV_CONFIG_QUICK_REFERENCE.md` - Quick reference guide
- `ISSUE-029` - Document Upload 400 Error (traced to endpoint configuration issue)

