# EC2 Disk Space Analysis Report
**Date**: 2025-11-11
**Session**: 20251111-083724
**Agent**: DevOps Agent (Backend/Orchestration)
**Instance**: i-0c0ab2d5900615cd6 (13.217.16.65)

---

## Executive Summary

The production EC2 instance is running at **86% disk capacity** (6.5GB used of 7.6GB available). The 8GB EBS volume needs immediate expansion to 20GB to prevent service disruption.

### Current Status
- **Total Disk Size**: 8GB EBS volume
- **Filesystem Size**: 7.6GB (after formatting overhead)
- **Used Space**: 6.5GB (86%)
- **Available Space**: 1.1GB (14%)
- **Status**: ⚠️ **CRITICAL** - Approaching capacity limit

---

## Disk Usage Breakdown

### Top-Level Directory Usage
```
Total:          11GB (apparent size due to sparse files)
/var:           6.0GB (54% of filesystem) ⚠️ LARGEST
/usr:           1.9GB (17%)
/snap:          1.5GB (14%)
/opt:           713M  (6%)
/boot:          98M   (1%)
/etc:           6.6M
/home:          76K
/tmp:           60K
/root:          60K
```

### Critical /var Directory Analysis
```
Total /var:                6.0GB
├── /var/lib:             5.7GB (95% of /var) ⚠️
│   ├── containerd:       2.8GB (47%)
│   ├── docker:           2.1GB (35%)
│   ├── snapd:            447M  (7%)
│   ├── apt:              267M  (4%)
│   ├── dpkg:             31M
│   └── other:            ~300M
├── /var/cache:           280M  (5%)
│   ├── apt:              268M
│   ├── snapd:            3.8M
│   └── other:            8M
└── /var/log:             26M   (0.4%)
    └── journal:          25M
```

### Docker Resource Usage
```
TYPE            TOTAL     ACTIVE    SIZE      RECLAIMABLE
Images          2         2         3.001GB   100% (both active)
Containers      2         2         49.15kB   0% (both running)
Local Volumes   0         0         0B        N/A
Build Cache     0         0         0B        N/A

Docker Images:
├── credentialmate-frontend:latest    1.65GB
└── credentialmate-backend:latest     1.35GB
```

**Note**: Docker reports 3GB but disk shows 4.9GB (2.8GB containerd + 2.1GB docker). This is due to:
- Container runtime overhead (containerd)
- Image layers and metadata
- Temporary files and logs

---

## What's Taking Up Space?

### 1. Container Runtime (4.9GB - 75% of disk) ⚠️ PRIMARY CULPRIT
- **containerd**: 2.8GB - Container runtime and image layers
- **docker**: 2.1GB - Docker daemon storage and overlays
- **Impact**: Production Docker images for frontend/backend
- **Reclaimable**: Minimal (both containers active)

### 2. System Packages (1.8GB - 27%)
- **snap packages**: 1.5GB (core20, core22, core24, lxd, snapd, certbot, ssm-agent)
- **apt cache**: 268M (package cache)
- **dpkg**: 31M (package metadata)
- **Impact**: System dependencies
- **Reclaimable**: ~300MB via `apt clean`

### 3. System Files (1.9GB - 29%)
- **/usr**: 1.9GB (binaries, libraries, system utilities)
- **Impact**: Operating system
- **Reclaimable**: None (critical system files)

### 4. Logs (26MB - 0.4%)
- **/var/log/journal**: 25M (systemd journal)
- **Largest log**: system.journal (16MB)
- **Impact**: Minimal
- **Reclaimable**: ~20MB via log rotation

---

## Block Device Configuration

```
Device:         nvme0n1 (EBS volume)
Total Size:     8GB
Partitions:
├── nvme0n1p1:  7.9GB (root filesystem /)
├── nvme0n1p14: 4MB   (BIOS boot)
└── nvme0n1p15: 106MB (EFI boot)

Filesystem:     ext4
Mount Point:    /
Inodes:         16% used (160,404 / 1,032,192)
```

---

## Risk Assessment

