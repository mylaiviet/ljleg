# Document Upload API Contract

**Module**: upload
**Version**: 1.0.0
**Status**: Production Ready
**Author**: Claude Code
**Last Updated**: 2025-11-05

---

## Overview

The Document Upload API provides AI-powered document parsing for medical licenses and CME certificates using AWS Bedrock (Claude 3). Upload a PDF, JPG, or PNG document and receive structured, validated data ready for form auto-population.

**Key Features**:
- 🤖 AI-powered extraction (AWS Bedrock Claude 3 Sonnet)
- 📄 Supports PDF, JPG, PNG (max 10MB)
- 🔒 HIPAA compliant (AWS BAA required)
- 🎯 High accuracy with confidence scores
- ⚡ Fast processing (3-10 seconds typical)
- 📊 Per-field confidence scores
- ⚠️ Intelligent warnings for low-confidence fields

---

## Endpoints

### 1. Parse Document (POST /api/upload/parse-document)

Upload and parse a medical document with AI.

**Authentication**: Required (JWT Bearer token)

**Request**:
```http
POST /api/upload/parse-document
Content-Type: multipart/form-data
Authorization: Bearer {access_token}

--boundary
Content-Disposition: form-data; name="file"; filename="license.pdf"
Content-Type: application/pdf

[binary file content]
--boundary
Content-Disposition: form-data; name="document_type"

license
--boundary--
```

**Form Fields**:
- `file` (required): Document file (PDF, JPG, PNG, max 10MB)
- `document_type` (required): Either "license" or "cme_certificate"

**Response (License)**:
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
    "renewal_cycle_months": 24,
    "provider_name": "Dr. Jane Smith",
    "npi": "1234567890",
    "metadata": {
      "specialty": "Internal Medicine",
      "board_certified": true
    },
    "confidence_score": 0.95,
    "field_confidence": {
      "state": 0.99,
      "license_type": 0.98,
      "license_number": 0.97,
      "expiration_date": 0.92
    }
  },
  "cme_data": null,
  "error": null,
  "warnings": [],
  "processing_time_seconds": 5.2,
  "ai_model_used": "anthropic.claude-3-sonnet-20240229-v1:0"
}
```

**Response (CME Certificate)**:
```json
{
  "success": true,
  "document_type": "cme_certificate",
  "license_data": null,
  "cme_data": {
    "title": "Advanced Cardiology Update 2024",
    "credits": 10.0,
    "completion_date": "2024-03-15",
    "activity_type": "Conference",
    "category": "Category 1",
    "provider": "American College of Cardiology",
    "state": "CA",
    "certificate_number": "ACC-2024-12345",
    "metadata": {
      "topics": ["Cardiology", "Heart Failure", "ECG"],
      "hours": 10.0
    },
    "confidence_score": 0.93,
    "field_confidence": {
      "title": 0.98,
      "credits": 0.95,
      "completion_date": 0.90,
      "provider": 0.88
    }
  },
  "error": null,
  "warnings": ["Low confidence in 'provider' field. Please verify."],
  "processing_time_seconds": 6.8,
  "ai_model_used": "anthropic.claude-3-sonnet-20240229-v1:0"
}
```

**Error Response (400 Bad Request)**:
```json
{
  "detail": {
    "detail": "File too large. Maximum size: 10MB",
    "error_code": "FILE_TOO_LARGE",
    "suggestions": [
      "Compress your PDF file",
      "Use a lower resolution image",
      "Split multi-page documents"
    ]
  }
}
```

**Status Codes**:
- `200 OK`: Document parsed successfully (check `success` field in response)
- `400 Bad Request`: Invalid file type, file too large, or missing parameters
- `401 Unauthorized`: Missing or invalid authentication token
- `500 Internal Server Error`: Unexpected server error

---

### 2. Get Supported Formats (GET /api/upload/supported-formats)

Get information about supported file formats and limits.

**Authentication**: Not required

**Response**:
```json
{
  "supported_extensions": [".pdf", ".jpg", ".jpeg", ".png"],
  "max_file_size_mb": 10,
  "max_file_size_bytes": 10485760,
  "document_types": ["license", "cme_certificate"],
  "ai_model": "anthropic.claude-3-sonnet-20240229-v1:0",
  "mock_mode": false
}
```

---

### 3. Health Check (GET /api/upload/health)

Check if the upload service is operational.

**Authentication**: Not required

**Response**:
```json
{
  "status": "healthy",
  "service": "document_upload",
  "bedrock_available": true,
  "mock_mode": false
}
```

---

## Data Models

### ParsedLicenseData

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `state` | string | Yes | 2-letter US state code (e.g., "CA") |
| `license_type` | string | Yes | License type (e.g., "MD", "DO", "NP") |
| `license_number` | string | Yes | License number |
| `issue_date` | date | No | License issue date (YYYY-MM-DD) |
| `expiration_date` | date | No | License expiration date (YYYY-MM-DD) |
| `renewal_cycle_months` | integer | No | Renewal cycle in months |
| `provider_name` | string | No | Provider name from document |
| `npi` | string | No | National Provider Identifier |
| `metadata` | object | Yes | Additional extracted data |
| `confidence_score` | float | Yes | Overall confidence (0.0-1.0) |
| `field_confidence` | object | Yes | Per-field confidence scores |

### ParsedCMEData

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `title` | string | Yes | CME activity title |
| `credits` | float | Yes | CME credits earned (≥0) |
| `completion_date` | date | Yes | Completion date (YYYY-MM-DD) |
| `activity_type` | string | No | Activity type (e.g., "Conference") |
| `category` | string | No | CME category (e.g., "Category 1") |
| `provider` | string | No | CME provider organization |
| `state` | string | No | State for which credits apply |
| `certificate_number` | string | No | Certificate number |
| `metadata` | object | Yes | Additional extracted data |
| `confidence_score` | float | Yes | Overall confidence (0.0-1.0) |
| `field_confidence` | object | Yes | Per-field confidence scores |

---

## Frontend Integration

### React Hook Example

```typescript
// frontend/hooks/use-document-upload.ts
import { useMutation } from '@tanstack/react-query'
import { fetchApi } from '@/lib/api'

