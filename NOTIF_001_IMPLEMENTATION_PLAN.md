# NOTIF-001 Implementation Plan: Email & Notification Infrastructure

**Initiative ID:** NOTIF-001
**Priority:** 🔴 Critical
**HIPAA Compliance:** 45 CFR 164.308(a)(5)(ii)(C) - Login Monitoring
**Assigned To:** TBD
**Estimated Duration:** 40-60 hours
**Status:** Planned
**Created:** 2025-11-11

---

## Executive Summary

Build production-ready email and notification infrastructure for CredentialMate to enable:
- Automated license expiration alerts (NOTIF-002)
- CME deadline reminders (NOTIF-003)
- Compliance status notifications
- User preference management (NOTIF-004)

This initiative follows **Test-Driven Development (TDD)** methodology and includes comprehensive governance standards for documentation, logging, issues, tasks, knowledge, and change management.

---

## Business Requirements

### Critical User Needs
1. **License Expiration Alerts** - Physicians must receive timely warnings (30-90 days before expiration) to avoid practicing with expired licenses
2. **CME Deadline Reminders** - State-specific CME reporting deadlines require advance notification (60-90 days)
3. **Compliance Status Changes** - Immediate notification when compliance status changes (e.g., from compliant to at-risk)
4. **Preference Control** - Users must control notification frequency, channels, and timing

### HIPAA Compliance Requirements
- **45 CFR 164.308(a)(5)(ii)(C)** - Log Monitoring: All notification events must be logged for audit trail
- **PHI Protection** - Email content must not expose sensitive data in subject lines or preview text
- **Encryption** - Email transmission must use TLS 1.2+ (verified through AWS SES or SendGrid)
- **Audit Trail** - Complete tracking of notification attempts, deliveries, failures, and user preferences

---

## Technical Architecture

### Components Overview

```
┌─────────────────────────────────────────────────────────────┐
│                    NOTIFICATION SYSTEM                       │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐ │
│  │  Scheduler   │───▶│ Notification │───▶│    Queue     │ │
│  │   Service    │    │   Service    │    │  Processor   │ │
│  └──────────────┘    └──────────────┘    └──────────────┘ │
│         │                    │                    │         │
│         ▼                    ▼                    ▼         │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐ │
│  │    Checks    │    │   Template   │    │    Email     │ │
│  │ License/CME  │    │    Engine    │    │   Provider   │ │
│  │  Deadlines   │    │   (Jinja2)   │    │ (AWS SES)    │ │
│  └──────────────┘    └──────────────┘    └──────────────┘ │
│         │                    │                    │         │
│         └────────────────────┴────────────────────┘         │
│                              │                              │
│                              ▼                              │
│                    ┌──────────────────┐                    │
│                    │  Audit Service   │                    │
│                    │  (HIPAA Logging) │                    │
│                    └──────────────────┘                    │
└─────────────────────────────────────────────────────────────┘
```

### Database Schema (Already Exists)

**notification_settings** - User preferences
- `user_id` - Foreign key to users table
- `prefer_email`, `prefer_sms`, `prefer_inapp` - Channel preferences
- `timezone` - User timezone for scheduled notifications

**notification_queue** - Outbound notification queue
- `user_id` - Recipient
- `type` - Notification type (license_expiration, cme_deadline, compliance_change)
- `template_id` - Email template identifier
- `payload` - JSON data for template rendering
- `status` - queued, sent, failed, retry
- `sent_at`, `delivery_status` - Delivery tracking

---

## Phase 1: Foundation & Email Provider Integration (TDD)

**Duration:** 12-16 hours
**Priority:** 🔴 Critical
**Goal:** Establish email sending capability with AWS SES and TDD test coverage

### Tasks

#### NOTIF-001-P1-T1: TDD - Write Email Service Tests (RED Phase)
**Duration:** 2 hours
**Deliverables:**
- `backend/tests/test_email_service.py` - Comprehensive test suite
- Tests MUST FAIL initially (RED phase)

**Test Coverage:**
```python
# Test Cases (15 tests minimum)
test_send_email_success()
test_send_email_with_html_template()
test_send_email_with_attachments()
test_send_email_invalid_recipient()
test_send_email_provider_failure()
test_send_bulk_emails()
test_rate_limiting_enforcement()
test_bounce_handling()
test_complaint_handling()
test_email_sanitization_xss()
test_email_logging_to_audit()
test_retry_mechanism_on_failure()
test_ses_configuration_validation()
test_email_size_limit_enforcement()
test_domain_verification_check()
```

**Documentation:**
- Create `KB-NOTIF-001` knowledge base entry
- Document AWS SES setup requirements
- Log as `ISSUE-NOTIF-001` if configuration blockers found

---

#### NOTIF-001-P1-T2: AWS SES Configuration & Verification
**Duration:** 2 hours
**Deliverables:**
- AWS SES domain verification (credentialmate.com)
- DKIM, SPF, DMARC DNS records configured
- Production sending limits verified (50,000+ per day)
- Sandbox mode exit completed
- `.env.example` updated with SES variables

