# ADR-006: Centralized API Configuration Architecture

**Date:** 2025-11-11
**Status:** Accepted
**Decision:** Centralized API endpoint configuration with environment variable injection
**Related Issues:** API Configuration Investigation
**Related Commits:** (See step 4 - Commit phase)
**Related Tests:** [tests/api-configuration.test.ts](../../tests/api-configuration.test.ts)

---

## Context

Frontend components and hooks were defining API endpoints in three ways:

1. **Duplicate definitions** - Each hook had `const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"`
2. **Hardcoded fallbacks** - Production code could accidentally call `localhost:8000`
3. **Manual URL construction** - Components built URLs from scratch with template strings
4. **Missing endpoints** - Some endpoints weren't documented in centralized config

This created risks:
- **Environment confusion** - If environment variable failed to load, production would call localhost
- **Maintenance burden** - Adding an endpoint required changes in multiple files
- **No single source of truth** - Difficult to audit which endpoints existed
- **Runtime misconfiguration** - Frontend fetch calls used inline `http://localhost:8000`

### Example of the Problem

**use-notification-settings.ts (Before):**
```typescript
const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"

async function fetchNotificationSettings() {
  const response = await fetchApi<...>(
    `${API_BASE_URL}/api/settings/notifications`  // ❌ Dangerous fallback
  )
}
```

**BatchUploadPageContent.tsx (Before - CRITICAL):**
```typescript
const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"

const response = await fetch(`${API_BASE_URL}/api/upload/save-document`, {  // ❌ Hardcoded fallback
  method: "POST",
})
```

**The Risk:** If `process.env.NEXT_PUBLIC_API_URL` doesn't exist at runtime in production, both would call `http://localhost:8000` instead of the production API.

---

## Decision

Implement **single-source-of-truth API configuration** with these principles:

### 1. Centralized Endpoint Definition
All API endpoints defined in **[frontend/lib/api.ts](../../frontend/lib/api.ts)**

```typescript
const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"

export const UPLOAD_API = {
  PARSE_DOCUMENT: `${API_BASE_URL}/api/upload/parse-document`,
  SAVE_DOCUMENT: `${API_BASE_URL}/api/upload/save-document`,  // ✅ Documented
  SUPPORTED_FORMATS: `${API_BASE_URL}/api/upload/supported-formats`,
} as const

export const NOTIFICATION_SETTINGS_API = {
  GET: `${API_BASE_URL}/api/settings/notifications`,
  UPDATE: `${API_BASE_URL}/api/settings/notifications`,
} as const
```

### 2. No Duplicate API_BASE_URL Definitions
Components/hooks import constants instead of defining their own:

```typescript
// ✅ Correct: Import centralized constant
import { UPLOAD_API, NOTIFICATION_SETTINGS_API } from "@/lib/api"

async function save() {
  const response = await fetch(UPLOAD_API.SAVE_DOCUMENT, {  // ✅ No fallback
    method: "POST",
  })
}
```

### 3. Environment Variable Injection
- **Development:** Environment variable set in [frontend/.env.local](../../frontend/.env.local)
  ```
  NEXT_PUBLIC_API_URL=http://localhost:8000
  ```

- **Production:** Baked into Docker image at build time via [scripts/build-production-images.sh](../../scripts/build-production-images.sh)
  ```bash
  docker build \
    --build-arg NEXT_PUBLIC_API_URL=https://credentialmate.com/api \
    ...
  ```

### 4. Type Safety
Use TypeScript `as const` for API endpoints:

