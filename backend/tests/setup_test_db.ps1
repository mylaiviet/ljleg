<#
.SYNOPSIS
    Setup CredentialMate PostgreSQL test database (Windows PowerShell version).

.DESCRIPTION
    Mirrors backend/tests/setup_test_db.sh behaviour for Windows environments.
    Performs the following steps:
      1. Verifies that PostgreSQL client utilities are available and the server is reachable.
      2. Creates the credentialmate_test database if it does not exist.
      3. Prompts before dropping and recreating an existing database.
      4. Provides clear instructions for running backend tests.

.USAGE
    PS> ./setup_test_db.ps1

.NOTES
    Author: ChatGPT Codex
    Module: tests
#>

param()

$ErrorActionPreference = "Stop"

Write-Host "========================================="
Write-Host " CredentialMate Test Database Setup"
Write-Host "========================================="
Write-Host ""

$testDbName = "credentialmate_test"
$postgresUser = if ([string]::IsNullOrWhiteSpace($env:POSTGRES_USER)) { "postgres" } else { $env:POSTGRES_USER }

function Test-CommandAvailable {
    param([string]$CommandName)
    return [bool](Get-Command $CommandName -ErrorAction SilentlyContinue)
}

function Test-PostgresRunning {
    param([string]$UserName)

    if (Test-CommandAvailable "pg_isready") {
        & pg_isready | Out-Null
        return $LASTEXITCODE -eq 0
    }

    if (-not (Test-CommandAvailable "psql")) {
        throw "PostgreSQL client utilities (psql) not found in PATH. Install PostgreSQL or add bin directory to PATH."
    }

    & psql -U $UserName -d postgres -c "SELECT 1;" 1>$null 2>$null
    return $LASTEXITCODE -eq 0
}

function Invoke-PostgresNonQuery {
    param(
        [string]$Sql,
        [string]$UserName
    )

    & psql -U $UserName -d postgres -c $Sql
    if ($LASTEXITCODE -ne 0) {
        throw "Failed executing SQL command: $Sql"
    }
}

Write-Host "[1/3] Checking PostgreSQL status..."
try {
    if (-not (Test-PostgresRunning -UserName $postgresUser)) {
        throw "PostgreSQL is not responding for user '$postgresUser'. Ensure the server is running and reachable."
    }
    Write-Host "✅ PostgreSQL is running" -ForegroundColor Green
} catch {
    Write-Host "❌ ERROR: $($_.Exception.Message)" -ForegroundColor Red
    Write-Host ""
    Write-Host "Please start PostgreSQL first:"
    Write-Host "  - Windows Services: Start the PostgreSQL service (e.g., postgresql-x64-16)"
    Write-Host "  - Docker: docker start <container-name>"
    Write-Host ""
    Write-Host "If client tools are missing, install PostgreSQL or ensure pg_isready/psql are in PATH."
    exit 1
}
Write-Host ""

Write-Host "[2/3] Checking if test database exists..."
try {
    $dbExistsQuery = "SELECT 1 FROM pg_database WHERE datname='$testDbName';"
    $result = & psql -U $postgresUser -d postgres -tAc $dbExistsQuery
    if ($LASTEXITCODE -ne 0) {
        throw "Unable to query PostgreSQL for existing databases. Ensure the user '$postgresUser' has sufficient privileges."
    }
} catch {
    Write-Host "❌ ERROR: $($_.Exception.Message)" -ForegroundColor Red
    exit 1
}

$dbExists = -not [string]::IsNullOrWhiteSpace($result)

if ($dbExists) {
    Write-Host "⚠️  Test database '$testDbName' already exists."
    $response = Read-Host "Do you want to drop and recreate it? (y/N)"
    if ($response -match '^[Yy]$') {
        Write-Host "Dropping existing database..."
        try {
            Invoke-PostgresNonQuery -Sql "DROP DATABASE IF EXISTS $testDbName;" -UserName $postgresUser
            Write-Host "✅ Dropped existing database"
        } catch {
            Write-Host "❌ ERROR: Failed to drop database '$testDbName'." -ForegroundColor Red
            Write-Host $_.Exception.Message
            exit 1
        }
    } else {
        Write-Host "✅ Using existing database"
        Write-Host ""
        Write-Host "========================================="
        Write-Host " Test Database Ready!"
        Write-Host "========================================="
        Write-Host ""
        Write-Host "Run backend tests with:"
        Write-Host "  cd backend"
        Write-Host "  $env:ComSpec /c `"set DATABASE_URL=postgresql://$postgresUser:password@localhost:5432/credentialmate`""
        Write-Host "  $env:ComSpec /c `"set SECRET_KEY=test-secret-key-minimum-32-characters-long`""
        Write-Host "  pytest"
        Write-Host ""
        Write-Host "Or configure TEST_DATABASE_URL explicitly:"
        Write-Host "  set TEST_DATABASE_URL=postgresql://$postgresUser:password@localhost:5432/$testDbName"
        Write-Host "  set SECRET_KEY=test-secret-key-minimum-32-characters-long"
        Write-Host "  pytest"
        Write-Host ""
        Write-Host "Note: Replace 'password' with your actual PostgreSQL password."
        exit 0
    }
}

Write-Host "[3/3] Creating test database '$testDbName'..."
try {
    Invoke-PostgresNonQuery -Sql "CREATE DATABASE $testDbName;" -UserName $postgresUser
    Write-Host "✅ Test database created successfully" -ForegroundColor Green
} catch {
    Write-Host "❌ ERROR: Failed to create test database '$testDbName'." -ForegroundColor Red
    Write-Host $_.Exception.Message
    Write-Host ""
    Write-Host "Please verify that user '$postgresUser' has CREATE DATABASE privileges."
    exit 1
}

Write-Host ""
Write-Host "========================================="
Write-Host " ✅ Setup Complete!"
Write-Host "========================================="
Write-Host ""
Write-Host "Test database '$testDbName' is ready."
Write-Host ""
Write-Host "To run backend tests:"
Write-Host "  cd backend"
Write-Host "  set DATABASE_URL=postgresql://$postgresUser:password@localhost:5432/credentialmate"
Write-Host "  set SECRET_KEY=test-secret-key-minimum-32-characters-long"
Write-Host "  pytest"
Write-Host ""
Write-Host "Or configure the test database URL explicitly:"
Write-Host "  set TEST_DATABASE_URL=postgresql://$postgresUser:password@localhost:5432/$testDbName"
Write-Host "  set SECRET_KEY=test-secret-key-minimum-32-characters-long"
Write-Host "  pytest"
Write-Host ""
Write-Host "Remember to replace 'password' with your PostgreSQL password or set PGPASSWORD for non-interactive usage."
Write-Host ""
