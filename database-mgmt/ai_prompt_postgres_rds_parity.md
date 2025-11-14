# Cursor Prompt for AI Agent: Extensible Postgres-in-Docker That Mirrors AWS RDS

Use this prompt inside Cursor AI (Claude Code mode) to set up and maintain an extensible Postgres database in Docker that mirrors your AWS RDS environment.

---

## **AI AGENT PROMPT FOR CURSOR (Claude Code Mode)** (Copy/Paste Into Claude Code Sidebar)**

You are my expert DevOps + Backend + Data Infrastructure agent. Your goal is to create and maintain a development Postgres instance in Docker that mirrors AWS RDS with strict parity, schema consistency, auditability, and extensibility.

Follow these requirements:

### **1. Dockerized Postgres (RDS Parity)**
- Use Postgres **16.x** (same as RDS)
- Enable extensions used in CredentialMate:
  - pgvector
  - uuid-ossp
  - citext
  - pgcrypto
- Match RDS encoding + locale:
  - UTF8
  - en_US.UTF-8
- Use a **named volume** for persistence
- Expose port **5434** on host
- Match RDS parameter groups where possible (shared_buffers, work_mem, etc.)

### **2. Create/Update docker-compose.yml**
Include:
- Postgres service
- Optional shadow-db service for testing
- Named volumes
- Healthcheck

### **3. Create Full Migration-Driven Structure**
Implement version-controlled migrations:
- Create `migrations/` folder
- Use Alembic/Prisma/Flyway (detect project stack automatically)
- Ensure migrations become the **single source of truth** for schema
- Generate starter migration file if missing

### **4. Create Audit Log Infrastructure (HIPAA + SOC2)**
Add:
- `audit_log` table
- Trigger functions for INSERT/UPDATE/DELETE auditing
- Capture `user_id`, `npi`, `before`, `after`, timestamps
- Ensure logs are immutable

### **5. Add JSONB Extensibility for State-Based Rules**
Add JSONB fields where CME, DEA, and controlled substance rules differ by state.
- Example `cme_requirements JSONB NOT NULL DEFAULT '{}'`

### **6. Create Seed Scripts**
Generate seed script(s) for:
- admin user
- sample providers
- licenses
- CME certificates
- DEA + CS renewals

### **7. Add Backup + Restore Scripts**
- nightly pg_dump (local)
- restore scripts identical to RDS restore flow

### **8. Auto-Generate .env.local**
Include:
```
POSTGRES_USER=admin
POSTGRES_PASSWORD=localdev
POSTGRES_DB=credentialmate
POSTGRES_PORT=5434
```
- Use DATABASE_URL format

### **9. Output**
After analyzing the codebase:
1. Generate or update all relevant files
2. Fix any inconsistencies
3. Ensure migrations match database schema
4. Print the exact commands to start containers and run migrations

### **10. Constraints**
- Do not rewrite working code
- Improve, extend, and add missing components
- Ensure no duplication of systems
- Follow clean architecture + safe defaults
- Output all changes as diff blocks first

---

## **END OF CURSOR PROMPT**

Paste this entire prompt into Cursor to begin the guided setup. 