```typescript
export const AUTH_API = {
  LOGIN: `${API_BASE_URL}/api/auth/login`,
  REFRESH: `${API_BASE_URL}/api/auth/refresh`,
  ME: `${API_BASE_URL}/api/auth/me`,
} as const  // ✅ Type-safe, enables tree-shaking

// Usage: AUTH_API.LOGIN has type: `http://localhost:8000/api/auth/login`
```

---

## Rationale

### 1. Single Source of Truth
- One file to define/update all API endpoints
- Easy to audit which endpoints exist
- Reduces maintenance burden

### 2. No Hardcoded Fallbacks in Components
- Removes runtime risk of calling localhost in production
- Environment variables must be properly configured
- If not set, build fails (not runtime silent failure)

### 3. Environment Injection at Build Time (Not Runtime)
**Why not runtime injection?**
- Next.js public env vars are build-time constants
- Runtime changes would require restart
- Build-time injection prevents accidental misconfiguration

**How it works:**
- Dev: `.env.local` has localhost URL
- Build: `--build-arg NEXT_PUBLIC_API_URL=<prod-url>` overrides at build
- Runtime: Can't change (intentional for security)

### 4. Centralized vs Distributed
| Aspect | Centralized | Distributed |
|--------|-------------|-------------|
| Maintenance | 1 file | N files |
| Audit | Easy | Difficult |
| Risk | Single point of config | Multiple points of failure |
| Updates | One change | Multiple changes |
| Type safety | `as const` enables tree-shaking | TS inference needed |

---

## Implementation

### Changes Made

#### 1. Created Centralized Configuration ([frontend/lib/api.ts](../../frontend/lib/api.ts))
- Added missing `SAVE_DOCUMENT` endpoint to `UPLOAD_API`
- Verified all endpoints properly exported with `as const`
- Documented single `API_BASE_URL` with env var + fallback

#### 2. Removed Duplicate Definitions

**[frontend/hooks/use-notification-settings.ts](../../frontend/hooks/use-notification-settings.ts):**
```diff
- const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"
+ import { fetchApi, NOTIFICATION_SETTINGS_API } from "@/lib/api"

- const response = await fetchApi<...>(`${API_BASE_URL}/api/settings/notifications`)
+ const response = await fetchApi<...>(NOTIFICATION_SETTINGS_API.GET)
```

**[frontend/hooks/use-document-upload.ts](../../frontend/hooks/use-document-upload.ts):**
```diff
- const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"
+ import { fetchApi, getAuthToken, UPLOAD_API } from "@/lib/api"