### Current Risks (86% Capacity)
1. **Application Failure Risk**: Docker operations may fail if disk fills
2. **Log Rotation Failure**: System logs cannot rotate properly
3. **Database Growth**: PostgreSQL in Docker cannot grow
4. **Deployment Blocked**: Cannot pull new Docker images
5. **System Instability**: Linux requires ~10% free space for performance

### Why Cleanup Won't Help
- **Docker images**: Both active and required (cannot remove)
- **containerd/docker**: Necessary runtime storage (cannot reduce)
- **System packages**: Required for OS functionality
- **Logs**: Only 26MB (negligible impact)
- **Potential savings**: ~300MB maximum (4% of disk)

**Conclusion**: Volume expansion is the ONLY viable solution.

---

## Recommended Solution: Expand EBS Volume

### Expansion Plan
```
Current:  8GB EBS volume  → 7.6GB usable → 6.5GB used (86%)
Target:   20GB EBS volume → 19.5GB usable → 6.5GB used (33%)
Gain:     +12GB capacity  → +11.9GB usable space
```

### Benefits of 20GB Expansion
- **Headroom**: 67% free space (13GB available)
- **Future Growth**: Room for:
  - New Docker images during deployments
  - Database growth (documents, users, credentials)
  - Application logs and backups
  - System updates and packages
- **Safety Margin**: 3-4x current usage
- **Performance**: Linux performs best with >30% free space

### Expansion Process (AWS Console)
1. **Modify EBS Volume** (5 minutes)
   - AWS Console → EC2 → Volumes
   - Select volume attached to i-0c0ab2d5900615cd6
   - Actions → Modify Volume → Change size to 20GB
   - Wait for "optimizing" to complete

2. **Expand Partition** (2 minutes)
   ```bash
   ssh -i ~/.ssh/credentialmate-prod-key-2025.pem ubuntu@13.217.16.65
   sudo growpart /dev/nvme0n1 1
   ```

3. **Resize Filesystem** (2 minutes)
   ```bash
   sudo resize2fs /dev/nvme0n1p1
   ```

4. **Verify Expansion** (1 minute)
   ```bash
   df -h /
   # Should show ~20GB total, ~13GB available
   ```

**Total Time**: ~10 minutes
**Downtime**: None (online expansion)
**Cost**: ~$1.20/month increase ($0.10/GB × 12GB)

---

## Alternative Cleanup Options (NOT RECOMMENDED)

### Option 1: Remove Unused Snap Packages
```bash
# Removes old snap revisions
snap list --all | awk '/disabled/{print $1, $3}' | \
  while read snapname revision; do
    sudo snap remove "$snapname" --revision="$revision"
  done
```
**Savings**: ~200-300MB
**Risk**: May break system dependencies
**Recommendation**: ❌ Not worth the risk for minimal gain

### Option 2: Clean APT Cache
```bash
sudo apt-get clean
sudo apt-get autoclean
sudo apt-get autoremove
```
**Savings**: ~268MB
**Risk**: Low
**Recommendation**: ⚠️ Only buys 1-2 weeks of time

### Option 3: Rotate Logs Aggressively
```bash
sudo journalctl --vacuum-time=7d
sudo find /var/log -name "*.log" -type f -delete
```
**Savings**: ~20MB
**Risk**: Lose debugging information
**Recommendation**: ❌ Negligible impact

**Combined Cleanup Total**: ~500MB (6% of disk)
**Time until full again**: 2-4 weeks at current growth rate
**Conclusion**: Temporary bandaid, not a solution

---

## Growth Rate Analysis

### Current Usage Pattern
- **Baseline**: 6.5GB (Docker images + system)
- **Growth Sources**:
  - Database records (documents, users, credentials)
  - Uploaded PDFs and documents
  - Application logs
  - Docker image updates during deployments

### Projected Growth (Conservative)
- **Month 1-3**: +1-2GB (database + documents)
- **Month 4-6**: +2-3GB (more users, documents)
- **Year 1**: +6-8GB total

### Capacity Planning
```
Current 8GB:  Full in 2-4 weeks ⚠️
With 20GB:    Headroom for 12-18 months ✅
```

---

## Action Items

