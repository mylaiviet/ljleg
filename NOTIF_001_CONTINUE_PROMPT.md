# NOTIF-001 Continuation Prompt: Phases 2-6

**Current Status:** Phase 1 Complete (Email Service ✅)
**Remaining Work:** Phases 2-6 (Template Engine, Queue, Service, Scheduler, Integration)
**Estimated Time:** 46-62 hours
**Agent:** Continue as Agent 1 (Backend)

---

## Quick Start Command

```bash
# Continue the existing session or start a new one
credctl session start --initiative NOTIF-001-P2 --agent "Agent 1 (Backend)"

# Navigate to backend
cd backend

# Activate Python environment
# Windows: .venv\Scripts\activate
# Linux/Mac: source .venv/bin/activate

# Verify Phase 1 tests still passing
python -m pytest tests/test_email_service.py -v
# Expected: 15/15 PASSED

# Begin Phase 2
```

---

## Phase 2: Template Engine & Email Templates (12 hours)

**Goal:** Build Jinja2 template system with 12 responsive HTML email templates

### Step 1: Write Template Engine Tests (RED Phase) - 2 hours

**File:** `backend/tests/test_template_service.py`

**Prompt:**
```
Create comprehensive test file for template service with TDD RED phase.

Write 12 tests that will FAIL initially (EmailService not implemented yet):

1. test_render_simple_template() - Basic template rendering
2. test_render_template_with_variables() - Variable substitution
3. test_render_template_with_loops() - Jinja2 loops
4. test_render_template_with_conditionals() - If/else logic
5. test_template_not_found_error() - Missing template handling
6. test_template_syntax_error() - Invalid template syntax
7. test_template_xss_escaping() - Auto-escape dangerous HTML
8. test_template_missing_variable_error() - Undefined variable handling
9. test_template_inheritance() - Base template extension
10. test_template_custom_filters() - date_format, currency filters
11. test_template_caching() - Template caching for performance
12. test_preview_mode_generation() - HTML preview with sample data

Use mocks for file system operations.
Include docstrings and type hints.
Run: pytest tests/test_template_service.py -v
Verify: ALL 12 tests FAIL (RED phase confirmed)

Reference: NOTIF_001_IMPLEMENTATION_PLAN.md lines 264-282
```

---

### Step 2: Implement Template Service (GREEN Phase) - 3 hours

**File:** `backend/app/services/template_service.py`

**Prompt:**
```
Implement TemplateService class using Jinja2 to pass all 12 tests.

Requirements:
- Use Jinja2 Environment with FileSystemLoader
- Auto-escape HTML for security (XSS prevention)
- Template directory: backend/app/templates/emails/
- Methods:
  - render_template(template_name, context) -> str
  - render_email_template(template_id, context) -> tuple[str, str]  # (html, text)
  - preview_template(template_id, sample_data) -> str
  - validate_template(template_content) -> list[str]  # errors

Custom Filters:
- date_format(date, format="%-m/%-d/%Y") - Format dates
- currency(amount) - Format currency ($1,234.56)
- phone_format(phone) - Format phone numbers

Template Caching:
- Enable bytecode caching for performance
- Cache compiled templates in memory

Error Handling:
- TemplateNotFound -> Return clear error message
- TemplateSyntaxError -> Return syntax error details
- UndefinedError -> Return missing variable name

Run: pytest tests/test_template_service.py -v
Verify: ALL 12 tests PASS (GREEN phase confirmed)

Reference: NOTIF_001_IMPLEMENTATION_PLAN.md lines 287-340
```

---

### Step 3: Create 12 Email Templates - 5 hours

**Directory:** `backend/app/templates/emails/`

