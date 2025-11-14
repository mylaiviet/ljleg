# Namecheap Nameserver Update Guide
## For credentialmate.com → AWS Route 53

**Date**: 2025-11-09
**Session**: 20251109-174043
**Registrar**: ✅ Namecheap (Confirmed)

---

## Quick Steps (5 minutes)

1. ✅ Log into Namecheap: https://www.namecheap.com/
2. ✅ Go to: Domain List → Find credentialmate.com → Click **"Manage"**
3. ✅ Scroll to: **"NAMESERVERS"** section
4. ✅ Change dropdown from "Namecheap BasicDNS" to **"Custom DNS"**
5. ✅ Enter these 4 nameservers:
   ```
   ns-1549.awsdns-01.co.uk
   ns-1230.awsdns-25.org
   ns-640.awsdns-16.net
   ns-234.awsdns-29.com
   ```
6. ✅ Click the green **checkmark (✓)** to save
7. ✅ Wait 30 min - 2 hours for propagation (Namecheap is fast!)

---

## Current Status

### Before Update
- **Current Nameservers**:
  - `dns1.registrar-servers.com`
  - `dns2.registrar-servers.com`
- **Type**: Namecheap BasicDNS (default)
- **Registrar**: ✅ Namecheap

### Target Nameservers (AWS Route 53)
```
ns-1549.awsdns-01.co.uk
ns-1230.awsdns-25.org
ns-640.awsdns-16.net
ns-234.awsdns-29.com
```

### After Update (Expected)
- **DNS Propagation**: 30 min - 2 hours (Namecheap is usually FAST)
- **SSL Validation**: ~30 minutes after DNS propagates
- **Ready to Deploy**: After SSL shows "ISSUED" status

---

## Detailed Step-by-Step with Screenshots

### Step 1: Log into Namecheap
1. Go to https://www.namecheap.com/
2. Click **"Sign In"** (top right corner)
3. Enter your **username** and **password**
4. Complete 2FA if enabled

**What you'll see**: Namecheap dashboard

---

### Step 2: Access Domain List
1. Hover over your **profile name/icon** (top right)
2. Click **"Domain List"** from the dropdown menu

**What you'll see**: Table showing all your domains

---

### Step 3: Manage credentialmate.com
1. Find `credentialmate.com` in the table
2. On the right side, click the **"Manage"** button

**What you'll see**: Domain management page with multiple sections

---

### Step 4: Find Nameservers Section
1. Scroll down the page
2. Look for a section called **"NAMESERVERS"**
3. You'll see a dropdown menu

**Current setting**: Shows "Namecheap BasicDNS" or "Namecheap PremiumDNS"

---

### Step 5: Change to Custom DNS
1. Click the dropdown menu in the NAMESERVERS section
2. Select **"Custom DNS"** from the options

**What happens**: Four text input boxes will appear

---

### Step 6: Enter AWS Route 53 Nameservers
Copy and paste these nameservers into the four boxes:

**Box 1**: `ns-1549.awsdns-01.co.uk`
**Box 2**: `ns-1230.awsdns-25.org`
**Box 3**: `ns-640.awsdns-16.net`
**Box 4**: `ns-234.awsdns-29.com`

