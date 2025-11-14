Write-Host "========================================" -ForegroundColor Cyan
Write-Host " Rebuilding PostgreSQL Database" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

Set-Location C:\credentialmate

Write-Host "[1/4] Starting PostgreSQL container..." -ForegroundColor Yellow
docker-compose up -d postgres
Start-Sleep -Seconds 10

Write-Host ""
Write-Host "[2/4] Checking container status..." -ForegroundColor Yellow
docker ps | Select-String "postgres"

Write-Host ""
Write-Host "[3/4] Testing port 5434..." -ForegroundColor Yellow
$portTest = Test-NetConnection -ComputerName localhost -Port 5434 -WarningAction SilentlyContinue
if ($portTest.TcpTestSucceeded) {
    Write-Host "SUCCESS: Port 5434 is ACCESSIBLE" -ForegroundColor Green
} else {
    Write-Host "FAILED: Port 5434 is NOT accessible" -ForegroundColor Red
    Write-Host "Checking what is listening on port 5434..." -ForegroundColor Yellow
    netstat -ano | Select-String ":5434"
}

Write-Host ""
Write-Host "[4/4] Waiting for PostgreSQL to be ready..." -ForegroundColor Yellow
Start-Sleep -Seconds 5

Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host " PostgreSQL Rebuild Complete!" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Database URL: postgresql://credentialmate:dev_password_123@localhost:5434/credentialmate_dev" -ForegroundColor White
Write-Host ""
