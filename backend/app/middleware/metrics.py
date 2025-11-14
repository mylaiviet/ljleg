"""
Prometheus metrics middleware for FastAPI.

Collects application metrics for monitoring:
- HTTP request duration and count
- Request status codes
- Active requests
- Document processing metrics
- AWS Bedrock API usage
- Queue depth

HIPAA Compliance:
- No PHI in metric labels
- Uses user_id hashes for anonymization
- All metrics aggregated for privacy

Author: Claude Code
Module: middleware
Created: 2025-11-08
Session: 20251108-225537
"""

import time
import logging
from typing import Callable
from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from prometheus_client import (
    Counter,
    Histogram,
    Gauge,
    generate_latest,
    CONTENT_TYPE_LATEST,
    CollectorRegistry
)

logger = logging.getLogger(__name__)

# Create a custom registry to avoid conflicts
registry = CollectorRegistry()

# HTTP Metrics
http_requests_total = Counter(
    'credentialmate_http_requests_total',
    'Total HTTP requests',
    ['method', 'endpoint', 'status'],
    registry=registry
)

http_request_duration_seconds = Histogram(
    'credentialmate_http_request_duration_seconds',
    'HTTP request duration in seconds',
    ['method', 'endpoint'],
    registry=registry,
    buckets=(0.01, 0.05, 0.1, 0.5, 1.0, 2.5, 5.0, 10.0)
)

http_requests_in_progress = Gauge(
    'credentialmate_http_requests_in_progress',
    'Number of HTTP requests in progress',
    ['method', 'endpoint'],
    registry=registry
)

# Document Processing Metrics
documents_parsed_total = Counter(
    'credentialmate_documents_parsed_total',
    'Total documents parsed',
    ['document_type', 'status'],
    registry=registry
)

document_parse_duration_seconds = Histogram(
    'credentialmate_document_parse_duration_seconds',
    'Document parsing duration in seconds',
    ['document_type'],
    registry=registry,
    buckets=(1.0, 5.0, 10.0, 20.0, 30.0, 60.0, 120.0)
)

document_confidence_score = Histogram(
    'credentialmate_document_confidence_score',
    'Document parsing confidence scores',
    ['document_type'],
    registry=registry,
    buckets=(0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0)
)

# AWS Bedrock Metrics
bedrock_api_calls_total = Counter(
    'credentialmate_bedrock_api_calls_total',
    'Total AWS Bedrock API calls',
    ['model', 'status'],
    registry=registry
)

bedrock_tokens_used_total = Counter(
    'credentialmate_bedrock_tokens_used_total',
    'Total tokens used in Bedrock API calls',
    ['model', 'token_type'],
    registry=registry
)

bedrock_api_duration_seconds = Histogram(
    'credentialmate_bedrock_api_duration_seconds',
    'AWS Bedrock API call duration',
    ['model'],
    registry=registry,
    buckets=(1.0, 5.0, 10.0, 20.0, 30.0, 60.0)
)

# Queue Metrics
queue_depth = Gauge(
    'credentialmate_queue_depth',
    'Number of messages in SQS queue',
    registry=registry
)

queue_messages_in_flight = Gauge(
    'credentialmate_queue_messages_in_flight',
    'Number of messages being processed',
    registry=registry
)

jobs_processed_total = Counter(
    'credentialmate_jobs_processed_total',
    'Total background jobs processed',
    ['job_type', 'status'],
    registry=registry
)

job_processing_duration_seconds = Histogram(
    'credentialmate_job_processing_duration_seconds',
    'Background job processing duration',
    ['job_type'],
    registry=registry,
    buckets=(1.0, 5.0, 10.0, 30.0, 60.0, 120.0, 300.0)
)

# Database Metrics
db_connections_active = Gauge(
    'credentialmate_db_connections_active',
    'Number of active database connections',
    registry=registry
)

db_query_duration_seconds = Histogram(
    'credentialmate_db_query_duration_seconds',
    'Database query duration',
    ['query_type'],
    registry=registry,
    buckets=(0.001, 0.005, 0.01, 0.05, 0.1, 0.5, 1.0, 5.0)
)

# Application Health Metrics
app_info = Gauge(
    'credentialmate_app_info',
    'Application version and environment info',
    ['version', 'environment'],
    registry=registry
)

