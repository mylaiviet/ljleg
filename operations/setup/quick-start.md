# Quick Start - CredentialMate Developer Guide

**Last Updated**: 2025-11-05
**Project Status**: Week 1 Complete (~90%), Week 2 In Progress

---

## 📊 Current Project Status

```
✅ Week 1: Core CRUD APIs & Frontend Components (~90% complete)
   - Backend: Auth, Licenses, CME Activities (66 tests passing)
   - Frontend: Auth, Licenses, CME components (15 hook tests passing)
   - Database: PostgreSQL with 182 realistic test records

🔄 Week 2: Compliance Dashboard & Calendar (IN PROGRESS)
   - Backend: Compliance API complete (ready for frontend)
   - Frontend: Dashboard page needs to be built

🔜 Week 3: AI Document Upload (~2 weeks away)
   - PDF upload with drag-and-drop
   - AI extraction of CME certificate data
   - Human verification workflow
```

---

## 🚀 Quick Start Options

### Option 1: Test Existing Features (Week 1 Complete) - 15 minutes

**What's working:**
- User authentication (login/register)
- License management (add/edit/delete)
- CME activity tracking (add/edit/delete)

### Option 2: Test New Compliance Dashboard (Week 2) - 5 minutes

**What's ready:**
- Backend API for compliance status
- Backend API for gap analysis
- Frontend dashboard page needs to be built by Cursor AI

### Option 3: Check Backend Only - 2 minutes

**Verify all APIs are working**

---

## Option 1: Test Week 1 Features (15 minutes)

### Step 1: Start Backend (if not running)

```bash
# Terminal 1: Backend
cd backend
python -m uvicorn main:app --reload
```

**Verify**: Open http://localhost:8000/health
**Should see**: `{"status":"healthy"}`

### Step 2: Start Frontend

```bash
# Terminal 2: Frontend
cd frontend
npm run dev
```

**Verify**: Open http://localhost:3000
**Should see**: Login page

### Step 3: Login with Test User

Open browser: http://localhost:3000/login

**Test credentials**:
- Email: `lauren.chen@example.com`
- Password: `TestPass123!`

**Other test users** (see [seed_data/README.md](seed_data/README.md)):
- `michael.rodriguez@example.com` / TestPass123!
- `sarah.johnson@example.com` / TestPass123!

### Step 4: Test License Management (5 minutes)

1. Go to: http://localhost:3000/dashboard/licenses
2. You should see 2-5 existing licenses (from seed data)
3. Click "Add License"
4. Fill form with:
   - State: California
   - License Type: MD
   - License Number: TEST123456
   - Issue Date: 2024-01-01
   - Expiration Date: 2026-12-31
5. Submit and verify new license appears in list

### Step 5: Test CME Activity Tracking (5 minutes)

1. Go to: http://localhost:3000/dashboard/cme-activities
2. You should see 8-12 existing activities (from seed data)
3. Click "Log CME Activity"
4. Fill form with:
   - Title: "Test CME Course"
   - Activity Type: Course
   - Category: Clinical
   - Credits: 10.0
   - Completion Date: 2025-01-15
   - State: CA
5. Submit and verify:
   - New activity appears in list
   - Total credits increase

---

## Option 2: Test Compliance Dashboard API (5 minutes)

**Backend API is ready, frontend UI needs to be built by Cursor AI**

### Test Compliance Status API

```bash
# Get auth token first
curl -X POST http://localhost:8000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"lauren.chen@example.com","password":"TestPass123!"}'

# Copy the access_token from response, then:
curl -X GET http://localhost:8000/api/compliance/status \
  -H "Authorization: Bearer YOUR_TOKEN_HERE"
```

**Should see**:
- Overall compliance status
- Per-state breakdown with CME progress
- Days until expiration
- Action items
- Color-coded status (green/yellow/red)

### Test Gap Analysis API

