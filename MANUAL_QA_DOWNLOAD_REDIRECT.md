# Manual QA: Download Redirect Testing

**Date**: 2025-11-09
**Tester**: QA Team
**Duration**: 15 minutes
**Purpose**: Verify S3 pre-signed URL redirect works in production before deployment

---

## Prerequisites

✅ Backend server running (development or staging)
✅ Valid user credentials
✅ At least one document uploaded to test with
✅ S3 configuration enabled (`FILE_STORAGE_TYPE=s3`)

---

## Test Environment Setup

### 1. Start Backend Server

```bash
cd backend
python -m uvicorn main:app --reload --port 8000
```

**Expected**: Server starts on `http://localhost:8000`

### 2. Verify S3 Configuration

Check `.env` file contains:
```bash
FILE_STORAGE_TYPE=s3
AWS_ACCESS_KEY_ID=<your-key>
AWS_SECRET_ACCESS_KEY=<your-secret>
AWS_S3_BUCKET_NAME=<your-bucket>
AWS_REGION=us-east-1
```

**Expected**: S3 storage is configured

---

## Test Cases

### ✅ TEST 1: Upload Document (Setup)

**Purpose**: Create a document to download

**Steps**:
1. Login to get access token:
```bash
curl -X POST http://localhost:8000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "test@example.com",
    "password": "your-password"
  }'
```

2. Save the access token from response:
```json
{
  "access_token": "eyJhbGc...",
  "token_type": "bearer"
}
```

3. Upload a test document:
```bash
curl -X POST http://localhost:8000/api/upload/save-document \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -F "file=@test-document.pdf" \
  -F "document_type=state_license" \
  -F "extracted_data={\"license_number\":\"TEST123\"}" \
  -F "confidence_score=0.95"
```

**Expected Result**:
- ✅ HTTP 201 Created
- ✅ Response includes `document_id`
- ✅ File uploaded to S3

**Save**: Document ID for next test

**Result**: [ ] PASS [ ] FAIL
**Document ID**: _________________
**Notes**: _______________________

---

### ✅ TEST 2: Download with S3 Redirect (CRITICAL)

**Purpose**: Verify pre-signed URL redirect works

**Steps**:
1. Request document download using document ID from Test 1:
```bash
curl -v -X GET http://localhost:8000/api/documents/DOCUMENT_ID/download \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"
```

2. Check response headers:
```
< HTTP/1.1 307 Temporary Redirect
< location: https://credentialmate-bucket.s3.amazonaws.com/...?AWSAccessKeyId=...&Signature=...&Expires=...
```

**Expected Results**:
- ✅ HTTP 307 Temporary Redirect
- ✅ `Location` header contains S3 pre-signed URL
- ✅ URL includes `amazonaws.com`
- ✅ URL includes `AWSAccessKeyId`, `Signature`, `Expires` parameters

**CRITICAL CHECK**: Copy the pre-signed URL and paste into browser
- ✅ File downloads successfully
- ✅ File content is correct (matches uploaded file)
- ✅ URL expires after 1 hour (check timestamp)

**Result**: [ ] PASS [ ] FAIL
**Pre-signed URL**: _______________________
**URL Expiry Time**: _______________________
**File Downloaded Successfully**: [ ] YES [ ] NO
**Notes**: _______________________

---

### ✅ TEST 3: Authorization Check

**Purpose**: Verify users can't download other users' documents

**Steps**:
1. Try to download document with wrong user token:
```bash
curl -v -X GET http://localhost:8000/api/documents/DOCUMENT_ID/download \
  -H "Authorization: Bearer DIFFERENT_USER_TOKEN"
```

**Expected Results**:
- ✅ HTTP 404 Not Found
- ✅ Error message: "Document not found"

**Result**: [ ] PASS [ ] FAIL
**Notes**: _______________________

---

### ✅ TEST 4: Invalid Document ID

**Purpose**: Verify error handling for non-existent documents

**Steps**:
1. Request download with fake document ID:
```bash
curl -v -X GET http://localhost:8000/api/documents/99999999-9999-9999-9999-999999999999/download \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"
```

**Expected Results**:
- ✅ HTTP 404 Not Found
- ✅ Error message: "Document not found"

**Result**: [ ] PASS [ ] FAIL
**Notes**: _______________________

---

### ✅ TEST 5: Expired Token

**Purpose**: Verify authentication enforcement

**Steps**:
1. Request download without token:
```bash
curl -v -X GET http://localhost:8000/api/documents/DOCUMENT_ID/download
```

**Expected Results**:
- ✅ HTTP 403 Forbidden
- ✅ Error message about missing authentication

**Result**: [ ] PASS [ ] FAIL
**Notes**: _______________________

---

### ✅ TEST 6: Local Storage Mode (Optional)

**Purpose**: Verify local storage fallback works

**Steps**:
1. Change `.env`:
```bash
FILE_STORAGE_TYPE=local
```

2. Restart server

3. Upload a new document (repeat Test 1)

4. Request download:
```bash
curl -v -X GET http://localhost:8000/api/documents/NEW_DOCUMENT_ID/download \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  --output downloaded-file.pdf
```

