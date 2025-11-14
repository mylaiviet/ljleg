# AWS Resource Inventory Management

**Last Updated:** 2025-11-12
**Session ID:** 20251112-203205
**Agent:** Claude (Infrastructure Audit)

---

## 📁 Files in This Directory

### CSV Files (Machine-Readable Data)
- **[AWS_RESOURCE_INVENTORY.csv](./AWS_RESOURCE_INVENTORY.csv)** - Complete inventory of all AWS resources (31 resources across 3 projects)
- **[VPC_ISOLATION_MAP.csv](./VPC_ISOLATION_MAP.csv)** - Network isolation analysis for all VPCs
- **[DOCKER_LOCATIONS.csv](./DOCKER_LOCATIONS.csv)** - Docker image storage locations (EC2 vs ECR)
- **[AWS_COST_BREAKDOWN.csv](./AWS_COST_BREAKDOWN.csv)** - Cost analysis with optimization recommendations

### Documentation
- **[AWS_RESOURCE_INVENTORY_REPORT.md](./AWS_RESOURCE_INVENTORY_REPORT.md)** - Comprehensive 1,000+ line report with diagrams, analysis, and recommendations

---

## 🎯 Quick Reference

### Current AWS Monthly Cost
- **Total:** $117.10/month
- **CredentialMate:** $31.00/month (26.5%)
- **KareMatch:** $86.10/month (73.5%) 🚨
- **OpenEMR:** Unknown (needs audit)

### Optimization Potential
- **Optimized Total:** $46.60/month
- **Savings:** $70.50/month (60% reduction!)
- **Annual Savings:** $846.00/year

### Top 3 Cost Optimizations
1. 🚨 Replace KareMatch NAT Gateways → **-$64/month**
2. 🔴 Clean up ECR images → **-$1.50/month**
3. 🟡 EC2 Reserved Instance → **-$5/month**

---

## 🔑 Key Findings

### ✅ Docker Image Storage (RESOLVED)
- **CredentialMate:** Images stored on EC2 EBS volume `vol-0ed0662555378a42f` (NOT in ECR)
- **KareMatch:** Images stored in ECR repository (50 images, 10.5GB)
- **Why ECR was empty:** CredentialMate uses docker-compose on EC2 (intentional)

### ✅ RDS "Shared Subdomain" (RESOLVED)
- Both RDS instances share `cm1ksgqm0c00.us-east-1.rds.amazonaws.com`
- **This is NORMAL** - AWS DNS routing convention
- Databases are **completely isolated** by VPC, subnet groups, security groups

### ✅ VPC Isolation (CONFIRMED)
- **All 3 projects completely isolated**
- No VPC peering connections exist
- Network traffic cannot cross VPC boundaries

### 🚨 Critical Issues Found
1. **KareMatch NAT Gateways** - $64/month waste (74% of project cost)
2. **CIDR Overlap** - KareMatch + OpenEMR both use 10.0.0.0/16
3. **OpenEMR Unaudited** - No tags, no HIPAA compliance tracking
4. **ECR Image Bloat** - 50 images in KareMatch ECR (excessive)

---

## 📊 Resource Summary

| Project | VPCs | Subnets | EC2 | RDS | ECR | NAT GW | Cost/Month |
|---------|------|---------|-----|-----|-----|--------|------------|
| CredentialMate | 1 | 3 | 1 | 1 | 0 (empty) | 0 | $31.00 |
| KareMatch | 1 | 6 | 0 | 1 | 50 images | 2 🚨 | $86.10 |
| OpenEMR | 1 | 4 | ? | 0 | 0 | 0 | Unknown |

---

## 🎯 Immediate Action Items

### This Week
1. 🚨 Audit OpenEMR resources and add HIPAA tags (2 hours)
2. 🔴 Implement ECR lifecycle policy for KareMatch (15 min) → saves $1.50/month
3. 🔴 SSH to CredentialMate EC2, run `docker images` inventory (15 min)

### This Month
1. 🚨 Replace KareMatch NAT Gateways with VPC Endpoints (4 hours) → **saves $64/month**
2. 🔴 Re-CIDR OpenEMR VPC to 10.2.0.0/16 (2-4 hours)
3. 🟡 Evaluate 1-year Reserved Instance for CredentialMate EC2 (30 min) → saves $5/month

---

## 🔄 Keeping This Updated

### Automated Options
1. **GitHub Actions** (Free) - Weekly scheduled workflow
2. **AWS Lambda** ($0.20/month) - EventBridge scheduled function
3. **AWS Config** ($2-5/month) - Continuous compliance monitoring

**Recommended:** Start with GitHub Actions (see automation plan in main report)

---

## 📖 How to Use These Files

### For Cost Analysis
```bash
# Import cost breakdown into Excel/Google Sheets
open AWS_COST_BREAKDOWN.csv

# Filter by Project to see per-project costs
# Filter by Cost_Category to see compute vs storage vs networking
```

### For Security Audit
```bash
# Check VPC isolation
cat VPC_ISOLATION_MAP.csv

# Verify no VPC peering exists
# Confirm HIPAA compliance tagging
```

### For Docker Investigation
```bash
# Find where Docker images are stored
cat DOCKER_LOCATIONS.csv

# SSH to CredentialMate EC2 to inventory images
ssh -i ~/.ssh/credentialmate-prod-key-2025.pem ec2-user@13.217.16.65
docker images
```

### For Resource Inventory
```bash
# List all resources by project
grep "CredentialMate" AWS_RESOURCE_INVENTORY.csv
grep "KareMatch" AWS_RESOURCE_INVENTORY.csv
grep "OpenEMR" AWS_RESOURCE_INVENTORY.csv

# Find all resources with HIPAA tags
grep "HIPAA.*Yes" AWS_RESOURCE_INVENTORY.csv

# Find all resources missing tags
grep "No tags" AWS_RESOURCE_INVENTORY.csv
```

---

## 📞 Support

For questions about this inventory:
- **Session Summary:** See `../SESSIONS/20251112-203205_SUMMARY.md`
- **Knowledge Base:** 4 entries added to `.orchestration/KNOWLEDGE_BASE.csv`
  - AWS_RDS_SUBDOMAIN_001 - RDS subdomain architecture
  - DOCKER_STORAGE_002 - Docker storage patterns
  - NAT_COST_OPT_003 - NAT Gateway optimization
  - VPC_CIDR_OVERLAP_004 - CIDR overlap prevention

---

**Next Review:** Schedule weekly update (see automation plan in main report)
