# Local Development Guide

**Last Updated**: 2025-11-06
**Maintained by**: Claude Code

---

## Quick Start (Fastest Development Experience)

### Option 1: Docker Compose with Watch Mode (Recommended)

**Best for**: Full-stack development with auto-reload on file changes

```bash
# Start all services with watch mode (Docker Compose 2.22+)
docker-compose watch

# What you get:
# - Backend auto-reloads on .py file changes (no restart needed!)
# - Frontend auto-reloads on .tsx/.ts file changes
# - Database persists across restarts
# - No manual refresh needed
```

**How it works**:
- Backend: Changes to `backend/app/**/*.py` → FastAPI auto-reloads (1-2 seconds)
- Frontend: Changes to `frontend/**/*.tsx` → Next.js hot reload (instant)
- Dependencies: Changes to `requirements.txt` or `package.json` → Container rebuilds

### Option 2: Local Development (Without Docker)

**Best for**: Faster iteration, no Docker overhead

#### Backend (FastAPI)
```bash
cd backend

# Install dependencies
pip install -r requirements.txt

# Run with auto-reload (already enabled in main.py)
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Server starts at: http://localhost:8000
# API docs at: http://localhost:8000/api/docs
```

**Auto-reload is enabled**: FastAPI watches `backend/app/**/*.py` and reloads on changes.

#### Frontend (Next.js)

**Standard mode** (Webpack):
```bash
cd frontend

# Install dependencies
npm install

# Run with standard bundler
npm run dev

# Server starts at: http://localhost:3000
```

**Turbo mode** (Faster - Experimental):
```bash
cd frontend

# Run with Turbopack (5-10x faster cold starts)
npm run dev:turbo

# Server starts at: http://localhost:3000
```

**What's faster**:
- Turbopack: ~50-80% faster hot reload
- Webpack (standard): More stable, battle-tested

---

## Performance Comparison

| Method | Backend Reload | Frontend Reload | Setup Time | Stability |
|--------|----------------|-----------------|------------|-----------|
| **Docker watch** | 1-2s | Instant | 5 min (initial build) | ⭐⭐⭐⭐ |
| **Local + Webpack** | Instant | 1-2s | 2 min | ⭐⭐⭐⭐⭐ |
| **Local + Turbopack** | Instant | <1s | 2 min | ⭐⭐⭐⭐ (experimental) |
| **Docker (old way)** | Manual restart | Manual restart | 5 min | ⭐⭐⭐ |

---

## Auto-Reload Configuration

### Backend (FastAPI)

**Already enabled** in `backend/app/main.py`:
```python
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,  # ✅ Auto-reload enabled
    )
```

**Docker Compose** (`docker-compose.yml`):
```yaml
backend:
  environment:
    RELOAD: "true"  # ✅ FastAPI reload enabled
  develop:
    watch:
      - action: sync
        path: ./backend/app
        target: /app/app
        ignore:
          - __pycache__
          - "*.pyc"
```

**What gets reloaded**:
- ✅ `backend/app/**/*.py` - All Python source files
- ✅ Route handlers (`routers/*.py`)
- ✅ Models (`models/*.py`)
- ✅ Services (`services/*.py`)
- ❌ `requirements.txt` - Requires container rebuild

### Frontend (Next.js)

**Already enabled** by Next.js (no config needed):
- Fast Refresh is enabled by default
- Changes to `.tsx`, `.ts`, `.jsx`, `.js` files trigger hot reload

**Docker Compose** (`docker-compose.yml`):
```yaml
frontend:
  develop:
    watch:
      - action: sync
        path: ./frontend
        target: /app
        ignore:
          - node_modules
          - .next
```

**What gets reloaded**:
- ✅ `frontend/**/*.tsx` - All React components
- ✅ `frontend/**/*.ts` - All TypeScript files
- ✅ `frontend/app/**/*` - All App Router pages
- ✅ `frontend/components/**/*` - All components
- ❌ `package.json` - Requires container rebuild

**Turbopack optimization** (`next.config.js`):
```javascript
webpack: (config, { dev, isServer }) => {
  if (dev && !isServer) {
    config.watchOptions = {
      poll: 1000, // Check for changes every second
      aggregateTimeout: 300, // Delay rebuild after change
    }
  }
  return config
}
```

