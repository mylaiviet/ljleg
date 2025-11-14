#!/bin/bash
################################################################################
# Archive Old Audit Logs to S3 Glacier Deep Archive
#
# HIPAA Compliance: 10-year retention requirement for audit logs
# Schedule: Run monthly on 1st at 2:00 AM via cron
#
# Crontab entry:
#   0 2 1 * * /path/to/scripts/archive-old-audit-logs.sh >> /var/log/audit-archive.log 2>&1
#
# Author: Agent 3 (Audit & Security)
# Task: C1 - Comprehensive Audit Logging (40h) - HIPAA-001
# Compliance: HIPAA 45 CFR 164.312(b) - 10-year retention requirement
################################################################################

set -e  # Exit on any error
set -u  # Exit on undefined variable

################################################################################
# Configuration
################################################################################

# Database connection (from environment or .env file)
DATABASE_URL="${DATABASE_URL:-}"

# S3 bucket for audit archive (MUST be configured in AWS)
S3_BUCKET="${AUDIT_ARCHIVE_S3_BUCKET:-credentialmate-audit-archive}"
S3_REGION="${AWS_REGION:-us-east-1}"

# Retention configuration
RETENTION_DAYS=365  # Keep 1 year in database, archive older logs
ARCHIVE_DATE=$(date +%Y%m)
ARCHIVE_YEAR=$(date +%Y)

# Temporary file for export
TEMP_EXPORT_FILE="audit_logs_${ARCHIVE_DATE}.csv.gz"

# Log file
LOG_FILE="/var/log/audit-archive.log"

################################################################################
# Logging Functions
################################################################################

log_info() {
    echo "[$(date +'%Y-%m-%d %H:%M:%S')] [INFO] $*" | tee -a "${LOG_FILE}"
}

log_error() {
    echo "[$(date +'%Y-%m-%d %H:%M:%S')] [ERROR] $*" | tee -a "${LOG_FILE}" >&2
}

log_success() {
    echo "[$(date +'%Y-%m-%d %H:%M:%S')] [SUCCESS] $*" | tee -a "${LOG_FILE}"
}

################################################################################
# Validation
################################################################################

# Check DATABASE_URL is set
if [ -z "${DATABASE_URL}" ]; then
    log_error "DATABASE_URL environment variable is not set"
    log_error "Set it in /etc/environment or load from .env file"
    exit 1
fi

# Check AWS CLI is installed
if ! command -v aws &> /dev/null; then
    log_error "AWS CLI is not installed"
    log_error "Install with: pip install awscli"
    exit 1
fi

# Check psql is installed
if ! command -v psql &> /dev/null; then
    log_error "PostgreSQL client (psql) is not installed"
    log_error "Install with: sudo apt-get install postgresql-client"
    exit 1
fi

# Check AWS credentials are configured
if ! aws sts get-caller-identity &> /dev/null; then
    log_error "AWS credentials are not configured"
    log_error "Configure with: aws configure"
    exit 1
fi

# Check S3 bucket exists
if ! aws s3 ls "s3://${S3_BUCKET}" --region "${S3_REGION}" &> /dev/null; then
    log_error "S3 bucket ${S3_BUCKET} does not exist or is not accessible"
    log_error "Create bucket with: aws s3 mb s3://${S3_BUCKET} --region ${S3_REGION}"
    exit 1
fi

################################################################################
# Archive Process
################################################################################

log_info "=========================================="
log_info "Starting audit log archival process"
log_info "Archive date: ${ARCHIVE_DATE}"
log_info "Retention: ${RETENTION_DAYS} days"
log_info "S3 bucket: s3://${S3_BUCKET}/${ARCHIVE_YEAR}/"
log_info "=========================================="

# Step 1: Count records to be archived
log_info "Counting records to be archived..."
RECORD_COUNT=$(psql "${DATABASE_URL}" -t -c \
    "SELECT COUNT(*) FROM audit_logs WHERE timestamp < NOW() - INTERVAL '${RETENTION_DAYS} days'")
RECORD_COUNT=$(echo "${RECORD_COUNT}" | xargs)  # Trim whitespace

log_info "Found ${RECORD_COUNT} audit log records to archive"

if [ "${RECORD_COUNT}" -eq 0 ]; then
    log_info "No records to archive. Exiting."
    exit 0
fi

