# AWS Bedrock Mock Mode Analysis - Development Environment Issue

**Session ID**: 20251111-004332
**Agent**: Claude Code (Backend)
**Date**: 2025-11-11
**Status**: ✅ INVESTIGATION COMPLETE

---

## Executive Summary

The AWS Bedrock LLM document parsing feature has a **three-layer configuration system** that defaults to mock mode in the development environment. This prevents real AWS Bedrock API calls unless explicitly enabled. The architecture is intentionally conservative and safe by default.

**Key Finding**: Mock mode is **enabled by default** in three places:
1. **Environment variable**: `.env` file sets `USE_MOCK_DOCUMENT_PARSER=true`
2. **Configuration default**: `config.py` defaults to `False` (but env var overrides)
3. **Runtime checks**: Every parsing method verifies mock mode before calling Bedrock

---

## Root Cause Analysis

### 1. Environment Variable Default (HIGHEST PRIORITY)

**File**: `.env` (Line 33)
```
USE_MOCK_DOCUMENT_PARSER=true
```

**What This Does**:
- Explicitly enables mock mode in the development environment
- Is read by the upload router at module initialization time (Line 44 of `upload.py`)
- **Prevents ALL real AWS Bedrock API calls** to the upload endpoints

**How It Works**:
```python
# From app/routers/upload.py (Line 44)
USE_MOCK_PARSER = os.getenv("USE_MOCK_DOCUMENT_PARSER", "false").lower() == "true"
#                           ↑ Reads from .env file
#                           ↑ Current value in dev: "true"
#                           ↑ Converts to boolean: True

document_parser = DocumentParserService(
    aws_region=AWS_REGION,
    use_mock=USE_MOCK_PARSER  # ← Passes True to parser
)
```

### 2. Configuration File Default (FALLBACK)

**File**: `app/core/config.py` (Line 59)
```python
USE_MOCK_DOCUMENT_PARSER: bool = False
```

**What This Does**:
- Provides a fallback default of `False` (real API enabled)
- **BUT** is overridden by the `.env` file if `USE_MOCK_DOCUMENT_PARSER=true` is set
- Rarely used because `.env` is present in development

**Why Two Defaults?**:
- `config.py`: Defaults to real API (safer for production)
- `.env`: Explicitly sets to true (safer for development)
- This layering prevents accidental API calls in dev

### 3. Service Constructor Logic (TRIPLE CHECK)

**File**: `app/services/document_parser.py` (Lines 88-119)

Even if the environment variable is somehow not set, the service has a safety check:
```python
def __init__(self, aws_region: str = "us-east-1", use_mock: bool = False, ...):
    self.use_mock = use_mock

    if not use_mock and BEDROCK_AVAILABLE:
        # Only initialize real Bedrock if BOTH true:
        # 1. use_mock=False (not requested)
        # 2. boto3 is installed (BEDROCK_AVAILABLE=True)
        self.bedrock_runtime = boto3.client('bedrock-runtime', region_name=aws_region)
    else:
        self.bedrock_runtime = None
        if not use_mock:
            logger.warning("Bedrock client not initialized. Using mock mode.")
            self.use_mock = True  # Force mock mode as fallback
```

### 4. Runtime Method Checks (FINAL BARRIER)

**Every parsing method** checks `self.use_mock` BEFORE calling Bedrock:

```python
def parse_license_document(self, file_content: bytes, filename: str):
    # ... validation ...

    if self.use_mock:  # ← First check - exits early if mock
        return self._mock_license_response(start_time)

    # Only reached if self.use_mock=False
    parsed_data = self._call_bedrock_with_image(...)  # Real API
```

This pattern is used in:
- `parse_license_document()` (Line 195)
- `parse_cme_certificate()` (Line 260)
- `classify_document_type()` (DocumentTypeDetector, Line 197)
- `parse_document_conversational()` (ConversationalDocumentParser, Line 135)

---

## How Mock Mode Prevents Real API Calls

```
┌─────────────────────────────────────────────────────────┐
│ Document Upload Request Received                        │
└─────────────────────────────────────────────────────────┘
                        ↓
┌─────────────────────────────────────────────────────────┐
│ LAYER 1: Upload Router (upload.py:44)                  │
│ READ: USE_MOCK_DOCUMENT_PARSER from .env                │
│ CURRENT: "true" → USE_MOCK_PARSER = True               │
│ ACTION: Pass use_mock=True to DocumentParserService    │
└─────────────────────────────────────────────────────────┘
                        ↓
┌─────────────────────────────────────────────────────────┐
│ LAYER 2: Service Constructor (document_parser.py:88-119)│
│ RECEIVE: use_mock=True                                   │
│ ACTION: Set self.use_mock = True                        │
│ ACTION: Skip boto3 client initialization                │
│         Set self.bedrock_runtime = None                 │
└─────────────────────────────────────────────────────────┘
                        ↓
┌─────────────────────────────────────────────────────────┐
│ LAYER 3: Parse Method Called (document_parser.py:195)  │
│ CHECK: if self.use_mock:                               │
│ RESULT: TRUE - Exit early with mock response          │
│ ACTION: Return _mock_license_response()                │
│ RESULT: ❌ NO BEDROCK API CALL MADE                    │
└─────────────────────────────────────────────────────────┘
```

