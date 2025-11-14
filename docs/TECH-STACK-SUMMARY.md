# CredentialMate Tech Stack Summary

**Last Updated:** 2025-11-12
**Status:** MVP Development (v0.1.0)
**Compliance:** HIPAA-compliant architecture with audit logging and encryption

---

## Frontend

### Framework & Runtime
- **Framework:** Next.js 14.2.0
- **Runtime:** Node.js 18
- **Language:** TypeScript 5.3.3
- **Package Manager:** npm

### UI & Styling
- **CSS Framework:** Tailwind CSS 3.4.1
- **UI Components:** Radix UI (dialog, label, select, tabs)
- **Charts:** Recharts 3.3.0, Chart.js
- **Icons:** Lucide React 0.344.0
- **Utilities:** clsx, tailwind-merge, class-variance-authority

### Data & State Management
- **Data Fetching:** TanStack React Query 5.56.0
- **State:** React Context (dashboard provider hooks)
- **Date Handling:** date-fns 4.1.0, moment 2.30.1
- **File Upload:** react-dropzone 14.3.8

### Testing & Development
- **Test Framework:** Vitest 1.2.0
- **UI Testing:** Testing Library (React 14.1.2, DOM 6.1.5)
- **Storybook:** 10.0.6 (component documentation)
- **ESLint:** 8.56.0 with Next.js config
- **Build Tools:** Turbo (turbo dev, next build)

### Environment Variables
- `NEXT_PUBLIC_API_URL`: Backend API endpoint (default: `http://localhost:8000`)
- `NEXT_PUBLIC_USE_MOCK_DATA`: Toggle real/mock API calls (default: `false`)
- `NEXT_PUBLIC_USE_MOCK_UPLOAD`: Toggle real/mock file uploads (default: `false`)

### Deployment
- **Hosting:** Docker Compose (development) / TBD (production)
- **Port:** 3000
- **Health Check:** Depends on backend API availability

---

## Backend

### Framework & Runtime
- **Framework:** FastAPI 0.104.1
- **Runtime:** Python 3.11-slim
- **Server:** Uvicorn 0.24.0
- **HTTP:** Starlette 0.27.0

### Core Dependencies
- **Database ORM:** SQLAlchemy 2.0.23
- **Database Migrations:** Alembic 1.12.1
- **Database Driver:** psycopg2-binary 2.9.9

### API & Validation
- **Validation:** Pydantic 2.5.0 + Pydantic Settings 2.1.0
- **Security:**
  - PyJWT 2.8.0 (JWT tokens)
  - bcrypt 4.1.1 (password hashing)
  - cryptography 41.0.7 (encryption)
  - passlib 1.7.4 (password utilities)

### AWS Integration
- **SDK:** boto3 1.29.7, botocore 1.32.7
- **Bedrock (AI/ML):** AWS Bedrock Runtime client
  - Model: `anthropic.claude-3-sonnet-20240229-v1:0`
  - Feature: Conversational AI document parsing
  - Metrics: Prometheus tracking for API calls, tokens, duration
- **S3 (Storage):** S3 bucket for document uploads with:
  - Server-side encryption (AES256/KMS)
  - Versioning enabled for audit trail
  - Pre-signed URLs for secure downloads
- **SES (Email):** AWS SES for notification emails
- **Secrets Manager:** AWS Secrets Manager for production credentials
- **SQS (Queues):** SQS queue for async job processing (optional)

### Document Processing
- **PDF/Document Parsing:**
  - PyMuPDF 1.23.8 (PDF extraction)
  - python-docx 1.0.1 (Word documents)
  - python-pptx 0.6.23 (PowerPoint)
  - python-magic 0.4.27 (file type detection)
  - pytesseract 0.3.10 (OCR)
  - BeautifulSoup4 4.14.2 (HTML/XML parsing)
  - lxml 6.0.2 (XML processing)
- **Hybrid Approach:**
  - Rigid schema extraction (high confidence ≥90%)
  - Conversational parsing fallback (confidence 70-90%)
  - AWS Bedrock integration for complex documents

