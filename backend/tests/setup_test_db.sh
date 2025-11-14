#!/bin/bash
# Setup Test Database for CredentialMate
#
# This script creates the PostgreSQL test database for running pytest.
# Run this once before running tests for the first time.
#
# Usage: ./setup_test_db.sh
#
# Author: Claude Code
# Module: tests

set -e  # Exit on error

echo "========================================="
echo " CredentialMate Test Database Setup"
echo "========================================="
echo ""

# Configuration
TEST_DB_NAME="credentialmate_test"
POSTGRES_USER="${POSTGRES_USER:-postgres}"

# Check if PostgreSQL is running
echo "[1/3] Checking PostgreSQL status..."
if ! pg_isready -q; then
    echo "❌ ERROR: PostgreSQL is not running"
    echo ""
    echo "Please start PostgreSQL first:"
    echo "  - macOS (Homebrew): brew services start postgresql"
    echo "  - Linux (systemd): sudo systemctl start postgresql"
    echo "  - Windows: Start via Services app"
    exit 1
fi
echo "✅ PostgreSQL is running"
echo ""

# Check if test database already exists
echo "[2/3] Checking if test database exists..."
if psql -U "$POSTGRES_USER" -lqt | cut -d \| -f 1 | grep -qw "$TEST_DB_NAME"; then
    echo "⚠️  Test database '$TEST_DB_NAME' already exists"
    read -p "Do you want to drop and recreate it? (y/N) " -n 1 -r
    echo ""
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        echo "Dropping existing database..."
        dropdb -U "$POSTGRES_USER" "$TEST_DB_NAME"
        echo "✅ Dropped existing database"
    else
        echo "✅ Using existing database"
        echo ""
        echo "========================================="
        echo " Test Database Ready!"
        echo "========================================="
        echo ""
        echo "Run tests with:"
        echo "  cd backend"
        echo "  export DATABASE_URL=\"postgresql://$POSTGRES_USER:password@localhost:5432/credentialmate\""
        echo "  export SECRET_KEY=\"test-secret-key-minimum-32-characters-long\""
        echo "  pytest"
        echo ""
        exit 0
    fi
fi

# Create test database
echo "[3/3] Creating test database '$TEST_DB_NAME'..."
if createdb -U "$POSTGRES_USER" "$TEST_DB_NAME"; then
    echo "✅ Test database created successfully"
else
    echo "❌ ERROR: Failed to create test database"
    echo ""
    echo "Please check:"
    echo "  - PostgreSQL user '$POSTGRES_USER' has CREATE DATABASE privilege"
    echo "  - You have sufficient permissions"
    exit 1
fi

echo ""
echo "========================================="
echo " ✅ Setup Complete!"
echo "========================================="
echo ""
echo "Test database '$TEST_DB_NAME' is ready."
echo ""
echo "To run tests:"
echo "  cd backend"
echo "  export DATABASE_URL=\"postgresql://$POSTGRES_USER:password@localhost:5432/credentialmate\""
echo "  export SECRET_KEY=\"test-secret-key-minimum-32-characters-long\""
echo "  pytest"
echo ""
echo "Or set TEST_DATABASE_URL explicitly:"
echo "  export TEST_DATABASE_URL=\"postgresql://$POSTGRES_USER:password@localhost:5432/$TEST_DB_NAME\""
echo "  export SECRET_KEY=\"test-secret-key-minimum-32-characters-long\""
echo "  pytest"
echo ""
echo "Note: Replace 'password' with your actual PostgreSQL password"
echo ""