**Important**:
- Copy-paste to avoid typos
- Make sure NO extra spaces
- All lowercase (though it's case-insensitive)

---

### Step 7: Save Changes
1. Look for a green **checkmark (✓)** button to the right of the nameserver boxes
2. Click the checkmark to save

**What you'll see**:
- Green success message: "Nameservers successfully saved"
- The nameservers will be displayed as confirmation

---

### Step 8: Verification in Namecheap
After saving, verify in the Namecheap dashboard:

1. The NAMESERVERS section should now show "Custom DNS"
2. All 4 AWS nameservers should be visible
3. Green checkmark or success indicator

✅ **Done in Namecheap!** Now wait for propagation.

---

## Namecheap Propagation Timeline

Namecheap is one of the **fastest** registrars for DNS changes:

| Time | Status |
|------|--------|
| **Immediate** | Namecheap shows updated nameservers in dashboard |
| **5-10 min** | Namecheap's DNS servers start updating |
| **30 min - 1 hour** | Most locations see new nameservers |
| **1-2 hours** | Global propagation usually complete |
| **Maximum** | 48 hours (worst case, very rare) |

**Typical Namecheap speed**: 30 minutes to 2 hours ⚡

---

## Common Namecheap Issues & Solutions

### Issue 1: "Checkmark button is grayed out"
**Cause**: Invalid nameserver format
**Solution**:
- Check for typos
- Make sure no extra spaces
- Nameservers must end in valid TLD (.com, .org, .uk, etc.)

### Issue 2: "Cannot save nameservers"
**Cause**: Domain may be locked or transfer-locked
**Solution**:
1. Check domain lock status (should show on same page)
2. If locked, you can still change nameservers (lock doesn't prevent this)
3. If it says "Transfer Lock", that's fine - doesn't affect nameservers

### Issue 3: Domain shows "Expired" or "Grace Period"
**Cause**: Domain needs renewal
**Solution**:
1. Renew domain first
2. Wait for renewal to process (5-10 min)
3. Then update nameservers

### Issue 4: "Only 2 nameserver boxes showing"
**Cause**: Namecheap always shows 4 boxes for Custom DNS
**Solution**:
- If you only see 2, you might not have selected "Custom DNS" from dropdown
- Make sure you selected "Custom DNS" not "Custom Email DNS"

---

## Verification Commands

### Check if Namecheap Updated (Immediate)
```bash
nslookup -type=NS credentialmate.com
```

**Before**: Shows `dns1.registrar-servers.com`, `dns2.registrar-servers.com`
**After**: Shows AWS nameservers `ns-1549.awsdns-01.co.uk`, etc.

### Check SSL Certificate Status
```bash
aws acm describe-certificate --certificate-arn arn:aws:acm:us-east-1:051826703172:certificate/ba7178ef-07ab-49c1-a2ce-f5ae69e1b88c --query 'Certificate.Status' --output text
```

**Status**:
- `PENDING_VALIDATION` = Still waiting for DNS
- `ISSUED` = Certificate ready! ✅

### Use Automated Checker
```bash
# Run from project root
infrastructure\check-dns-detailed.bat
```

This checks both DNS and SSL status automatically.

---

## Online DNS Propagation Checkers

Check from multiple locations worldwide:

1. **WhatsMyDNS**: https://www.whatsmydns.net/#NS/credentialmate.com
   - Shows DNS from ~20 locations
   - Green checkmarks = Propagated
   - Red X = Not yet propagated

2. **DNS Checker**: https://dnschecker.org/#NS/credentialmate.com
   - Shows DNS from ~30 locations
   - Useful for seeing propagation progress

**Tip**: Don't worry if not all locations show green immediately. As long as most (>50%) are green, you're good!

---

## What Happens After DNS Propagates

### Automatic SSL Validation (~30 min)

Once AWS Route 53 nameservers propagate:

1. ✅ AWS ACM checks the CNAME record we added
2. ✅ Finds the validation record in Route 53
3. ✅ Automatically validates the certificate
4. ✅ Certificate status changes to `ISSUED`

**You don't need to do anything** - it's automatic!

### Check SSL Status
```bash
# Run this every 30 min after DNS propagates
aws acm describe-certificate --certificate-arn arn:aws:acm:us-east-1:051826703172:certificate/ba7178ef-07ab-49c1-a2ce-f5ae69e1b88c --query 'Certificate.{Status:Status,DomainName:DomainName}' --output table
```

---

## After Both DNS + SSL Complete

### Next Steps: EC2 Launch & Deployment

Once you see:
- ✅ DNS shows AWS nameservers
- ✅ SSL status shows `ISSUED`

We'll proceed with:

1. **Launch EC2 instance** (t3.micro)
2. **Install Docker + Nginx**
3. **Configure Let's Encrypt** SSL
4. **Migrate database** to RDS
5. **Deploy application** containers
6. **Go live!**

**Estimated time**: 4-6 hours total

---

## Namecheap Support

**If you have issues**:

- **Namecheap Live Chat**: Available 24/7 in account dashboard
- **Namecheap Support**: https://www.namecheap.com/support/
- **Namecheap Knowledge Base**: https://www.namecheap.com/support/knowledgebase/

**Common help topics**:
- Forgot password
- 2FA recovery
- Domain lock/unlock
- Nameserver changes

---

## Helpful Namecheap Tips

### ✅ You CAN change nameservers even if:
- Domain is locked (domain lock doesn't prevent NS changes)
- Domain has privacy protection
- Domain is in your account less than 60 days

### ❌ You CANNOT change nameservers if:
- Domain is expired (renew first)
- Domain is in "Redemption Period" (contact support)
- You don't have account access (reset password)

---

## Quick Reference Card

**Domain**: `credentialmate.com`
**Registrar**: Namecheap ✅
**Current NS**: `dns1.registrar-servers.com`, `dns2.registrar-servers.com`

**New Nameservers** (AWS Route 53):
```
ns-1549.awsdns-01.co.uk
ns-1230.awsdns-25.org
ns-640.awsdns-16.net
ns-234.awsdns-29.com
```

**Steps**:
1. Namecheap → Domain List → Manage
2. NAMESERVERS → Custom DNS
3. Paste 4 nameservers
4. Click ✓ checkmark
5. Wait 30 min - 2 hours

**Check Status**:
```bash
infrastructure\check-dns-detailed.bat
```

---

## Session Info

**Session ID**: 20251109-174043
**Current Task**: Update Namecheap nameservers to AWS Route 53
**Status**: ⏳ Waiting for user to update nameservers

**Progress**: 8/14 tasks completed (57%)

---

**Ready to update?** Follow the steps above and let me know when you've clicked the checkmark to save in Namecheap!

I'll periodically check if DNS has propagated once you let me know it's updated.
