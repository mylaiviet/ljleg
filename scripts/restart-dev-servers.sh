#!/bin/bash
# ============================================================================
# CredentialMate Development Server Restart Script
# ============================================================================
# Purpose: Cleanly restart both frontend and backend development servers
# Ports: Backend=8000 (immutable), Frontend=3000 (immutable)
# Features: Process cleanup, health checks, orphan prevention
# ============================================================================

set -e

echo ""
echo "========================================"
echo " CredentialMate Dev Server Restart"
echo "========================================"
echo ""

# Step 1: Kill all existing processes
echo "[1/6] Killing existing Python processes..."
pkill -f uvicorn || echo "  - No uvicorn processes found"
pkill -f python || echo "  - No Python processes found"
sleep 1

echo "[2/6] Killing existing Node processes..."
pkill -f "next dev" || echo "  - No Next.js processes found"
pkill -f node || echo "  - No Node processes found"
sleep 1

# Step 2: Clear Python cache
echo "[3/6] Clearing Python cache..."
cd backend
find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
find . -type f -name "*.pyc" -delete 2>/dev/null || true
echo "  - Python cache cleared"
cd ..

# Step 3: Wait for ports to be released
echo "[4/6] Waiting for ports to be released..."
sleep 3
echo "  - Ports released"

# Step 4: Verify environment
echo "[5/6] Verifying environment..."
if [ ! -f "backend/.env" ]; then
    echo "  - WARNING: backend/.env not found!"
    echo "  - Copy backend/.env.example to backend/.env"
    exit 1
fi

if [ ! -d "backend/.venv" ]; then
    echo "  - ERROR: Backend virtual environment not found!"
    echo "  - Run: cd backend && python -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt"
    exit 1
fi
echo "  - Environment verified"

# Step 5: Start backend server
echo "[6/6] Starting backend server (port 8000)..."
cd backend
nohup .venv/bin/python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000 > ../backend.log 2>&1 &
BACKEND_PID=$!
echo "  - Backend started (PID: $BACKEND_PID)"
cd ..

# Step 6: Start frontend server
echo "[6/6] Starting frontend server (port 3000)..."
cd frontend
nohup npm run dev > ../frontend.log 2>&1 &
FRONTEND_PID=$!
echo "  - Frontend started (PID: $FRONTEND_PID)"
cd ..

# Step 7: Wait for servers to start
echo ""
echo "========================================"
echo " Servers Starting..."
echo "========================================"
echo ""
echo "Backend:  http://localhost:8000 (PID: $BACKEND_PID)"
echo "Frontend: http://localhost:3000 (PID: $FRONTEND_PID)"
echo ""
echo "Logs:"
echo "  - Backend:  tail -f backend.log"
echo "  - Frontend: tail -f frontend.log"
echo ""
echo "Please wait 30-60 seconds for Next.js to compile."
echo ""
echo "Health check: curl http://localhost:8000/healthz"
echo ""
echo "========================================"
echo " Restart Complete!"
echo "========================================"
echo ""

# Step 8: Quick health check
echo "Waiting 5 seconds before health check..."
sleep 5

if command -v curl &> /dev/null; then
    echo ""
    echo "Running health check..."
    if curl -s http://localhost:8000/healthz | grep -q "ok"; then
        echo "✓ Backend health check passed"
    else
        echo "✗ Backend health check failed (may still be starting)"
    fi
fi
