#!/bin/bash
#
# Production Database Seeding Script
# =====================================
#
# This script should be run ON the EC2 instance (not locally)
# The EC2 instance has access to RDS, local machine does not.
#
# Location: /home/ubuntu/credentialmate/scripts/seed_production_database.sh
# Run as:   bash scripts/seed_production_database.sh
#
# Purpose: Seeds test users to production RDS database
# Issue: ISSUE-029 - Missing Test Users in Production Database
#

set -e  # Exit on error

echo "=========================================="
echo "Production Database Seeding"
echo "=========================================="
echo ""

# Verify we're in the right directory
if [ ! -f "scripts/seed_users.py" ]; then
    echo "ERROR: scripts/seed_users.py not found"
    echo "Please run this script from the repository root"
    exit 1
fi

echo "[1/4] Loading environment variables..."
cd backend
source .env 2>/dev/null || echo "Note: .env not found (may be in AWS Secrets Manager)"
cd ..

echo "[2/4] Getting database password from AWS Secrets Manager..."
DB_SECRET=$(aws secretsmanager get-secret-value \
    --secret-id credentialmate/db-password \
    --query SecretString \
    --output text \
    --region us-east-1)

# Parse JSON to extract values
DB_HOST=$(echo $DB_SECRET | jq -r '.host')
DB_USER=$(echo $DB_SECRET | jq -r '.username')
DB_PASSWORD=$(echo $DB_SECRET | jq -r '.password')
DB_NAME=$(echo $DB_SECRET | jq -r '.dbname')
DB_PORT=$(echo $DB_SECRET | jq -r '.port')

echo "   Host: $DB_HOST"
echo "   User: $DB_USER"
echo "   Database: $DB_NAME"
echo ""

echo "[3/4] Testing database connection..."
python << 'PYTHON_TEST'
import sys
import psycopg2
import os

host = os.environ.get('DB_HOST')
user = os.environ.get('DB_USER')
password = os.environ.get('DB_PASSWORD')
dbname = os.environ.get('DB_NAME')
port = os.environ.get('DB_PORT', 5432)

try:
    conn = psycopg2.connect(
        host=host,
        user=user,
        password=password,
        database=dbname,
        port=int(port)
    )
    cursor = conn.cursor()
    cursor.execute("SELECT version();")
    version = cursor.fetchone()
    print(f"✅ Connected to: {version[0][:60]}...")
    cursor.close()
    conn.close()
except Exception as e:
    print(f"❌ Connection failed: {e}")
    sys.exit(1)
PYTHON_TEST

echo ""
echo "[4/4] Seeding users to production database..."

# Construct database URL with proper URL encoding for special password characters
# Note: psycopg2 connection string has special character rules
export DATABASE_URL="postgresql://$DB_USER:$DB_PASSWORD@$DB_HOST:$DB_PORT/$DB_NAME"

python scripts/seed_users.py --apply 2>&1 | tee seed_output.log

if [ $? -eq 0 ]; then
    echo ""
    echo "=========================================="
    echo "✅ DATABASE SEEDING SUCCESSFUL"
    echo "=========================================="
    echo ""
    echo "Test users have been seeded to production:"
    echo "  - admin@test.com / test1234"
    echo "  - provider@test.com / test1234"
    echo "  - + 12 additional users (see seed_users.py)"
    echo ""
    echo "You can now test login at:"
    echo "  https://credentialmate.com/login"
    exit 0
else
    echo ""
    echo "=========================================="
    echo "❌ DATABASE SEEDING FAILED"
    echo "=========================================="
    echo ""
    echo "Check seed_output.log for details"
    exit 1
fi
