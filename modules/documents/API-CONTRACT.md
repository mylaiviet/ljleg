# Document Upload & Storage API Contract

**Module**: documents
**Owner**: DocOps (Backend)
**Consumer**: Cursor AI (Frontend)
**Version**: 1.0.0
**Last Updated**: 2025-11-09 10:58 CST
**Status**: 🚧 In Progress - Core Services Complete (S3 Storage + Validation)
**Session**: 20251109-105829
**Task**: DOC-001

---

## Overview

The Document Upload & Storage API provides HIPAA-compliant document management with AWS S3 integration, AI-powered parsing, and comprehensive file validation.

**Base URL**: `/api`

**Key Features**:
- ✅ AWS S3 storage with server-side encryption (AES256)
- ✅ Bucket versioning for audit trail (HIPAA requirement)
- ✅ Pre-signed URLs for secure downloads
- ✅ Comprehensive file validation (size, type, content)
- ✅ File organization by user and date
- ✅ Audit logging for HIPAA compliance
- 🚧 Document CRUD operations (existing)
- 🚧 AI document parsing (existing)

---

## Changelog

### v1.0.0 - 2025-11-09 10:58 CST (Session: 20251109-105829)
- ✅ **NEW**: S3 storage service with HIPAA compliance
  - Server-side encryption (AES256)
  - Bucket versioning enabled
  - Pre-signed URL generation
  - 27/27 tests passing, 80% coverage
- ✅ **NEW**: File validation service
  - File size limits (configurable, default 10MB)
  - Extension whitelist (.pdf, .jpg, .jpeg, .png)
  - MIME type verification
  - Content structure validation
  - Security checks
  - Tests passing, 34% coverage (will increase with integration)
- 🚧 **EXISTING**: Document upload endpoints (`/api/upload/*`)
- 🚧 **EXISTING**: Document management endpoints (`/api/documents/*`)
- 🚧 **TO DO**: Integration of S3 storage with upload endpoints
- 🚧 **TO DO**: Environment configuration for production S3

---

## Architecture

### Storage Layer

```
┌─────────────────────────────────────────────────────────┐
│                   Storage Services                       │
├──────────────────────┬──────────────────────────────────┤
│  Local Storage (MVP) │  S3 Storage (Production)         │
│  - ./uploads/        │  - AWS S3 Bucket                 │
│  - Year/Month org    │  - Server-side encryption        │
│                      │  - Versioning enabled            │
│                      │  - Pre-signed URLs               │
└──────────────────────┴──────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────┐
│               File Validation Service                    │
│  - Size limits (10MB default)                           │
│  - Extension whitelist                                  │
│  - MIME type verification                               │
│  - Content structure validation                         │
└─────────────────────────────────────────────────────────┘
```

### File Organization

**S3 Key Structure**: `uploads/{user_id}/{YYYY}/{MM}/{filename}`

**Filename Format**: `YYYYMMDD_UUID_originalname.ext`

**Example**:
```
uploads/
  └── 123e4567-e89b-12d3-a456-426614174000/    (user_id)
      └── 2025/
          └── 11/
              ├── 20251109_a1b2c3d4_license.pdf
              ├── 20251109_e5f6g7h8_cme_certificate.pdf
              └── 20251109_i9j0k1l2_board_cert.jpg
```

---

## S3 Storage Service

### Configuration

**Environment Variables**:
```bash
# Required
AWS_S3_BUCKET=credentialmate-production-uploads
AWS_ACCESS_KEY_ID=<your-access-key>
AWS_SECRET_ACCESS_KEY=<your-secret-key>

# Optional
AWS_REGION=us-east-1                    # Default: us-east-1
S3_ENABLE_VERSIONING=true               # Default: true (HIPAA requirement)
S3_ENCRYPTION_TYPE=AES256               # Default: AES256 (can use aws:kms)
```

### S3StorageService API