**Enable Turbopack**:
```bash
npm run dev:turbo  # Use Turbopack instead of Webpack
```

---

## Docker Compose Watch Mode

### Requirements
- Docker Compose **v2.22+** (includes `watch` feature)
- Check version: `docker-compose version`

### Commands

```bash
# Start with watch mode (recommended)
docker-compose watch

# Start services without watch (old way)
docker-compose up

# Rebuild containers (if dependencies changed)
docker-compose up --build

# Stop services
docker-compose down

# View logs
docker-compose logs -f backend
docker-compose logs -f frontend

# Check service status
docker-compose ps
```

### Watch Mode Behavior

**Backend (FastAPI)**:
- **Sync**: Changes to `backend/app/**/*.py` → File synced → FastAPI reloads
- **Rebuild**: Changes to `backend/requirements.txt` → Container rebuilds
- **Time**: 1-2 seconds for sync, 30-60 seconds for rebuild

**Frontend (Next.js)**:
- **Sync**: Changes to `frontend/**/*.tsx` → File synced → Next.js hot reload
- **Rebuild**: Changes to `frontend/package.json` → Container rebuilds
- **Time**: Instant for sync, 60-90 seconds for rebuild

**Database (PostgreSQL)**:
- No watch mode (database state persists)
- Data stored in volume: `credentialmate-postgres-data`

---

## Troubleshooting

### Backend not reloading

**Check 1**: Is `RELOAD=true` set?
```bash
docker-compose exec backend env | grep RELOAD
# Expected: RELOAD=true
```

**Check 2**: Is FastAPI running in reload mode?
```bash
docker-compose logs backend | grep "Uvicorn running"
# Expected: "Reloading enabled"
```

**Fix**: Restart backend service
```bash
docker-compose restart backend
```

### Frontend not hot reloading

**Check 1**: Is Next.js in development mode?
```bash
docker-compose exec frontend env | grep NODE_ENV
# Expected: NODE_ENV=development
```

**Check 2**: Are you modifying the right files?
- ✅ Components in `frontend/app/**/*.tsx`
- ✅ Components in `frontend/components/**/*.tsx`
- ❌ Files in `node_modules/` (ignored)
- ❌ Files in `.next/` (ignored)

**Fix**: Clear Next.js cache
```bash
cd frontend
npm run clear-cache
npm run dev
```

### Docker Compose watch not working

**Check Docker Compose version**:
```bash
docker-compose version
# Required: 2.22.0 or higher
```

**Upgrade Docker Compose**:
```bash
# Windows (Docker Desktop)
# Update Docker Desktop to latest version

# macOS (Homebrew)
brew upgrade docker-compose

# Linux
sudo curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
sudo chmod +x /usr/local/bin/docker-compose
```

**Fallback**: Use `docker-compose up` (manual reload)

---

## Performance Tips

### 1. Use Local Dev for Fastest Iteration

**When to use**:
- Working on UI/UX (frontend only)
- Testing API logic (backend only)
- Need instant feedback (<1 second)

**Setup**:
```bash
# Terminal 1: Backend
cd backend
python -m uvicorn app.main:app --reload

# Terminal 2: Frontend
cd frontend
npm run dev:turbo  # Use Turbopack for speed
```

**Speed**: Instant hot reload (0.1-0.5 seconds)

### 2. Use Docker Watch for Full Integration

**When to use**:
- Testing backend + frontend together
- Need database integration
- Testing Docker-specific behavior

**Setup**:
```bash
docker-compose watch
```

**Speed**: 1-2 seconds hot reload

### 3. Optimize Webpack Performance (Frontend)

**Already configured** in `next.config.js`:
- `poll: 1000` - Check for changes every second
- `aggregateTimeout: 300` - Wait 300ms before rebuilding

**Further optimization**:
```bash
# Use Turbopack (experimental, 5-10x faster)
npm run dev:turbo
```

### 4. Optimize FastAPI Performance (Backend)

**Already configured**:
- `reload=True` in `main.py`
- Uvicorn watches all `.py` files

**Further optimization**:
- Exclude test files from watch (already done)
- Use `--reload-dir` to limit watch scope (optional)

---

## Development Workflow Recommendations

### Scenario 1: Frontend UI Work (Cursor AI)