**Environment Variables:**
```bash
# AWS SES Configuration
AWS_SES_REGION=us-east-1
AWS_SES_FROM_EMAIL=noreply@credentialmate.com
AWS_SES_FROM_NAME=CredentialMate
AWS_SES_REPLY_TO=support@credentialmate.com
AWS_SES_CONFIGURATION_SET=credentialmate-production
AWS_SES_RATE_LIMIT=14  # Messages per second (default SES limit)

# Email Feature Flags
EMAIL_ENABLED=true
EMAIL_PROVIDER=aws_ses  # Options: aws_ses, sendgrid, mock
EMAIL_RETRY_ATTEMPTS=3
EMAIL_RETRY_DELAY_SECONDS=60
```

**Documentation:**
- Update `KB-NOTIF-001` with SES configuration steps
- Create `AWS_SES_SETUP.md` in docs folder
- Log configuration as `CHANGE-NOTIF-001-P1-T2`

---

#### NOTIF-001-P1-T3: Email Service Implementation (GREEN Phase)
**Duration:** 4 hours
**Deliverables:**
- `backend/app/services/email_service.py` - Email service class
- Integration with AWS SES via boto3
- All 15 tests passing (GREEN phase)

**Service Interface:**
```python
class EmailService:
    async def send_email(
        self,
        to: str | list[str],
        subject: str,
        html_body: str,
        text_body: str,
        attachments: list[dict] | None = None,
        template_data: dict | None = None
    ) -> EmailResult

    async def send_bulk_emails(
        self,
        messages: list[EmailMessage]
    ) -> list[EmailResult]

    async def verify_email_address(self, email: str) -> bool

    async def handle_bounce(self, bounce_data: dict) -> None

    async def handle_complaint(self, complaint_data: dict) -> None
```

**Error Handling:**
- Rate limiting (14 messages/second SES default)
- Retry mechanism with exponential backoff
- Bounce/complaint tracking
- Dead letter queue for failed messages

**Documentation:**
- Update `KB-NOTIF-001` with API examples
- Create ADR-007: Email Provider Selection (AWS SES vs SendGrid)
- Log changes in `CHANGES_LOG.csv`

---

#### NOTIF-001-P1-T4: Audit Integration & HIPAA Logging
**Duration:** 2 hours
**Deliverables:**
- Audit logging for all email events
- Integration with existing `audit_service.py`
- Compliance verification tests

**Audit Events Logged:**
```python
# Email Sent Successfully
{
    "event_type": "email_sent",
    "user_id": "uuid",
    "recipient": "user@example.com",
    "template_id": "license_expiration_30days",
    "status": "delivered",
    "message_id": "ses-message-id",
    "timestamp": "2025-11-11T10:30:00Z"
}

# Email Failed
{
    "event_type": "email_failed",
    "user_id": "uuid",
    "recipient": "user@example.com",
    "error": "Bounced - Mailbox full",
    "retry_count": 2,
    "timestamp": "2025-11-11T10:30:00Z"
}

# User Preference Changed
{
    "event_type": "notification_preference_changed",
    "user_id": "uuid",
    "field": "prefer_email",
    "old_value": true,
    "new_value": false,
    "timestamp": "2025-11-11T10:30:00Z"
}
```

**Documentation:**
- Update `KB-NOTIF-001` with audit event schema
- Log compliance verification in `COMPLIANCE.csv`

---

#### NOTIF-001-P1-T5: Email Service Refactoring & Optimization (REFACTOR Phase)
**Duration:** 2 hours
**Deliverables:**
- Code quality improvements
- Performance optimization
- Security hardening
- All 15 tests still passing

**Optimizations:**
- Connection pooling for SES client
- Async batch processing
- Template caching
- XSS sanitization for user-generated content

**Documentation:**
- Update `KB-NOTIF-001` with performance metrics
- Create `NOTIF_001_P1_COMPLETION.md` summary

---

## Phase 2: Template Engine & Email Templates (TDD)

**Duration:** 10-12 hours
**Priority:** 🔴 Critical
**Goal:** Build Jinja2 template system with responsive HTML emails

### Tasks

#### NOTIF-001-P2-T1: TDD - Write Template Engine Tests (RED Phase)
**Duration:** 2 hours
**Deliverables:**
- `backend/tests/test_template_engine.py` - Test suite
- Tests MUST FAIL initially

**Test Coverage:**
```python
# Test Cases (12 tests minimum)
test_render_simple_template()
test_render_template_with_variables()
test_render_template_with_loops()
test_render_template_with_conditionals()
test_template_not_found_error()
test_template_syntax_error()
test_template_xss_escaping()
test_template_missing_variable_error()
test_template_inheritance()
test_template_custom_filters()
test_template_caching()
test_preview_mode_generation()
```

---

#### NOTIF-001-P2-T2: Template Engine Implementation (GREEN Phase)
**Duration:** 3 hours
**Deliverables:**
- `backend/app/services/template_service.py`
- Jinja2 integration with custom filters
- All 12 tests passing

**Template Service Interface:**
```python
class TemplateService:
    def render_template(
        self,
        template_name: str,
        context: dict
    ) -> str

    def render_email_template(
        self,
        template_id: str,
        context: dict
    ) -> tuple[str, str]  # (html_body, text_body)

    def preview_template(
        self,
        template_id: str,
        sample_data: dict
    ) -> str  # HTML preview

    def validate_template(
        self,
        template_content: str
    ) -> list[str]  # List of errors
```

