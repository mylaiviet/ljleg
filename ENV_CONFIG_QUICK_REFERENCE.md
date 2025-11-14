# Environment Configuration - Quick Reference

## Problem Solved
**Eliminated URL/endpoint confusion between local dev and production environments**

---

## 5 Issues Found & Fixed

### 1. ❌ Duplicate API_BASE_URL in `use-notification-settings.ts`
```typescript
// BEFORE
const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"

// AFTER
import { NOTIFICATION_SETTINGS_API } from "@/lib/api"
NOTIFICATION_SETTINGS_API.GET  // Uses centralized constant
```

### 2. ❌ Duplicate API_BASE_URL in `use-document-upload.ts`
```typescript
// BEFORE
const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"

// AFTER
import { UPLOAD_API } from "@/lib/api"
UPLOAD_API.PARSE_DOCUMENT  // Uses centralized constant
```

### 3. ❌ Hardcoded localhost in `BatchUploadPageContent.tsx` (CRITICAL!)
```typescript
// BEFORE - Line 244 had dangerous fallback
const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"
const response = await fetch(`${API_BASE_URL}/api/upload/save-document`, ...)

// AFTER - Uses centralized constant
import { UPLOAD_API } from "@/lib/api"
const response = await fetch(UPLOAD_API.SAVE_DOCUMENT, ...)
```

### 4. ❌ Missing SAVE_DOCUMENT endpoint in `api.ts`
```typescript
// ADDED
export const UPLOAD_API = {
  PARSE_DOCUMENT: `${API_BASE_URL}/api/upload/parse-document`,
  SAVE_DOCUMENT: `${API_BASE_URL}/api/upload/save-document`,  // ← NEW
  SUPPORTED_FORMATS: `${API_BASE_URL}/api/upload/supported-formats`,
  // ...
}
```

### 5. ❌ Wrong health check endpoint in `docker-compose.prod.yml`
```yaml
# BEFORE
healthcheck:
  test: ["CMD", "curl", "-f", "http://localhost:8000/health"]

# AFTER
healthcheck:
  test: ["CMD", "curl", "-f", "http://localhost:8000/healthz"]
```

---

## How Environment Separation Works

### Development
```
Frontend: http://localhost:3000
Backend:  http://localhost:8000
DB:       postgresql://credentialmate:dev_password_123@localhost:5434/credentialmate_dev
```
**File:** [docker-compose.yml](docker-compose.yml)
**Env File:** [frontend/.env.local](frontend/.env.local)

### Production
```
Frontend: https://credentialmate.com
Backend:  https://credentialmate.com/api (same domain)
DB:       AWS RDS (from Secrets Manager)
```
**File:** [docker-compose.prod.yml](docker-compose.prod.yml)
**Env:** Baked into Docker image at build time

---

## Files Changed

| File | What Changed |
|------|--------------|
| [frontend/hooks/use-notification-settings.ts](frontend/hooks/use-notification-settings.ts) | Removed duplicate `API_BASE_URL` |
| [frontend/hooks/use-document-upload.ts](frontend/hooks/use-document-upload.ts) | Removed duplicate `API_BASE_URL` |
| [frontend/app/dashboard/documents/upload/BatchUploadPageContent.tsx](frontend/app/dashboard/documents/upload/BatchUploadPageContent.tsx) | Removed hardcoded localhost |
| [frontend/lib/api.ts](frontend/lib/api.ts) | Added `SAVE_DOCUMENT` endpoint |
| [docker-compose.prod.yml](docker-compose.prod.yml) | Fixed health check endpoint |

---

## Central API Configuration

**Single Source of Truth:** [frontend/lib/api.ts](frontend/lib/api.ts)

```typescript
// Automatically reads NEXT_PUBLIC_API_URL environment variable
// Dev: http://localhost:8000 (from .env.local)
// Prod: https://credentialmate.com/api (baked at build time)
const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"

// All endpoints derived from API_BASE_URL
export const AUTH_API = {
  LOGIN: `${API_BASE_URL}/api/auth/login`,
  REFRESH: `${API_BASE_URL}/api/auth/refresh`,
  // ...
}

export const UPLOAD_API = {
  PARSE_DOCUMENT: `${API_BASE_URL}/api/upload/parse-document`,
  SAVE_DOCUMENT: `${API_BASE_URL}/api/upload/save-document`,  // ← Fixed
  // ...
}
```

---

## Key Principles

✅ **Never hardcode localhost in component files**
- Use centralized constants from [lib/api.ts](frontend/lib/api.ts)

✅ **Environment variables control everything**
- `NEXT_PUBLIC_API_URL` for frontend (dev from .env.local, prod baked at build)
- Backend reads from Docker environment or Secrets Manager

✅ **Build-time injection for production**
- Production API URL is baked into Next.js build
- Cannot be changed at runtime
- See: [scripts/build-production-images.sh](scripts/build-production-images.sh) line 132

✅ **Separate docker-compose files for each environment**
- Dev: [docker-compose.yml](docker-compose.yml)
- Prod: [docker-compose.prod.yml](docker-compose.prod.yml)

✅ **Secrets from external source in production**
- Dev: `.env` files (gitignored)
- Prod: AWS Secrets Manager via EC2 user data

---

## Testing Checklist

- [ ] Dev: Frontend calls `http://localhost:8000` endpoints
- [ ] Dev: Backend CORS allows `http://localhost:3000`
- [ ] Prod: Frontend built with `https://credentialmate.com/api`
- [ ] Prod: Backend CORS allows `https://credentialmate.com`
- [ ] Prod: Health check uses `/healthz` endpoint
- [ ] All API calls use constants from `lib/api.ts`

---

## Full Documentation
See: [ENV_CONFIG_FIX_SUMMARY.md](ENV_CONFIG_FIX_SUMMARY.md)