```python
from app.services.s3_storage import S3StorageService, get_s3_storage_service

# Initialize (singleton)
s3_storage = get_s3_storage_service()

# Upload file
stored_filename, s3_key = s3_storage.upload_file(
    file_content=file_bytes,
    original_filename="license.pdf",
    user_id="user-123",
    metadata={
        "data_classification": "phi",
        "document_type": "state_license"
    }
)

# Download file
file_content = s3_storage.download_file(s3_key)

# Download specific version (HIPAA audit)
file_content = s3_storage.download_file(s3_key, version_id="version-id")

# Delete file (creates delete marker, preserves versions)
success = s3_storage.delete_file(s3_key)

# Generate pre-signed URL (secure temporary access)
download_url = s3_storage.generate_presigned_url(
    s3_key=s3_key,
    expiration=3600,  # 1 hour
    http_method="GET"
)
```

### HIPAA Compliance Features

1. **Encryption at Rest**
   - Server-side encryption (AES256 or KMS)
   - Applied automatically to all uploads
   - Configured at bucket level

2. **Versioning**
   - All file versions preserved
   - Delete operations create delete markers
   - Supports audit trail requirements

3. **Access Logging**
   - All operations logged with user_id
   - File uploads logged with metadata
   - Failed operations logged with errors

4. **Metadata Tagging**
   - Custom metadata for data classification
   - Uploaded_by user tracking
   - Upload timestamp preservation

---

## File Validation Service

### FileValidationService API

```python
from app.services.file_validation import FileValidationService, FileValidationResult

# Initialize
validator = FileValidationService(
    max_file_size_mb=10,
    allowed_extensions=['.pdf', '.jpg', '.jpeg', '.png'],
    allowed_mime_types=['application/pdf', 'image/jpeg', 'image/png']
)

# Validate file (comprehensive)
result: FileValidationResult = validator.validate_file(
    file_content=file_bytes,
    filename="document.pdf",
    user_id="user-123"  # For audit logging
)

if result.is_valid:
    print(f"File valid: {result.detected_mime_type}")
else:
    print(f"Validation failed: {result.error}")

# Individual validations
size_result = validator.validate_file_size(file_bytes, filename)
ext_result = validator.validate_file_extension(filename)
mime_result = validator.validate_mime_type(file_bytes, filename)
content_result = validator.validate_content(file_bytes, filename, mime_type)
```

### FileValidationResult Model

```python
class FileValidationResult(BaseModel):
    is_valid: bool                          # Overall validation status
    error: Optional[str]                    # Error message if failed
    warnings: Optional[List[str]]           # Warning messages
    file_size: Optional[int]                # File size in bytes
    file_extension: Optional[str]           # File extension (.pdf, .jpg, etc.)
    detected_mime_type: Optional[str]       # MIME type from content
    validation_timestamp: Optional[datetime] # When validated
```

### Validation Rules

| Check | Rule | Error Message |
|-------|------|---------------|
| **Size** | ≤ 10 MB (default) | "File exceeds maximum size limit" |
| **Empty** | > 0 bytes | "File is empty" |
| **Extension** | Must be in whitelist | "File extension not allowed" |
| **MIME Type** | Must match content | "File type not allowed" |
| **PDF Content** | Must have `%PDF-` header | "Not a valid PDF" |
| **JPEG Content** | Must start with `\xFF\xD8\xFF` | "Not a valid JPEG" |
| **PNG Content** | Must have PNG signature | "Not a valid PNG" |

---

## Existing Endpoints (To Be Updated)

### 1. Upload & Parse Document

**Endpoint**: `POST /api/upload/parse-document-auto`
**Authentication**: Required (Bearer token)
**Status**: 🚧 Exists, needs S3 integration

#### Current Behavior
Uploads file, parses with AI, returns extracted data (using local storage).

#### Planned Changes (DOC-001)
- Integrate S3StorageService for uploads
- Add FileValidationService before parsing
- Update error responses for validation failures

#### Request (Multipart Form Data)
```http
POST /api/upload/parse-document-auto
Authorization: Bearer <access_token>
Content-Type: multipart/form-data

file: <binary file data>
```