**Expected Results**:
- ✅ HTTP 200 OK
- ✅ File streams directly (no redirect)
- ✅ Content-Type: application/pdf
- ✅ Content-Disposition: attachment
- ✅ File downloads successfully

**Result**: [ ] PASS [ ] FAIL
**Notes**: _______________________

---

## Quick Test Script

For faster testing, use this Python script:

```python
#!/usr/bin/env python3
"""Quick manual QA for download redirect."""

import requests
import os

BASE_URL = "http://localhost:8000"
EMAIL = "test@example.com"
PASSWORD = "your-password"

# 1. Login
print("1. Logging in...")
response = requests.post(f"{BASE_URL}/api/auth/login", json={
    "email": EMAIL,
    "password": PASSWORD
})
token = response.json()["access_token"]
headers = {"Authorization": f"Bearer {token}"}
print(f"✅ Got token: {token[:20]}...")

# 2. Upload test file
print("\n2. Uploading test document...")
with open("test-document.pdf", "rb") as f:
    response = requests.post(
        f"{BASE_URL}/api/upload/save-document",
        headers=headers,
        files={"file": f},
        data={
            "document_type": "state_license",
            "extracted_data": '{"license_number":"TEST123"}',
            "confidence_score": 0.95
        }
    )
doc_id = response.json()["id"]
print(f"✅ Uploaded document ID: {doc_id}")

# 3. Test download redirect
print("\n3. Testing download redirect...")
response = requests.get(
    f"{BASE_URL}/api/documents/{doc_id}/download",
    headers=headers,
    allow_redirects=False  # Don't follow redirect
)

print(f"Status: {response.status_code}")
if response.status_code == 307:
    print("✅ PASS: Got 307 redirect")
    presigned_url = response.headers.get("location")
    print(f"Pre-signed URL: {presigned_url[:100]}...")

    # Verify URL contains required parameters
    if all(param in presigned_url for param in ["AWSAccessKeyId", "Signature", "Expires"]):
        print("✅ PASS: Pre-signed URL has required parameters")
    else:
        print("❌ FAIL: Pre-signed URL missing parameters")

    # Test downloading from pre-signed URL
    print("\n4. Downloading from pre-signed URL...")
    download_response = requests.get(presigned_url)
    if download_response.status_code == 200:
        print("✅ PASS: File downloaded successfully")
        print(f"File size: {len(download_response.content)} bytes")
    else:
        print(f"❌ FAIL: Download failed with status {download_response.status_code}")
else:
    print(f"❌ FAIL: Expected 307, got {response.status_code}")
    print(f"Response: {response.json()}")

print("\n5. Testing authorization (wrong user)...")
# This would require a second user - skip for now
print("⚠️  SKIP: Requires second user account")

print("\n✅ Manual QA complete!")
```

Save as `qa_test_download.py` and run:
```bash
python qa_test_download.py
```

---

## Checklist Summary

| Test | Status | Critical? | Notes |
|------|--------|-----------|-------|
| Upload Document | [ ] PASS [ ] FAIL | NO | Setup step |
| Download Redirect (S3) | [ ] PASS [ ] FAIL | **YES** | Main test |
| Authorization Check | [ ] PASS [ ] FAIL | YES | Security |
| Invalid Document ID | [ ] PASS [ ] FAIL | NO | Error handling |
| Expired Token | [ ] PASS [ ] FAIL | NO | Auth check |
| Local Storage Mode | [ ] PASS [ ] FAIL | NO | Optional |

---

## Success Criteria

**MINIMUM REQUIRED** (to pass QA):
- ✅ Test 2 (Download Redirect) PASSES
- ✅ Pre-signed URL downloads file successfully
- ✅ Authorization works (Test 3)

**OPTIONAL** (nice to have):
- Tests 4-6 pass
- Local storage mode verified

---

## Troubleshooting

### Issue: 404 error on download

**Check**:
- Document exists in database
- Document belongs to current user
- Document ID is correct UUID format

**Fix**: Verify document was uploaded successfully in Test 1

---

### Issue: 500 error on download

**Check**:
- S3 credentials are valid
- S3 bucket exists
- AWS region is correct

**Fix**: Check `.env` configuration and AWS console

---

### Issue: Pre-signed URL doesn't download

**Check**:
- URL hasn't expired (1 hour limit)
- S3 bucket permissions allow public access via pre-signed URL
- Firewall/network allows S3 access

**Fix**: Regenerate pre-signed URL or check S3 bucket policy

---

## Sign-off

**Tester**: _______________________
**Date**: _______________________
**Result**: [ ] PASS - READY FOR PRODUCTION [ ] FAIL - NEEDS FIXES

**Critical Tests Passing**: _____ / 2
**All Tests Passing**: _____ / 6

**Notes/Issues**:
_______________________
_______________________
_______________________

**Recommendation**: [ ] DEPLOY [ ] DO NOT DEPLOY

---

**Next Steps After Passing**:
1. ✅ Mark QA complete
2. ✅ Update deployment checklist
3. ✅ Deploy to production
4. ✅ Monitor for 24 hours

**Next Steps If Failing**:
1. ❌ Document issues in detail
2. ❌ Fix identified problems
3. ❌ Re-run manual QA
4. ❌ Repeat until passing