# Step 2: Export old logs to CSV and compress
log_info "Exporting audit logs older than ${RETENTION_DAYS} days to CSV..."
psql "${DATABASE_URL}" -c \
    "\\COPY (SELECT * FROM audit_logs WHERE timestamp < NOW() - INTERVAL '${RETENTION_DAYS} days' ORDER BY timestamp) TO STDOUT CSV HEADER" \
    | gzip > "${TEMP_EXPORT_FILE}"

# Check if export succeeded
if [ ! -f "${TEMP_EXPORT_FILE}" ]; then
    log_error "Failed to export audit logs to CSV"
    exit 1
fi

FILE_SIZE=$(du -h "${TEMP_EXPORT_FILE}" | cut -f1)
log_success "Exported ${RECORD_COUNT} records (${FILE_SIZE}) to ${TEMP_EXPORT_FILE}"

# Step 3: Upload to S3 Glacier Deep Archive
log_info "Uploading to S3 Glacier Deep Archive..."
aws s3 cp "${TEMP_EXPORT_FILE}" \
    "s3://${S3_BUCKET}/${ARCHIVE_YEAR}/audit_logs_${ARCHIVE_DATE}.csv.gz" \
    --storage-class DEEP_ARCHIVE \
    --region "${S3_REGION}" \
    --metadata "archive_date=${ARCHIVE_DATE},record_count=${RECORD_COUNT},retention_days=${RETENTION_DAYS}"

# Verify upload succeeded
if [ $? -eq 0 ]; then
    log_success "Upload to S3 Glacier Deep Archive successful"

    # Step 4: Verify the file exists in S3
    log_info "Verifying file in S3..."
    if aws s3 ls "s3://${S3_BUCKET}/${ARCHIVE_YEAR}/audit_logs_${ARCHIVE_DATE}.csv.gz" --region "${S3_REGION}" &> /dev/null; then
        log_success "File verified in S3"

        # Step 5: Delete from database (ONLY after successful upload and verification)
        log_info "Deleting archived records from database..."
        DELETED_COUNT=$(psql "${DATABASE_URL}" -t -c \
            "WITH deleted AS (DELETE FROM audit_logs WHERE timestamp < NOW() - INTERVAL '${RETENTION_DAYS} days' RETURNING *) SELECT COUNT(*) FROM deleted")
        DELETED_COUNT=$(echo "${DELETED_COUNT}" | xargs)

        log_success "Deleted ${DELETED_COUNT} old audit log entries from database"

        # Step 6: Clean up local file
        rm "${TEMP_EXPORT_FILE}"
        log_info "Cleaned up local export file"

        # Step 7: Summary
        log_info "=========================================="
        log_success "Archive completed successfully"
        log_info "Records archived: ${RECORD_COUNT}"
        log_info "Records deleted from DB: ${DELETED_COUNT}"
        log_info "Archive file size: ${FILE_SIZE}"
        log_info "S3 location: s3://${S3_BUCKET}/${ARCHIVE_YEAR}/audit_logs_${ARCHIVE_DATE}.csv.gz"
        log_info "Storage class: DEEP_ARCHIVE"
        log_info "Cost: ~$0.00099/GB/month (approximately $0.05/month for typical usage)"
        log_info "=========================================="

    else
        log_error "Failed to verify file in S3"
        log_error "NOT deleting from database for safety"
        rm "${TEMP_EXPORT_FILE}"
        exit 1
    fi
else
    log_error "Upload to S3 failed"
    log_error "NOT deleting from database for safety"
    rm "${TEMP_EXPORT_FILE}"
    exit 1
fi

################################################################################
# Database Maintenance
################################################################################

log_info "Running database maintenance..."

# Vacuum the audit_logs table to reclaim space
psql "${DATABASE_URL}" -c "VACUUM ANALYZE audit_logs"
log_success "Database maintenance complete"

################################################################################
# Notification (optional)
################################################################################

# Send notification email (if configured)
if command -v mail &> /dev/null && [ -n "${ADMIN_EMAIL:-}" ]; then
    echo "Audit log archival completed successfully. ${RECORD_COUNT} records archived to S3 Glacier." \
        | mail -s "[CredentialMate] Audit Log Archive Complete" "${ADMIN_EMAIL}"
    log_info "Notification email sent to ${ADMIN_EMAIL}"
fi

log_info "=========================================="
log_info "Archive process completed"
log_info "=========================================="

exit 0