**Prompt:**
```
Create 12 responsive HTML email templates with plain text fallbacks.

Directory Structure:
backend/app/templates/emails/
├── base.html                    # Base template with header/footer
├── license_expiration/
│   ├── 90_days.html
│   ├── 60_days.html
│   ├── 30_days.html
│   ├── 14_days.html
│   └── 7_days.html
├── cme_deadline/
│   ├── 90_days.html
│   ├── 60_days.html
│   ├── 30_days.html
│   └── overdue.html
└── compliance/
    ├── status_at_risk.html
    ├── status_non_compliant.html
    └── status_restored.html

Base Template Requirements (base.html):
- Responsive design (mobile, tablet, desktop)
- Email-safe HTML (Gmail, Outlook, Apple Mail compatible)
- WCAG 2.1 AA accessible
- Dark mode support (prefers-color-scheme)
- CredentialMate branding (blue theme: #1e40af)
- Header with logo
- Footer with unsubscribe link
- Social media links (optional)

Template Variables:
- {{ first_name }} - User's first name
- {{ license_type }} - E.g., "Medical License"
- {{ state }} - E.g., "Texas"
- {{ expiration_date }} - ISO date string
- {{ days_remaining }} - Integer
- {{ renewal_url }} - Action button URL
- {{ cme_hours_required }} - Integer
- {{ cme_hours_completed }} - Integer
- {{ support_url }} - Contact support link

PHI Protection:
- NO sensitive data in subject lines
- NO sensitive data in preview text (first 100 chars)
- Use generic greetings like "Hi {{ first_name }}"

Each Template Must Include:
1. Clear subject line variable
2. Personalized greeting
3. Main message content
4. Call-to-action button (styled, centered)
5. Supporting information (bulleted list)
6. Unsubscribe link in footer
7. Plain text fallback (auto-generated or manual)

Test on:
- Gmail (web, mobile)
- Outlook (Windows, Mac, web)
- Apple Mail (macOS, iOS)
- Dark mode on all platforms

Reference: NOTIF_001_IMPLEMENTATION_PLAN.md lines 345-403
Example template: lines 364-403
```

---

### Step 4: Build Template Preview Tool - 2 hours

**File:** `backend/app/routers/admin.py` (add endpoint)

**Prompt:**
```
Add admin endpoint for template preview with sample data.

Endpoint: GET /admin/email-templates/preview/{template_id}

Requirements:
- Requires admin authentication (use existing admin middleware)
- template_id format: "license_expiration/30_days" or "cme_deadline/90_days"
- Generate realistic sample data for template context
- Return rendered HTML (not JSON)
- Add navigation UI to browse all 12 templates

Sample Data Generator:
- Realistic dates (30/60/90 days from today)
- Realistic names (use Faker library)
- Realistic license types ("Medical License", "NP License")
- Realistic states ("Texas", "California")
- Realistic CME hours (required: 50, completed: 35)

HTML Response:
- Include template preview in iframe
- Add sidebar with template selector dropdown
- Add "Refresh" button to regenerate sample data
- Show template variables used (for debugging)

Security:
- Only accessible by admin users
- Validate template_id (prevent path traversal)
- Sanitize all template output

Test:
- Access: http://localhost:8000/admin/email-templates/preview/license_expiration/30_days
- Verify: All 12 templates render correctly
- Verify: Sample data looks realistic
- Verify: Mobile responsive preview

Reference: NOTIF_001_IMPLEMENTATION_PLAN.md lines 408-420
```

---

### Phase 2 Completion Checklist

```bash
# Run all tests
pytest tests/test_template_service.py -v

# Expected: 12/12 PASSED

# Manual testing
# 1. Start backend server: uvicorn app.main:app --reload
# 2. Login as admin user
# 3. Navigate to: http://localhost:8000/admin/email-templates/preview/license_expiration/30_days
# 4. Verify all 12 templates render
# 5. Test on Gmail, Outlook, Apple Mail
# 6. Test dark mode

# Create completion summary
# File: NOTIF_001_P2_COMPLETION.md
```

**Before proceeding to Phase 3, verify:**
- [ ] All 12 template engine tests passing
- [ ] 12 email templates created
- [ ] Templates tested on major email clients
- [ ] Preview tool working
- [ ] EMAIL_TEMPLATE_GUIDE.md documentation created
- [ ] KB-NOTIF-003 entry created

---

## Phase 3: Queue Processor (14 hours)

**Goal:** Background worker to process notification queue with retry logic

### Step 1: Write Queue Processor Tests (RED Phase) - 2 hours

**File:** `backend/tests/test_queue_processor.py`

**Prompt:**
```
Create comprehensive test file for queue processor with TDD RED phase.

Write 18 tests that will FAIL initially:

1. test_process_single_notification() - Process one notification
2. test_process_batch_notifications() - Process batch of 50
3. test_handle_failed_notification() - Handle email send failure
4. test_retry_mechanism() - Retry failed notifications
5. test_max_retry_limit() - Stop after 3 attempts
6. test_dead_letter_queue() - Move to DLQ after max retries
7. test_rate_limiting() - Enforce 10 emails/hour/user
8. test_priority_queue_ordering() - Process critical first
9. test_duplicate_detection() - Skip duplicate notifications
10. test_user_preference_respected() - Skip if user disabled emails
11. test_quiet_hours_enforcement() - Delay notifications during quiet hours
12. test_timezone_handling() - Respect user timezone
13. test_template_rendering_error() - Handle template errors gracefully
14. test_email_send_failure() - Handle email service failures
15. test_queue_empty_graceful_exit() - Handle empty queue
16. test_concurrent_processing() - Multiple workers don't conflict
17. test_audit_logging() - All queue events logged
18. test_health_check_endpoint() - GET /health/notifications

Mock: database, email_service, template_service, audit_service
Run: pytest tests/test_queue_processor.py -v
Verify: ALL 18 tests FAIL (RED phase)

Reference: NOTIF_001_IMPLEMENTATION_PLAN.md lines 433-463
```

