# CredentialMate Database Fix Script (No Admin Required)
# This script uses a different port to avoid the broken Windows PostgreSQL

Write-Host "========================================" -ForegroundColor Cyan
Write-Host " CredentialMate Database Fix (Port 5435)" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "NOTE: Port 5434 is blocked by a broken PostgreSQL service." -ForegroundColor Yellow
Write-Host "This script will use port 5435 instead." -ForegroundColor Yellow
Write-Host ""

Set-Location C:\credentialmate

Write-Host "[1/6] Stopping Docker containers..." -ForegroundColor Yellow
docker-compose down 2>$null
Start-Sleep -Seconds 3

Write-Host ""
Write-Host "[2/6] Removing PostgreSQL volume..." -ForegroundColor Yellow
docker volume rm credentialmate_postgres_data -ErrorAction SilentlyContinue 2>$null
docker volume rm credentialmate-postgres-data -ErrorAction SilentlyContinue 2>$null

Write-Host ""
Write-Host "[3/6] Starting PostgreSQL on port 5435..." -ForegroundColor Yellow
docker run -d `
  --name credentialmate-postgres-temp `
  -e POSTGRES_DB=credentialmate_dev `
  -e POSTGRES_USER=credentialmate `
  -e POSTGRES_PASSWORD=dev_password_123 `
  -p 5435:5432 `
  postgres:15-alpine

Write-Host "  Waiting for PostgreSQL to be ready (15 seconds)..." -ForegroundColor Gray
Start-Sleep -Seconds 15

Write-Host ""
Write-Host "[4/6] Updating .env to use port 5435..." -ForegroundColor Yellow
$envPath = "backend\.env"
$envContent = Get-Content $envPath -Raw
$envContent = $envContent -replace "localhost:5434", "localhost:5435"
Set-Content $envPath $envContent
Write-Host "  Updated DATABASE_URL to use port 5435" -ForegroundColor Green

Write-Host ""
Write-Host "[5/6] Running database migrations..." -ForegroundColor Yellow
Set-Location backend
try {
    python -m alembic upgrade head 2>&1
    if ($LASTEXITCODE -eq 0) {
        Write-Host "  Migrations completed successfully!" -ForegroundColor Green
    } else {
        Write-Host "  ERROR: Migrations failed!" -ForegroundColor Red
        Set-Location ..
        pause
        exit 1
    }
} catch {
    Write-Host "  ERROR: Could not run migrations: $_" -ForegroundColor Red
    Set-Location ..
    pause
    exit 1
}
Set-Location ..

Write-Host ""
Write-Host "[6/6] Seeding database with test users..." -ForegroundColor Yellow
try {
    python scripts/seed_all.py 2>&1
    Write-Host "  Database seeded successfully!" -ForegroundColor Green
} catch {
    Write-Host "  ERROR: Could not seed database: $_" -ForegroundColor Red
}

Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host " Database Setup Complete!" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "IMPORTANT: Database is now running on PORT 5435" -ForegroundColor Yellow
Write-Host ""
Write-Host "Test credentials:" -ForegroundColor White
Write-Host "  Email:    lauren.chen@example.com" -ForegroundColor Green
Write-Host "  Password: TestPass123!" -ForegroundColor Green
Write-Host ""
Write-Host "Database URL: postgresql://credentialmate:dev_password_123@localhost:5435/credentialmate_dev" -ForegroundColor Gray
Write-Host ""
Write-Host "Next steps:" -ForegroundColor White
Write-Host "  1. Restart your backend if it's running" -ForegroundColor Yellow
Write-Host "  2. Navigate to http://localhost:3000/login" -ForegroundColor Gray
Write-Host "  3. Login with the credentials above" -ForegroundColor Gray
Write-Host ""
pause