**Template Directory Structure:**
```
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
├── compliance/
│   ├── status_at_risk.html
│   ├── status_non_compliant.html
│   └── status_restored.html
└── system/
    ├── welcome.html
    ├── password_reset.html
    └── email_verification.html
```

---

#### NOTIF-001-P2-T3: Responsive Email Templates Design
**Duration:** 5 hours
**Deliverables:**
- 12 responsive HTML email templates
- Plain text fallbacks for all templates
- Mobile-tested (iPhone, Android, Outlook)
- Dark mode support

**Template Requirements:**
- **Responsive:** Work on all email clients (Gmail, Outlook, Apple Mail)
- **Accessible:** WCAG 2.1 AA compliant
- **Branded:** CredentialMate logo, colors, fonts
- **PHI-Safe:** No sensitive data in subject lines or preview text
- **CTA Buttons:** Clear call-to-action buttons
- **Unsubscribe:** Footer with preference management link

**Example Template (license_expiration/30_days.html):**
```html
{% extends "base.html" %}

{% block title %}License Expiring Soon{% endblock %}

{% block content %}
<h1>Your {{ state }} {{ license_type }} License Expires in 30 Days</h1>

<p>Hi {{ first_name }},</p>

<p>This is a friendly reminder that your <strong>{{ state }} {{ license_type }}</strong> license is expiring soon:</p>

<div class="alert alert-warning">
    <strong>Expiration Date:</strong> {{ expiration_date | date_format }}
    <br>
    <strong>Days Remaining:</strong> {{ days_remaining }}
</div>

<p>To ensure uninterrupted practice, please renew your license before it expires.</p>

<a href="{{ renewal_url }}" class="btn btn-primary">Start Renewal Process</a>

<h2>What You Need to Know</h2>
<ul>
    <li>Processing time: {{ processing_time }} business days</li>
    <li>Renewal fee: ${{ renewal_fee }}</li>
    <li>CME requirements: {{ cme_hours }} hours ({{ cme_completed }}/{{ cme_required }} completed)</li>
</ul>

{% if cme_deficit > 0 %}
<div class="alert alert-danger">
    <strong>Action Required:</strong> You need {{ cme_deficit }} more CME hours to renew.
    <a href="{{ cme_search_url }}">Find CME Courses</a>
</div>
{% endif %}

<p>Questions? <a href="{{ support_url }}">Contact Support</a></p>
{% endblock %}
```

**Documentation:**
- Create `EMAIL_TEMPLATE_GUIDE.md`
- Update `KB-NOTIF-001` with template examples
- Log design decisions in `CHANGES_LOG.csv`

---

#### NOTIF-001-P2-T4: Template Preview & Testing Tool
**Duration:** 2 hours
**Deliverables:**
- Admin endpoint: `GET /admin/email-templates/preview/{template_id}`
- Test data generator for previews
- Email client compatibility tests

**Documentation:**
- Update `KB-NOTIF-001` with preview tool usage

---

## Phase 3: Notification Queue Processor (TDD)

**Duration:** 10-14 hours
**Priority:** 🔴 Critical
**Goal:** Background worker to process notification queue

### Tasks

#### NOTIF-001-P3-T1: TDD - Write Queue Processor Tests (RED Phase)
**Duration:** 2 hours
**Deliverables:**
- `backend/tests/test_queue_processor.py`
- Tests MUST FAIL initially

**Test Coverage:**
```python
# Test Cases (18 tests minimum)
test_process_single_notification()
test_process_batch_notifications()
test_handle_failed_notification()
test_retry_mechanism()
test_max_retry_limit()
test_dead_letter_queue()
test_rate_limiting()
test_priority_queue_ordering()
test_duplicate_detection()
test_user_preference_respected()
test_quiet_hours_enforcement()
test_timezone_handling()
test_template_rendering_error()
test_email_send_failure()
test_queue_empty_graceful_exit()
test_concurrent_processing()
test_audit_logging()
test_health_check_endpoint()
```

---

#### NOTIF-001-P3-T2: Queue Processor Implementation (GREEN Phase)
**Duration:** 5 hours
**Deliverables:**
- `backend/app/services/queue_processor.py`
- Background worker with APScheduler
- All 18 tests passing

**Queue Processor Interface:**
```python
class NotificationQueueProcessor:
    async def process_queue(self, batch_size: int = 50) -> int

    async def process_notification(
        self,
        notification: NotificationQueue
    ) -> NotificationResult

    async def retry_failed_notifications(self) -> int

    async def cleanup_old_notifications(self, days: int = 30) -> int

    def start_worker(self, interval_seconds: int = 60) -> None

    def stop_worker(self) -> None
```

**Background Worker:**
- APScheduler for periodic queue processing (every 60 seconds)
- Batch processing (50 notifications per batch)
- Concurrent processing (5 workers)
- Graceful shutdown on SIGTERM

**Configuration:**
```python
# backend/app/core/config.py
NOTIFICATION_WORKER_ENABLED = True
NOTIFICATION_WORKER_INTERVAL = 60  # seconds
NOTIFICATION_BATCH_SIZE = 50
NOTIFICATION_MAX_RETRIES = 3
NOTIFICATION_RETRY_DELAY = [60, 300, 900]  # 1min, 5min, 15min
NOTIFICATION_DEAD_LETTER_RETENTION_DAYS = 30
```

