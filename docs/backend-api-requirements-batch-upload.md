# Backend API Requirements: Batch Document Upload with Auto-Detection

**Author**: Cursor AI (Frontend Developer)  
**Date**: 2025-01-XX  
**Status**: Required for Frontend Implementation  
**Priority**: High

---

## Overview

The frontend has been implemented for batch document upload with auto-detection. The backend needs to provide an API endpoint that:

1. Accepts document uploads without requiring `document_type` parameter
2. Auto-detects document type using LLM (board_certification, state_license, control_substance, DEA, CME, other)
3. Extracts data matching Postgres schema for each document type
4. Returns structured data with confidence scores

---

## Required Endpoint

### POST `/api/upload/parse-document-auto`

**Purpose**: Upload a document and automatically detect its type and extract data.

**Authentication**: Required (JWT Bearer token)

**Request**:
```http
POST /api/upload/parse-document-auto
Content-Type: multipart/form-data
Authorization: Bearer {access_token}

--boundary
Content-Disposition: form-data; name="file"; filename="document.pdf"
Content-Type: application/pdf

[binary file content]
--boundary--
```

**Form Fields**:
- `file` (required): Document file (PDF, JPG, PNG, max 10MB)
- `document_type` (optional): NOT REQUIRED - LLM will auto-detect

**Response**:
```json
{
  "success": true,
  "document_type": "state_license",
  "confidence_score": 0.92,
  "field_confidence": {
    "state": 0.95,
    "license_number": 0.98,
    "license_type": 0.92,
    "expiration_date": 0.90
  },
  "extracted_data": {
    "state": "CA",
    "license_number": "A123456",
    "license_type": "MD",
    "issue_date": "2020-01-15",
    "expiration_date": "2026-01-15",
    "status": "active",
    "renewal_cycle_months": 24
  },
  "warnings": ["Low confidence in 'issue_date' field. Please verify."],
  "processing_time_seconds": 5.2,
  "ai_model_used": "anthropic.claude-3-sonnet-20240229-v1:0"
}
```

---

## Document Types and Data Schemas

### 1. `board_certification`

**Database Table**: `board_certifications` (may need to be created - see SCHEMA-COMPARISON.md)

**Extracted Data Schema**:
```json
{
  "board_name": "string (required)",
  "specialty": "string (required)",
  "subspecialty": "string (optional)",
  "certification_number": "string (required)",
  "initial_certification_date": "date (required, YYYY-MM-DD)",
  "expiration_date": "date (optional, YYYY-MM-DD)",
  "recertification_required": "boolean (optional, default: true)",
  "recertification_cycle_years": "integer (optional)",
  "status": "string (optional): active | expired | inactive"
}
```

**Postgres Fields** (from SCHEMA-COMPARISON.md):
- `board_name` VARCHAR(255) NOT NULL
- `specialty` VARCHAR(100) NOT NULL
- `subspecialty` VARCHAR(100)
- `certification_number` VARCHAR(100) NOT NULL
- `initial_certification_date` DATE NOT NULL
- `expiration_date` DATE (NULL if lifetime)
- `recertification_required` BOOLEAN DEFAULT TRUE
- `recertification_cycle_years` INTEGER
- `status` VARCHAR(50) NOT NULL DEFAULT 'active'

---

### 2. `state_license`

**Database Table**: `licenses` (already exists)

**Extracted Data Schema**:
```json
{
  "state": "string (required, 2-letter US state code)",
  "license_number": "string (required)",
  "license_type": "string (required, e.g., MD, DO, NP, PA)",
  "issue_date": "date (optional, YYYY-MM-DD)",
  "expiration_date": "date (optional, YYYY-MM-DD)",
  "renewal_cycle_months": "integer (optional)",
  "status": "string (optional): active | expired | inactive | suspended"
}
```

**Postgres Fields** (already exists):
- `state` VARCHAR(2) NOT NULL
- `license_number` VARCHAR(100) NOT NULL
- `license_type` VARCHAR(20) NOT NULL
- `issue_date` DATE NOT NULL
- `expiration_date` DATE NOT NULL
- `status` ENUM: active | expired | inactive | suspended
- `renewal_cycle_months` INTEGER NOT NULL

**Note**: This is already implemented in `/api/upload/parse-document` with `document_type=license`. The new endpoint should reuse this logic but auto-detect the type.

---

### 3. `control_substance`

**Database Table**: May need to be created (not found in current schema)

**Extracted Data Schema**:
```json
{
  "state": "string (required, 2-letter US state code)",
  "registration_number": "string (required)",
  "registration_type": "string (optional, e.g., Practitioner, Pharmacy)",
  "issue_date": "date (optional, YYYY-MM-DD)",
  "expiration_date": "date (optional, YYYY-MM-DD)",
  "status": "string (optional): active | expired | inactive"
}
```

**Suggested Postgres Schema**:
```sql
CREATE TABLE control_substance_registrations (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    state VARCHAR(2) NOT NULL,
    registration_number VARCHAR(100) NOT NULL,
    registration_type VARCHAR(50),
    issue_date DATE,
    expiration_date DATE,
    status VARCHAR(50) NOT NULL DEFAULT 'active',
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP NOT NULL DEFAULT NOW(),
    metadata JSONB
);
```

---

### 4. `dea`

**Database Table**: May need to be created (not found in current schema)