---

## Configuration Priority Order

When determining whether to use mock mode:

```
1. Environment Variable (HIGHEST)
   ↓ USE_MOCK_DOCUMENT_PARSER in .env

2. Defaults in code
   ↓ Falls back to config.py: USE_MOCK_DOCUMENT_PARSER = False

3. Runtime checks
   ↓ Checks if boto3 is available
   ↓ Forces mock mode if boto3 missing (safety fallback)
```

**Current State in Development**:
```
Step 1: .env says USE_MOCK_DOCUMENT_PARSER=true
        → USE_MOCK_PARSER = True

Step 2: DocumentParserService(use_mock=True)
        → self.use_mock = True

Step 3: parse_license_document() checks if self.use_mock
        → if True: return mock data ❌ NO API CALL
```

---

## To Enable Real AWS Bedrock API Calls

### Option 1: Modify .env File (Recommended)

Edit `backend/.env`:
```bash
# Change this line:
USE_MOCK_DOCUMENT_PARSER=true

# To this:
USE_MOCK_DOCUMENT_PARSER=false
```

Then restart the backend:
```bash
# Kill existing process
pkill -f "uvicorn"

# Restart backend
cd backend
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Option 2: Environment Variable at Runtime

```bash
# Linux/Mac
USE_MOCK_DOCUMENT_PARSER=false python -m uvicorn app.main:app --reload

# Windows (PowerShell)
$env:USE_MOCK_DOCUMENT_PARSER="false"; python -m uvicorn app.main:app --reload

# Windows (Command Prompt)
set USE_MOCK_DOCUMENT_PARSER=false && python -m uvicorn app.main:app --reload
```

### Option 3: Programmatically (For Testing)

```python
# In Python code before starting server
import os
os.environ["USE_MOCK_DOCUMENT_PARSER"] = "false"

# Start uvicorn
```

---

## What Happens When Real API is Enabled

### Before (Mock Mode)
```
User uploads document
    ↓
Parser sees use_mock=True
    ↓
Returns mock response
    ↓
Response includes: mock_mode=true, ai_model_used="mock-model"
    ↓
NO AWS API CALL
NO AWS CHARGES
Response time: ~50ms
```

### After (Real API Enabled)
```
User uploads document
    ↓
Parser sees use_mock=False
    ↓
Calls bedrock_runtime.invoke_model()
    ↓
AWS Bedrock processes with Claude 3 Sonnet
    ↓
Response includes: mock_mode=false, ai_model_used="anthropic.claude-3-sonnet-20240229-v1:0"
    ↓
AWS API CALL MADE
AWS CHARGES INCURRED
Response time: 500ms - 2000ms (network dependent)
```

---

## Configuration Structure

### Settings Class Hierarchy

```
app/core/config.py (Line 59)
    ↓
    USE_MOCK_DOCUMENT_PARSER: bool = False

    (but overridden by .env file)

backend/.env (Line 33)
    ↓
    USE_MOCK_DOCUMENT_PARSER=true

    (read by upload.py at module load time)

app/routers/upload.py (Line 44)
    ↓
    USE_MOCK_PARSER = os.getenv("USE_MOCK_DOCUMENT_PARSER", "false").lower() == "true"

    (passed to DocumentParserService constructor)
```

### Data Flow

```
DocumentParserService.__init__(use_mock=True)
    ↓
    self.use_mock = True
    ↓
    if not use_mock and BEDROCK_AVAILABLE:
        ✓ Condition False (use_mock is True)
        ✓ Skip boto3 initialization
        ✓ bedrock_runtime = None
    ↓
parse_license_document():
    ↓
    if self.use_mock:  # ← True
        ✓ Return mock response
        ✓ Skip Bedrock API call
