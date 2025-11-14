#!/bin/bash
# CredentialMate EC2 User Data Script
# Session: 20251109-174043
# This script runs on first boot to set up the production environment

set -e  # Exit on error

# Logging
exec > >(tee /var/log/user-data.log)
exec 2>&1

echo "============================================"
echo "CredentialMate Production Setup"
echo "Starting at: $(date)"
echo "============================================"

# Update system
echo "[1/10] Updating system packages..."
apt-get update -y
apt-get upgrade -y

# Install dependencies
echo "[2/10] Installing dependencies..."
apt-get install -y \
    apt-transport-https \
    ca-certificates \
    curl \
    gnupg \
    lsb-release \
    software-properties-common \
    git \
    awscli \
    jq \
    postgresql-client

# Install Docker
echo "[3/10] Installing Docker..."
curl -fsSL https://get.docker.com -o get-docker.sh
sh get-docker.sh
systemctl enable docker
systemctl start docker

# Install Docker Compose
echo "[4/10] Installing Docker Compose..."
curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
chmod +x /usr/local/bin/docker-compose

# Install Nginx
echo "[5/10] Installing Nginx..."
apt-get install -y nginx
systemctl enable nginx

# Install Certbot for Let's Encrypt
echo "[6/10] Installing Certbot..."
apt-get install -y certbot python3-certbot-nginx

# Create application directory
echo "[7/10] Creating application directory..."
mkdir -p /opt/credentialmate
cd /opt/credentialmate

# Get secrets from AWS Secrets Manager
echo "[8/10] Fetching secrets from AWS Secrets Manager..."
aws secretsmanager get-secret-value \
    --secret-id credentialmate/db-password \
    --region us-east-1 \
    --query SecretString \
    --output text > /opt/credentialmate/db-secret.json

aws secretsmanager get-secret-value \
    --secret-id credentialmate/jwt-secret \
    --region us-east-1 \
    --query SecretString \
    --output text > /opt/credentialmate/jwt-secret.txt

# Extract database credentials
DB_HOST=$(jq -r '.host' /opt/credentialmate/db-secret.json)
DB_PORT=$(jq -r '.port' /opt/credentialmate/db-secret.json)
DB_NAME=$(jq -r '.dbname' /opt/credentialmate/db-secret.json)
DB_USER=$(jq -r '.username' /opt/credentialmate/db-secret.json)
DB_PASSWORD=$(jq -r '.password' /opt/credentialmate/db-secret.json)
JWT_SECRET=$(cat /opt/credentialmate/jwt-secret.txt)

# Create environment file for backend
echo "[9/10] Creating environment configuration..."
cat > /opt/credentialmate/backend.env <<EOF
DATABASE_URL=postgresql://${DB_USER}:${DB_PASSWORD}@${DB_HOST}:${DB_PORT}/${DB_NAME}
SECRET_KEY=${JWT_SECRET}
AWS_REGION=us-east-1
AWS_S3_BUCKET=credentialmate-documents
ENVIRONMENT=production
DEBUG=false
CORS_ORIGINS=https://credentialmate.com,https://www.credentialmate.com
ALLOWED_HOSTS=credentialmate.com,www.credentialmate.com
EOF

# Create environment file for frontend
cat > /opt/credentialmate/frontend.env <<EOF
NEXT_PUBLIC_API_URL=https://credentialmate.com/api
NODE_ENV=production
EOF

# Configure Nginx (basic config - will update after cloning repo)
echo "[10/10] Configuring Nginx basic setup..."
cat > /etc/nginx/sites-available/credentialmate <<'NGINX_CONFIG'
server {
    listen 80;
    server_name credentialmate.com www.credentialmate.com;

    # Temporary response until app is deployed
    location / {
        return 200 'CredentialMate server is ready! Application deployment in progress...\n';
        add_header Content-Type text/plain;
    }

    location /health {
        return 200 'OK\n';
        add_header Content-Type text/plain;
    }
}
NGINX_CONFIG

ln -sf /etc/nginx/sites-available/credentialmate /etc/nginx/sites-enabled/
rm -f /etc/nginx/sites-enabled/default
nginx -t
systemctl restart nginx

# Clean up sensitive files
rm -f /opt/credentialmate/db-secret.json
chmod 600 /opt/credentialmate/backend.env
chmod 600 /opt/credentialmate/frontend.env
chmod 600 /opt/credentialmate/jwt-secret.txt

# Create deployment marker
echo "Production server initialized at $(date)" > /opt/credentialmate/INITIALIZED

echo "============================================"
echo "Setup complete at: $(date)"
echo "Server is ready for application deployment"
echo "============================================"