---

### Step 2: Implement Queue Processor (GREEN Phase) - 5 hours

**File:** `backend/app/services/queue_processor.py`

**Prompt:**
```
Implement NotificationQueueProcessor class to pass all 18 tests.

Requirements:
- Use APScheduler for background job scheduling
- Process notifications from notification_queue table
- Batch processing: 50 notifications per batch
- Retry mechanism: 3 attempts with delays [60s, 300s, 900s]
- Rate limiting: Max 10 emails/hour/user
- Priority levels: critical, high, normal, low

Class: NotificationQueueProcessor

Methods:
- async process_queue(batch_size=50) -> int  # Returns count processed
- async process_notification(notification) -> NotificationResult
- async retry_failed_notifications() -> int
- async cleanup_old_notifications(days=30) -> int
- start_worker(interval_seconds=60) -> None
- stop_worker() -> None

Background Worker:
- APScheduler CronTrigger (every 60 seconds)
- Graceful shutdown on SIGTERM
- Auto-restart on failure (max 3 attempts)

Priority Queue:
- CRITICAL: Process immediately
- HIGH: Process within 5 minutes
- NORMAL: Process within 1 hour
- LOW: Process within 24 hours

Rate Limiting:
- Track emails sent per user per hour
- Skip notifications if user exceeded limit
- Log rate limit hits to audit_logs

Quiet Hours:
- User-defined quiet hours (e.g., 10 PM - 7 AM)
- Timezone-aware (use user.timezone from notification_settings)
- Exceptions for CRITICAL priority

Database Schema:
notification_queue table:
- id (UUID)
- user_id (UUID)
- type (str) - "license_expiration", "cme_deadline", etc.
- template_id (str)
- payload (JSON)
- status (enum) - queued, processing, sent, failed, dlq
- priority (enum) - critical, high, normal, low
- send_at (timestamp) - Scheduled send time
- sent_at (timestamp)
- retry_count (int)
- error_message (text)
- created_at (timestamp)

Dependencies:
- EmailService (from Phase 1)
- TemplateService (from Phase 2)
- AuditService (existing)

Run: pytest tests/test_queue_processor.py -v
Verify: ALL 18 tests PASS (GREEN phase)

Reference: NOTIF_001_IMPLEMENTATION_PLAN.md lines 468-522
```

---

### Step 3: Add Priority & Rate Limiting - 3 hours

**Prompt:**
```
Enhance queue processor with priority queue and rate limiting.

Priority Levels (Enum):
class NotificationPriority(str, Enum):
    CRITICAL = "critical"    # Security alerts, immediate action required
    HIGH = "high"            # License expiring in 7 days
    NORMAL = "normal"        # License expiring in 30+ days
    LOW = "low"              # Weekly summaries

Processing Order:
1. CRITICAL (always process immediately)
2. HIGH (process within 5 minutes)
3. NORMAL (process within 1 hour)
4. LOW (process within 24 hours)

Rate Limiting Algorithm:
- Use token bucket algorithm
- Bucket size: 10 tokens (10 emails/hour)
- Refill rate: 10 tokens per hour (continuous)
- Track per user_id
- Store in Redis or database (user_email_tokens table)

Rate Limit Table Schema:
user_email_tokens:
- user_id (UUID, PK)
- tokens_remaining (int, default=10)
- last_refill_at (timestamp)
- updated_at (timestamp)

Quiet Hours:
- Read from notification_settings.quiet_hours_start/end
- Convert to user timezone
- If current time in quiet hours:
  - CRITICAL: Send anyway (security)
  - HIGH/NORMAL/LOW: Delay until quiet hours end

Add 6 new tests:
- test_priority_ordering_critical_first()
- test_rate_limit_bucket_algorithm()
- test_rate_limit_refill()
- test_quiet_hours_delay()
- test_quiet_hours_exception_critical()
- test_user_timezone_conversion()

Run: pytest tests/test_queue_processor.py -v
Verify: 24/24 tests PASS (18 original + 6 new)

Reference: NOTIF_001_IMPLEMENTATION_PLAN.md lines 527-573
```