```

---

## Safety Features

### 1. Default to Safe (Mock Mode)
- `.env` explicitly sets `USE_MOCK_DOCUMENT_PARSER=true`
- Even if env var not set, `config.py` defaults to `False` but requires real AWS creds

### 2. Multiple Checkpoints
- Environment variable check (upload.py)
- Constructor logic (service initialization)
- Runtime method checks (parse methods)
- All three must pass to allow real API

### 3. Auto-Fallback
- If boto3 not installed, forces mock mode automatically
- Prevents runtime errors from missing dependencies

### 4. Clear Indicators
- All responses include `mock_mode: true/false` flag
- Indicates whether real API was called
- API model name clearly shows "mock-model" vs "anthropic.claude-3-..."

### 5. Explicit Parameters
- `use_mock` parameter is explicit in constructor
- Not trying to guess or auto-detect
- Clear intent in code

---

## Files Involved

| File | Purpose | Mock-Related Lines |
|------|---------|-------------------|
| `backend/.env` | Environment config | Line 33 |
| `backend/app/core/config.py` | Settings class | Line 59 |
| `backend/app/routers/upload.py` | API endpoint | Lines 44-50 |
| `backend/app/services/document_parser.py` | Main parser | Lines 88-119, 195, 260 |
| `backend/app/services/document_type_detector.py` | Type classification | Lines 145-175, 197 |
| `backend/app/services/conversational_parser.py` | Conversational parsing | Lines 75-102, 135 |

---

## Test Cases

### Mock Mode Enabled (Current State)

```bash
# Environment: USE_MOCK_DOCUMENT_PARSER=true

# Upload a document
curl -X POST http://localhost:8000/api/upload/parse-document \
  -F "file=@license.pdf" \
  -F "document_type=license"

# Expected Response:
{
  "success": true,
  "mock_mode": true,  ← Indicates mock response
  "ai_model_used": "mock-model",  ← Not real API
  "bedrock_available": true,
  "data": {
    "state": "CA",
    "license_type": "MD",
    "license_number": "A123456",
    ...
  }
}

# What happened:
# ✓ parse_license_document() called
# ✓ if self.use_mock check: TRUE
# ✓ Returned _mock_license_response()
# ✓ NO AWS BEDROCK API CALL
```

### Real API Enabled (If .env Changed to `false`)

```bash
# Environment: USE_MOCK_DOCUMENT_PARSER=false
# AWS credentials configured in .env

# Upload a document
curl -X POST http://localhost:8000/api/upload/parse-document \
  -F "file=@license.pdf" \
  -F "document_type=license"

# Expected Response:
{
  "success": true,
  "mock_mode": false,  ← Real API called
  "ai_model_used": "anthropic.claude-3-sonnet-20240229-v1:0",  ← Real model
  "bedrock_available": true,
  "data": {
    "state": "CA",
    "license_type": "MD",
    "license_number": actual_data_from_bedrock,
    ...
  }
}

# What happened:
# ✓ parse_license_document() called
# ✓ if self.use_mock check: FALSE
# ✓ Called _call_bedrock_with_image()
# ✓ bedrock_runtime.invoke_model() executed
# ✓ AWS BEDROCK API CALL MADE
# ⚠️ AWS charges incurred
```

---

## Knowledge Base Recommendations

### Issue Category
- **Type**: Configuration/Environment
- **Severity**: Low (intentional design, working as designed)
- **Scope**: AWS Bedrock integration in development environment

### Key Learnings
1. **Three-layer safety system** ensures accidental API calls are very unlikely
2. **Environment variable** is the primary control point for real vs mock
3. **Default is conservative** - mock mode by default in dev environment
4. **Explicit configuration** required to enable real API calls

### For Future Reference
- When developing against Bedrock in dev, check `.env` for `USE_MOCK_DOCUMENT_PARSER`
- To enable real API: Set to `false` and provide AWS credentials
- Response includes `mock_mode` flag - use this for debugging
- Architecture is intentionally safe-by-default for development environments

---

## Recommendations

### For Developers
1. **Keep mock mode enabled** during normal development
2. **Only disable mock mode** when testing real Bedrock integration
3. **Check response `mock_mode` flag** to verify which mode was used
4. **Use AWS credentials** only when intentionally testing real API

### For Production
1. `.env` file should be managed by deployment pipeline
2. Real AWS credentials required (no mock mode in prod)
3. Monitor AWS API calls and charges
4. Consider using AWS CloudWatch for Bedrock API monitoring

### For Testing
1. Unit tests should use mock mode (no AWS calls)
2. Integration tests can test both mock and real modes
3. E2E tests in staging should use real AWS credentials
4. Performance tests should account for network latency

---

## Conclusion

The AWS Bedrock mock mode system is **working exactly as designed**. The three-layer configuration:

1. **Environment variable** (`.env`): Primary control, currently set to `true`
2. **Config defaults** (`config.py`): Backup, set to `false` (but overridden by .env)
3. **Runtime checks** (service code): Final barrier, prevents accidental API calls

This architecture is intentionally conservative for development environments and prevents accidental AWS API calls and costs. Real API calls require explicit configuration change plus valid AWS credentials.

**No code changes required** - the system is working correctly. The mock mode is intentional for development and must be explicitly disabled to enable real Bedrock API calls.

---

**Generated by**: Claude Code (Backend Agent)
**Session**: 20251111-004332
**Time**: 2025-11-11 00:43:32 UTC
