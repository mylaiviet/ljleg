# CredentialMate - External Services Inventory Summary
Generated: 2025-11-12

## Summary

Total Services Found: 34
- AWS Services: 7
- Python Libraries: 27

### AWS Services (7)
1. AWS S3 (Cloud Storage) - HIPAA, PHI, Critical
2. AWS Bedrock (AI/ML) - HIPAA, PHI, Critical
3. AWS RDS PostgreSQL (Database) - HIPAA, PHI, Critical
4. AWS Secrets Manager (Secrets) - HIPAA, Critical
5. AWS SES (Email) - SOC2, Critical
6. AWS CloudWatch (Monitoring) - SOC2, Optional
7. AWS SQS (Message Queue) - Optional

### Authentication Methods
- IAM Roles (Production) - Primary
- API Keys (Development) - Fallback
- Database Connection Strings - PostgreSQL
- Environment Variables - Configuration
- JWT Secrets - Token Management

### Compliance Summary
- HIPAA Required: 10 services
- SOC2 Required: 3 services
- PHI Handling: 9 services
- Critical: 15 services

### Key Findings
✓ AWS S3 with versioning enabled for audit trail
✓ AWS Bedrock with BAA for HIPAA compliance
✓ RDS PostgreSQL with encryption at rest
✓ Secrets Manager for credential rotation
✓ SES for HIPAA-compliant email
✓ CloudWatch for audit logging
✓ Comprehensive authentication & encryption

### Python Framework Stack
- FastAPI 0.104.1 (REST API)
- Uvicorn 0.24.0 (ASGI Server)
- SQLAlchemy 2.0.23 (ORM)
- psycopg2 2.9.9 (PostgreSQL)
- Pydantic 2.5.0 (Validation)

### Security Stack
- PyJWT 2.8.0 (Authentication)
- bcrypt 4.1.1 (Password)
- cryptography 41.0.7 (Encryption)
- Prometheus 0.23.1 (Metrics)
- structlog 23.2.0 (Audit Logging)

### Document Processing
- PyMuPDF 1.23.8 (PDF Conversion)
- Pillow 10.1.0 (Image Processing)
- pytesseract 0.3.10 (OCR)
- Jinja2 3.1.6 (Templates)

### Testing & Quality
- pytest 7.4.3 (Tests)
- black 23.11.0 (Formatter)
- flake8 6.1.0 (Linter)
- mypy 1.7.1 (Type Checker)

### Critical Dependencies (Cannot function without)
1. AWS S3 - Document storage
2. AWS Bedrock - Parsing engine
3. AWS RDS - Database
4. FastAPI - API framework
5. SQLAlchemy - ORM
6. PyJWT - Authentication
7. bcrypt - Security

### CSV File Location
governance/EXTERNAL_SERVICES_INVENTORY.csv (34 services documented)