interface UploadDocumentParams {
  file: File
  documentType: 'license' | 'cme_certificate'
}

export function useDocumentUpload() {
  const uploadMutation = useMutation({
    mutationFn: async ({ file, documentType }: UploadDocumentParams) => {
      const formData = new FormData()
      formData.append('file', file)
      formData.append('document_type', documentType)

      // Don't set Content-Type header - browser will set multipart/form-data
      return fetchApi('/api/upload/parse-document', {
        method: 'POST',
        body: formData,
        // Important: omit headers to let browser set Content-Type with boundary
      })
    }
  })

  return {
    uploadDocument: uploadMutation.mutate,
    uploadAsync: uploadMutation.mutateAsync,
    isUploading: uploadMutation.isPending,
    error: uploadMutation.error,
    data: uploadMutation.data,
  }
}
```

### Component Example

```typescript
// frontend/components/upload/document-upload.tsx
import { useDocumentUpload } from '@/hooks/use-document-upload'

export function DocumentUpload({ onSuccess }: { onSuccess: (data: any) => void }) {
  const { uploadDocument, isUploading, error, data } = useDocumentUpload()

  const handleFileChange = (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0]
    if (!file) return

    uploadDocument(
      { file, documentType: 'license' },
      {
        onSuccess: (response) => {
          if (response.success && response.license_data) {
            onSuccess(response.license_data)
          }
        }
      }
    )
  }

  return (
    <div>
      <input
        type="file"
        accept=".pdf,.jpg,.jpeg,.png"
        onChange={handleFileChange}
        disabled={isUploading}
      />
      {isUploading && <p>Parsing document with AI...</p>}
      {error && <p>Error: {error.message}</p>}
      {data?.success && <p>Confidence: {(data.license_data.confidence_score * 100).toFixed(0)}%</p>}
    </div>
  )
}
```

---

## Business Logic

### AI Extraction Process

1. **File Validation**:
   - Check file size (≤10MB)
   - Check file extension (.pdf, .jpg, .jpeg, .png)
   - Check file content is not empty

2. **AI Processing**:
   - Convert file to base64
   - Send to AWS Bedrock Claude 3 Sonnet
   - Provide structured extraction prompt
   - Parse JSON response

3. **Data Validation**:
   - Validate extracted fields with Pydantic
   - Calculate confidence scores
   - Generate warnings for low-confidence fields

4. **Response Generation**:
   - Return structured data
   - Include confidence scores
   - Include processing time
   - Include warnings

### Confidence Scores

- **0.9-1.0**: Very high confidence - data is highly reliable
- **0.7-0.9**: Good confidence - data is likely correct
- **0.5-0.7**: Moderate confidence - user should verify
- **0.0-0.5**: Low confidence - high risk of error

**Warnings generated when**:
- Overall confidence < 0.7
- Any field confidence < 0.6

### Mock Mode

For development/testing without AWS credentials:
```bash
# backend/.env
USE_MOCK_DOCUMENT_PARSER=true
```

Mock responses return realistic sample data with high confidence scores.

---

## Security & HIPAA Compliance

### HIPAA Requirements

✅ **BAA Required**: AWS Bedrock requires Business Associate Agreement
✅ **No Data Retention**: Claude 3 does not retain input/output data
✅ **Audit Logging**: All requests logged with user ID and timestamp
✅ **Encryption in Transit**: TLS 1.2+ for all API calls
✅ **Encryption at Rest**: Files not stored, processed in memory only
✅ **Access Control**: JWT authentication required

### Security Best Practices

1. **Authentication**: All upload endpoints require valid JWT token
2. **File Size Limits**: 10MB max to prevent DoS attacks
3. **File Type Validation**: Only allow PDF, JPG, PNG
4. **Error Handling**: No PHI in error messages
5. **Audit Trail**: Log all upload attempts with user ID

---

## Error Codes

| Code | HTTP Status | Description | Suggested Action |
|------|-------------|-------------|------------------|
| `FILE_TOO_LARGE` | 400 | File exceeds 10MB | Compress file or split document |
| `UNSUPPORTED_FILE_TYPE` | 400 | Invalid file extension | Convert to PDF, JPG, or PNG |
| `MISSING_FILENAME` | 400 | No filename provided | Ensure file has valid name |
| `INTERNAL_ERROR` | 500 | Unexpected server error | Retry or contact support |

---

## Testing

### Manual Testing

```bash
# Test license upload
curl -X POST http://localhost:8000/api/upload/parse-document \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -F "file=@license.pdf" \
  -F "document_type=license"