### Email & Notifications
- **Email Library:** fastapi-mail 1.4.1
- **Provider:** AWS SES (default)
- **Features:**
  - Configurable retry logic (default: 3 attempts, 60s delay)
  - Rate limiting (14 msgs/sec, SES default)
  - Template support for formatted emails

### Middleware & Security
- **CORS:** CORSMiddleware (configurable origins)
- **Audit Logging:** Custom AuditLoggingMiddleware for HIPAA compliance
  - Logs all PHI access (HIPAA 45 CFR 164.312(b))
  - Tracks user, action, resource, IP, status
  - Comprehensive audit trail for compliance
- **Rate Limiting:** slowapi 0.1.9
- **Security Headers:** Custom SecurityHeadersMiddleware
- **Metrics:** Prometheus middleware with custom registry

### Monitoring & Observability
- **Metrics Collection:** prometheus_client 0.23.1
- **Metrics Tracked:**
  - HTTP request duration, count, status
  - Active request count
  - Document parsing metrics (type, duration, confidence)
  - AWS Bedrock API usage (calls, tokens, duration)
  - Background job processing (duration, status)
  - Database connection pool metrics
  - Application version/environment info

### Testing
- **Test Framework:** pytest 7.4.3
- **Async Testing:** pytest-asyncio 0.21.1
- **Coverage:** pytest-cov 4.1.0
- **Mocking:** moto 4.2.9 (AWS service mocking)
- **HTTP Client:** responses 0.25.8 (HTTP mocking)

### Utilities
- **File Handling:** aiofiles 23.2.1, python-multipart 0.0.6
- **Logging:** structlog 23.2.0, logging configuration via core/logging.py
- **Email:** aiosmtplib 2.0.2 (SMTP client)
- **Data Processing:** pandas 2.2.0, numpy 1.26.4, pyarrow 21.0.0
- **CLI Tools:** typer 0.20.0, click 8.2.1
- **Validation:** validators 0.35.0, email-validator 2.1.0

### Environment Variables
**Database:**
- `DATABASE_URL`: PostgreSQL connection (REQUIRED, per ADR-002)
- `TEST_DATABASE_URL`: Test database URL (optional)

**Security:**
- `SECRET_KEY`: JWT signing key (≥32 characters, required in production)
- `ALGORITHM`: JWT algorithm (default: HS256)
- `ACCESS_TOKEN_EXPIRE_MINUTES`: Token lifetime (default: 30)
- `REFRESH_TOKEN_EXPIRE_DAYS`: Refresh token lifetime (default: 7)
- `ENCRYPTION_KEY`: Field-level encryption key (for NPI, SSN)

**Application:**
- `ENVIRONMENT`: dev, staging, or production
- `DEBUG`: Enable debug mode (false in production)
- `HOST`: Listen address (default: 0.0.0.0)
- `PORT`: Listen port (default: 8000)
- `RELOAD`: Auto-reload on changes (false in production)

**AWS:**
- `AWS_REGION`: AWS region (default: us-east-1)
- `AWS_ACCESS_KEY_ID`: AWS access key (optional, uses IAM role if in EC2)
- `AWS_SECRET_ACCESS_KEY`: AWS secret key (optional)
- `AWS_S3_BUCKET`: S3 bucket for document uploads
- `AWS_BEDROCK_MODEL`: Bedrock model ID
- `AWS_SQS_QUEUE_URL`: SQS queue URL for async jobs (optional)
- `AWS_SES_REGION`: SES region (default: us-east-1)
- `AWS_SES_FROM_EMAIL`: Sender email address
- `USE_MOCK_DOCUMENT_PARSER`: Use mock parser instead of Bedrock (default: false)

**File Storage:**
- `FILE_STORAGE_TYPE`: local or s3 (default: local)
- `FILE_STORAGE_LOCAL_PATH`: Local storage path (default: ./uploads)
- `S3_ENABLE_VERSIONING`: Enable S3 versioning (default: true)
- `S3_ENCRYPTION_TYPE`: AES256 or KMS (default: AES256)