# API Governance Metrics (Phase 3: TelemetryOps)
governance_status_total = Counter(
    'credentialmate_governance_status_total',
    'Total governance validation checks by status',
    ['check_type', 'status'],
    registry=registry
)

governance_validation_duration_seconds = Histogram(
    'credentialmate_governance_validation_duration_seconds',
    'Governance validation check duration in seconds',
    ['check_type'],
    registry=registry,
    buckets=(0.01, 0.05, 0.1, 0.5, 1.0, 5.0, 10.0)
)

audit_events_total = Counter(
    'credentialmate_audit_events_total',
    'Total audit log events by type and status',
    ['event_type', 'resource_type', 'status'],
    registry=registry
)

phi_access_events_total = Counter(
    'credentialmate_phi_access_events_total',
    'Total PHI access events (HIPAA compliance metric)',
    ['action_type', 'resource_type'],
    registry=registry
)

compliance_checklist_status = Gauge(
    'credentialmate_compliance_checklist_status',
    'API governance compliance checklist status (1=passing, 0=failing)',
    ['check_name'],
    registry=registry
)

# Phase 0: RepoAuditor Metrics - Service Dependencies
service_dependency_status = Gauge(
    'credentialmate_service_dependency_status',
    'Service dependency status (1=up, 0=down)',
    ['service_name', 'service_type', 'hipaa_compliant', 'current_status'],
    registry=registry
)

service_dependency_calls_total = Counter(
    'credentialmate_service_dependency_calls_total',
    'Total calls to external service dependencies',
    ['service_name', 'status'],
    registry=registry
)

# Phase 0: RepoAuditor Metrics - Auth Mechanisms
auth_mechanism_status = Gauge(
    'credentialmate_auth_mechanism_status',
    'Auth mechanism status (1=active, 0=inactive)',
    ['mechanism', 'type', 'hipaa_standard', 'status'],
    registry=registry
)

auth_events_total = Counter(
    'credentialmate_auth_events_total',
    'Total authentication events by mechanism',
    ['mechanism', 'status'],
    registry=registry
)

auth_token_blacklist_lookup_duration_seconds = Histogram(
    'credentialmate_auth_token_blacklist_lookup_duration_seconds',
    'Token blacklist lookup duration in seconds',
    registry=registry,
    buckets=(0.001, 0.002, 0.003, 0.004, 0.005, 0.010, 0.020, 0.050)
)

# Phase 0: RepoAuditor Metrics - API Census
api_contract_coverage_percent = Gauge(
    'credentialmate_api_contract_coverage_percent',
    'Percentage of APIs with OpenAPI contracts',
    registry=registry
)

api_endpoints_total = Gauge(
    'credentialmate_api_endpoints_total',
    'Total number of API endpoints',
    ['service', 'status'],
    registry=registry
)

api_registry_drift_count = Gauge(
    'credentialmate_api_registry_drift_count',
    'Number of endpoints with registry drift',
    registry=registry
)


class PrometheusMetricsMiddleware(BaseHTTPMiddleware):
    """
    Middleware to collect Prometheus metrics for all HTTP requests.

    Measures:
    - Request duration
    - Request count by endpoint and status
    - Concurrent requests
    """

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """
        Process request and record metrics.

        Args:
            request: FastAPI request
            call_next: Next middleware/handler

        Returns:
            Response from handler
        """
        # Skip metrics endpoint itself
        if request.url.path == "/metrics":
            return await call_next(request)

        # Extract method and endpoint
        method = request.method
        endpoint = request.url.path

        # Sanitize endpoint (remove IDs for better aggregation)
        endpoint = self._sanitize_endpoint(endpoint)

        # Track in-progress requests
        http_requests_in_progress.labels(method=method, endpoint=endpoint).inc()

        # Start timer
        start_time = time.time()

        try:
            # Process request
            response = await call_next(request)

            # Record metrics
            duration = time.time() - start_time
            status = response.status_code

            http_requests_total.labels(
                method=method,
                endpoint=endpoint,
                status=status
            ).inc()

            http_request_duration_seconds.labels(
                method=method,
                endpoint=endpoint
            ).observe(duration)

            return response

        except Exception as e:
            # Record error
            duration = time.time() - start_time

            http_requests_total.labels(
                method=method,
                endpoint=endpoint,
                status=500
            ).inc()

            http_request_duration_seconds.labels(
                method=method,
                endpoint=endpoint
            ).observe(duration)

            raise

        finally:
            # Decrement in-progress counter
            http_requests_in_progress.labels(method=method, endpoint=endpoint).dec()

    def _sanitize_endpoint(self, endpoint: str) -> str:
        """
        Sanitize endpoint path for better metric aggregation.

        Replaces UUIDs and numeric IDs with placeholders.

        Args:
            endpoint: Raw endpoint path

        Returns:
            Sanitized endpoint path
        """
        import re

        # Replace UUIDs with {id}
        endpoint = re.sub(
            r'/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}',
            '/{id}',
            endpoint,
            flags=re.IGNORECASE
        )

        # Replace numeric IDs with {id}
        endpoint = re.sub(r'/\d+', '/{id}', endpoint)

        return endpoint


