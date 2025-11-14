# Quick Start: Manual QA for Download Redirect

## 🚀 Quick Run (5 minutes)

### Option 1: Automated Script (Recommended)

```bash
# 1. Make sure backend server is running
cd backend
python -m uvicorn main:app --reload --port 8000

# 2. In another terminal, run the QA script
cd backend
python qa_test_download_redirect.py
```

**Expected Output**:
```
====================================
TEST 3: Download Redirect (CRITICAL)
====================================

✅ Got 307 Temporary Redirect
✅ Location header present
   Pre-signed URL: https://credentialmate-bucket.s3.amazonaws.com/...
✅ URL points to S3
✅ Pre-signed URL has required parameters
✅ File downloaded successfully from S3
   File size: 1234 bytes
✅ Downloaded file is valid PDF

🎉 CRITICAL TEST PASSED - Ready for production!
```

---

### Option 2: Manual cURL Commands

```bash
# 1. Login
curl -X POST http://localhost:8000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"test@example.com","password":"your-password"}' \
  | jq -r '.access_token' > token.txt

# 2. Upload test file
echo "%PDF-1.4\nTest\n%%EOF" > test.pdf

curl -X POST http://localhost:8000/api/upload/save-document \
  -H "Authorization: Bearer $(cat token.txt)" \
  -F "file=@test.pdf" \
  -F "document_type=state_license" \
  -F "extracted_data={\"license_number\":\"TEST123\"}" \
  -F "confidence_score=0.95" \
  | jq -r '.id' > doc_id.txt

# 3. Test download redirect
curl -v -X GET "http://localhost:8000/api/documents/$(cat doc_id.txt)/download" \
  -H "Authorization: Bearer $(cat token.txt)"
```

**Look for**:
```
< HTTP/1.1 307 Temporary Redirect
< location: https://...s3.amazonaws.com/...?Signature=...
```

---

## ✅ Pass Criteria

**MUST SEE**:
- ✅ HTTP 307 redirect
- ✅ Location header with S3 URL
- ✅ File downloads from pre-signed URL

**If you see this**: **PRODUCTION READY** ✅

**If not**: **DO NOT DEPLOY** ❌

---

## 🔧 Troubleshooting

### Error: "Cannot connect to server"
```bash
# Start the backend server:
cd backend
python -m uvicorn main:app --reload --port 8000
```

### Error: "Login failed"
```bash
# Check .env has valid user credentials or create test user:
cd backend
python
>>> from app.core.database import get_db
>>> from app.core.security import hash_password
>>> # Create test user in database
```

### Error: "404 on download"
- Check document was uploaded successfully
- Verify S3 configuration in `.env`

---

## 📊 What Gets Tested

1. **Server Health** - Backend is running
2. **Authentication** - Login works
3. **Upload** - Document saves to S3
4. **Download Redirect** ⭐ **CRITICAL** - Pre-signed URL redirect
5. **Authorization** - Security check
6. **Error Handling** - Invalid requests handled

---

## ⏱️ Time Estimate

- **Automated Script**: 2 minutes
- **Manual cURL**: 5 minutes
- **Full Manual QA**: 15 minutes (using [MANUAL_QA_DOWNLOAD_REDIRECT.md](MANUAL_QA_DOWNLOAD_REDIRECT.md))

---

## 📝 Sign-off

After passing:

```bash
# Mark as complete
echo "✅ Manual QA PASSED - $(date)" >> QA_LOG.txt
echo "Tester: $(whoami)" >> QA_LOG.txt
echo "Ready for production deployment" >> QA_LOG.txt
```

---

## 🚢 Next Steps

**When QA passes**:
1. ✅ Mark QA complete
2. ✅ Deploy to production
3. ✅ Monitor for 24 hours

**Need help?**
- See detailed guide: [MANUAL_QA_DOWNLOAD_REDIRECT.md](MANUAL_QA_DOWNLOAD_REDIRECT.md)
- Check test reports: [TEST_REPORT.csv](TEST_REPORT.csv)
- Review TDD status: [FINAL-TDD-STATUS.md](FINAL-TDD-STATUS.md)
