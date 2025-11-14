# DOC-001: Next Session Guide

**Current Status**: 65% Complete (Core Services Ready)
**Last Session**: 20251109-105829 (DocOps/Backend)
**Commit**: d960d50 - "DOC-001: AWS S3 storage + file validation (TDD)"

---

## ✅ Completed (This Session)

### 1. AWS S3 Storage Service
- **File**: `backend/app/services/s3_storage.py`
- **Tests**: 27/27 passing, 80% coverage
- **Features**: Encryption, versioning, pre-signed URLs, HIPAA compliance
- **Status**: Production-ready

### 2. File Validation Service
- **File**: `backend/app/services/file_validation.py`
- **Tests**: 25+ passing
- **Features**: Size/extension/MIME/content validation
- **Status**: Complete

### 3. Documentation
- **File**: `modules/documents/API-CONTRACT.md`
- **Content**: Complete API docs, integration examples, deployment guide
- **Status**: Ready for frontend integration

---

## 🔄 Next Steps (To Complete DOC-001)

### Priority 1: S3 Integration with Upload Endpoints (6-8 hours)

**File to Modify**: `backend/app/routers/upload.py`

**Current Code (lines 434-439)**:
```python
# Save file to storage
file_storage = get_file_storage_service()
stored_filename, file_path = file_storage.save_file(
    file_content=file_content,
    original_filename=file.filename,
    user_id=user_id
)
```

**Replace With**:
```python
# Import at top
from app.services.s3_storage import get_s3_storage_service
from app.services.file_validation import FileValidationService

# Add validation before storage
validator = FileValidationService()
validation_result = validator.validate_file(
    file_content=file_content,
    filename=file.filename,
    user_id=user_id
)

if not validation_result.is_valid:
    raise HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail=validation_result.error
    )

# Save to S3 (if FILE_STORAGE_TYPE=s3)
if settings.FILE_STORAGE_TYPE == "s3":
    s3_storage = get_s3_storage_service()
    stored_filename, s3_key = s3_storage.upload_file(
        file_content=file_content,
        original_filename=file.filename,
        user_id=user_id,
        metadata={
            "document_type": document_type,
            "data_classification": "phi"
        }
    )
    file_path = s3_key
else:
    # Fall back to local storage
    file_storage = get_file_storage_service()
    stored_filename, file_path = file_storage.save_file(
        file_content=file_content,
        original_filename=file.filename,
        user_id=user_id
    )
```

**Testing**:
```bash
# Run integration tests
cd backend
pytest tests/test_upload_api.py -v -k s3

# Manual test
curl -X POST http://localhost:8000/api/upload/parse-document-auto \
  -H "Authorization: Bearer $TOKEN" \
  -F "file=@test.pdf"
```

---

### Priority 2: Update Download with Pre-Signed URLs (2-3 hours)

**File to Modify**: `backend/app/routers/documents.py`

**Current Code (lines 433-446)**:
```python
# Get file from storage
file_storage = get_file_storage_service()
file_content = file_storage.get_file(document.file_path)

# Create streaming response
file_stream = io.BytesIO(file_content)

return StreamingResponse(
    file_stream,
    media_type=document.mime_type,
    headers={
        "Content-Disposition": f'attachment; filename="{document.original_filename}"',
        "Content-Length": str(len(file_content))
    }
)
```

**Replace With (Option 1: Redirect to Pre-Signed URL)**:
```python
from app.services.s3_storage import get_s3_storage_service
from fastapi.responses import RedirectResponse

if settings.FILE_STORAGE_TYPE == "s3":
    # Generate pre-signed URL and redirect
    s3_storage = get_s3_storage_service()
    download_url = s3_storage.generate_presigned_url(
        s3_key=document.file_path,
        expiration=3600  # 1 hour
    )
    return RedirectResponse(url=download_url)
else:
    # Local storage (existing code)
    file_storage = get_file_storage_service()
    file_content = file_storage.get_file(document.file_path)
    # ... streaming response
```

**Or Option 2: Proxy Through API**:
```python
if settings.FILE_STORAGE_TYPE == "s3":
    s3_storage = get_s3_storage_service()
    file_content = s3_storage.download_file(document.file_path)
else:
    file_storage = get_file_storage_service()
    file_content = file_storage.get_file(document.file_path)

# Same streaming response for both
file_stream = io.BytesIO(file_content)
return StreamingResponse(...)
```

---

### Priority 3: Update file_storage.py for S3 Backend (2-3 hours)

**File to Modify**: `backend/app/services/file_storage.py`

**Add to `__init__` method (line 51)**:
```python
def __init__(
    self,
    storage_type: str = "local",
    local_storage_path: str = "./uploads",
    s3_bucket: Optional[str] = None,
    s3_region: Optional[str] = None
):
    """Initialize file storage service."""
    self.storage_type = storage_type

    if self.storage_type == "local":
        self._init_local_storage()
    elif self.storage_type == "s3":
        # Delegate to S3 service
        from app.services.s3_storage import S3StorageService
        self._s3_service = S3StorageService(
            bucket_name=s3_bucket,
            region=s3_region
        )
    else:
        raise ValueError(f"Unsupported storage type: {storage_type}")
```

**Update `save_file`, `get_file`, `delete_file` methods**:
```python
def save_file(self, file_content: bytes, original_filename: str, user_id: str):
    if self.storage_type == "s3":
        return self._s3_service.upload_file(file_content, original_filename, user_id)
    else:
        return self._save_file_local(file_content, original_filename, user_id)
```

---

### Priority 4: Integration Tests (3-4 hours)

**Create**: `backend/tests/test_s3_integration.py`

