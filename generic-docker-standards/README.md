# Generic Docker Build Standards & Toolkit

**Version**: 1.0
**Created**: 2025-11-10
**Purpose**: Reusable Docker build validation and deployment toolkit for any project

---

## Overview

This toolkit provides a production-ready Docker build and deployment system that can be adapted to any project. It prevents common mistakes like:

- ❌ Localhost URLs in production builds
- ❌ Environment files copied into Docker images
- ❌ Missing environment variables
- ❌ Insufficient disk space during builds
- ❌ Unverified builds deployed to production

## What's Included

1. **Configuration File** (`docker-build-config.yaml`) - Project-specific settings
2. **Validation Scripts** - Pre-build and post-build checks
3. **Build Scripts** - Automated build orchestration
4. **Documentation Templates** - Checklists and runbooks
5. **Dockerfile Templates** - Best practices with inline documentation

## Quick Start

### 1. Copy to Your Project

```bash
# Copy the entire toolkit
cp -r generic-docker-standards /path/to/your/project/

# Or copy individual components
cp generic-docker-standards/docker-build-config.yaml /path/to/your/project/
cp generic-docker-standards/scripts/* /path/to/your/project/scripts/
```

### 2. Configure for Your Project

Edit `docker-build-config.yaml`:

```yaml
project:
  name: "yourproject"
  production_url: "https://yourproject.com"

images:
  backend:
    name: "yourproject-backend"
    dockerfile: "backend/Dockerfile"
    context: "backend/"
    port: 8000

  frontend:
    name: "yourproject-frontend"
    dockerfile: "frontend/Dockerfile.prod"
    context: "frontend/"
    port: 3000
    build_args:
      - name: "NEXT_PUBLIC_API_URL"
        value: "https://yourproject.com/api"
```

### 3. Run Validation

```bash
# Validate environment
python scripts/validate-docker-build.py --config docker-build-config.yaml --env production

# Build with validation
./scripts/build-from-config.sh docker-build-config.yaml production
```

## Components

### Configuration File (`docker-build-config.yaml`)

The single source of truth for your project's Docker configuration:

- Project metadata (name, URLs, ports)
- Image definitions (names, paths, build args)
- Environment variables (required, optional)
- Validation rules (localhost patterns, required files)
- Infrastructure details (AWS, registry)

### Scripts

#### `validate-docker-build.py`
Reads config and validates:
- Docker/Docker Compose versions
- Required files exist
- Environment variables configured correctly
- No localhost in production configs
- Sufficient disk space

#### `build-from-config.sh`
Orchestrates the build:
1. Runs validation
2. Builds images with correct arguments
3. Verifies built images
4. Generates build report
5. Optionally pushes to registry

#### `verify-docker-image.py`
Tests built images:
- Container can start
- Environment variables correct
- No secrets in image
- Health checks pass
- No localhost references

### Documentation Templates

#### `CHECKLIST_TEMPLATE.md`
6-phase Docker rebuild checklist:
1. Pre-Build Validation
2. Build Phase
3. Image Testing
4. Registry Phase
5. Deployment Phase
6. Post-Deployment Validation

Includes project-specific variables that are auto-replaced from config.

#### `RUNBOOK_TEMPLATE.md`
Production deployment runbook template:
- Pre-deployment checklist
- Build instructions
- Deployment steps
- Post-deployment validation
- Rollback procedures
- Troubleshooting guide

Variables are replaced with values from config file.

### Dockerfile Templates

#### `Dockerfile.backend.template`
Best practices for backend services:
- Multi-stage builds
- Build arguments for metadata
- Non-root user
- Health checks
- Extensive inline documentation

#### `Dockerfile.frontend.template`
Best practices for frontend applications:
- Build-time environment variables
- .env file exclusion
- Localhost detection warnings
- Multi-stage optimization

## Adaptation Guide

### For a New Project (5 minutes)

1. **Copy the toolkit**
   ```bash
   cp -r generic-docker-standards /path/to/new/project/
   cd /path/to/new/project/
   ```

2. **Edit `docker-build-config.yaml`**
   - Update `project.name`
   - Update `project.production_url`
   - Update image names
   - Update file paths
   - Update ports
   - Update environment variables

3. **Run setup script** (generates documentation)
   ```bash
   python generic-docker-standards/setup-project.py
   ```

   This will:
   - Generate customized checklist from template
   - Generate customized runbook from template
   - Copy scripts to `scripts/` folder
   - Update script references to use your config

4. **Test the validation**
   ```bash
   python scripts/validate-docker-build.py --config docker-build-config.yaml --env local
   ```