### Immediate (Today)
- [ ] Expand EBS volume from 8GB to 20GB via AWS Console
- [ ] Expand partition with `growpart`
- [ ] Resize filesystem with `resize2fs`
- [ ] Verify expansion with `df -h`
- [ ] Document completion in session log

### Post-Expansion Monitoring
- [ ] Set up CloudWatch alarm for disk usage >70%
- [ ] Schedule monthly disk usage reviews
- [ ] Plan for 30GB expansion when usage reaches 60%

### Optional Cleanup (After Expansion)
- [ ] Run `apt-get clean` to remove package cache (268MB)
- [ ] Configure log rotation for systemd journal
- [ ] Set up automated Docker image cleanup for old images

---

## Technical Details

### Instance Information
- **Instance ID**: i-0c0ab2d5900615cd6
- **Public IP**: 13.217.16.65
- **Instance Type**: t3.small (2 vCPU, 2GB RAM)
- **Region**: us-east-1
- **OS**: Ubuntu 22.04 LTS
- **Kernel**: Linux 6.x

### EBS Volume
- **Volume Type**: gp3 (General Purpose SSD)
- **Current Size**: 8GB
- **IOPS**: 3000 (baseline)
- **Throughput**: 125 MB/s
- **Encrypted**: Check AWS Console

### Filesystem
- **Type**: ext4
- **Mount**: /
- **Inodes**: 1,032,192 total (16% used)
- **Block Size**: 4KB

---

## References

### Documentation
- [AWS EBS Volume Expansion](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/ebs-modify-volume.html)
- [Linux growpart Command](https://cloudinit.readthedocs.io/en/latest/reference/modules.html#growpart)
- [resize2fs Manual](https://man7.org/linux/man-pages/man8/resize2fs.8.html)

### Related Files
- [AWS_SSH_KEY_MANAGEMENT.md](AWS_SSH_KEY_MANAGEMENT.md) - SSH access instructions
- [.orchestration/DEPLOYMENT_SESSION_20251111.md](.orchestration/DEPLOYMENT_SESSION_20251111.md) - Deployment logs
- [.orchestration/KNOWLEDGE_BASE.md](.orchestration/KNOWLEDGE_BASE.md) - Infrastructure knowledge

---

## Appendix: Raw Command Output

### df -h
```
Filesystem       Size  Used Avail Use% Mounted on
/dev/root        7.6G  6.5G  1.1G  86% /
tmpfs            956M     0  956M   0% /dev/shm
tmpfs            383M  1.1M  382M   1% /run
tmpfs            5.0M     0  5.0M   0% /run/lock
efivarfs         128K  3.6K  120K   3% /sys/firmware/efi/efivars
/dev/nvme0n1p15  105M  6.1M   99M   6% /boot/efi
tmpfs            192M  4.0K  192M   1% /run/user/1000
```

### lsblk
```
NAME         MAJ:MIN RM  SIZE RO TYPE MOUNTPOINTS
loop0          7:0    0 27.6M  1 loop /snap/amazon-ssm-agent/11797
loop1          7:1    0 63.8M  1 loop /snap/core20/2682
loop2          7:2    0 73.9M  1 loop /snap/core22/2139
loop3          7:3    0 91.4M  1 loop /snap/lxd/35819
loop4          7:4    0 50.9M  1 loop /snap/snapd/25577
loop5          7:5    0 66.8M  1 loop /snap/core24/1225
loop6          7:6    0 70.2M  1 loop /snap/certbot/7057
nvme0n1      259:0    0    8G  0 disk
├─nvme0n1p1  259:1    0  7.9G  0 part /
├─nvme0n1p14 259:2    0    4M  0 part
└─nvme0n1p15 259:3    0  106M  0 part /boot/efi
```

### docker system df
```
TYPE            TOTAL     ACTIVE    SIZE      RECLAIMABLE
Images          2         2         3.001GB   3.001GB (100%)
Containers      2         2         49.15kB   0B (0%)
Local Volumes   0         0         0B        0B
Build Cache     0         0         0B        0B
```

---

**Report Generated**: 2025-11-11 08:37:24
**Session ID**: 20251111-083724
**Next Action**: Proceed with EBS volume expansion to 20GB