**Documentation:**
- Create `QUEUE_PROCESSOR_ARCHITECTURE.md`
- Update `KB-NOTIF-001` with worker configuration

---

#### NOTIF-001-P3-T3: Priority Queue & Rate Limiting
**Duration:** 3 hours
**Deliverables:**
- Priority levels (critical, high, normal, low)
- Rate limiting per user (max 10 emails/hour)
- Quiet hours enforcement (user timezone aware)

**Priority Levels:**
```python
class NotificationPriority(str, Enum):
    CRITICAL = "critical"    # Process immediately (e.g., security alerts)
    HIGH = "high"            # Process within 5 minutes
    NORMAL = "normal"        # Process within 1 hour
    LOW = "low"              # Process within 24 hours
```

**Rate Limiting:**
- Max 10 emails per user per hour (configurable)
- Max 5 SMS per user per day (future)
- Aggregate across all notification types

**Quiet Hours:**
- User-defined quiet hours (e.g., 10 PM - 7 AM)
- Timezone-aware scheduling
- Exceptions for critical notifications

**Documentation:**
- Update `KB-NOTIF-001` with rate limiting algorithm
- Document quiet hours logic

---

#### NOTIF-001-P3-T4: Health Check & Monitoring Endpoints
**Duration:** 2 hours
**Deliverables:**
- `GET /health/notifications` - Queue health metrics
- Metrics: queue length, processing rate, failure rate
- Integration with existing health check system

**Health Metrics:**
```json
{
  "status": "healthy",
  "queue_length": 42,
  "processing_rate_per_minute": 15,
  "failure_rate_percentage": 2.5,
  "last_processed_at": "2025-11-11T10:30:00Z",
  "worker_status": "running",
  "oldest_queued_notification_age_minutes": 3
}
```

**Documentation:**
- Update `KB-NOTIF-001` with monitoring guide

---

#### NOTIF-001-P3-T5: Queue Processor Refactoring & Optimization (REFACTOR Phase)
**Duration:** 2 hours
**Deliverables:**
- Performance optimization
- Code quality improvements
- All 18 tests still passing

**Documentation:**
- Create `NOTIF_001_P3_COMPLETION.md` summary

---

## Phase 4: Notification Service (TDD)

**Duration:** 8-10 hours
**Priority:** 🟡 High
**Goal:** High-level notification service for creating notifications

### Tasks

#### NOTIF-001-P4-T1: TDD - Write Notification Service Tests (RED Phase)
**Duration:** 2 hours
**Deliverables:**
- `backend/tests/test_notification_service.py`
- Tests MUST FAIL initially

**Test Coverage:**
```python
# Test Cases (15 tests minimum)
test_create_license_expiration_notification()
test_create_cme_deadline_notification()
test_create_compliance_change_notification()
test_create_bulk_notifications()
test_deduplicate_notifications()
test_respect_user_preferences()
test_check_notification_cooldown()
test_validate_notification_data()
test_invalid_template_error()
test_invalid_user_error()
test_audit_notification_creation()
test_notification_preview()
test_send_immediate_notification()
test_schedule_future_notification()
test_cancel_scheduled_notification()
```

---

#### NOTIF-001-P4-T2: Notification Service Implementation (GREEN Phase)
**Duration:** 4 hours
**Deliverables:**
- `backend/app/services/notification_service.py`
- All 15 tests passing

**Notification Service Interface:**
```python
class NotificationService:
    async def create_notification(
        self,
        user_id: UUID,
        notification_type: str,
        template_id: str,
        context: dict,
        priority: NotificationPriority = NotificationPriority.NORMAL,
        send_at: datetime | None = None
    ) -> NotificationQueue

    async def create_bulk_notifications(
        self,
        notifications: list[NotificationRequest]
    ) -> list[NotificationQueue]

    async def send_immediate(
        self,
        user_id: UUID,
        template_id: str,
        context: dict
    ) -> EmailResult

    async def cancel_notification(
        self,
        notification_id: UUID
    ) -> bool

    async def get_user_notification_history(
        self,
        user_id: UUID,
        limit: int = 50
    ) -> list[NotificationQueue]
```

**Notification Types:**
```python
class NotificationType(str, Enum):
    LICENSE_EXPIRATION = "license_expiration"
    CME_DEADLINE = "cme_deadline"
    COMPLIANCE_STATUS_CHANGE = "compliance_status_change"
    WEEKLY_SUMMARY = "weekly_summary"
    SYSTEM_ANNOUNCEMENT = "system_announcement"
    PASSWORD_RESET = "password_reset"
    EMAIL_VERIFICATION = "email_verification"
```

**Documentation:**
- Update `KB-NOTIF-001` with service API examples
- Create `NOTIFICATION_SERVICE_GUIDE.md`

---

#### NOTIF-001-P4-T3: Deduplication & Cooldown Logic
**Duration:** 2 hours
**Deliverables:**
- Prevent duplicate notifications within 24 hours
- Cooldown periods per notification type
- Consolidation of similar notifications