5. **Build your first image**
   ```bash
   ./scripts/build-from-config.sh docker-build-config.yaml local
   ```

### For Different Technology Stacks

The toolkit supports any Docker-based project:

#### Python/FastAPI Backend
```yaml
images:
  backend:
    dockerfile: "backend/Dockerfile"
    base_image: "python:3.11-slim"
    health_endpoint: "/health"
```

#### Node.js/Express Backend
```yaml
images:
  backend:
    dockerfile: "server/Dockerfile"
    base_image: "node:18-alpine"
    health_endpoint: "/api/health"
```

#### React/Vue/Angular Frontend
```yaml
images:
  frontend:
    dockerfile: "client/Dockerfile"
    build_args:
      - name: "VITE_API_URL"  # or REACT_APP_API_URL
        value: "https://yourproject.com/api"
```

#### Java/Spring Boot
```yaml
images:
  backend:
    dockerfile: "Dockerfile"
    base_image: "openjdk:17-slim"
    health_endpoint: "/actuator/health"
```

#### Go/Gin
```yaml
images:
  backend:
    dockerfile: "Dockerfile"
    base_image: "golang:1.21-alpine"
    health_endpoint: "/health"
```

## Universal Patterns

These patterns apply to **any** Docker project and are enforced by this toolkit:

### 1. Build-Time vs Runtime Configuration

**Build-Time** (baked into image):
- API URLs for frontend applications
- Feature flags
- Build metadata (git commit, timestamp)

Use Docker `ARG`:
```dockerfile
ARG API_URL=https://production.com/api
ENV REACT_APP_API_URL=$API_URL
```

**Runtime** (changeable per deployment):
- Database credentials
- Secret keys
- AWS credentials
- Service endpoints

Use environment variables from docker-compose or Kubernetes:
```yaml
environment:
  DATABASE_URL: ${DATABASE_URL}
  SECRET_KEY: ${SECRET_KEY}
```

### 2. Never Copy .env Files

**Always exclude**:
```dockerignore
.env
.env.local
.env.*.local
.env.development
.env.production
*.pem
*.key
```

**Why**: .env files contain:
- Development localhost URLs → CORS errors in production
- Secrets → security vulnerabilities
- Developer-specific config → inconsistent builds

### 3. Three-Stage Validation

1. **Pre-Build**: Catch config errors before building
2. **Build**: Use correct arguments and track metadata
3. **Post-Build**: Verify image correctness before deployment

### 4. Image Tagging Strategy

Always tag with multiple identifiers:
```bash
yourproject-backend:latest
yourproject-backend:20251110-143022
yourproject-backend:abc1234  # git commit
```

Benefits:
- `latest` for current deployment
- `timestamp` for rollback by time
- `git-commit` for rollback to specific code version

### 5. Localhost Detection

Always scan for localhost references in production builds:
```bash
# In built images
docker run --rm yourimage sh -c 'grep -r "localhost" /app || echo OK'

# In environment variables
docker run --rm yourimage sh -c 'env | grep localhost'
```

### 6. Health Checks

Every production image should have a health check:
```dockerfile
HEALTHCHECK --interval=30s --timeout=10s --retries=3 \
  CMD curl -f http://localhost:8000/health || exit 1
```

### 7. Non-Root User

Security best practice:
```dockerfile
RUN useradd -m -u 1000 appuser
USER appuser
```

### 8. Build Metadata Labels

Track what's in your images:
```dockerfile
LABEL build.date="${BUILD_DATE}"
LABEL git.commit="${GIT_COMMIT}"
LABEL git.branch="${GIT_BRANCH}"
```

## Examples

### Example 1: Simple Node.js App

```yaml
# docker-build-config.yaml
project:
  name: "myapp"
  production_url: "https://myapp.com"

images:
  app:
    name: "myapp"
    dockerfile: "Dockerfile"
    context: "."
    port: 3000
    build_args:
      - name: "NODE_ENV"
        value: "production"
```

### Example 2: Microservices Architecture

```yaml
# docker-build-config.yaml
project:
  name: "myplatform"
  production_url: "https://myplatform.com"

images:
  api:
    name: "myplatform-api"
    dockerfile: "services/api/Dockerfile"
    context: "services/api/"
    port: 8000

  auth:
    name: "myplatform-auth"
    dockerfile: "services/auth/Dockerfile"
    context: "services/auth/"
    port: 8001

  frontend:
    name: "myplatform-web"
    dockerfile: "web/Dockerfile"
    context: "web/"
    port: 3000
    build_args:
      - name: "NEXT_PUBLIC_API_URL"
        value: "https://myplatform.com/api"
```