def get_metrics_response() -> Response:
    """
    Generate Prometheus metrics response.

    Returns:
        Response with metrics in Prometheus format
    """
    metrics_data = generate_latest(registry)

    return Response(
        content=metrics_data,
        media_type=CONTENT_TYPE_LATEST
    )


# Helper functions to record custom metrics

def record_document_parse(
    document_type: str,
    duration_seconds: float,
    confidence_score: float,
    success: bool
):
    """
    Record document parsing metrics.

    Args:
        document_type: Type of document parsed
        duration_seconds: Time taken to parse
        confidence_score: Parsing confidence (0.0-1.0)
        success: Whether parsing succeeded
    """
    status = 'success' if success else 'failure'

    documents_parsed_total.labels(
        document_type=document_type,
        status=status
    ).inc()

    document_parse_duration_seconds.labels(
        document_type=document_type
    ).observe(duration_seconds)

    document_confidence_score.labels(
        document_type=document_type
    ).observe(confidence_score)


def record_bedrock_call(
    model: str,
    duration_seconds: float,
    input_tokens: int,
    output_tokens: int,
    success: bool
):
    """
    Record AWS Bedrock API call metrics.

    Args:
        model: Bedrock model ID
        duration_seconds: API call duration
        input_tokens: Number of input tokens
        output_tokens: Number of output tokens
        success: Whether call succeeded
    """
    status = 'success' if success else 'failure'

    bedrock_api_calls_total.labels(model=model, status=status).inc()

    bedrock_api_duration_seconds.labels(model=model).observe(duration_seconds)

    bedrock_tokens_used_total.labels(
        model=model,
        token_type='input'
    ).add(input_tokens)

    bedrock_tokens_used_total.labels(
        model=model,
        token_type='output'
    ).add(output_tokens)


def update_queue_metrics(depth: int, in_flight: int):
    """
    Update SQS queue metrics.

    Args:
        depth: Number of messages in queue
        in_flight: Number of messages being processed
    """
    queue_depth.set(depth)
    queue_messages_in_flight.set(in_flight)


def record_job_processed(
    job_type: str,
    duration_seconds: float,
    success: bool
):
    """
    Record background job processing metrics.

    Args:
        job_type: Type of job processed
        duration_seconds: Processing duration
        success: Whether job succeeded
    """
    status = 'success' if success else 'failure'

    jobs_processed_total.labels(job_type=job_type, status=status).inc()

    job_processing_duration_seconds.labels(job_type=job_type).observe(duration_seconds)


# Governance Metrics Recording Functions (Phase 3)

def record_governance_check(
    check_type: str,
    duration_seconds: float,
    passed: bool
):
    """
    Record API governance validation check results.

    Args:
        check_type: Type of governance check (contract_validation, schema_validation, etc.)
        duration_seconds: Check duration
        passed: Whether check passed
    """
    status = 'passed' if passed else 'failed'

    governance_status_total.labels(check_type=check_type, status=status).inc()
    governance_validation_duration_seconds.labels(check_type=check_type).observe(duration_seconds)


def record_audit_event(
    event_type: str,
    resource_type: str,
    status: str = 'success'
):
    """
    Record audit log event for HIPAA compliance tracking.

    Args:
        event_type: Type of event (CREATE, READ, UPDATE, DELETE, etc.)
        resource_type: Type of resource being accessed
        status: Event status (success, failure, denied)
    """
    audit_events_total.labels(
        event_type=event_type,
        resource_type=resource_type,
        status=status
    ).inc()


