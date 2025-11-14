# Clear Cache Script for CredentialMate Frontend
# This script clears Next.js, TypeScript, and node_modules caches
# Run from the frontend directory: .\clear-cache.ps1

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  CredentialMate Cache Clearing Tool" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Check if we're in the frontend directory
if (-not (Test-Path "package.json")) {
    Write-Host "Error: This script must be run from the frontend directory." -ForegroundColor Red
    Write-Host "Please run: cd frontend; .\clear-cache.ps1" -ForegroundColor Yellow
    exit 1
}

# Level 1: Clear Next.js build cache
Write-Host "Level 1: Clearing Next.js build cache (.next/)..." -ForegroundColor Yellow
if (Test-Path ".next") {
    Remove-Item -Recurse -Force .next -ErrorAction SilentlyContinue
    Write-Host "  ✓ Next.js cache cleared" -ForegroundColor Green
} else {
    Write-Host "  - No .next directory found (already clean)" -ForegroundColor Gray
}

# Clear TypeScript build cache
Write-Host "Level 1: Clearing TypeScript cache (tsconfig.tsbuildinfo)..." -ForegroundColor Yellow
if (Test-Path "tsconfig.tsbuildinfo") {
    Remove-Item -Force tsconfig.tsbuildinfo -ErrorAction SilentlyContinue
    Write-Host "  ✓ TypeScript cache cleared" -ForegroundColor Green
} else {
    Write-Host "  - No tsconfig.tsbuildinfo found (already clean)" -ForegroundColor Gray
}

# Level 2: Clear node_modules cache
Write-Host "Level 2: Clearing node_modules cache..." -ForegroundColor Yellow
if (Test-Path "node_modules\.cache") {
    Remove-Item -Recurse -Force node_modules\.cache -ErrorAction SilentlyContinue
    Write-Host "  ✓ node_modules cache cleared" -ForegroundColor Green
} else {
    Write-Host "  - No node_modules/.cache found (already clean)" -ForegroundColor Gray
}

Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  Cache Clearing Complete!" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Next Steps:" -ForegroundColor Yellow
Write-Host "1. Restart TypeScript server in IDE:" -ForegroundColor White
Write-Host "   - Press Ctrl+Shift+P" -ForegroundColor Gray
Write-Host "   - Type: TypeScript: Restart TS Server" -ForegroundColor Gray
Write-Host "   - Press Enter" -ForegroundColor Gray
Write-Host ""
Write-Host "2. (Optional) Rebuild project:" -ForegroundColor White
Write-Host "   npm run build" -ForegroundColor Gray
Write-Host ""
Write-Host "3. (Optional) Start dev server:" -ForegroundColor White
Write-Host "   npm run dev" -ForegroundColor Gray
Write-Host ""

