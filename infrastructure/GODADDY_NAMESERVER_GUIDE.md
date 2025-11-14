# GoDaddy Nameserver Update Guide
## For credentialmate.com → AWS Route 53

**Date**: 2025-11-09
**Session**: 20251109-174043

---

## Quick Steps

1. ✅ Log into GoDaddy: https://www.godaddy.com/
2. ✅ Go to: My Products → Domains → credentialmate.com → DNS
3. ✅ Scroll to: "Nameservers" section → Click "Change"
4. ✅ Select: "I'll use my own nameservers"
5. ✅ Enter these 4 nameservers:
   ```
   ns-1549.awsdns-01.co.uk
   ns-1230.awsdns-25.org
   ns-640.awsdns-16.net
   ns-234.awsdns-29.com
   ```
6. ✅ Click "Save"
7. ✅ Wait 1-8 hours for propagation

---

## Current Status

### Before Update
- **Current Nameservers**: `dns1.registrar-servers.com`, `dns2.registrar-servers.com`
- **Registrar**: GoDaddy (detected from nameserver pattern)

### Target Nameservers (AWS Route 53)
```
ns-1549.awsdns-01.co.uk
ns-1230.awsdns-25.org
ns-640.awsdns-16.net
ns-234.awsdns-29.com
```

### After Update (Expected)
- **DNS Propagation**: 1-8 hours (GoDaddy is usually fast)
- **SSL Validation**: ~30 minutes after DNS propagates
- **Ready to Deploy**: After SSL shows "ISSUED" status

---

## Detailed Step-by-Step

### Step 1: Log into GoDaddy
1. Go to https://www.godaddy.com/
2. Click **"Sign In"** (top right)
3. Enter credentials and complete 2FA if enabled

### Step 2: Navigate to Domain
1. Click your **profile icon** (top right)
2. Select **"My Products"**
3. Find **"Domains"** section
4. Locate `credentialmate.com`

### Step 3: Access DNS Settings
1. Click **"DNS"** button next to credentialmate.com
   - OR click three dots (**...**) → **"Manage DNS"**

### Step 4: Update Nameservers
1. Scroll to **"Nameservers"** section
2. Click **"Change"** button
3. Select **"I'll use my own nameservers"**
4. If only 2 fields show, click **"Add Nameserver"** twice to get 4 fields
5. Delete any existing nameservers
6. Enter the 4 AWS Route 53 nameservers (copy-paste recommended)

### Step 5: Save and Verify
1. Click **"Save"**
2. Confirm any warning popups
3. Verify all 4 AWS nameservers are displayed
4. Look for success message

---

## Common GoDaddy Issues

### Issue 1: "Cannot change nameservers"
**Solution**: Domain may be locked
1. Go to domain settings
2. Find **"Domain lock"** section
3. Turn off lock temporarily
4. Update nameservers
5. Re-enable lock (recommended)

### Issue 2: Domain forwarding enabled
**Solution**: Remove forwarding
1. On DNS management page, find **"Forwarding"** section
2. Delete any forwarding rules
3. Forwarding conflicts with custom nameservers

### Issue 3: Only 2 nameserver fields visible
**Solution**: Add more fields
1. Look for **"Add Nameserver"** button
2. Click it twice to add 2 more fields
3. AWS Route 53 requires all 4 nameservers

### Issue 4: Recent domain registration
**Solution**: Wait before changing
- If domain was just registered, wait 1 hour
- GoDaddy needs setup time for new domains

---

## Verification Commands

### Check Current Nameservers
```bash
# Windows
nslookup -type=NS credentialmate.com

# Expected output after update:
# credentialmate.com nameserver = ns-1549.awsdns-01.co.uk
# credentialmate.com nameserver = ns-1230.awsdns-25.org
# credentialmate.com nameserver = ns-640.awsdns-16.net
# credentialmate.com nameserver = ns-234.awsdns-29.com
```

### Check SSL Certificate Status
```bash
aws acm describe-certificate \
  --certificate-arn arn:aws:acm:us-east-1:051826703172:certificate/ba7178ef-07ab-49c1-a2ce-f5ae69e1b88c \
  --query 'Certificate.Status' --output text

# PENDING_VALIDATION = Waiting for DNS
# ISSUED = Ready to use!
```

### Use Automated Checker
```bash
# Run from project root
infrastructure\check-dns-detailed.bat
```

---

## Timeline After Update

| Time | What Happens |
|------|--------------|
| **Immediate** | GoDaddy shows updated nameservers in dashboard |
| **5-15 min** | Some DNS servers start seeing new nameservers |
| **1-4 hours** | Most DNS servers have propagated |
| **4-8 hours** | Global propagation complete (typical) |
| **8-48 hours** | Maximum propagation time (rare) |
| **+30 min after DNS** | AWS ACM validates SSL certificate |

---

## What Happens Automatically

Once DNS propagates to AWS Route 53:

1. ✅ **Route 53** becomes authoritative for credentialmate.com
2. ✅ **SSL Certificate** validates automatically (AWS ACM reads the CNAME record we added)
3. ✅ **Certificate Status** changes from `PENDING_VALIDATION` → `ISSUED`
4. ✅ **Ready for EC2 launch** - We can proceed with deployment

---

## Check Propagation Globally

Optional: Check DNS propagation from multiple locations worldwide:

**Online Tools**:
- https://www.whatsmydns.net/#NS/credentialmate.com
- https://dnschecker.org/#NS/credentialmate.com

These show DNS status from servers around the world.

---

## After Nameservers Propagate

### Next Step: Launch EC2 Instance

Once SSL certificate shows `ISSUED` status, we'll:

1. Launch EC2 t3.micro instance
2. Install Docker + Nginx
3. Configure Let's Encrypt SSL (as backup to ACM)
4. Deploy application containers
5. Update DNS A record to point to EC2 IP
6. Go live!

---

## Contact Info

**If you have issues updating nameservers**:

- **GoDaddy Support**: https://www.godaddy.com/help
- **GoDaddy Phone**: Available 24/7
- **GoDaddy Chat**: Available in account dashboard

**Common reasons to contact support**:
- Forgot login credentials
- 2FA issues
- Domain transfer lock
- Account ownership verification

---

## Session Tracking

**Session ID**: 20251109-174043
**Current Task**: Update domain nameservers at GoDaddy
**Status**: Waiting for user action

---

## Quick Reference

**Domain**: credentialmate.com
**Registrar**: GoDaddy
**Action**: Change nameservers to AWS Route 53

**AWS Nameservers** (copy all 4):
```
ns-1549.awsdns-01.co.uk
ns-1230.awsdns-25.org
ns-640.awsdns-16.net
ns-234.awsdns-29.com
```

**Check Status**: Run `infrastructure\check-dns-detailed.bat`

---

**Ready?** Follow the steps above and let me know when you've updated the nameservers in GoDaddy!