**Extracted Data Schema**:
```json
{
  "dea_number": "string (required, format: [A-Z]{2}[0-9]{7})",
  "registration_type": "string (optional, e.g., Practitioner, Mid-Level Practitioner)",
  "issue_date": "date (optional, YYYY-MM-DD)",
  "expiration_date": "date (optional, YYYY-MM-DD)",
  "status": "string (optional): active | expired | inactive",
  "schedules": "array of strings (optional, e.g., ['II', 'III', 'IV'])"
}
```

**Suggested Postgres Schema**:
```sql
CREATE TABLE dea_registrations (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    dea_number VARCHAR(10) NOT NULL UNIQUE,
    registration_type VARCHAR(50),
    issue_date DATE,
    expiration_date DATE,
    status VARCHAR(50) NOT NULL DEFAULT 'active',
    schedules TEXT[], -- Array of schedule strings (II, III, IV, etc.)
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP NOT NULL DEFAULT NOW(),
    metadata JSONB
);
```

---

### 5. `cme`

**Database Table**: `cme_activities` (already exists)

**Extracted Data Schema**:
```json
{
  "title": "string (required)",
  "provider": "string (required)",
  "activity_type": "string (optional)",
  "category": "string (optional)",
  "credits": "float (required, >= 0)",
  "completion_date": "date (required, YYYY-MM-DD)",
  "state": "string (optional, 2-letter US state code)",
  "certificate_number": "string (optional)"
}
```

**Postgres Fields** (already exists):
- `title` VARCHAR(255) NOT NULL
- `provider` VARCHAR(255) NOT NULL
- `activity_type` VARCHAR(100)
- `category` VARCHAR(100)
- `credits` FLOAT NOT NULL
- `completion_date` DATE NOT NULL
- `state` VARCHAR(2)

**Note**: This is already implemented in `/api/upload/parse-document` with `document_type=cme_certificate`. The new endpoint should reuse this logic but auto-detect the type.

---

### 6. `other`

**Database Table**: Generic document storage (may need to be created)

**Extracted Data Schema**:
```json
{
  "document_name": "string (optional)",
  "document_category": "string (optional)",
  "extracted_fields": "object (optional, key-value pairs of extracted data)"
}
```

**Suggested Postgres Schema**:
```sql
CREATE TABLE other_documents (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    document_name VARCHAR(255),
    document_category VARCHAR(100),
    extracted_fields JSONB,
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP NOT NULL DEFAULT NOW(),
    metadata JSONB
);
```

---

## LLM Prompt Requirements

The LLM (Claude 3 Sonnet via AWS Bedrock) should:

1. **First**: Classify the document type into one of:
   - `board_certification`
   - `state_license`
   - `control_substance`
   - `dea`
   - `cme`
   - `other`

2. **Then**: Extract data based on the detected type using the schemas above.

3. **Provide confidence scores** for:
   - Overall document classification confidence
   - Per-field extraction confidence

4. **Generate warnings** for:
   - Low overall confidence (< 0.7)
   - Low field confidence (< 0.6)
   - Missing required fields
   - Inconsistent data (e.g., expiration date before issue date)

---

## Implementation Notes

1. **Reuse Existing Logic**: The current `/api/upload/parse-document` endpoint already handles `license` and `cme_certificate`. The new endpoint should:
   - First classify the document type
   - Then route to appropriate extraction logic (reuse existing where possible)
   - Return data in the unified format above

2. **Error Handling**: If document type cannot be determined with >50% confidence, classify as `other` and extract generic fields.

3. **Performance**: Process documents sequentially (not in parallel) to avoid overwhelming the LLM API. Frontend already handles sequential processing.

4. **HIPAA Compliance**: Same requirements as existing upload endpoint:
   - No data retention in LLM
   - Audit logging
   - Encryption in transit
   - No file storage (process in memory)

---

## Testing Requirements

1. **Test each document type** with sample documents
2. **Verify confidence scores** are reasonable
3. **Test error cases**: invalid files, corrupted PDFs, low-quality images
4. **Test edge cases**: missing fields, ambiguous documents, multi-page documents

---

## Frontend Integration

The frontend is already implemented and uses mock data when this endpoint is not available. Once the backend endpoint is ready:

1. Set `NEXT_PUBLIC_USE_MOCK_UPLOAD=false` in frontend `.env`
2. Frontend will automatically switch to real API calls
3. No frontend changes needed

---

## Related Files

- Frontend Hook: `frontend/hooks/use-batch-document-upload.ts`
- Frontend Page: `frontend/app/dashboard/documents/upload/page.tsx`
- Frontend Component: `frontend/components/documents/document-validation-view.tsx`
- Type Definitions: `frontend/lib/types.ts` (lines 390-529)
- Existing Upload API: `modules/upload/API-CONTRACT.md`
- Database Schema: `backend/DATABASE-SCHEMA.md`
- Schema Comparison: `.orchestration/SCHEMA-COMPARISON.md`

---

## Questions for Claude Code

1. Should `board_certifications` table be created now, or deferred to Phase 6?
2. Should `control_substance_registrations` and `dea_registrations` tables be created now, or deferred?
3. Should we create a generic `other_documents` table, or defer until needed?
4. Can we reuse the existing document parser service, or do we need a new one?
5. What's the expected processing time for document classification + extraction?

---

**Status**: Waiting for backend implementation  
**Next Steps**: Claude Code to implement endpoint and any required database migrations