**Deduplication Rules:**
```python
# Example: License expiration notification
# Only send once per day per license
dedup_key = f"{user_id}:{license_id}:license_expiration:{date}"

# CME deadline notification
# Only send when milestone reached (90, 60, 30 days)
dedup_key = f"{user_id}:{state}:cme_deadline:{milestone}"
```

**Documentation:**
- Update `KB-NOTIF-001` with deduplication logic

---

#### NOTIF-001-P4-T4: Notification Service Refactoring (REFACTOR Phase)
**Duration:** 2 hours
**Deliverables:**
- Code quality improvements
- All 15 tests still passing

**Documentation:**
- Create `NOTIF_001_P4_COMPLETION.md` summary

---

## Phase 5: Scheduler Service (TDD)

**Duration:** 8-10 hours
**Priority:** 🟡 High
**Goal:** Automated scheduling for license/CME checks

### Tasks

#### NOTIF-001-P5-T1: TDD - Write Scheduler Tests (RED Phase)
**Duration:** 2 hours
**Deliverables:**
- `backend/tests/test_scheduler_service.py`
- Tests MUST FAIL initially

**Test Coverage:**
```python
# Test Cases (12 tests minimum)
test_check_license_expirations()
test_check_cme_deadlines()
test_check_compliance_status()
test_schedule_daily_checks()
test_schedule_weekly_summaries()
test_timezone_handling()
test_batch_processing()
test_error_handling()
test_notification_creation()
test_duplicate_prevention()
test_audit_logging()
test_dry_run_mode()
```

---

#### NOTIF-001-P5-T2: Scheduler Service Implementation (GREEN Phase)
**Duration:** 4 hours
**Deliverables:**
- `backend/app/services/scheduler_service.py`
- APScheduler integration
- All 12 tests passing

**Scheduler Service Interface:**
```python
class SchedulerService:
    async def check_license_expirations(self) -> int

    async def check_cme_deadlines(self) -> int

    async def check_compliance_status(self) -> int

    async def send_weekly_summaries(self) -> int

    def start_scheduler(self) -> None

    def stop_scheduler(self) -> None
```

**Scheduled Jobs:**
```python
# Daily at 8:00 AM CST - Check license expirations
scheduler.add_job(
    check_license_expirations,
    trigger="cron",
    hour=8,
    minute=0,
    timezone="America/Chicago"
)

# Daily at 8:30 AM CST - Check CME deadlines
scheduler.add_job(
    check_cme_deadlines,
    trigger="cron",
    hour=8,
    minute=30,
    timezone="America/Chicago"
)

# Every Monday at 7:00 AM CST - Send weekly summaries
scheduler.add_job(
    send_weekly_summaries,
    trigger="cron",
    day_of_week="mon",
    hour=7,
    minute=0,
    timezone="America/Chicago"
)
```

**License Expiration Check Logic:**
```python
# Check for licenses expiring in: 90, 60, 30, 14, 7 days
milestones = [90, 60, 30, 14, 7]

for license in active_licenses:
    days_until_expiration = (license.expiration_date - today).days

    if days_until_expiration in milestones:
        # Create notification
        await notification_service.create_notification(
            user_id=license.user_id,
            notification_type=NotificationType.LICENSE_EXPIRATION,
            template_id=f"license_expiration/{days_until_expiration}_days",
            context={
                "license": license,
                "days_remaining": days_until_expiration,
                "renewal_url": f"https://credentialmate.com/licenses/{license.id}/renew"
            },
            priority=NotificationPriority.HIGH if days_until_expiration <= 14 else NotificationPriority.NORMAL
        )
```

**Documentation:**
- Create `SCHEDULER_SERVICE_GUIDE.md`
- Update `KB-NOTIF-001` with scheduling logic

---

#### NOTIF-001-P5-T3: Dry Run Mode & Testing Tools
**Duration:** 2 hours
**Deliverables:**
- Dry run mode for testing without sending emails
- Admin endpoint to trigger scheduler jobs manually
- Notification preview for debugging

**Admin Endpoints:**
```python
POST /admin/scheduler/check-expirations?dry_run=true
POST /admin/scheduler/check-cme-deadlines?dry_run=true
POST /admin/scheduler/send-weekly-summaries?dry_run=true
```

**Documentation:**
- Update `KB-NOTIF-001` with testing procedures

---

#### NOTIF-001-P5-T4: Scheduler Service Refactoring (REFACTOR Phase)
**Duration:** 2 hours
**Deliverables:**
- Performance optimization
- All 12 tests still passing

**Documentation:**
- Create `NOTIF_001_P5_COMPLETION.md` summary

---

## Phase 6: Integration & End-to-End Testing

**Duration:** 6-8 hours
**Priority:** 🔴 Critical
**Goal:** Complete system integration and testing

### Tasks

#### NOTIF-001-P6-T1: Integration Tests
**Duration:** 3 hours
**Deliverables:**
- `backend/tests/test_notification_integration.py`
- End-to-end workflow tests