```bash
curl -X GET http://localhost:8000/api/compliance/gap-analysis \
  -H "Authorization: Bearer YOUR_TOKEN_HERE"
```

**Should see**:
- Total CME hours needed per state
- Category-by-category breakdown
- Urgency levels
- Personalized recommendations

**Documentation**: [modules/compliance/API-CONTRACT.md](modules/compliance/API-CONTRACT.md)

---

## Option 3: Quick Backend Verification (2 minutes)

### Test All API Endpoints

```bash
# Health check
curl http://localhost:8000/health

# API documentation (open in browser)
http://localhost:8000/api/docs

# Auth endpoints
http://localhost:8000/api/docs#/Authentication

# License endpoints
http://localhost:8000/api/docs#/Licenses

# CME endpoints
http://localhost:8000/api/docs#/CME%20Activities

# Compliance endpoints (NEW - Week 2)
http://localhost:8000/api/docs#/Compliance
```

**All endpoints documented with examples at**: http://localhost:8000/api/docs

---

## ✅ Success Criteria

### Week 1 Complete (~90%):
- ✅ Backend: 66 tests passing, 74.72% coverage
- ✅ Frontend: 15 hook tests passing
- ✅ Database: 182 realistic test records
- ✅ User can login and access dashboard
- ✅ User can manage licenses (CRUD)
- ✅ User can track CME activities (CRUD)
- 🔄 Frontend-backend integration (component field alignment in progress)

### Week 2 Ready to Build:
- ✅ Compliance API complete (4 endpoints)
- ✅ Gap analysis logic implemented
- ✅ Report generation working
- 🔲 Compliance dashboard UI (Cursor AI to build)
- 🔲 Calendar component (Cursor AI to build)

---

## 📚 Documentation References

**Current Implementation**:
- [modules/auth/API-CONTRACT.md](modules/auth/API-CONTRACT.md) - Auth API v1.0.1
- [modules/licenses/API-CONTRACT.md](modules/licenses/API-CONTRACT.md) - License API v1.0.0
- [modules/cme/API-CONTRACT.md](modules/cme/API-CONTRACT.md) - CME API v1.0.0
- [modules/compliance/API-CONTRACT.md](modules/compliance/API-CONTRACT.md) - Compliance API v1.0.0 (NEW)

**Planning & Architecture**:
- [docs/planning/08-PHASE-PLAN.md](docs/planning/08-PHASE-PLAN.md) - Implementation roadmap
- [docs/planning/02-ARCHITECTURE-DECISIONS.md](docs/planning/02-ARCHITECTURE-DECISIONS.md) - 12 ADRs
- [.orchestration/TASKS.md](.orchestration/TASKS.md) - Current task status

**Test Data**:
- [seed_data/README.md](seed_data/README.md) - Seed data documentation
- [seed_data/state_requirements/cme_requirements.json](seed_data/state_requirements/cme_requirements.json) - 50 states CME requirements

---

## 🔮 What's Next (Week 2-3)

### Immediate Next Steps (Week 2):
1. **Cursor AI**: Build compliance dashboard page
2. **Cursor AI**: Build calendar component
3. **Cursor AI**: Finish frontend-backend integration (field alignment)
4. **User**: Test compliance dashboard with real data

### Coming Soon (Week 3 - ~2 weeks):
1. **AI Document Upload**:
   - Drag-and-drop PDF certificates
   - AI extracts: title, credits, date, category
   - Human verification with confidence scores
   - One-click save to CME activities

2. **Smart Document Sorting**:
   - Auto-categorize by activity type
   - Match to state requirements
   - Intelligent category suggestions

**Sample certificates ready**: [seed_data/sample_documents/cme_certificates/](seed_data/sample_documents/cme_certificates/)

**Timeline to AI Upload Testing**: ~2 weeks (after Week 2 complete)

---

## 🚨 Troubleshooting

### Backend Issues