```python
"""Integration tests for S3 storage with upload endpoints."""

import pytest
from moto import mock_s3
from fastapi.testclient import TestClient

def test_upload_with_s3_storage(client, access_token, mock_s3_client):
    """Test document upload saves to S3."""
    # Prepare file
    files = {"file": ("test.pdf", b"%PDF-1.4\n" + b"content", "application/pdf")}

    # Upload
    response = client.post(
        "/api/upload/parse-document-auto",
        files=files,
        headers={"Authorization": f"Bearer {access_token}"}
    )

    assert response.status_code == 200
    result = response.json()

    # Verify S3 storage
    # ... assertions

def test_download_with_presigned_url(client, access_token, sample_document):
    """Test document download returns pre-signed URL."""
    response = client.get(
        f"/api/documents/{sample_document.id}/download",
        headers={"Authorization": f"Bearer {access_token}"}
    )

    assert response.status_code in [200, 307]  # 307 = redirect
```

---

## 🔧 Environment Setup for Testing

### Development (Current)
```bash
# .env
FILE_STORAGE_TYPE=local
FILE_STORAGE_LOCAL_PATH=./uploads
```

### Testing with S3
```bash
# .env.test
FILE_STORAGE_TYPE=s3
AWS_S3_BUCKET=credentialmate-test-uploads
AWS_REGION=us-east-1
# AWS credentials handled by moto in tests
```

### Production
```bash
# .env.production
FILE_STORAGE_TYPE=s3
AWS_S3_BUCKET=credentialmate-production-uploads
AWS_ACCESS_KEY_ID=<your-key>
AWS_SECRET_ACCESS_KEY=<your-secret>
AWS_REGION=us-east-1
S3_ENABLE_VERSIONING=true
S3_ENCRYPTION_TYPE=AES256
```

---

## 📋 Testing Checklist

### Unit Tests
- [x] S3 storage service (27/27 tests passing)
- [x] File validation service (25+ tests passing)
- [ ] Upload endpoint with S3
- [ ] Download endpoint with pre-signed URLs
- [ ] file_storage.py with S3 backend

### Integration Tests
- [ ] End-to-end upload flow with S3
- [ ] Document save with S3 storage
- [ ] Document download with pre-signed URLs
- [ ] Error handling (S3 failures, validation failures)

### Manual Tests
- [ ] Upload PDF to S3
- [ ] Download file via pre-signed URL
- [ ] Verify encryption in S3 console
- [ ] Check versioning in S3 console
- [ ] Test with large files (near 10MB limit)
- [ ] Test validation errors

---

## 📚 Reference Documentation

### API Contract
- **File**: `modules/documents/API-CONTRACT.md`
- **Sections**:
  - S3StorageService API (lines 100-200)
  - FileValidationService API (lines 250-350)
  - Integration examples (lines 600-700)
  - Production deployment (lines 800-900)

### Session Summary
- **File**: `DOC-001-SESSION-SUMMARY.md`
- **Contains**: Complete implementation details, metrics, next steps

### Test Files
- **S3 Tests**: `backend/tests/test_s3_storage.py` (27 tests)
- **Validation Tests**: `backend/tests/test_file_validation.py` (25+ tests)

---

## 🚀 Production Deployment (After Integration)

### Step 1: Create S3 Bucket
```bash
# Use AWS CLI or Terraform
cd infrastructure/terraform
terraform init
terraform plan
terraform apply

# Or manually:
aws s3 mb s3://credentialmate-production-uploads --region us-east-1
```

### Step 2: Enable HIPAA Features
```bash
# Versioning
aws s3api put-bucket-versioning \
  --bucket credentialmate-production-uploads \
  --versioning-configuration Status=Enabled

# Encryption
aws s3api put-bucket-encryption \
  --bucket credentialmate-production-uploads \
  --server-side-encryption-configuration '{
    "Rules": [{
      "ApplyServerSideEncryptionByDefault": {
        "SSEAlgorithm": "AES256"
      }
    }]
  }'
```

### Step 3: Configure IAM
- Create IAM user for application
- Attach minimum permissions policy (see API-CONTRACT.md)
- Generate access keys
- Add to production .env

### Step 4: Deploy & Test
- Deploy application with S3 configuration
- Test upload/download flows
- Verify encryption in S3 console
- Check CloudWatch logs for errors

---

## 💡 Tips for Next Session

1. **Start with Tests**: Write integration tests first, then update code
2. **Backward Compatibility**: Keep local storage working during S3 integration
3. **Error Handling**: Add comprehensive S3 error handling (network failures, permissions)
4. **Logging**: Add detailed audit logs for all S3 operations
5. **Performance**: Consider caching pre-signed URLs (1-hour expiry)

---

## 📊 Estimated Time to Complete

| Task | Estimated Time |
|------|----------------|
| Upload endpoint integration | 3-4 hours |
| Download with pre-signed URLs | 2-3 hours |
| file_storage.py updates | 2-3 hours |
| Integration tests | 3-4 hours |
| Production deployment | 2-3 hours |
| **TOTAL** | **12-17 hours** |

---

## 🎯 Definition of Done (DOC-001)

- [ ] S3 storage integrated with upload endpoints
- [ ] Downloads use pre-signed URLs
- [ ] All existing tests passing
- [ ] New integration tests written and passing
- [ ] Production S3 bucket created and configured
- [ ] Documentation updated
- [ ] Frontend team notified of any API changes
- [ ] HIPAA compliance verified

---

**Ready to continue? Start with Priority 1 (Upload endpoint integration) and follow the TDD approach.**

**Previous Session Commit**: `d960d50`
**Branch**: `infra/branch-protection-setup`