**Integration Test Scenarios:**
```python
# Scenario 1: License expiration notification flow
test_license_expiration_e2e()
# 1. Create user with license expiring in 30 days
# 2. Run scheduler check
# 3. Verify notification created in queue
# 4. Process queue
# 5. Verify email sent via SES
# 6. Verify audit log entry created

# Scenario 2: User preference changes
test_user_disables_email_notifications()
# 1. User disables email notifications
# 2. Run scheduler check
# 3. Verify no notification created
# 4. Verify audit log entry for preference change

# Scenario 3: Retry mechanism
test_notification_retry_on_failure()
# 1. Mock SES failure
# 2. Process notification
# 3. Verify status = 'failed', retry_count = 1
# 4. Wait for retry delay
# 5. Process queue again
# 6. Verify retry attempted

# Scenario 4: Weekly summary
test_weekly_summary_generation()
# 1. Create user with multiple licenses and CME
# 2. Trigger weekly summary job
# 3. Verify summary email generated with correct data
# 4. Verify template rendering
```

**Documentation:**
- Create `INTEGRATION_TEST_RESULTS.md`
- Update `KB-NOTIF-001` with E2E test scenarios

---

#### NOTIF-001-P6-T2: Performance Testing
**Duration:** 2 hours
**Deliverables:**
- Load testing with 10,000+ notifications
- Performance benchmarks
- Optimization recommendations

**Performance Targets:**
- Queue processing: 100+ notifications/minute
- Email sending: 50+ emails/minute (AWS SES rate limit)
- Database queries: <50ms per notification
- Template rendering: <100ms per template

**Documentation:**
- Create `PERFORMANCE_TEST_RESULTS.md`
- Log findings in `KB-NOTIF-001`

---

#### NOTIF-001-P6-T3: Security Testing
**Duration:** 2 hours
**Deliverables:**
- XSS vulnerability testing
- SQL injection testing
- Email spoofing prevention verification
- HIPAA compliance audit

**Security Checklist:**
- ✅ Template XSS escaping
- ✅ Email header injection prevention
- ✅ Rate limiting enforcement
- ✅ Audit logging complete
- ✅ TLS encryption verified
- ✅ PHI protection in email content
- ✅ Unsubscribe mechanism working

**Documentation:**
- Create `SECURITY_AUDIT_NOTIF_001.md`
- Update `COMPLIANCE.csv` with audit results

---

#### NOTIF-001-P6-T4: Production Readiness Review
**Duration:** 1 hour
**Deliverables:**
- Production deployment checklist
- Rollback plan
- Monitoring setup verification

**Production Checklist:**
- ✅ AWS SES production limits verified
- ✅ Domain verification complete
- ✅ Environment variables configured
- ✅ Database migrations applied
- ✅ Worker service configured
- ✅ Health check endpoints working
- ✅ Audit logging verified
- ✅ Error tracking configured (Sentry)
- ✅ Monitoring dashboards created
- ✅ Documentation complete

**Documentation:**
- Create `NOTIF_001_PRODUCTION_DEPLOYMENT.md`
- Update `DEPLOYMENT_QUICK_START.md`

---

## Governance & Documentation Standards

### Knowledge Base (KB) Entries Required

1. **KB-NOTIF-001** - Email & Notification Infrastructure Overview
2. **KB-NOTIF-002** - AWS SES Configuration Guide
3. **KB-NOTIF-003** - Email Template Development Guide
4. **KB-NOTIF-004** - Queue Processor Architecture
5. **KB-NOTIF-005** - Scheduler Service Configuration
6. **KB-NOTIF-006** - Troubleshooting Email Delivery Issues
7. **KB-NOTIF-007** - Performance Optimization Tips

### Issues Log

All blockers, bugs, and technical debt must be logged in `ISSUES_LOG.csv`:

**Example Issues:**
- `ISSUE-NOTIF-001` - AWS SES sandbox mode exit required
- `ISSUE-NOTIF-002` - Email template rendering slow (>500ms)
- `ISSUE-NOTIF-003` - Rate limiting not enforced in bulk operations
- `ISSUE-NOTIF-004` - Bounce handling webhook not receiving events

### Task Log

All tasks must be logged in `TASK_LOG.csv` with:
- Timestamp
- Task_ID (e.g., NOTIF-001-P1-T1)
- Session_ID
- Agent
- Action
- Summary
- Status
- Key_Finding
- Documentation
- Git_Commits

### Changes Log

All code changes must be logged in `CHANGES_LOG.csv` with:
- Timestamp
- Change_ID
- Files modified
- Description
- Reason (feature, bug fix, refactor, security)
- Git commit hash

### Compliance Log

HIPAA compliance verification must be logged in `COMPLIANCE.csv`:

**Example Entries:**
```csv
Compliance_ID,Regulation,Requirement,Status,Evidence,Verification_Date,Notes
COMP-NOTIF-001,45 CFR 164.308(a)(5)(ii)(C),Log Monitoring,✅ Compliant,audit_service.py logs all email events,2025-11-11,All notification events logged with user_id and timestamp
COMP-NOTIF-002,45 CFR 164.312(e)(1),Transmission Security,✅ Compliant,AWS SES uses TLS 1.2+,2025-11-11,Verified via SES configuration
COMP-NOTIF-003,45 CFR 164.514(b),De-identification,✅ Compliant,Email subjects do not contain PHI,2025-11-11,Template review completed
```

### Git Commit Standards

All commits must follow this format:
```
[Session: YYYYMMDD-HHMMSS] [TASK-ID] Brief description

Detailed description:
- Change 1
- Change 2

Tests: X passing
Documentation: KB-XXX updated
Compliance: COMP-XXX verified
```

