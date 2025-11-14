# Quick Check: Is Mock Parsing Disabled?

## One-Line Checks

### Local Development
```bash
cd backend && python -c "from dotenv import load_dotenv; import os; load_dotenv(); print('Mock:', os.getenv('USE_MOCK_DOCUMENT_PARSER', 'NOT SET'))"
```
**Expected:** `Mock: false`

### Docker Environment
```bash
docker-compose config | grep USE_MOCK_DOCUMENT_PARSER
```
**Expected:** `USE_MOCK_DOCUMENT_PARSER: "false"`

### Runtime Check (Backend Running)
```bash
curl http://localhost:8000/api/upload/health | jq .mock_mode
```
**Expected:** `false`

---

## Quick Fix Commands

### If Mock is Still Enabled

**Local Dev:**
```bash
echo "USE_MOCK_DOCUMENT_PARSER=false" >> backend/.env
```

**Docker:**
```bash
# Edit docker-compose.yml line 80:
USE_MOCK_DOCUMENT_PARSER: "false"

# Restart
docker-compose down && docker-compose up -d
```

---

## Status Indicators

| Check | Expected | Problem |
|-------|----------|---------|
| `backend/.env` | `USE_MOCK_DOCUMENT_PARSER=false` | Mock enabled in local dev |
| `docker-compose.yml` | `USE_MOCK_DOCUMENT_PARSER: "false"` | Mock enabled in Docker |
| `.env` (root) | Contains AWS credentials | Docker can't access AWS |
| Health endpoint | `"mock_mode": false` | Fallback to mock (AWS issue) |
| Logs | No "Using mock mode" warning | AWS credentials invalid |

---

## What Mock Data Looks Like

If mock data is still loading, you'll see:

1. **In API response:**
   ```json
   {
     "parsing_method": "mock",
     "parsing_metadata": {
       "routing_reason": "mock_mode"
     }
   }
   ```

2. **In logs:**
   ```
   WARNING: Bedrock client not initialized. Using mock mode.
   ```

3. **Same data every time** (random but predictable)

---

## Real AWS Parsing Indicators

When working correctly:

1. **Variable data** (different for each document)
2. **Processing time:** 2-5 seconds (vs instant for mock)
3. **Confidence scores** that vary by document quality
4. **No "mock" in parsing_method**

---

## Emergency Rollback

```bash
# If AWS is down and you need mock data temporarily:

# Local
sed -i 's/USE_MOCK_DOCUMENT_PARSER=false/USE_MOCK_DOCUMENT_PARSER=true/' backend/.env

# Docker
sed -i 's/USE_MOCK_DOCUMENT_PARSER: "false"/USE_MOCK_DOCUMENT_PARSER: "true"/' docker-compose.yml
docker-compose restart backend
```
