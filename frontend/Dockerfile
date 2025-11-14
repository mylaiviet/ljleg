# ============================================================================
# CredentialMate Frontend Development Dockerfile
# ============================================================================
# This Dockerfile runs the Next.js frontend in development mode.
# It enables hot-reloading and uses development dependencies.
#
# Usage: docker-compose up frontend
# The docker-compose.yml handles volume mounting for live code reloading.
# ============================================================================

FROM node:18-alpine

WORKDIR /app

# Set environment for development
ENV NODE_ENV=development
ENV NEXT_PUBLIC_API_URL=http://localhost:8000

# Install dependencies
COPY package*.json ./
RUN npm install

# Copy source code
COPY . .

# Expose port 3000
EXPOSE 3000

# Start the Next.js development server
CMD ["npm", "run", "dev"]
