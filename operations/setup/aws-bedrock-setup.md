# AWS Bedrock Setup Guide

**Date**: 2025-11-05
**Status**: Ready for AWS Credentials
**Agent**: Claude Code

---

## ✅ What's Complete

All OpenAI code has been removed and the system is now configured **exclusively for AWS Bedrock**.

### Files Modified:
1. ✅ Deleted `backend/app/services/openai_document_parser.py`
2. ✅ Restored `backend/app/routers/upload.py` (AWS Bedrock only)
3. ✅ Updated `backend/.env` (removed OpenAI, ready for AWS)
4. ✅ Updated `backend/.env.example` (AWS credentials template)
5. ✅ Updated `backend/app/core/config.py` (removed OpenAI settings)
6. ✅ Updated `backend/requirements.txt` (removed openai package)
7. ✅ Killed all background server processes

---

## 🚀 Next Steps: Get Your AWS Credentials

### Step 1: Create AWS Account (if needed)
1. Go to https://aws.amazon.com
2. Click "Create an AWS Account"
3. Follow signup process (requires credit card, but free tier available)

### Step 2: Enable Bedrock Model Access
1. Sign in to AWS Console
2. Go to **AWS Bedrock** service
3. Click "**Model Access**" in left sidebar
4. Click "**Request model access**" (or "Manage model access")
5. Find **Anthropic Claude 3 Sonnet** and click "Request access"
6. Wait 1-2 minutes for approval (usually instant)

### Step 3: Create IAM User & Access Keys
1. Go to **IAM** service in AWS Console
2. Click "**Users**" in left sidebar
3. Click "**Create user**"
4. User name: `credentialmate-bedrock`
5. Click "Next"
6. Permissions: Attach policies directly
   - Search for "**BedrockFullAccess**" and select it