**CORS & Compliance:**
- `CORS_ORIGINS`: Comma-separated allowed origins
- `AUDIT_LOG_ENABLED`: Enable audit logging (default: true)
- `ENCRYPTION_AT_REST`: Enable encryption (default: true)
- `PHI_LOGGING_DISABLED`: Disable PHI in logs (default: true)

**Features:**
- `ENABLE_CONVERSATIONAL_PARSING`: Enable conversational AI fallback (default: true)
- `CONVERSATIONAL_CONFIDENCE_THRESHOLD_HIGH`: High confidence threshold (default: 0.90)
- `CONVERSATIONAL_CONFIDENCE_THRESHOLD_LOW`: Low confidence threshold (default: 0.70)
- `EMAIL_ENABLED`: Enable email notifications (default: true)
- `EMAIL_PROVIDER`: aws_ses, sendgrid, or mock (default: aws_ses)
- `EMAIL_RETRY_ATTEMPTS`: Email retry count (default: 3)
- `EMAIL_RETRY_DELAY_SECONDS`: Email retry delay (default: 60)

### Routers & Endpoints
- **auth** - Authentication/JWT tokens
- **licenses** - Physician license management
- **cme_activities** - CME credit tracking
- **compliance** - Compliance checking and reporting
- **admin** - Admin dashboard endpoints
- **upload** - Document upload and parsing
- **delegation** - Delegation/permission management
- **notification_settings** - User notification preferences
- **documents** - Document management
- **governance** - API governance and observability

---

## Database

### Type & Version
- **DBMS:** PostgreSQL 15-alpine
- **Driver:** psycopg2-binary
- **ORM:** SQLAlchemy 2.0.23 (synchronous)
- **Migrations:** Alembic 1.12.1

### Configuration (Docker)
- **Container:** credentialmate-postgres
- **Port (Host):** 5434 → 5432 (container)
- **Database:** credentialmate_dev (development)
- **User:** credentialmate
- **Encoding:** UTF-8 with en_US.utf8 locale
- **Health Check:** pg_isready every 10 seconds

### Features
- **Connection Pooling:**
  - Pool size: 10 connections
  - Max overflow: 20 connections
  - Connection pre-ping: enabled (verify before use)
- **Logging:** SQL query logging in debug mode
- **Backup:** Persistent volumes (credentialmate-postgres-data)

### Tables/Models
Key models tracked via SQLAlchemy:
- User (with roles: Admin, Provider, Delegate)
- License (state, number, expiration)
- CME Activity (credits, completion date)
- Document (parsed content, metadata)
- Audit Log (HIPAA compliance tracking)
- Change Event (data change history)
- Token Blacklist (logout tracking)
- Notification Settings (user preferences)
- Password Reset (recovery tokens)
- Delegation (permission grants)

### Compliance
- **HIPAA:** Audit logging (all PHI access), field-level encryption, encryption at rest
- **ADR-002:** PostgreSQL-only, no SQLite fallback

---

## Storage

### Local Storage (Development)
- **Type:** Filesystem
- **Path:** `./uploads` (configurable)
- **Use:** Development and testing

### AWS S3 (Production)
- **Bucket:** `credentialmate-production-uploads` (configurable)
- **Region:** us-east-1 (configurable via AWS_REGION)
- **Encryption:** AES256 (default) or KMS
- **Versioning:** Enabled (audit trail)
- **File Organization:** By user ID and date
- **Access:** Pre-signed URLs (secure, time-limited)
- **Audit:** S3 access logging integration

### Features
- File type validation (PDF, DOCX, PPTX)
- Size limits (default: 10 MB)
- Virus scanning capability (integrated)
- Metadata tagging for data classification

---

## CI/CD Pipeline

### Version Control
- **Platform:** GitHub
- **Main Branch:** master
- **Develop Branch:** develop
- **Deployment Branches:** master (prod), develop (staging)

### GitHub Actions Workflows
Located in `.github/workflows/`:

#### 1. **ci.yml** - Main CI/CD Pipeline
- **Triggers:** Push to master/develop, pull requests
- **Jobs:**
  - **backend-tests:**
    - Python 3.11 setup
    - PostgreSQL 15 service with health checks
    - Dependency caching (pip)
    - Alembic migrations
    - pytest with coverage reporting
    - Codecov upload
  - **frontend-tests:**
    - Node.js 18 setup
    - npm install (cached)
    - Vitest run
    - Next.js build
  - **security-scan:**
    - Trivy vulnerability scanner (filesystem scan)
    - SARIF report upload to GitHub Security tab
  - **deploy-staging:**
    - Runs on develop branch (if tests pass)
    - Environment: staging
    - Status: Placeholder (echo message)
  - **deploy-production:**
    - Runs on master branch (if tests + security pass)
    - Environment: production
    - Status: Placeholder (manual approval pending)

#### 2. **Other Workflows**
- `full-orchestration.yml` - Complex orchestration tasks
- `progress-dashboard.yml` - Progress tracking
- `weekly-health-check.yml` - Automated health checks
- `security-audit.yml` - Security audits
- `orchestration-guardrails.yml` - Guardrails enforcement
- `csv-validation.yml` - CSV validation

### Build & Deployment
- **Backend Build:**
  - Docker image: `python:3.11-slim`
  - Multi-stage: Base image with dependencies
  - Non-root user: appuser (UID 1000)
  - Health check: `curl http://localhost:8000/health`

- **Frontend Build:**
  - Docker image: Node.js 18
  - Next.js build optimization
  - Static export capability

### Testing Coverage
- **Backend:** pytest with --cov-report
- **Frontend:** Vitest with coverage collection
- **Security:** Trivy scans + GitHub security alerts

### Environment Management
- **Staging:** Auto-deploy from develop (on successful tests)
- **Production:** Manual approval required on master
- **Credentials:** GitHub Secrets for environment variables

---

## Monitoring & Observability

### Metrics Collection
**Prometheus** (Docker service: credentialmate-prometheus)
- Port: 9090
- Config: `./prometheus/prometheus.yml`
- Storage: Persistent volume (prometheus_data)
- Retention: Configurable via command args
- Lifecycle: Enabled for dynamic config reload

### Metrics Visualization
**Grafana** (Docker service: credentialmate-grafana)
- Port: 3001
- Admin: admin/admin (configurable)
- Home Dashboard: `credentialmate.json`
- Persistent storage: grafana_data volume
- Data source: Prometheus (auto-configured)

### Collected Metrics
**HTTP Request Metrics:**
- `credentialmate_http_requests_total` (by method, endpoint, status)
- `credentialmate_http_request_duration_seconds` (by method, endpoint)
- `credentialmate_http_requests_in_progress` (by method, endpoint)

**Document Processing:**
- `credentialmate_documents_parsed_total` (by type, status)
- `credentialmate_document_parse_duration_seconds` (by type)
- `credentialmate_document_confidence_score` (by type)

**AWS Bedrock Integration:**
- `credentialmate_bedrock_api_calls_total` (by model, status)
- `credentialmate_bedrock_tokens_used_total` (by model, token_type)
- `credentialmate_bedrock_api_duration_seconds` (by model)

**Queue & Async Jobs:**
- `credentialmate_queue_depth`
- `credentialmate_queue_messages_in_flight`
- `credentialmate_jobs_processed_total` (by type, status)
- `credentialmate_job_processing_duration_seconds` (by type)

**Database:**
- `credentialmate_db_connections_active`
- `credentialmate_db_query_duration_seconds` (by query_type)

**Application Health:**
- `credentialmate_app_info` (version, environment)

### HIPAA-Compliant Audit Logging
**Audit Middleware** (`audit_middleware.py`):
- Automatic PHI access logging (45 CFR 164.312(b))
- Request ID tracking for tracing
- User authentication verification
- Resource and action tracking
- IP address logging (with X-Forwarded-For support)
- Comprehensive status tracking (success, failure, unauthorized, error)
- PHI field mapping by resource type

**Logged Events:**
- All PHI-containing endpoint access
- User identity and role
- Action type (GET, POST, PUT, DELETE, PATCH)
- Resource type and ID
- HTTP status code
- Request/response timing
- Client IP and user agent