# Test CME certificate upload
curl -X POST http://localhost:8000/api/upload/parse-document \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -F "file=@cme_cert.pdf" \
  -F "document_type=cme_certificate"

# Get supported formats
curl http://localhost:8000/api/upload/supported-formats

# Health check
curl http://localhost:8000/api/upload/health
```

### Integration Tests

See `backend/tests/test_upload.py` for comprehensive test suite (20+ tests).

---

## Performance

**Typical Processing Times**:
- PDF (1-2 pages): 3-5 seconds
- PDF (3-5 pages): 5-8 seconds
- JPG/PNG (high res): 2-4 seconds
- JPG/PNG (low res): 1-3 seconds

**Optimization Tips**:
- Use compressed PDFs
- Use lower resolution images when possible
- Consider using Haiku model for faster processing (lower accuracy)

---

## Roadmap

### v1.1 (Future)
- [ ] Multi-page PDF support (extract all licenses)
- [ ] Batch upload (multiple documents at once)
- [ ] Document storage (optional, requires S3)
- [ ] OCR preprocessing for scanned documents
- [ ] Support for additional document types (DEA, malpractice insurance)

---

## Support

**Questions?**
- Check this API contract first
- Review `backend/app/services/document_parser.py` for implementation
- Check `backend/tests/test_upload.py` for examples

**Issues?**
- Log in `.orchestration/ISSUES_LOG.md`
- Check for similar issues first

---

**Version History**:
- v1.0.0 (2025-11-05): Initial release with license and CME parsing