**Backend won't start**:
```bash
# Check if port 8000 is in use
netstat -ano | findstr :8000

# Kill process if needed
taskkill /F /PID <PID>

# Restart backend
cd backend
python -m uvicorn main:app --reload
```

**Database connection error**:
```bash
# Check PostgreSQL is running
# Windows: Check Services for PostgreSQL

# Verify .env file exists
cd backend
cat .env

# Should contain:
# DATABASE_URL=postgresql://user:password@localhost:5432/credentialmate
```

**Tests failing**:
```bash
# Run tests to see errors
cd backend
python -m pytest -v

# Check coverage
python -m pytest --cov=app --cov-report=term-missing
```

### Frontend Issues

**Frontend won't start**:
```bash
# Reinstall dependencies
cd frontend
rm -rf node_modules
npm install

# Clear Next.js cache
rm -rf .next

# Restart
npm run dev
```

**Login fails**:
- ✅ Check backend is running: http://localhost:8000/health
- ✅ Verify credentials: `lauren.chen@example.com` / `TestPass123!`
- ✅ Check browser console for errors
- ✅ Try different test user from seed data

**No data shows / Empty lists**:
- ✅ Check database has seed data:
  ```bash
  cd backend
  python -c "from app.database import get_db; from app.models import User; db = next(get_db()); print(f'Users: {db.query(User).count()}')"
  ```
- ✅ If no data, run seed scripts:
  ```bash
  cd scripts
  python seed_all.py
  ```

**CORS errors**:
- Check `backend/main.py` has CORS middleware configured
- Verify `NEXT_PUBLIC_API_URL` in frontend env matches backend URL
- Try restarting both backend and frontend

**Component TypeScript errors**:
- Normal if components haven't been updated to match API contracts yet
- Check [TASKS.md](.orchestration/TASKS.md) handoff notices for field name changes
- Update component field names to match API contracts

---

## 📞 Getting Help

**For specific issues**:
1. Check [.orchestration/ISSUES_LOG.md](.orchestration/ISSUES_LOG.md) for known issues
2. Check [.orchestration/CHANGES_LOG.md](.orchestration/CHANGES_LOG.md) for recent changes
3. Review API contracts in `modules/*/API-CONTRACT.md`

**For development questions**:
1. Check [docs/planning/01-LESSONS-LEARNED.md](docs/planning/01-LESSONS-LEARNED.md)
2. Review [docs/planning/02-ARCHITECTURE-DECISIONS.md](docs/planning/02-ARCHITECTURE-DECISIONS.md)
3. See [.orchestration/KNOWLEDGE_BASE.md](.orchestration/KNOWLEDGE_BASE.md)

**For task coordination**:
1. Check [.orchestration/TASKS.md](.orchestration/TASKS.md) for current work
2. Look for handoff notices at bottom of TASKS.md
3. See agent-specific configs in `.ai/agents/`

---

## 🎯 Key Metrics (Current)

**Backend**:
- 📊 66 tests passing
- 📈 74.72% code coverage
- 🏗️ 4 modules: Auth, Licenses, CME, Compliance
- 🔌 15 API endpoints active

**Frontend**:
- 🧪 15 hook tests passing
- 🎨 3 feature modules built
- 🔐 Auth + protected routes working
- 📝 Feature flag system operational

**Database**:
- 👥 14 test users
- 📜 42 licenses across 30+ states
- 📚 126 CME activities
- 🗺️ 50 states CME requirements

**Documentation**:
- 📖 8 planning documents
- 📋 12 architecture decisions (ADRs)
- 📝 4 API contracts
- 🤝 Multi-agent orchestration system

---

## 🚀 Ready to Start?

1. **Backend devs**: Start with Option 3 (Backend Verification)
2. **Frontend devs**: Start with Option 1 (Test Week 1 Features)
3. **Full-stack**: Test backend APIs first, then frontend
4. **Week 2 work**: Check compliance API documentation and start building dashboard

**Happy coding! 🎉**
