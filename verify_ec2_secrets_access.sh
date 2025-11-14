#!/bin/bash
# TDD Verification Script: Test EC2 can access Secrets Manager
# Phase 1.3 VERIFY - Run this ON the EC2 instance
# Session: 20251112-DEPLOY-A

echo "======================================================================"
echo "TDD Verification: EC2 Secrets Manager Access Test"
echo "======================================================================"

SECRET_NAME="credentialmate/production/secrets"
REGION="us-east-1"

echo ""
echo "[TEST 1] AWS CLI installed?"
if command -v aws &> /dev/null; then
    echo "✅ AWS CLI installed: $(aws --version)"
else
    echo "❌ AWS CLI not installed"
    exit 1
fi

echo ""
echo "[TEST 2] Can retrieve secret from Secrets Manager?"
SECRET_OUTPUT=$(aws secretsmanager get-secret-value \
    --secret-id "$SECRET_NAME" \
    --region "$REGION" \
    --query SecretString \
    --output text 2>&1)

if [ $? -eq 0 ]; then
    echo "✅ Secret retrieved successfully"

    # Verify JSON structure
    echo "$SECRET_OUTPUT" | python3 -m json.tool > /dev/null 2>&1
    if [ $? -eq 0 ]; then
        echo "✅ Secret is valid JSON"
    else
        echo "❌ Secret is not valid JSON"
        exit 1
    fi

    # Count keys
    KEY_COUNT=$(echo "$SECRET_OUTPUT" | python3 -c "import sys, json; print(len(json.load(sys.stdin)))")
    echo "✅ Secret contains $KEY_COUNT keys"

    # Verify required keys present (don't display values)
    REQUIRED_KEYS=("DATABASE_URL" "SECRET_KEY" "ENCRYPTION_KEY" "AWS_ACCESS_KEY_ID" "AWS_SECRET_ACCESS_KEY")
    for KEY in "${REQUIRED_KEYS[@]}"; do
        if echo "$SECRET_OUTPUT" | python3 -c "import sys, json; d=json.load(sys.stdin); exit(0 if '$KEY' in d else 1)"; then
            echo "✅ Key present: $KEY"
        else
            echo "❌ Key missing: $KEY"
            exit 1
        fi
    done

else
    echo "❌ Failed to retrieve secret"
    echo "$SECRET_OUTPUT"
    exit 1
fi

echo ""
echo "[TEST 3] Can parse DATABASE_URL?"
DATABASE_URL=$(echo "$SECRET_OUTPUT" | python3 -c "import sys, json; print(json.load(sys.stdin)['DATABASE_URL'][:50])")
echo "✅ DATABASE_URL: ${DATABASE_URL}... (truncated)"

echo ""
echo "[TEST 4] Can load ENCRYPTION_KEY?"
ENCRYPTION_KEY=$(echo "$SECRET_OUTPUT" | python3 -c "import sys, json; print(json.load(sys.stdin)['ENCRYPTION_KEY'][:20])")
echo "✅ ENCRYPTION_KEY: ${ENCRYPTION_KEY}... (truncated)"

echo ""
echo "======================================================================"
echo "✅ ALL VERIFICATION TESTS PASSED"
echo "======================================================================"
echo ""
echo "EC2 instance can successfully:"
echo "  - Access AWS Secrets Manager"
echo "  - Retrieve production secrets"
echo "  - Parse all 5 required keys"
echo ""
echo "✅ Phase 1 (AWS Secrets Manager) COMPLETE"