---

### Step 4: Health Check Endpoint - 2 hours

**File:** `backend/app/routers/health.py` (add endpoint)

**Prompt:**
```
Add health check endpoint for notification queue monitoring.

Endpoint: GET /health/notifications

Response JSON:
{
  "status": "healthy",  // or "degraded", "unhealthy"
  "queue_length": 42,
  "processing_rate_per_minute": 15.3,
  "failure_rate_percentage": 2.5,
  "last_processed_at": "2025-11-12T06:00:00Z",
  "worker_status": "running",  // or "stopped", "error"
  "oldest_queued_notification_age_minutes": 3,
  "metrics": {
    "queued": 42,
    "processing": 5,
    "sent_today": 1234,
    "failed_today": 32,
    "dlq": 3
  }
}

Health Status Logic:
- healthy: queue_length < 100 AND failure_rate < 5% AND worker running
- degraded: queue_length 100-500 OR failure_rate 5-10% OR worker restarting
- unhealthy: queue_length > 500 OR failure_rate > 10% OR worker stopped

Integrate with existing health check system:
- Add to main /health endpoint
- Include in monitoring dashboard
- Alert if status != "healthy" for > 5 minutes

Add test:
- test_health_check_endpoint_healthy()
- test_health_check_endpoint_degraded()
- test_health_check_endpoint_unhealthy()

Reference: NOTIF_001_IMPLEMENTATION_PLAN.md lines 578-601
```

---

### Step 5: Refactor & Optimize (REFACTOR Phase) - 2 hours

**Prompt:**
```
Optimize queue processor for production performance.

Performance Targets:
- Process 100+ notifications/minute
- <50ms database queries
- <100ms template rendering (cached)
- <5% failure rate

Optimizations:
1. Database:
   - Add indexes: (user_id, status), (priority, created_at), (send_at)
   - Use SELECT FOR UPDATE to prevent race conditions
   - Batch UPDATE queries (update all processed at once)

2. Template Caching:
   - Cache rendered templates in Redis (TTL: 1 hour)
   - Key: f"template:{template_id}:{hash(payload)}"
   - Invalidate on template changes

3. Connection Pooling:
   - Reuse database connections (SQLAlchemy pool)
   - Reuse SES connections (boto3 session)
   - Async I/O for non-blocking operations

4. Concurrent Processing:
   - Run 5 worker processes concurrently
   - Use asyncio.gather() for parallel sends
   - Implement circuit breaker for SES failures

5. Monitoring:
   - Add Prometheus metrics
   - Log processing time per notification
   - Alert on high failure rates

Run: pytest tests/test_queue_processor.py -v
Verify: ALL 24 tests still PASS after refactoring

Create: QUEUE_PROCESSOR_ARCHITECTURE.md (architecture diagram)

Reference: NOTIF_001_IMPLEMENTATION_PLAN.md lines 606-620
```

---

## Continue with Phases 4-6...

**Phase 4:** Notification Service (10 hours) - See NOTIF_001_IMPLEMENTATION_PLAN.md lines 625-772
**Phase 5:** Scheduler Service (10 hours) - See lines 775-946
**Phase 6:** Integration & Testing (8 hours) - See lines 951-1113

---

## Complete Reference

**Main Plan:** [NOTIF_001_IMPLEMENTATION_PLAN.md](NOTIF_001_IMPLEMENTATION_PLAN.md) (18,000+ lines)
**Agent Guide:** [NOTIF_001_AGENT_PROMPT.md](NOTIF_001_AGENT_PROMPT.md)
**Task Breakdown:** [.orchestration/INITIATIVE_NOTIF_001_EMAIL_INFRASTRUCTURE.csv](.orchestration/INITIATIVE_NOTIF_001_EMAIL_INFRASTRUCTURE.csv)
**Phase 1 Complete:** [NOTIF_001_P1_COMPLETION.md](NOTIF_001_P1_COMPLETION.md)

---

## Success Criteria

At the end of all 6 phases:

✅ **82+ tests passing** (95% code coverage)
✅ **12 email templates** working on all major email clients
✅ **AWS SES** sending emails successfully
✅ **Background workers** processing queue
✅ **Scheduler jobs** running daily
✅ **Performance targets met:** 100+ notifications/min

---

**Ready to continue? Start with Phase 2, Step 1 above!**