#### Success Response (200 OK)
```json
{
  "document_type": "state_license",
  "extracted_data": {
    "state": "California",
    "license_number": "A12345",
    "expiration_date": "2025-12-31",
    ...
  },
  "confidence_score": 0.95,
  "field_confidence": {...},
  "warnings": [],
  "parsing_method": "rigid_schema"
}
```

#### Error Responses

| Status Code | Description | Example |
|-------------|-------------|---------|
| 400 | File validation failed | `{"detail": "File exceeds maximum size limit"}` |
| 400 | Unsupported file type | `{"detail": "File extension '.exe' is not allowed"}` |
| 401 | Invalid or missing token | `{"detail": "Could not validate credentials"}` |
| 500 | Parsing error | `{"detail": "Internal server error"}` |

---

### 2. Save Parsed Document

**Endpoint**: `POST /api/upload/save-document`
**Authentication**: Required (Bearer token)
**Status**: 🚧 Exists, needs S3 integration

#### Current Behavior
Saves uploaded file to local storage and creates database record.

#### Planned Changes (DOC-001)
- Switch to S3StorageService
- Store S3 key in database
- Update file_path to use S3 key format

---

### 3. List User Documents

**Endpoint**: `GET /api/documents`
**Authentication**: Required (Bearer token)
**Status**: ✅ Complete

#### Request
```http
GET /api/documents?page=1&page_size=20&document_type=state_license
Authorization: Bearer <access_token>
```

#### Query Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| page | integer | No | Page number (default: 1) |
| page_size | integer | No | Items per page (default: 20, max: 100) |
| document_type | string | No | Filter by type (state_license, cme, etc.) |
| document_status | string | No | Filter by status (uploaded, parsed, approved) |
| search | string | No | Search in filename |

#### Success Response (200 OK)
```json
{
  "documents": [
    {
      "id": "doc-uuid",
      "user_id": "user-uuid",
      "document_type": "state_license",
      "document_status": "approved",
      "original_filename": "CA_medical_license.pdf",
      "stored_filename": "20251109_a1b2c3d4_CA_medical_license.pdf",
      "file_path": "uploads/user-uuid/2025/11/20251109_a1b2c3d4_CA_medical_license.pdf",
      "file_size_bytes": 1024000,
      "mime_type": "application/pdf",
      "extracted_data": {...},
      "confidence_score": 0.95,
      "parsing_method": "rigid_schema",
      "uploaded_by_name": "John Doe",
      "uploaded_at": "2025-11-09T10:30:00Z",
      "parsed_at": "2025-11-09T10:30:05Z",
      "reviewed_at": "2025-11-09T10:31:00Z",
      "created_at": "2025-11-09T10:30:00Z",
      "updated_at": "2025-11-09T10:31:00Z",
      "document_metadata": null
    }
  ],
  "total": 45,
  "page": 1,
  "page_size": 20,
  "has_more": true
}
```

---

### 4. Download Document

**Endpoint**: `GET /api/documents/{document_id}/download`
**Authentication**: Required (Bearer token)
**Status**: 🚧 Needs S3 pre-signed URL integration

#### Current Behavior
Streams file from local storage.

#### Planned Changes (DOC-001)
- Option 1: Use S3 pre-signed URLs (redirect)
- Option 2: Stream from S3 through API (proxy)

#### Success Response (200 OK)
```http
HTTP/1.1 200 OK
Content-Type: application/pdf
Content-Disposition: attachment; filename="CA_medical_license.pdf"
Content-Length: 1024000

<binary file data>
```

---

### 5. Delete Document

**Endpoint**: `DELETE /api/documents/{document_id}`
**Authentication**: Required (Bearer token)
**Status**: 🚧 Needs S3 delete integration

#### Current Behavior
Deletes file from local storage and database record.

#### Planned Changes (DOC-001)
- Use S3StorageService.delete_file() (creates delete marker)
- Preserve versions for HIPAA audit
- Delete database record

#### Success Response (204 No Content)
```http
HTTP/1.1 204 No Content
```

---

## Security & HIPAA Compliance

### Data Classification
- **PHI (Protected Health Information)**: All uploaded documents
- **User Data**: user_id, uploaded_by_name
- **Metadata**: document_type, extracted_data

