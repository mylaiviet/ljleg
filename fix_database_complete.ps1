# CredentialMate Database Fix Script
# This script stops the broken Windows PostgreSQL, rebuilds with Docker, and seeds data
# MUST BE RUN AS ADMINISTRATOR

Write-Host "========================================" -ForegroundColor Cyan
Write-Host " CredentialMate Database Complete Fix" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Check if running as administrator
$currentPrincipal = New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())
$isAdmin = $currentPrincipal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)

if (-not $isAdmin) {
    Write-Host "ERROR: This script must be run as Administrator!" -ForegroundColor Red
    Write-Host "Right-click PowerShell and select 'Run as Administrator'" -ForegroundColor Yellow
    Write-Host ""
    pause
    exit 1
}

Set-Location C:\credentialmate

Write-Host "[1/7] Finding and stopping Windows PostgreSQL services..." -ForegroundColor Yellow
$postgresServices = Get-Service | Where-Object {$_.DisplayName -like "*postgre*"}
if ($postgresServices) {
    foreach ($service in $postgresServices) {
        Write-Host "  Found service: $($service.Name) ($($service.DisplayName))" -ForegroundColor White
        Write-Host "  Status: $($service.Status)" -ForegroundColor White
        if ($service.Status -eq "Running") {
            Write-Host "  Stopping service..." -ForegroundColor Yellow
            try {
                Stop-Service -Name $service.Name -Force -ErrorAction Stop
                Write-Host "  Service stopped successfully!" -ForegroundColor Green
            } catch {
                Write-Host "  WARNING: Could not stop service: $_" -ForegroundColor Red
            }
        }
    }
} else {
    Write-Host "  No Windows PostgreSQL services found (this is OK)" -ForegroundColor Gray
}

Write-Host ""
Write-Host "[2/7] Stopping all Docker containers..." -ForegroundColor Yellow
docker-compose down 2>$null
Start-Sleep -Seconds 3

Write-Host ""
Write-Host "[3/7] Removing PostgreSQL volume..." -ForegroundColor Yellow
docker volume rm credentialmate_postgres_data -ErrorAction SilentlyContinue 2>$null
docker volume rm credentialmate-postgres-data -ErrorAction SilentlyContinue 2>$null
Start-Sleep -Seconds 2

Write-Host ""
Write-Host "[4/7] Starting fresh PostgreSQL container..." -ForegroundColor Yellow
docker-compose up -d postgres
Write-Host "  Waiting for PostgreSQL to be healthy (15 seconds)..." -ForegroundColor Gray
Start-Sleep -Seconds 15

Write-Host ""
Write-Host "[5/7] Checking PostgreSQL status..." -ForegroundColor Yellow
$containerStatus = docker ps --filter "name=credentialmate-postgres" --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"
Write-Host $containerStatus -ForegroundColor White

Write-Host ""
Write-Host "[6/7] Running database migrations..." -ForegroundColor Yellow
Set-Location backend
try {
    python -m alembic upgrade head
    if ($LASTEXITCODE -eq 0) {
        Write-Host "  Migrations completed successfully!" -ForegroundColor Green
    } else {
        Write-Host "  ERROR: Migrations failed!" -ForegroundColor Red
        Write-Host "  Check the error messages above" -ForegroundColor Yellow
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
Write-Host "[7/7] Seeding database with test users..." -ForegroundColor Yellow
try {
    python scripts/seed_all.py
    if ($LASTEXITCODE -eq 0) {
        Write-Host "  Database seeded successfully!" -ForegroundColor Green
    } else {
        Write-Host "  WARNING: Seeding may have had issues" -ForegroundColor Yellow
    }
} catch {
    Write-Host "  ERROR: Could not seed database: $_" -ForegroundColor Red
}

Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host " Database Fix Complete!" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Test credentials:" -ForegroundColor White
Write-Host "  Email:    lauren.chen@example.com" -ForegroundColor Green
Write-Host "  Password: TestPass123!" -ForegroundColor Green
Write-Host ""
Write-Host "Database URL: postgresql://credentialmate:dev_password_123@localhost:5434/credentialmate_dev" -ForegroundColor Gray
Write-Host ""
Write-Host "Next steps:" -ForegroundColor White
Write-Host "  1. Your backend should already be running" -ForegroundColor Gray
Write-Host "  2. Navigate to http://localhost:3000/login" -ForegroundColor Gray
Write-Host "  3. Login with the credentials above" -ForegroundColor Gray
Write-Host ""
pause
