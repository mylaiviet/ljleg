# Mock Parsing Data Disabled - Configuration Summary

**Date:** 2025-11-11
**Change:** Disabled mock document parsing data in both local and Docker environments

## What Changed

Mock data for **document parsing** has been permanently disabled in both environments. The application will now use **real AWS Bedrock AI** for parsing medical documents (licenses, CME certificates, etc.).

### Mock User Data (UNCHANGED)
- Test users and seed data remain available for development
- Authentication and user management still work with test accounts
- Only **parsing AI responses** are affected by this change

---

## Changes Made

### 1. Docker Environment (`docker-compose.yml`)

**Before:**
```yaml
# AWS (for future features)
AWS_REGION: us-east-1

# Document Parsing
USE_MOCK_DOCUMENT_PARSER: "true"
```

**After:**
```yaml
# AWS Configuration (for AI document parsing)
AWS_REGION: us-east-1
AWS_ACCESS_KEY_ID: ${AWS_ACCESS_KEY_ID}
AWS_SECRET_ACCESS_KEY: ${AWS_SECRET_ACCESS_KEY}
AWS_S3_BUCKET: ${AWS_S3_BUCKET:-credentialmate-production-uploads}

# Document Parsing - Use real AWS Bedrock (mock disabled)
USE_MOCK_DOCUMENT_PARSER: "false"
```

### 2. Root `.env` File (NEW)

Created `.env` at project root with AWS credentials for Docker Compose:

```bash
# CredentialMate Root Environment Configuration
# These variables are used by docker-compose.yml

# AWS Configuration (for AI document parsing with AWS Bedrock)
AWS_REGION=us-east-1
AWS_ACCESS_KEY_ID=[REDACTED-AWS-ACCESS-KEY-ID]
AWS_SECRET_ACCESS_KEY=[REDACTED-AWS-SECRET-ACCESS-KEY]
AWS_S3_BUCKET=credentialmate-production-uploads
```

### 3. Backend `.env` (VERIFIED - No Changes Needed)

```bash
# Already correctly configured:
USE_MOCK_DOCUMENT_PARSER=false
AWS_REGION=us-east-1
AWS_ACCESS_KEY_ID=[REDACTED-AWS-ACCESS-KEY-ID]
AWS_SECRET_ACCESS_KEY=[REDACTED-AWS-SECRET-ACCESS-KEY]
AWS_S3_BUCKET=credentialmate-production-uploads
```

---

## Verification Results

### Local Development Environment ✅
```
DocumentParserService Configuration:
  USE_MOCK env var: false
  USE_MOCK parsed: False

Parser initialized:
  parser.use_mock: False
  parser.bedrock_runtime: SET
  parser.aws_region: us-east-1

[PASS] Mock mode is DISABLED - parsing will use real AWS Bedrock
```

### Docker Environment ✅
```
Docker Compose Config:
  USE_MOCK_DOCUMENT_PARSER: "false"
  AWS_REGION: us-east-1
  AWS_ACCESS_KEY_ID: [REDACTED-AWS-ACCESS-KEY-ID]
  AWS_SECRET_ACCESS_KEY: [REDACTED-AWS-SECRET-ACCESS-KEY]
```

---

## How It Works

### Code Flow