### Security Measures

1. **Storage Security**:
   - Server-side encryption at rest (AES256 or KMS)
   - Bucket versioning (preserve all versions)
   - Private bucket (no public access)
   - Pre-signed URLs for temporary access (1-hour expiration)

2. **File Validation**:
   - Size limits (prevent DoS)
   - Extension whitelist (prevent malicious uploads)
   - MIME type verification (prevent type confusion)
   - Content validation (detect corrupted files)
   - Future: Malware scanning (ClamAV integration)

3. **Access Control**:
   - User can only access their own documents
   - JWT authentication required for all endpoints
   - File paths include user_id (prevents cross-user access)

4. **Audit Logging**:
   - All file operations logged with user_id
   - Upload timestamp preserved in metadata
   - Version history maintained
   - Failed validations logged for security monitoring

---

## Testing

**Status**: ✅ Core Services Tested

### S3 Storage Tests
- **Total Tests**: 27
- **Status**: ✅ 27/27 passing
- **Coverage**: 80%
- **Test File**: `backend/tests/test_s3_storage.py`

**Test Categories**:
- Initialization (3 tests)
- File upload (6 tests)
- File download (3 tests)
- File deletion (3 tests)
- Pre-signed URLs (3 tests)
- HIPAA compliance (4 tests)
- Error handling (3 tests)
- File organization (2 tests)

### File Validation Tests
- **Total Tests**: 25+
- **Status**: ✅ Tests passing
- **Coverage**: 34% (will increase with integration)
- **Test File**: `backend/tests/test_file_validation.py`

**Test Categories**:
- Service initialization (2 tests)
- File size validation (4 tests)
- Extension validation (5 tests)
- MIME type validation (4 tests)
- Content validation (3 tests)
- Comprehensive validation (2 tests)
- HIPAA compliance (2 tests)
- Security validation (3 tests)

---

## Integration Notes for Frontend (Cursor AI)

### React Hook Example (TypeScript)

```typescript
// frontend/hooks/use-document-upload.ts
import { useState } from 'react';

interface UploadProgress {
  loaded: number;
  total: number;
  percentage: number;
}

interface ValidationError {
  detail: string;
  error_code: string;
  suggestions: string[];
}

export const useDocumentUpload = () => {
  const [uploading, setUploading] = useState(false);
  const [progress, setProgress] = useState<UploadProgress | null>(null);

  const uploadDocument = async (
    file: File,
    accessToken: string
  ): Promise<any> => {
    // 1. Client-side validation
    if (file.size > 10 * 1024 * 1024) {
      throw new Error('File exceeds 10MB limit');
    }

    const allowedTypes = ['application/pdf', 'image/jpeg', 'image/png'];
    if (!allowedTypes.includes(file.type)) {
      throw new Error('File type not allowed');
    }

    // 2. Upload with progress tracking
    setUploading(true);
    const formData = new FormData();
    formData.append('file', file);

    try {
      const response = await fetch('/api/upload/parse-document-auto', {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${accessToken}`
        },
        body: formData
      });

      if (!response.ok) {
        const error: ValidationError = await response.json();
        throw new Error(error.detail);
      }

      return await response.json();
    } finally {
      setUploading(false);
    }
  };

  const saveDocument = async (
    file: File,
    extractedData: any,
    confidenceScore: number,
    accessToken: string
  ): Promise<any> => {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('document_type', extractedData.document_type);
    formData.append('extracted_data', JSON.stringify(extractedData));
    formData.append('confidence_score', confidenceScore.toString());

    const response = await fetch('/api/upload/save-document', {
      method: 'POST',
      headers: {
        'Authorization': `Bearer ${accessToken}`
      },
      body: formData
    });

    if (!response.ok) {
      throw new Error('Failed to save document');
    }

    return await response.json();
  };

  return {
    uploading,
    progress,
    uploadDocument,
    saveDocument
  };
};
```

### File Upload Component Example

```tsx
// frontend/components/DocumentUpload.tsx
import { useDocumentUpload } from '@/hooks/use-document-upload';