### Admin Tools
**pgAdmin** (optional, Docker service: credentialmate-pgadmin)
- Port: 5050
- Access: admin@credentialmate.local / admin
- DB Connection: Pre-configured to credentialmate-postgres
- Profile: tools (start with `--profile tools`)

---

## AI & LLM Integration

### AWS Bedrock
- **Service:** AWS Bedrock Runtime (boto3 client)
- **Default Model:** `anthropic.claude-3-sonnet-20240229-v1:0`
- **Use Cases:**
  - Document content extraction and parsing
  - Conversational fallback for uncertain extractions
  - Medical document understanding
  - Credential verification assistance

### Bedrock Features
**Hybrid Parsing Strategy:**
- **Rigid Schema Extraction:** High-confidence parsing (≥90%)
- **Conversational Fallback:** Low-confidence documents (70-90%)
- **Thresholds:**
  - High confidence: ≥0.90 (use structured extraction)
  - Low confidence: 0.70-0.90 (use conversational)
  - Conversational fallback for <0.70 confidence

**Token Tracking:**
- Input tokens counted per API call
- Output tokens counted per API call
- Metrics recorded via Prometheus

### Document Parsing Pipeline
1. **File Upload** → S3 storage
2. **Type Detection** → MIME type + magic detection
3. **Extraction Attempt** → Rigid schema parser
4. **Confidence Check:**
   - ≥90%: Use extracted data
   - 70-89%: Use conversational parser for verification
   - <70%: Fall back to conversational parsing
5. **Data Validation** → Schema validation before storage
6. **Audit Log** → HIPAA-compliant logging of all access

### OpenAI Integration
- **Library:** openai 1.52.0
- **Status:** Available but not primary (Bedrock is primary for HIPAA)
- **Use:** Optional fallback or future expansion

---

## Other Integrations

### Email Notifications
**AWS SES (Simple Email Service)**
- Region: us-east-1 (configurable)
- From: noreply@credentialmate.com (configurable)
- Reply-To: support@credentialmate.com
- Rate Limit: 14 messages/second
- Features:
  - Configuration set support (bounce/complaint tracking)
  - Retry logic (3 attempts, 60-second delay)
  - Template support for formatted emails
  - HTML and plain text support

### Third-Party Services
- **Stripe** (stripe 7.8.0) - Optional payment processing
- **Selenium** (selenium 4.37.0) - Web automation/testing
- **Streamlit** (streamlit 1.31.1) - Optional analytics dashboards
- **Altair** (altair 5.5.0) - Declarative visualization

### Development & Analytics
- **Faker** (faker 20.1.0) - Test data generation
- **Rich** (rich 13.9.4) - Rich console output
- **GitPython** (gitpython 3.1.45) - Git automation
- **Plotly** (plotly 5.18.0) - Interactive visualizations
- **Seaborn** (seaborn 0.13.2) - Statistical visualization

---

## Infrastructure & Deployment

### Local Development
**Docker Compose** (`docker-compose.yml`)
```
Services:
  - postgres (PostgreSQL 15)
  - backend (FastAPI)
  - frontend (Next.js)
  - prometheus (metrics)
  - grafana (visualization)
  - pgadmin (optional, DB GUI)
```

**Network:** credentialmate-network (bridge driver)
**Volumes:** postgres_data, pgadmin_data, backend_cache, prometheus_data, grafana_data

### Development Features
- **Hot Reload:** Docker Compose watch mode (sync + rebuild)
- **Health Checks:** Service-level health endpoints
- **Service Dependencies:** Explicit ordering (backend depends on postgres)
- **Port Mapping:**
  - Frontend: 3000
  - Backend: 8000
  - Postgres: 5434
  - pgAdmin: 5050
  - Prometheus: 9090
  - Grafana: 3001

### Production Considerations
**Current Status:** Development configuration only