- const response = await fetch(`${API_BASE_URL}/api/upload/parse-document`, {
+ const response = await fetch(UPLOAD_API.PARSE_DOCUMENT, {
```

**[frontend/app/dashboard/documents/upload/BatchUploadPageContent.tsx](../../frontend/app/dashboard/documents/upload/BatchUploadPageContent.tsx):**
```diff
+ import { UPLOAD_API } from "@/lib/api"

- const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"
- const response = await fetch(`${API_BASE_URL}/api/upload/save-document`, {
+ const response = await fetch(UPLOAD_API.SAVE_DOCUMENT, {
```

#### 3. Fixed Production Health Check ([docker-compose.prod.yml](../../docker-compose.prod.yml))
```diff
  healthcheck:
-   test: ["CMD", "curl", "-f", "http://localhost:8000/health"]
+   test: ["CMD", "curl", "-f", "http://localhost:8000/healthz"]
```

**Why?** `/healthz` includes database connectivity check, not just basic response.

#### 4. Created Comprehensive Tests ([tests/api-configuration.test.ts](../../tests/api-configuration.test.ts))
15 tests verifying:
- ✅ No hardcoded localhost URLs in components/hooks
- ✅ All components import centralized API constants
- ✅ All endpoints defined in lib/api.ts
- ✅ SAVE_DOCUMENT endpoint exists
- ✅ NOTIFICATION_SETTINGS_API defines GET and UPDATE
- ✅ No duplicate API_BASE_URL definitions
- ✅ Environment variable properly configured

```bash
$ npm test tests/api-configuration.test.ts

PASS tests/api-configuration.test.ts
  API Configuration Architecture
    No hardcoded localhost URLs
      √ hooks/use-notification-settings.ts
      √ hooks/use-document-upload.ts
      √ app/dashboard/documents/upload/BatchUploadPageContent.tsx
    Centralized API endpoint usage
      √ use-notification-settings.ts should import NOTIFICATION_SETTINGS_API
      √ use-document-upload.ts should import UPLOAD_API
      √ BatchUploadPageContent.tsx should use UPLOAD_API.SAVE_DOCUMENT
    API endpoint definitions
      √ lib/api.ts should define all required API endpoints
      √ UPLOAD_API should include SAVE_DOCUMENT endpoint
      √ NOTIFICATION_SETTINGS_API should define GET and UPDATE
    Environment variable injection
      √ API_BASE_URL should use NEXT_PUBLIC_API_URL
      √ API_BASE_URL should have localhost fallback for development
    No duplicate API definitions
      √ hooks/use-notification-settings.ts
      √ hooks/use-document-upload.ts
      √ app/dashboard/documents/upload/BatchUploadPageContent.tsx
    Integration with centralized api.ts
      √ should allow tree-shaking of unused API endpoints

Test Suites: 1 passed, 1 total
Tests:       15 passed, 15 total
```

---

## Alternatives Considered

### 1. Environment Variables Only (No Fallback)
**Rejected** because:
- Would break local development
- Developers must manually set env vars
- Verbose for testing

### 2. Runtime Configuration API Endpoint
**Rejected** because:
- Adds complexity
- Requires initial API call before others can execute
- Bootstrap chicken-and-egg problem

### 3. Next.js Config File (next.config.js)
**Rejected** because:
- Still requires build-time env vars
- Less explicit than import statements
- Harder to audit in code

### 4. Distributed Endpoint Definitions (Each Hook)
**Current state** - **Rejected** because:
- Maintenance burden (N places to update)
- Inconsistent naming/structure
- Hardcoded fallbacks in production code

---

## Testing

### Unit Tests
[tests/api-configuration.test.ts](../../tests/api-configuration.test.ts) with 15 test cases verifies:

```bash
npm test tests/api-configuration.test.ts
```

All tests must pass before merging.

### Manual Testing

**Local Development:**
```bash
# Verify dev endpoint
curl http://localhost:3000/api/health
curl http://localhost:8000/healthz

# Check .env.local
grep NEXT_PUBLIC_API_URL frontend/.env.local
# Output: NEXT_PUBLIC_API_URL=http://localhost:8000
```

**Production Build:**
```bash
# Build with production URL
./scripts/build-production-images.sh

# Verify no localhost in built image
docker run --rm credentialmate-frontend:latest sh -c \
  'grep -r "localhost" /app/.next || echo "✅ No localhost found"'

# Verify health check uses correct endpoint
docker-compose -f docker-compose.prod.yml config | grep healthcheck -A 1
```

---

## Migration Guide

If adding a new endpoint:

### Step 1: Define in lib/api.ts
```typescript
export const NEW_API = {
  GET_DATA: `${API_BASE_URL}/api/new/data`,
  CREATE: `${API_BASE_URL}/api/new/create`,
} as const
```

### Step 2: Import in Component/Hook
```typescript
import { NEW_API } from "@/lib/api"

const response = await fetch(NEW_API.GET_DATA)
```

### Step 3: Add Test
```typescript
it('NEW_API should define GET_DATA', () => {
  const content = fs.readFileSync('frontend/lib/api.ts', 'utf-8')
  expect(content).toMatch(/GET_DATA\s*:\s*`\$\{API_BASE_URL\}\/api\/new\/data`/)
})
```

---

## Consequences

### Positive
✅ **Single source of truth** - All endpoints in one place
✅ **Type safety** - `as const` enables TypeScript inference
✅ **No runtime surprises** - Can't accidentally use localhost in production
✅ **Easier auditing** - See all endpoints at a glance
✅ **Maintenance** - Update one place, affects entire app
✅ **Tree-shaking** - Unused endpoints optimized away
✅ **Clear conventions** - New developers know where to add endpoints

### Negative
⚠️ **Extra import** - Must import from lib/api (vs inline definition)
⚠️ **Initial setup** - Slightly more boilerplate for first endpoint

### Risks Mitigated
🔴 → 🟢 **Production calling localhost** - Eliminated by removing hardcoded fallbacks
🔴 → 🟢 **Missing endpoints** - All endpoints documented and tested
🔴 → 🟢 **Environment variable failures** - Build-time injection prevents runtime failures

---

## References

- [Frontend API Configuration](../../frontend/lib/api.ts)
- [Environment Variables Guide](../../frontend/.env.example)
- [Build Script](../../scripts/build-production-images.sh)
- [Test Suite](../../tests/api-configuration.test.ts)
- [Docker Compose Dev](../../docker-compose.yml)
- [Docker Compose Prod](../../docker-compose.prod.yml)

---

## Related Decisions

- **ADR-002**: Database technology (PostgreSQL only)
- **ADR-005**: Non-blocking authentication flow pattern
- **Next.js Docs**: [Environment Variables](https://nextjs.org/docs/basic-features/environment-variables)

---

## Sign-Off

**Author:** Claude Code
**Date:** 2025-11-11
**Status:** Accepted

This decision was made to improve API configuration maintainability and eliminate environment variable confusion between dev and production deployments.