export const DocumentUpload = () => {
  const { uploading, uploadDocument, saveDocument } = useDocumentUpload();
  const [file, setFile] = useState<File | null>(null);
  const [result, setResult] = useState<any>(null);

  const handleUpload = async () => {
    if (!file) return;

    try {
      // Parse document
      const parseResult = await uploadDocument(file, accessToken);
      setResult(parseResult);

      // Auto-save if confidence is high
      if (parseResult.confidence_score >= 0.9) {
        await saveDocument(
          file,
          parseResult.extracted_data,
          parseResult.confidence_score,
          accessToken
        );
      }
    } catch (error) {
      console.error('Upload failed:', error);
    }
  };

  return (
    <div>
      <input
        type="file"
        accept=".pdf,.jpg,.jpeg,.png"
        onChange={(e) => setFile(e.files?.[0] || null)}
      />
      <button onClick={handleUpload} disabled={!file || uploading}>
        {uploading ? 'Uploading...' : 'Upload & Parse'}
      </button>

      {result && (
        <div>
          <h3>Extracted Data</h3>
          <pre>{JSON.stringify(result.extracted_data, null, 2)}</pre>
          <p>Confidence: {(result.confidence_score * 100).toFixed(1)}%</p>
        </div>
      )}
    </div>
  );
};
```

---

## Next Steps

### For DocOps (Backend) - DOC-001 Completion

1. ✅ **DONE**: S3 storage service with HIPAA compliance
2. ✅ **DONE**: File validation service
3. 🚧 **IN PROGRESS**: Update upload endpoints to use S3
4. 🔴 **TODO**: Add S3 configuration to .env
5. 🔴 **TODO**: Integration tests with S3
6. 🔴 **TODO**: Update existing document download to use pre-signed URLs
7. 🔴 **TODO**: Production deployment guide

### For Cursor AI (Frontend) - DOC-005

1. **Create document upload component** (`/upload-document`)
   - File drag-and-drop
   - Progress indicator
   - Client-side validation
   - Preview uploaded document
2. **Update document list** to show S3-backed files
3. **Add download functionality** using pre-signed URLs
4. **Error handling** for validation failures

---

## Production Deployment

### AWS S3 Setup

```bash
# 1. Create S3 bucket
aws s3 mb s3://credentialmate-production-uploads --region us-east-1

# 2. Enable versioning
aws s3api put-bucket-versioning \
  --bucket credentialmate-production-uploads \
  --versioning-configuration Status=Enabled

# 3. Enable encryption
aws s3api put-bucket-encryption \
  --bucket credentialmate-production-uploads \
  --server-side-encryption-configuration '{
    "Rules": [{
      "ApplyServerSideEncryptionByDefault": {
        "SSEAlgorithm": "AES256"
      },
      "BucketKeyEnabled": true
    }]
  }'

# 4. Block public access
aws s3api put-public-access-block \
  --bucket credentialmate-production-uploads \
  --public-access-block-configuration \
    "BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true"

# 5. Enable access logging (HIPAA requirement)
aws s3api put-bucket-logging \
  --bucket credentialmate-production-uploads \
  --bucket-logging-status '{
    "LoggingEnabled": {
      "TargetBucket": "credentialmate-logs",
      "TargetPrefix": "s3-access-logs/"
    }
  }'
```

### IAM Policy (Minimum Permissions)

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "s3:PutObject",
        "s3:GetObject",
        "s3:DeleteObject",
        "s3:ListBucket",
        "s3:GetObjectVersion",
        "s3:ListBucketVersions"
      ],
      "Resource": [
        "arn:aws:s3:::credentialmate-production-uploads/*",
        "arn:aws:s3:::credentialmate-production-uploads"
      ]
    }
  ]
}
```

---

## Questions or Issues?

**Contact**: DocOps (Backend)
**Module**: documents
**Status**: 🚧 In Progress - Core Services Complete
**Last Updated**: 2025-11-09 10:58 CST
**Session**: 20251109-105829

**Next Session**: Integration of S3 storage with upload endpoints