7. Click "Next" → "Create user"
8. Click on the new user → "**Security credentials**" tab
9. Scroll to "Access keys" → Click "**Create access key**"
10. Use case: "Application running outside AWS"
11. Click "Next" → "Create access key"
12. **SAVE THESE CREDENTIALS** (you'll only see them once):
    - Access key ID: `AKIA...`
    - Secret access key: `wJalrXUtn...`

### Step 4: Add Credentials to .env
Open `backend/.env` and add your credentials:

```bash
AWS_REGION=us-east-1
AWS_ACCESS_KEY_ID=AKIA________________  # ← Paste your Access Key ID here
AWS_SECRET_ACCESS_KEY=wJalrXUtn_______  # ← Paste your Secret Access Key here
AWS_S3_BUCKET=
AWS_BEDROCK_MODEL=anthropic.claude-3-sonnet-20240229-v1:0
```

**IMPORTANT**: Never commit `.env` to git! It's already in `.gitignore`.

---

## 🧪 Test Your Setup

### 1. Start Backend Server
```bash
cd backend
python -m uvicorn main:app --reload --port 8000
```

### 2. Check Health Endpoint
```bash
curl http://localhost:8000/api/upload/health
```

Expected response:
```json
{
  "status": "healthy",
  "service": "document_upload",
  "bedrock_available": true,
  "mock_mode": false
}
```

### 3. Check Supported Formats
```bash
curl http://localhost:8000/api/upload/supported-formats
```

Expected response:
```json
{
  "supported_extensions": [".jpg", ".jpeg", ".png", ".pdf"],
  "max_file_size_mb": 10,
  "max_file_size_bytes": 10485760,
  "document_types": ["license", "cme_certificate"],
  "ai_model": "anthropic.claude-3-sonnet-20240229-v1:0",
  "mock_mode": false
}
```

### 4. Test Document Upload

First, get an auth token:
```bash
# Register a test user
curl -X POST http://localhost:8000/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "email": "test@example.com",
    "password": "SecurePassword123!",
    "full_name": "Test User",
    "npi": "1234567890",
    "role": "provider"
  }'

# Login to get token
curl -X POST http://localhost:8000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "test@example.com",
    "password": "SecurePassword123!"
  }'
```

Save the `access_token` from the response, then test upload:

```bash
# Upload a medical license (replace YOUR_TOKEN and path/to/license.pdf)
curl -X POST http://localhost:8000/api/upload/parse-document \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -F "file=@path/to/license.pdf" \
  -F "document_type=license"
```

**Expected Response**:
```json
{
  "success": true,
  "document_type": "license",
  "license_data": {
    "state": "CA",
    "license_type": "MD",
    "license_number": "A123456",
    "issue_date": "2020-01-15",
    "expiration_date": "2025-01-15",
    "npi": "1234567890",
    "specialty": "Internal Medicine",
    "confidence_score": 0.95,
    "field_confidence": {
      "state": 0.99,
      "license_type": 0.98,
      ...
    }
  },
  "processing_time_seconds": 3.2,
  "ai_model_used": "anthropic.claude-3-sonnet-20240229-v1:0"
}
```

---

## 📊 Test with Swagger UI

Easiest way to test:

1. Start backend server: `cd backend && python -m uvicorn main:app --reload`
2. Open browser: http://localhost:8000/api/docs
3. Find "**upload**" section
4. Try "**POST /api/upload/parse-document**"
5. Click "Try it out"
6. Upload a medical license PDF or image
7. Select `document_type`: `license` or `cme_certificate`
8. Click "Execute"
9. See AI-extracted structured data!

---

## 💰 Pricing (Very Affordable!)

**Claude 3 Sonnet** via AWS Bedrock:
- **Input**: $3 per 1M tokens (~750,000 words)
- **Output**: $15 per 1M tokens

**Typical document parsing**:
- ~500 tokens per document (input + output)
- **Cost per document**: ~$0.0008 (less than 1 cent!)
- **100 documents**: ~$0.08
- **1,000 documents**: ~$0.80

**Free tier**: AWS offers free tier for first 12 months (some services)

---

## 🔐 HIPAA Compliance

### Sign Business Associate Agreement (BAA)

For production use with PHI (Protected Health Information):

1. Contact AWS Support
2. Request **AWS BAA for Bedrock**
3. Sign the agreement
4. Configure data retention policies

**Note**: For development/testing, you can skip this. For production with real patient data, BAA is **required** for HIPAA compliance.

---

## ⚠️ Security Best Practices

1. **Never commit `.env` to git** ✅ (already in .gitignore)
2. **Rotate access keys** every 90 days
3. **Use IAM policies** to limit permissions (BedrockFullAccess is fine for dev, but narrow it for prod)
4. **Enable MFA** on your AWS account
5. **Monitor costs** in AWS Console → Billing Dashboard
6. **Use environment-specific keys** (different keys for dev/staging/prod)

---

## 🐛 Troubleshooting

### Error: "The security token included in the request is invalid"
- **Fix**: Check your `AWS_ACCESS_KEY_ID` and `AWS_SECRET_ACCESS_KEY` in `.env`
- Ensure no extra spaces or quotes

### Error: "Model access not granted"
- **Fix**: Go to AWS Console → Bedrock → Model Access
- Ensure "Anthropic Claude 3 Sonnet" shows "Access granted"

### Error: "Region not supported"
- **Fix**: Change `AWS_REGION` to a supported region (e.g., `us-east-1`, `us-west-2`)
- Check AWS Bedrock availability: https://aws.amazon.com/bedrock/regions/

### Slow responses
- **Normal**: First request can take 5-10 seconds (cold start)
- Subsequent requests: 2-5 seconds

---

## 📝 Sample Documents for Testing

Sample CME certificates are available in:
```
seed_data/sample_documents/
├── cme_certificate_ca.pdf
├── cme_certificate_tx.pdf
├── cme_certificate_fl.pdf
├── cme_certificate_ny.pdf
└── cme_certificate_wa.pdf
```

Upload these to test the AI extraction!

---

## ✅ Checklist

Before you're ready to test:

- [ ] AWS account created
- [ ] Bedrock model access granted (Claude 3 Sonnet)
- [ ] IAM user created (`credentialmate-bedrock`)
- [ ] Access keys generated (Access Key ID + Secret Access Key)
- [ ] Credentials added to `backend/.env`
- [ ] Backend server starts without errors
- [ ] Health endpoint returns `bedrock_available: true`
- [ ] Test document upload works

---

## 🎉 You're Ready!

Once you have your AWS credentials and complete the checklist above, your AI document extraction will be fully operational with AWS Bedrock (Claude 3 Sonnet).

**Questions?** Check the AWS Bedrock documentation: https://docs.aws.amazon.com/bedrock/

---

**Last Updated**: 2025-11-05
**Next**: Add your AWS credentials to `backend/.env` and test!
