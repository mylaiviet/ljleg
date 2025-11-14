#!/bin/bash
# CredentialMate Frontend Deployment Script
# Fixes registration CORS issue by deploying frontend with correct API URL
# Date: 2025-11-11

set -e  # Exit on error

echo "==================================="
echo "CredentialMate Frontend Deployment"
echo "==================================="
echo ""

# Configuration
SSH_KEY="~/.ssh/credentialmate-prod-key-2025.pem"
SSH_USER="ubuntu"
SERVER_IP="13.217.16.65"
IMAGE_NAME="credentialmate-frontend:latest"
TEMP_TAR="/tmp/credentialmate-frontend-fixed.tar.gz"

# Step 1: Export Docker image
echo "[1/6] Exporting Docker image..."
docker save $IMAGE_NAME | gzip > $TEMP_TAR
echo "✅ Image exported to $TEMP_TAR"
echo "Size: $(du -h $TEMP_TAR | cut -f1)"
echo ""

# Step 2: Transfer to EC2
echo "[2/6] Transferring image to EC2..."
scp -i $SSH_KEY $TEMP_TAR $SSH_USER@$SERVER_IP:/tmp/
echo "✅ Image transferred successfully"
echo ""

# Step 3: Load image on EC2
echo "[3/6] Loading Docker image on EC2..."
ssh -i $SSH_KEY $SSH_USER@$SERVER_IP "gunzip -c /tmp/credentialmate-frontend-fixed.tar.gz | docker load"
echo "✅ Image loaded on server"
echo ""

# Step 4: Restart backend (for CORS changes)
echo "[4/6] Restarting backend container..."
ssh -i $SSH_KEY $SSH_USER@$SERVER_IP "cd /opt/credentialmate && docker-compose -f docker-compose.prod.yml restart backend"
echo "✅ Backend restarted"
echo ""

# Step 5: Restart frontend
echo "[5/6] Restarting frontend container..."
ssh -i $SSH_KEY $SSH_USER@$SERVER_IP "cd /opt/credentialmate && docker-compose -f docker-compose.prod.yml up -d frontend"
echo "✅ Frontend restarted"
echo ""

# Step 6: Verify deployment
echo "[6/6] Verifying deployment..."
ssh -i $SSH_KEY $SSH_USER@$SERVER_IP "cd /opt/credentialmate && docker-compose -f docker-compose.prod.yml ps"
echo ""

# Show logs
echo "==================================="
echo "Recent Frontend Logs:"
echo "==================================="
ssh -i $SSH_KEY $SSH_USER@$SERVER_IP "docker logs credentialmate-frontend-prod --tail 20"
echo ""

echo "==================================="
echo "Recent Backend Logs:"
echo "==================================="
ssh -i $SSH_KEY $SSH_USER@$SERVER_IP "docker logs credentialmate-backend-prod --tail 20"
echo ""

echo "==================================="
echo "✅ Deployment Complete!"
echo "==================================="
echo ""
echo "Next steps:"
echo "1. Test registration at https://www.credentialmate.com/register"
echo "2. Check browser console for errors (F12)"
echo "3. Verify API calls go to http://credentialmate.com:8001"
echo ""
echo "If issues persist, check:"
echo "- Backend logs: docker logs credentialmate-backend-prod"
echo "- Frontend logs: docker logs credentialmate-frontend-prod"
echo "- CORS config: cat /opt/credentialmate/backend.env | grep CORS"
echo ""