### Example 3: Monorepo with Multiple Frontends

```yaml
# docker-build-config.yaml
project:
  name: "saas-platform"
  production_url: "https://platform.com"

images:
  backend:
    name: "saas-backend"
    dockerfile: "backend/Dockerfile"
    context: "backend/"
    port: 8000

  admin-portal:
    name: "saas-admin"
    dockerfile: "frontends/admin/Dockerfile"
    context: "frontends/admin/"
    port: 3001
    build_args:
      - name: "VITE_API_URL"
        value: "https://api.platform.com"
      - name: "VITE_APP_NAME"
        value: "Admin Portal"

  customer-portal:
    name: "saas-customer"
    dockerfile: "frontends/customer/Dockerfile"
    context: "frontends/customer/"
    port: 3002
    build_args:
      - name: "VITE_API_URL"
        value: "https://api.platform.com"
      - name: "VITE_APP_NAME"
        value: "Customer Portal"
```

## Benefits

### Time Savings
- ✅ No more rebuilding due to localhost URLs: **2-3 hours saved per incident**
- ✅ Automated validation catches errors early: **30 minutes saved per build**
- ✅ Standardized process reduces learning curve: **2-4 hours saved per new team member**

### Quality Improvements
- ✅ Consistent builds across environments
- ✅ No configuration drift between developers
- ✅ Audit trail of what was built and when
- ✅ Quick rollback capability

### Team Benefits
- ✅ New developers can deploy confidently on day 1
- ✅ Clear documentation reduces context switching
- ✅ Automated checks prevent human error
- ✅ Common language across projects

## Maintenance

### Updating the Toolkit

When you improve the scripts or templates in one project:

1. Extract the improvements to `generic-docker-standards/`
2. Update the version number
3. Document changes in CHANGELOG.md
4. Apply to other projects as needed

### Version Compatibility

- **v1.0**: Initial release (Docker 20.10+, Python 3.7+, Bash 4.0+)
- Works with any Docker-based project
- No external dependencies beyond Docker, Python, Bash

## Support

### Common Questions

**Q: Can I use this with Kubernetes?**
A: Yes! The validation scripts work the same. You'll deploy using kubectl instead of docker-compose.

**Q: What about CI/CD pipelines?**
A: These scripts work great in CI/CD. See `docs/CI_CD_INTEGRATION.md` for examples with GitHub Actions, GitLab CI, Jenkins.

**Q: Do I need to use all the scripts?**
A: No. Start with what's useful for your project. Even just the Dockerfile templates and checklist provide value.

**Q: Can I modify the scripts?**
A: Absolutely! Fork and customize. The config file approach makes it easy to adapt.

### Getting Help

1. Check the examples above
2. Review the generated documentation from templates
3. Look at the original implementation in CredentialMate project
4. Modify scripts to fit your specific needs

## License

This toolkit is provided as-is for reuse across projects. Modify freely for your needs.

---

## File Structure

```
generic-docker-standards/
├── README.md                          # This file
├── docker-build-config.yaml           # Configuration template
├── setup-project.py                   # Auto-setup script
├── CHANGELOG.md                       # Version history
│
├── scripts/                           # Validation and build scripts
│   ├── validate-docker-build.py       # Pre-build validation (config-driven)
│   ├── build-from-config.sh           # Build orchestration (config-driven)
│   ├── verify-docker-image.py         # Post-build verification (config-driven)
│   └── README.md                      # Script documentation
│
├── templates/                         # Documentation templates
│   ├── CHECKLIST_TEMPLATE.md          # Docker rebuild checklist
│   ├── RUNBOOK_TEMPLATE.md            # Deployment runbook
│   ├── Dockerfile.backend.template    # Backend Dockerfile template
│   ├── Dockerfile.frontend.template   # Frontend Dockerfile template
│   └── dockerignore.template          # .dockerignore template
│
├── docs/                              # Additional documentation
│   ├── ADAPTATION_GUIDE.md            # How to adapt for your project
│   ├── CI_CD_INTEGRATION.md           # CI/CD examples
│   ├── BEST_PRACTICES.md              # Docker best practices
│   └── TROUBLESHOOTING.md             # Common issues
│
└── examples/                          # Example configurations
    ├── nodejs-express/
    ├── python-fastapi/
    ├── react-spa/
    ├── microservices/
    └── monorepo/
```

---

**Next Steps**: See [ADAPTATION_GUIDE.md](docs/ADAPTATION_GUIDE.md) for detailed instructions on adapting this toolkit to your specific project.