1. **Environment Variable Check** ([upload.py:44](backend/app/routers/upload.py#L44))
   ```python
   USE_MOCK_PARSER = os.getenv("USE_MOCK_DOCUMENT_PARSER", "false").lower() == "true"
   ```

2. **Parser Initialization** ([upload.py:47-50](backend/app/routers/upload.py#L47-L50))
   ```python
   document_parser = DocumentParserService(
       aws_region=AWS_REGION,
       use_mock=USE_MOCK_PARSER  # Now False
   )
   ```

3. **Parsing Logic** ([document_parser.py:195-196](backend/app/services/document_parser.py#L195-L196))
   ```python
   # Mock mode for testing
   if self.use_mock:
       return self._mock_license_response(start_time)  # SKIPPED NOW

   # Real AWS Bedrock parsing happens here ✅
   ```

### Fallback Mechanism (Still Active)

If boto3 fails to initialize or AWS credentials are invalid, the system will automatically fall back to mock mode with a warning:

```python
# backend/app/services/document_parser.py:116-118
if not use_mock and BEDROCK_AVAILABLE:
    self.bedrock_runtime = boto3.client(...)
else:
    self.bedrock_runtime = None
    if not use_mock:
        logger.warning("Bedrock client not initialized. Using mock mode.")
        self.use_mock = True  # Auto-fallback
```

**This is intentional** to prevent complete failure if AWS has issues.

---

## Testing

### Test Real Parsing (Local Dev)
```bash
cd backend
python -c "
from dotenv import load_dotenv
load_dotenv()
from app.services.document_parser import DocumentParserService
import os

parser = DocumentParserService(
    aws_region=os.getenv('AWS_REGION', 'us-east-1'),
    use_mock=False
)

print(f'Mock mode: {parser.use_mock}')
print(f'Bedrock available: {parser.bedrock_runtime is not None}')
"
```

### Test Real Parsing (Docker)
```bash
# Start services
docker-compose up -d backend

# Check logs for confirmation
docker-compose logs backend | grep -i "mock"

# Should see: mock_mode=False in health check endpoint
curl http://localhost:8000/api/upload/health
```

---

## Production Deployment

### For EC2 Deployment

When deploying to EC2, ensure:

1. **Environment variables are set** in the deployment script or EC2 instance
2. **IAM role** has permissions for:
   - AWS Bedrock (model invocation)
   - S3 (file storage)
3. **USE_MOCK_DOCUMENT_PARSER=false** in production `.env`

### AWS Permissions Required

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "bedrock:InvokeModel",
        "bedrock:InvokeModelWithResponseStream"
      ],
      "Resource": [
        "arn:aws:bedrock:us-east-1::foundation-model/anthropic.claude-3-sonnet-20240229-v1:0",
        "arn:aws:bedrock:us-east-1::foundation-model/anthropic.claude-3-haiku-20240307-v1:0"
      ]
    },
    {
      "Effect": "Allow",
      "Action": [
        "s3:PutObject",
        "s3:GetObject",
        "s3:DeleteObject"
      ],
      "Resource": "arn:aws:s3:::credentialmate-production-uploads/*"
    }
  ]
}
```

---

## Cost Impact

With mock data disabled, every document upload will call AWS Bedrock:

### Estimated Costs (November 2024 pricing)

| Model | Operation | Cost per 1K tokens |
|-------|-----------|-------------------|
| Claude 3 Haiku | Input | $0.00025 |
| Claude 3 Haiku | Output | $0.00125 |
| Claude 3 Sonnet | Input | $0.003 |
| Claude 3 Sonnet | Output | $0.015 |

**Typical document parse:**
- Classification (Haiku): ~$0.002 per document
- Extraction (Sonnet): ~$0.015 per document
- **Total: ~$0.02 per document**

For 1,000 documents/month: **~$20/month**

---

## Rollback Instructions

If you need to re-enable mock data:

### Local Development
```bash
# In backend/.env
USE_MOCK_DOCUMENT_PARSER=true
```

### Docker
```bash
# In docker-compose.yml
USE_MOCK_DOCUMENT_PARSER: "true"

# Restart services
docker-compose down
docker-compose up -d
```

---

## Related Files

- [docker-compose.yml](docker-compose.yml) - Docker environment configuration
- [.env](.env) - Root environment file (for Docker Compose)
- [backend/.env](backend/.env) - Backend environment file (for local dev)
- [backend/app/routers/upload.py](backend/app/routers/upload.py) - Upload endpoint with parser initialization
- [backend/app/services/document_parser.py](backend/app/services/document_parser.py) - Document parsing service
- [verify_parsing_config.py](verify_parsing_config.py) - Configuration verification script

---

## Questions?

If you see mock data appearing after this change:

1. **Check logs** for "Using mock mode" warning
2. **Verify AWS credentials** are valid
3. **Check boto3** is installed: `pip install boto3`
4. **Run verification**: `cd backend && python ../verify_parsing_config.py`
5. **Check health endpoint**: `curl http://localhost:8000/api/upload/health | jq .mock_mode`

Expected response: `"mock_mode": false`