**Example:**
```
[Session: 20251111-100000] [NOTIF-001-P1-T3] Implement Email Service with AWS SES

Implemented EmailService class with AWS SES integration:
- send_email() method with retry logic
- send_bulk_emails() with rate limiting
- Bounce/complaint handling
- Audit logging integration

Tests: 15/15 passing
Documentation: KB-NOTIF-001, KB-NOTIF-002 created
Compliance: COMP-NOTIF-001, COMP-NOTIF-002 verified
Files: backend/app/services/email_service.py, backend/tests/test_email_service.py
```

---

## Test Coverage Requirements

### Minimum Coverage Targets
- **Unit Tests:** 95% code coverage
- **Integration Tests:** 100% critical path coverage
- **E2E Tests:** 100% user workflow coverage

### Test Pyramid
```
        /\
       /  \  E2E Tests (10%)
      /____\  - 4 integration tests
     /      \  Integration Tests (20%)
    /        \  - 15+ integration tests
   /__________\  Unit Tests (70%)
                 - 72+ unit tests
```

### TDD Cycle Adherence
Every feature must follow RED → GREEN → REFACTOR:
1. **RED** - Write failing tests first
2. **GREEN** - Implement minimum code to pass tests
3. **REFACTOR** - Optimize while keeping tests green

### Test Documentation
- All tests must have docstrings explaining purpose
- Complex test scenarios must have inline comments
- Test data must be realistic and HIPAA-safe (no real PHI)

---

## Risk Register

### Technical Risks

| Risk ID | Risk Description | Probability | Impact | Mitigation |
|---------|-----------------|-------------|--------|------------|
| RISK-NOTIF-001 | AWS SES sandbox exit delayed | Medium | High | Start sandbox exit process in Phase 1 |
| RISK-NOTIF-002 | Email delivery rate too slow | Low | Medium | Implement batch processing and optimize queue |
| RISK-NOTIF-003 | Template rendering performance issues | Medium | Medium | Implement template caching |
| RISK-NOTIF-004 | High bounce rate from invalid emails | Medium | Low | Add email validation before sending |
| RISK-NOTIF-005 | Scheduler service crashes | Low | High | Add health checks and auto-restart |
| RISK-NOTIF-006 | Rate limiting too restrictive | Low | Medium | Make rate limits configurable |

### Business Risks

| Risk ID | Risk Description | Probability | Impact | Mitigation |
|---------|-----------------|-------------|--------|------------|
| RISK-NOTIF-007 | Users mark emails as spam | Medium | High | Clear unsubscribe links, preference control |
| RISK-NOTIF-008 | Email fatigue from too many notifications | Medium | Medium | Implement smart deduplication and consolidation |
| RISK-NOTIF-009 | Users miss critical notifications | Low | Critical | Use multiple notification milestones |
| RISK-NOTIF-010 | HIPAA compliance violations | Low | Critical | Security review and audit before production |

---

## Success Criteria

### Phase 1 - Email Provider Integration
✅ AWS SES configured and verified
✅ 15+ email service tests passing
✅ Emails sending successfully in production
✅ Audit logging working
✅ KB-NOTIF-001, KB-NOTIF-002 created

### Phase 2 - Template Engine
✅ 12+ template engine tests passing
✅ 12 responsive email templates created
✅ Templates tested on all major email clients
✅ Preview tool working
✅ EMAIL_TEMPLATE_GUIDE.md created

### Phase 3 - Queue Processor
✅ 18+ queue processor tests passing
✅ Background worker processing notifications
✅ Retry mechanism working
✅ Rate limiting enforced
✅ Health check endpoint operational

### Phase 4 - Notification Service
✅ 15+ notification service tests passing
✅ High-level API for creating notifications
✅ Deduplication working
✅ User preferences respected
✅ NOTIFICATION_SERVICE_GUIDE.md created

### Phase 5 - Scheduler Service
✅ 12+ scheduler tests passing
✅ Daily license expiration checks running
✅ Daily CME deadline checks running
✅ Weekly summaries sending
✅ Dry run mode working

### Phase 6 - Integration & Testing
✅ 4+ E2E integration tests passing
✅ Performance targets met
✅ Security audit completed
✅ Production deployment successful
✅ HIPAA compliance verified

### Overall Initiative
✅ **72+ tests passing** (95% code coverage)
✅ **12 email templates** created and tested
✅ **7 KB entries** documented
✅ **4+ compliance entries** verified
✅ **Zero critical/high severity issues** remaining
✅ **Production deployment** completed successfully

---

## Dependencies

### External Dependencies
- **AWS SES** - Email sending service (sandbox exit required)
- **Jinja2** - Template engine (already installed)
- **APScheduler** - Background job scheduler (needs installation)
- **boto3** - AWS SDK (already installed)

### Internal Dependencies
- **User Model** - Required for recipient information
- **License Model** - Required for expiration checks
- **CME Model** - Required for deadline checks
- **Audit Service** - Required for HIPAA logging (already exists)
- **NotificationSettings Model** - Required for preferences (already exists)
- **NotificationQueue Model** - Required for queue (already exists)

### Database Migrations
- No new migrations required (tables already exist)
- May need to add indexes for performance

---

## Rollback Plan