**Best setup**: Local frontend + Docker backend
```bash
# Terminal 1: Start backend + database
docker-compose up backend postgres

# Terminal 2: Start frontend locally
cd frontend
npm run dev:turbo
```

**Why**:
- Instant frontend hot reload (<0.5s)
- Backend API available for integration
- Database available for data

### Scenario 2: Backend API Work (Claude Code)

**Best setup**: Local backend + Docker database
```bash
# Terminal 1: Start database only
docker-compose up postgres

# Terminal 2: Start backend locally
cd backend
python -m uvicorn app.main:app --reload
```

**Why**:
- Instant backend reload (<0.5s)
- Database available for queries
- No frontend overhead

### Scenario 3: Full-Stack Integration

**Best setup**: Docker Compose watch mode
```bash
docker-compose watch
```

**Why**:
- All services running (backend, frontend, database)
- Auto-reload on file changes
- Matches production environment

### Scenario 4: Testing Deployment

**Best setup**: Docker Compose (production mode)
```bash
docker-compose -f docker-compose.prod.yml up
```

**Why**:
- Test production build process
- Verify environment variables
- Test container networking

---

## Port Configuration (CRITICAL - DO NOT MODIFY)

**IMPORTANT**: Ports are locked to ensure consistency across all development environments and AI agent sessions.

### Backend Port: 8000 (FIXED)
- **Configuration**: Set in `backend/.env` (PORT=8000)
- **Default**: `backend/app/core/config.py` (default: 8000)
- **Why locked**: Frontend expects backend on port 8000, CORS configured for this port
- **Override**: Only override in your local `.env` file (not committed to git)

### Frontend Port: 3000 (FIXED)
- **Configuration**: Set in `frontend/.env.local` (PORT=3000)
- **Script**: `frontend/package.json` dev script (`next dev -p 3000`)
- **Why locked**: Backend CORS expects frontend on port 3000
- **Override**: Only override in your local `.env.local` file (not committed to git)

**AI Agents**: DO NOT modify port configuration. See agent config files for port rules:
- `.ai/agents/cursor-ai-config.md` - Frontend port rules
- `.ai/agents/claude-code-config.md` - Backend port rules

---

## Environment Variables

### Backend (`.env` or docker-compose.yml)

**Template**: Copy `backend/.env.example` to `backend/.env` and fill in your values.

```bash
# Server Configuration (DO NOT MODIFY PORT)
PORT=8000
HOST=0.0.0.0

# Development
ENVIRONMENT=development
DEBUG=true
RELOAD=true  # Enable FastAPI auto-reload

# Database
DATABASE_URL=postgresql://credentialmate:dev_password@postgres:5432/credentialmate_dev

# Security
SECRET_KEY=development-secret-key-change-in-production

# CORS (allow frontend)
CORS_ORIGINS=http://localhost:3000,http://localhost:3001
```

### Frontend (`.env.local`)

**Template**: Copy `frontend/.env.example` to `frontend/.env.local` and fill in your values.

```bash
# Server Configuration (DO NOT MODIFY PORT)
PORT=3000

# API endpoint
NEXT_PUBLIC_API_URL=http://localhost:8000

# Mock data (for development without backend)
NEXT_PUBLIC_USE_MOCK_DATA=false  # Set to true to use mock data
```

**Note**: Both `.env` and `.env.local` files are gitignored. Each developer can have their own local configuration, but ports should remain 8000 (backend) and 3000 (frontend) for consistency.

---

## Next Steps

1. **Choose your setup**: Local dev or Docker Compose watch
2. **Start services**: Follow commands above
3. **Make changes**: Files auto-reload (no refresh needed!)
4. **Test integration**: Backend at :8000, Frontend at :3000
5. **Commit changes**: Use git workflow

---

## Additional Resources

- [FastAPI Auto-reload Docs](https://www.uvicorn.org/settings/#development)
- [Next.js Fast Refresh](https://nextjs.org/docs/architecture/fast-refresh)
- [Docker Compose Watch](https://docs.docker.com/compose/file-watch/)
- [Turbopack (Next.js)](https://nextjs.org/docs/architecture/turbopack)

---

**Questions?** Check [CLAUDE.md](CLAUDE.md) or ask in project chat.