**Production Requirements (Future):**
- AWS RDS for PostgreSQL (managed database)
- AWS ECS/Fargate or EKS for container orchestration
- AWS ALB/NLB for load balancing
- AWS CloudWatch for centralized logging
- AWS Secrets Manager for credential rotation
- AWS VPC for network isolation
- SSL/TLS termination at load balancer
- Auto-scaling policies
- Multi-region failover (optional)

### Security Practices
- **Secrets:** .env files excluded from Docker (gitignored)
- **Non-root User:** Backend runs as appuser (UID 1000)
- **Database:** Connection pooling with pre-ping
- **HIPAA:** Audit logging, encryption at rest, field-level encryption
- **Network:** Internal service communication via Docker network
- **Health Checks:** Container-level health verification

---

## Architecture Summary

### Technology Stack Overview
```
Frontend:            Next.js 14 + React 18 + TypeScript
Backend:             FastAPI (Python 3.11) + SQLAlchemy
Database:            PostgreSQL 15
Storage:             AWS S3 (prod) / Local (dev)
AI/ML:               AWS Bedrock (Claude 3 Sonnet)
Email:               AWS SES
Metrics:             Prometheus
Visualization:       Grafana
CI/CD:               GitHub Actions
IaC (Future):        AWS CloudFormation / Terraform
Monitoring (Future): CloudWatch / X-Ray
```

### Key Decisions (ADRs)
- **ADR-002:** PostgreSQL only (no SQLite fallback)
- **HIPAA-001:** Comprehensive audit logging
- **HIPAA-004:** AWS Secrets Manager for production secrets
- **HIPAA-007:** Field-level encryption for sensitive fields
- **DOC-001:** S3-based document storage with versioning
- **NOTIF-001:** AWS SES for email notifications

### Compliance Status
- ✅ HIPAA audit logging (45 CFR 164.312(b))
- ✅ Encryption at rest (PostgreSQL + field-level)
- ✅ Encryption in transit (TLS in production)
- ✅ Access control (JWT tokens + role-based)
- ✅ Data retention (S3 versioning, audit logs)
- ✅ Incident response (audit trail for troubleshooting)

---

## Performance & Scalability

### Caching & Optimization
- **Query Caching:** SQLAlchemy connection pooling (10 + 20 overflow)
- **HTTP Caching:** Redis-ready (not yet implemented)
- **Frontend Caching:** Next.js built-in image optimization, static generation

### Rate Limiting
- **API:** slowapi (0.1.9) for rate limit enforcement
- **Email:** AWS SES rate limit (14 msgs/sec)
- **Bedrock:** API-level throttling

### Scalability Considerations
- **Horizontal Scaling:** Stateless backend containers
- **Database Scaling:** Read replicas (RDS Multi-AZ)
- **Static Assets:** S3 + CloudFront CDN
- **Async Jobs:** SQS queue integration (configured, optional)
- **Load Balancing:** ALB/NLB for distribution

---

## Development Workflow

### Local Setup
```bash
# Start full stack
docker-compose up -d

# With monitoring
docker-compose --profile monitoring up -d

# With tools (pgAdmin)
docker-compose --profile tools up -d

# View logs
docker-compose logs -f backend
```

### Testing
```bash
# Backend
cd backend
pytest --cov=app

# Frontend
cd frontend
npm run test:run

# Type checking
npm run type-check
```

### Debugging
- Backend logs: docker-compose logs backend
- Frontend logs: browser console + Next.js dev tools
- Database: pgAdmin at http://localhost:5050
- Metrics: Prometheus at http://localhost:9090
- Dashboards: Grafana at http://localhost:3001

---

## Next Steps for API Governance & Observability System

This tech stack summary establishes the foundation for:

1. **API Gateway Integration** - API governance layer on top of FastAPI
2. **Enhanced Observability** - Distributed tracing (X-Ray), centralized logging
3. **Security & Compliance** - API-level authentication, authorization, rate limiting
4. **Monitoring & Alerting** - Custom dashboards, alert rules, incident response
5. **Documentation** - OpenAPI/Swagger integration, API versioning strategy
6. **Analytics** - User behavior tracking, usage patterns, performance analytics

---

**Document Version:** 1.0
**Repository:** CredentialMate
**Contact:** CredentialMate Team