### If Production Deployment Fails

1. **Disable Worker Service**
   ```bash
   # Stop queue processor and scheduler
   systemctl stop credentialmate-worker
   ```

2. **Disable Email Sending**
   ```bash
   # Set environment variable
   EMAIL_ENABLED=false
   ```

3. **Revert Code Changes**
   ```bash
   git revert <commit-hash>
   git push origin master
   ```

4. **Database Rollback** (if migrations were run)
   ```bash
   alembic downgrade -1
   ```

5. **Verify System Stability**
   - Check health endpoints
   - Verify existing features still working
   - Monitor error rates

6. **Post-Mortem**
   - Document failure in `ISSUES_LOG.csv`
   - Update `KB-NOTIF-001` with lessons learned
   - Create recovery plan in `KNOWLEDGE_BASE.csv`

---

## Maintenance & Monitoring

### Daily Monitoring
- Queue length (alert if >500)
- Email delivery rate (alert if <90%)
- Bounce rate (alert if >5%)
- Complaint rate (alert if >0.1%)
- Worker service uptime

### Weekly Monitoring
- Review failed notifications
- Analyze email open/click rates
- Review user preference changes
- Check AWS SES quotas

### Monthly Monitoring
- Performance review
- Cost analysis (AWS SES charges)
- User feedback review
- Template effectiveness analysis

### Alerts Configuration
```yaml
# Monitoring alerts
alerts:
  - name: High queue length
    condition: queue_length > 500
    severity: warning
    action: Scale worker instances

  - name: High failure rate
    condition: failure_rate > 10%
    severity: critical
    action: Page on-call engineer

  - name: Worker service down
    condition: worker_uptime < 1
    severity: critical
    action: Auto-restart + page on-call

  - name: High bounce rate
    condition: bounce_rate > 5%
    severity: warning
    action: Review email list quality
```

---

## Cost Estimation

### AWS SES Costs (Production)
- **Email Volume:** ~10,000 emails/month
- **Cost:** $1 per 10,000 emails = **$1/month**
- **Additional Costs:** Negligible (data transfer, attachments)

### Infrastructure Costs
- **Worker Service:** Runs on existing EC2 instance = **$0**
- **Database Storage:** Minimal increase = **$0**

### Development Costs
- **Total Hours:** 54-70 hours
- **Cost per Hour:** Variable (internal team)

**Total Monthly Operating Cost:** ~$1-5/month

---

## Timeline Summary

| Phase | Duration | Priority | Dependencies |
|-------|----------|----------|--------------|
| Phase 1: Email Provider | 12-16 hours | 🔴 Critical | None |
| Phase 2: Templates | 10-12 hours | 🔴 Critical | Phase 1 |
| Phase 3: Queue Processor | 10-14 hours | 🔴 Critical | Phase 1, 2 |
| Phase 4: Notification Service | 8-10 hours | 🟡 High | Phase 1, 2, 3 |
| Phase 5: Scheduler Service | 8-10 hours | 🟡 High | Phase 4 |
| Phase 6: Integration & Testing | 6-8 hours | 🔴 Critical | All phases |
| **Total** | **54-70 hours** | | |

**Estimated Calendar Time:** 2-3 weeks (with parallel work on phases)

---

## Next Steps

1. **Review & Approval**
   - Review this plan with stakeholders
   - Approve budget and timeline
   - Assign agents/developers to phases

2. **Start Session**
   ```bash
   credctl session start --initiative NOTIF-001
   ```

3. **Phase 1 Kickoff**
   - Set up AWS SES account
   - Create `backend/tests/test_email_service.py` (TDD RED)
   - Begin implementation

4. **Track Progress**
   - Update `TASK_LOG.csv` daily
   - Log all issues in `ISSUES_LOG.csv`
   - Create KB entries as you go
   - Update `CHANGES_LOG.csv` with all commits

5. **Weekly Sync**
   - Review progress against timeline
   - Update `PROJECT_PLAN.csv` with completion status
   - Address any blockers in `ISSUES_LOG.csv`

---

## References

### Documentation
- [AWS SES Documentation](https://docs.aws.amazon.com/ses/)
- [Jinja2 Documentation](https://jinja.palletsprojects.com/)
- [APScheduler Documentation](https://apscheduler.readthedocs.io/)
- [HIPAA Email Guidelines](https://www.hhs.gov/hipaa/for-professionals/security/guidance/cybersecurity/email-encryption/index.html)

### Internal Documentation
- `backend/app/models/notification_settings.py` - Notification preferences model
- `backend/app/models/notification_queue.py` - Notification queue model (to be created)
- `TASK_C2_COMPLETION_SUMMARY.md` - Example completion summary format
- `PROJECT_PLAN.csv` - Main project task list

### Related Tasks
- **NOTIF-002** - Automated alerts for upcoming license expirations (depends on NOTIF-001)
- **NOTIF-003** - Reminders for state CME reporting deadlines (depends on NOTIF-001)
- **NOTIF-004** - User settings for notification preferences (depends on NOTIF-001)
- **PROD-006** - Create and test email templates for all notification types (part of NOTIF-001)

---

**Document Version:** 1.0
**Last Updated:** 2025-11-11
**Author:** Claude Code (Orchestration)
**Status:** Ready for Review

---