def record_phi_access(
    action_type: str,
    resource_type: str
):
    """
    Record PHI access event (HIPAA 45 CFR 164.312(b) compliance).

    Args:
        action_type: Action type (READ, CREATE, UPDATE, DELETE)
        resource_type: Type of resource containing PHI
    """
    phi_access_events_total.labels(
        action_type=action_type,
        resource_type=resource_type
    ).inc()


def set_compliance_check(check_name: str, passing: bool):
    """
    Set compliance checklist status for a specific check.

    Args:
        check_name: Name of the compliance check
        passing: Whether check is passing (1) or failing (0)
    """
    status_value = 1.0 if passing else 0.0
    compliance_checklist_status.labels(check_name=check_name).set(status_value)


# Phase 0: RepoAuditor Metrics Recording Functions

def set_service_dependency_status(
    service_name: str,
    service_type: str,
    hipaa_compliant: str,
    current_status: str,
    is_up: bool
):
    """
    Set service dependency status metric.

    Args:
        service_name: Name of the service
        service_type: Type of service (AWS, Database, Python Library, etc.)
        hipaa_compliant: Whether service is HIPAA compliant (Yes/No/N/A)
        current_status: Current status (Active, Inactive, Partial)
        is_up: Whether service is currently up (1) or down (0)
    """
    status_value = 1.0 if is_up else 0.0
    service_dependency_status.labels(
        service_name=service_name,
        service_type=service_type,
        hipaa_compliant=hipaa_compliant,
        current_status=current_status
    ).set(status_value)


def record_service_dependency_call(service_name: str, success: bool):
    """
    Record a call to an external service dependency.

    Args:
        service_name: Name of the service
        success: Whether the call succeeded
    """
    status = 'success' if success else 'failure'
    service_dependency_calls_total.labels(
        service_name=service_name,
        status=status
    ).inc()


def set_auth_mechanism_status(
    mechanism: str,
    mechanism_type: str,
    hipaa_standard: str,
    status: str,
    is_active: bool
):
    """
    Set authentication mechanism status metric.

    Args:
        mechanism: Name of the auth mechanism (JWT Access Token, etc.)
        mechanism_type: Type of mechanism (JWT, Cookie, Database Table, etc.)
        hipaa_standard: HIPAA compliance standard (HIPAA-005, HIPAA-001, etc.)
        status: Current status (Active, Inactive, Planned)
        is_active: Whether mechanism is currently active (1) or inactive (0)
    """
    status_value = 1.0 if is_active else 0.0
    auth_mechanism_status.labels(
        mechanism=mechanism,
        type=mechanism_type,
        hipaa_standard=hipaa_standard,
        status=status
    ).set(status_value)


def record_auth_event(mechanism: str, success: bool):
    """
    Record an authentication event for a specific mechanism.

    Args:
        mechanism: Name of the auth mechanism
        success: Whether the auth event succeeded
    """
    status = 'success' if success else 'failure'
    auth_events_total.labels(
        mechanism=mechanism,
        status=status
    ).inc()


def record_token_blacklist_lookup(duration_seconds: float):
    """
    Record token blacklist lookup duration.

    Args:
        duration_seconds: Lookup duration in seconds
    """
    auth_token_blacklist_lookup_duration_seconds.observe(duration_seconds)


def set_api_contract_coverage(coverage_percent: float):
    """
    Set API contract coverage percentage.

    Args:
        coverage_percent: Percentage of APIs with OpenAPI contracts (0-100)
    """
    api_contract_coverage_percent.set(coverage_percent)


def set_api_endpoints_count(service: str, status: str, count: int):
    """
    Set total API endpoints count for a service.

    Args:
        service: Service name (Auth Service, Document Service, etc.)
        status: Endpoint status (active, inactive, down)
        count: Number of endpoints
    """
    api_endpoints_total.labels(service=service, status=status).set(count)


def set_api_registry_drift(drift_count: int):
    """
    Set API registry drift count.

    Args:
        drift_count: Number of endpoints with registry drift
    """
    api_registry_drift_count.set(drift_count)
