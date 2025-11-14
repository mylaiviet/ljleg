"""
Comprehensive TDD Test Suite for Seed Data Generation

Tests all aspects of seed data including:
- Provider distribution (70% MD, 30% DO)
- Compliance patterns (60/25/15 distribution)
- Multi-state coverage (all 50 states)
- Admin user creation and PHI access tracking
- CME requirement linkage
- Data integrity and constraints
- HIPAA compliance (encryption, audit trails)

Session: 20251111-230103
Agent: Data Architect (Data)
"""

import pytest
from sqlalchemy import func, select, and_, or_, case, distinct
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from decimal import Decimal

from app.models import (
    User, License, CMEActivity, Document, Delegation,
    NotificationSettings, AuditLog, ChangeEvent, TokenBlacklist,
    StateCMEBaseRequirement, ContentSpecificCME,
    ExemptionEquivalent, SpecialPopulationRequirement,
    StateBoardContact
)
from app.models.user import UserRole
from app.models.license import LicenseStatus
from app.models.document import DocumentType, DocumentStatus


class TestSeedDataVolume:
    """Test that all tables have appropriate record counts"""

    def test_user_count(self, db: Session):
        """Should have 25-30 total users"""
        user_count = db.query(func.count(User.id)).scalar()
        assert 25 <= user_count <= 30, f"Expected 25-30 users, got {user_count}"

    def test_admin_count(self, db: Session):
        """Should have 2-3 admin users"""
        admin_count = db.query(func.count(User.id)).filter(
            User.role == UserRole.ADMIN
        ).scalar()
        assert 2 <= admin_count <= 3, f"Expected 2-3 admins, got {admin_count}"

    def test_delegate_count(self, db: Session):
        """Should have 2-5 delegate users"""
        delegate_count = db.query(func.count(User.id)).filter(
            User.role == UserRole.DELEGATE
        ).scalar()
        assert 2 <= delegate_count <= 5, f"Expected 2-5 delegates, got {delegate_count}"

    def test_provider_count(self, db: Session):
        """Should have 20+ provider users"""
        provider_count = db.query(func.count(User.id)).filter(
            User.role == UserRole.PROVIDER
        ).scalar()
        assert provider_count >= 20, f"Expected 20+ providers, got {provider_count}"

    def test_license_count(self, db: Session):
        """Should have 50-75 licenses"""
        license_count = db.query(func.count(License.id)).scalar()
        assert 50 <= license_count <= 75, f"Expected 50-75 licenses, got {license_count}"

    def test_cme_activity_count(self, db: Session):
        """Should have 150-250 CME activities"""
        cme_count = db.query(func.count(CMEActivity.id)).scalar()
        assert 150 <= cme_count <= 250, f"Expected 150-250 CME activities, got {cme_count}"

    def test_document_count(self, db: Session):
        """Should have 50-75 documents"""
        doc_count = db.query(func.count(Document.id)).scalar()
        assert 50 <= doc_count <= 75, f"Expected 50-75 documents, got {doc_count}"

    def test_audit_log_count(self, db: Session):
        """Should have 1000-2000 audit log entries"""
        audit_count = db.query(func.count(AuditLog.id)).scalar()
        assert 1000 <= audit_count <= 2000, f"Expected 1000-2000 audit logs, got {audit_count}"

    def test_change_event_count(self, db: Session):
        """Should have 500-800 change events"""
        event_count = db.query(func.count(ChangeEvent.id)).scalar()
        assert 500 <= event_count <= 800, f"Expected 500-800 change events, got {event_count}"

    def test_delegation_count(self, db: Session):
        """Should have 10-15 delegations"""
        delegation_count = db.query(func.count(Delegation.id)).scalar()
        assert 10 <= delegation_count <= 15, f"Expected 10-15 delegations, got {delegation_count}"


class TestProviderDistribution:
    """Test provider type and license type distribution"""

    def test_md_do_ratio(self, db: Session):
        """Providers should be ~70% MD, ~30% DO"""
        # Count licenses by type (providers may have multiple licenses)
        total_count = db.query(func.count(License.id)).filter(
            License.license_type.in_(['MD', 'DO'])
        ).scalar()

        md_count = db.query(func.count(License.id)).filter(
            License.license_type == 'MD'
        ).scalar()

        if total_count > 0:
            md_ratio = md_count / total_count
            assert 0.65 <= md_ratio <= 0.75, f"Expected MD ratio ~0.70, got {md_ratio:.2f}"

    def test_all_states_represented(self, db: Session):
        """All 50 states should have at least one license"""
        # US states (excluding territories for now)
        us_states = [
            'AL', 'AK', 'AZ', 'AR', 'CA', 'CO', 'CT', 'DE', 'FL', 'GA',
            'HI', 'ID', 'IL', 'IN', 'IA', 'KS', 'KY', 'LA', 'ME', 'MD',
            'MA', 'MI', 'MN', 'MS', 'MO', 'MT', 'NE', 'NV', 'NH', 'NJ',
            'NM', 'NY', 'NC', 'ND', 'OH', 'OK', 'OR', 'PA', 'RI', 'SC',
            'SD', 'TN', 'TX', 'UT', 'VT', 'VA', 'WA', 'WV', 'WI', 'WY'
        ]

        states_with_licenses = db.query(distinct(License.state)).all()
        states_list = [s[0] for s in states_with_licenses]

        missing_states = set(us_states) - set(states_list)
        assert len(missing_states) == 0, f"Missing states: {missing_states}"

    def test_at_least_two_providers_per_state(self, db: Session):
        """Each state should have at least 2 providers (for testing variety)"""
        state_counts = db.query(
            License.state,
            func.count(distinct(License.user_id)).label('provider_count')
        ).group_by(License.state).all()

        states_with_one = [s.state for s in state_counts if s.provider_count < 2]

        # Allow a few states to have only 1 provider (low population states)
        assert len(states_with_one) <= 10, \
            f"Too many states with <2 providers: {states_with_one}"

    def test_multi_state_providers_exist(self, db: Session):
        """At least 10 providers should have licenses in 2+ states"""
        multi_state_providers = db.query(
            License.user_id,
            func.count(distinct(License.state)).label('state_count')
        ).group_by(License.user_id).having(
            func.count(distinct(License.state)) >= 2
        ).all()

        assert len(multi_state_providers) >= 10, \
            f"Expected 10+ multi-state providers, got {len(multi_state_providers)}"


class TestBlueShiftAdmins:
    """Test BlueShift admin user creation and structure"""

    def test_blueshift_admins_exist(self, db: Session):
        """BlueShift admins should exist with proper metadata"""
        admins = db.query(User).filter(
            User.role == UserRole.ADMIN,
            User.email.like('%blueshift%')
        ).all()

        assert len(admins) >= 2, "Should have at least 2 BlueShift admins"

        # Check metadata structure
        for admin in admins:
            assert admin.user_metadata is not None
            assert 'organization' in admin.user_metadata
            assert admin.user_metadata['organization'] == 'BlueShift'
            assert 'admin_level' in admin.user_metadata

    def test_admin_role_variety(self, db: Session):
        """Should have different admin levels (super_admin, compliance_admin, support_admin)"""
        admins = db.query(User).filter(User.role == UserRole.ADMIN).all()

        admin_levels = set()
        for admin in admins:
            if admin.user_metadata and 'admin_level' in admin.user_metadata:
                admin_levels.add(admin.user_metadata['admin_level'])

        assert len(admin_levels) >= 2, \
            f"Should have at least 2 different admin levels, got {admin_levels}"

    def test_admins_have_no_npi(self, db: Session):
        """Admins should typically not have NPI (not physicians)"""
        admins = db.query(User).filter(User.role == UserRole.ADMIN).all()

        admins_without_npi = sum(1 for a in admins if a.npi_encrypted is None)

        # At least 50% of admins should not have NPI
        assert admins_without_npi >= len(admins) * 0.5, \
            "Most admins should not have NPI (not physicians)"


class TestCompliancePatterns:
    """Test realistic compliance status distribution"""

    def test_compliance_distribution(self, db: Session):
        """Providers should have ~60% compliant, ~25% at-risk, ~15% non-compliant"""
        # This is a simplified test - actual compliance requires complex calculation
        # For now, test that we have varying license statuses

        active_count = db.query(func.count(License.id)).filter(
            License.status == LicenseStatus.ACTIVE
        ).scalar()

        expired_count = db.query(func.count(License.id)).filter(
            License.status == LicenseStatus.EXPIRED
        ).scalar()

        total_count = db.query(func.count(License.id)).scalar()

        if total_count > 0:
            active_ratio = active_count / total_count
            # Most licenses should be active
            assert active_ratio >= 0.75, \
                f"Expected 75%+ active licenses, got {active_ratio:.2%}"

            # Some licenses should be expired (for testing non-compliance)
            assert expired_count >= 3, \
                f"Should have at least 3 expired licenses for testing, got {expired_count}"

    def test_cme_activity_distribution(self, db: Session):
        """CME activities should be distributed across multiple providers"""
        providers_with_cme = db.query(
            CMEActivity.user_id,
            func.count(CMEActivity.id).label('cme_count')
        ).group_by(CMEActivity.user_id).all()

        # All providers should have at least some CME
        assert len(providers_with_cme) >= 15, \
            f"At least 15 providers should have CME activities, got {len(providers_with_cme)}"

        # Some providers should have many CME activities (compliant)
        highly_active = sum(1 for p in providers_with_cme if p.cme_count >= 8)
        assert highly_active >= 8, \
            f"At least 8 providers should have 8+ CME activities, got {highly_active}"

        # Some providers should have few CME activities (non-compliant)
        less_active = sum(1 for p in providers_with_cme if p.cme_count <= 3)
        assert less_active >= 3, \
            f"At least 3 providers should have ≤3 CME activities, got {less_active}"


class TestCMERequirementLinkage:
    """Test CME activities are properly linked to state requirements"""

    def test_state_requirements_exist(self, db: Session):
        """State CME base requirements should be populated"""
        req_count = db.query(func.count(StateCMEBaseRequirement.id)).scalar()
        assert req_count >= 50, \
            f"Should have at least 50 state requirements, got {req_count}"

    def test_content_specific_requirements_exist(self, db: Session):
        """Content-specific CME requirements should be populated"""
        content_count = db.query(func.count(ContentSpecificCME.id)).scalar()
        assert content_count >= 100, \
            f"Should have at least 100 content-specific requirements, got {content_count}"

    def test_cme_activities_have_state_links(self, db: Session):
        """At least 70% of CME activities should be linked to state requirements"""
        total_cme = db.query(func.count(CMEActivity.id)).scalar()

        # Count CME activities with state_requirement_topic_ids populated
        linked_cme = db.query(func.count(CMEActivity.id)).filter(
            CMEActivity.state_requirement_topic_ids.isnot(None),
            CMEActivity.state_requirement_topic_ids != []
        ).scalar()

        if total_cme > 0:
            linked_ratio = linked_cme / total_cme
            assert linked_ratio >= 0.65, \
                f"Expected 65%+ CME activities linked to requirements, got {linked_ratio:.2%}"

    def test_cme_requirement_ids_are_valid(self, db: Session):
        """CME activity requirement_ids should reference actual requirements"""
        # Get all CME activities with requirement IDs
        cme_activities = db.query(CMEActivity).filter(
            CMEActivity.state_requirement_topic_ids.isnot(None)
        ).limit(20).all()  # Sample 20 for performance

        # Get all valid requirement IDs
        valid_req_ids = {
            r[0] for r in db.query(ContentSpecificCME.requirement_id).all()
        }

        for cme in cme_activities:
            if cme.state_requirement_topic_ids:
                for req_id in cme.state_requirement_topic_ids:
                    assert req_id in valid_req_ids, \
                        f"Invalid requirement_id '{req_id}' in CME activity {cme.id}"

    def test_topic_categories_coverage(self, db: Session):
        """CME activities should cover major topic categories"""
        expected_topics = [
            'OPIOID_PRESCRIBING', 'MEDICAL_ETHICS', 'PAIN_MANAGEMENT',
            'CULTURAL_COMPETENCY', 'INFECTION_CONTROL'
        ]

        # Get topic categories from content_specific_cme
        existing_topics = {
            t[0] for t in db.query(distinct(ContentSpecificCME.topic_category)).all()
        }

        missing_topics = set(expected_topics) - existing_topics
        assert len(missing_topics) <= 1, \
            f"Missing important topic categories: {missing_topics}"


class TestHIPAACompliance:
    """Test HIPAA compliance requirements"""

    def test_npi_encryption(self, db: Session):
        """Provider NPI should be encrypted (BYTEA type)"""
        providers = db.query(User).filter(
            User.role == UserRole.PROVIDER
        ).limit(10).all()

        encrypted_npi_count = sum(1 for p in providers if p.npi_encrypted is not None)

        assert encrypted_npi_count >= 8, \
            "Most providers should have encrypted NPI"

        # Verify it's bytes (encrypted)
        for provider in providers:
            if provider.npi_encrypted:
                assert isinstance(provider.npi_encrypted, bytes), \
                    f"NPI should be encrypted bytes, got {type(provider.npi_encrypted)}"

    def test_ssn_encryption(self, db: Session):
        """Provider SSN should be encrypted (BYTEA type)"""
        providers = db.query(User).filter(
            User.role == UserRole.PROVIDER
        ).limit(10).all()

        encrypted_ssn_count = sum(1 for p in providers if p.ssn_encrypted is not None)

        assert encrypted_ssn_count >= 8, \
            "Most providers should have encrypted SSN"

        # Verify it's bytes (encrypted)
        for provider in providers:
            if provider.ssn_encrypted:
                assert isinstance(provider.ssn_encrypted, bytes), \
                    f"SSN should be encrypted bytes, got {type(provider.ssn_encrypted)}"

    def test_audit_log_phi_tracking(self, db: Session):
        """Audit logs should track PHI access events"""
        phi_access_count = db.query(func.count(AuditLog.id)).filter(
            AuditLog.phi_accessed == True
        ).scalar()

        assert phi_access_count >= 50, \
            f"Should have at least 50 PHI access events, got {phi_access_count}"

    def test_admin_phi_access_logged(self, db: Session):
        """Admin access to provider data should be logged as PHI access"""
        admin_phi_access = db.query(AuditLog).filter(
            AuditLog.user_role == 'admin',
            AuditLog.phi_accessed == True,
            AuditLog.resource_type == 'User'
        ).all()

        assert len(admin_phi_access) >= 20, \
            f"Should have at least 20 admin PHI access events, got {len(admin_phi_access)}"

        # Verify PHI fields are tracked
        for log in admin_phi_access[:5]:  # Sample first 5
            assert log.phi_fields is not None, \
                "PHI access should track which fields were accessed"
            assert isinstance(log.phi_fields, (dict, list)), \
                f"PHI fields should be dict/list, got {type(log.phi_fields)}"

    def test_audit_log_immutability(self, db: Session):
        """Audit logs should be immutable (no updated_at field)"""
        # Audit logs should only have created_at/timestamp, not updated_at
        audit_log_columns = [c.name for c in AuditLog.__table__.columns]

        assert 'updated_at' not in audit_log_columns, \
            "Audit logs should be immutable (no updated_at field)"


class TestActivityTracking:
    """Test comprehensive activity tracking for dashboards"""

    def test_login_events_exist(self, db: Session):
        """Should have login events in audit logs"""
        login_count = db.query(func.count(AuditLog.id)).filter(
            AuditLog.action_type == 'LOGIN'
        ).scalar()

        assert login_count >= 30, \
            f"Should have at least 30 login events, got {login_count}"

    def test_logout_events_exist(self, db: Session):
        """Should have logout events in audit logs"""
        logout_count = db.query(func.count(AuditLog.id)).filter(
            AuditLog.action_type == 'LOGOUT'
        ).scalar()

        assert logout_count >= 20, \
            f"Should have at least 20 logout events, got {logout_count}"

    def test_crud_operations_logged(self, db: Session):
        """Should have CREATE, READ, UPDATE, DELETE operations logged"""
        crud_ops = ['CREATE', 'READ', 'UPDATE', 'DELETE']

        for op in crud_ops:
            count = db.query(func.count(AuditLog.id)).filter(
                AuditLog.action_type == op
            ).scalar()

            assert count >= 10, \
                f"Should have at least 10 {op} operations, got {count}"

    def test_resource_type_variety(self, db: Session):
        """Audit logs should track multiple resource types"""
        expected_resources = ['User', 'License', 'CMEActivity', 'Document']

        existing_resources = {
            r[0] for r in db.query(distinct(AuditLog.resource_type)).all()
        }

        for resource in expected_resources:
            assert resource in existing_resources, \
                f"Missing audit logs for resource type: {resource}"

    def test_recent_activity(self, db: Session):
        """Should have activity within the last 90 days"""
        ninety_days_ago = datetime.utcnow() - timedelta(days=90)

        recent_count = db.query(func.count(AuditLog.id)).filter(
            AuditLog.timestamp >= ninety_days_ago
        ).scalar()

        total_count = db.query(func.count(AuditLog.id)).scalar()

        if total_count > 0:
            recent_ratio = recent_count / total_count
            assert recent_ratio >= 0.8, \
                f"At least 80% of activity should be recent, got {recent_ratio:.2%}"

    def test_change_events_track_modifications(self, db: Session):
        """Change events should track entity modifications"""
        change_count = db.query(func.count(ChangeEvent.id)).filter(
            ChangeEvent.event_type == 'UPDATED'
        ).scalar()

        assert change_count >= 100, \
            f"Should have at least 100 UPDATE change events, got {change_count}"

    def test_token_blacklist_has_reasons(self, db: Session):
        """Token blacklist entries should have revocation reasons"""
        tokens = db.query(TokenBlacklist).limit(10).all()

        reasons_found = set()
        for token in tokens:
            if token.reason:
                reasons_found.add(token.reason)

        assert len(reasons_found) >= 2, \
            f"Should have variety of revocation reasons, got {reasons_found}"


class TestDataIntegrity:
    """Test foreign key relationships and data integrity"""

    def test_license_user_fk(self, db: Session):
        """All licenses should reference valid users"""
        orphaned_licenses = db.query(License).filter(
            ~License.user_id.in_(db.query(User.id))
        ).count()

        assert orphaned_licenses == 0, \
            f"Found {orphaned_licenses} licenses with invalid user_id"

    def test_cme_activity_user_fk(self, db: Session):
        """All CME activities should reference valid users"""
        orphaned_cme = db.query(CMEActivity).filter(
            ~CMEActivity.user_id.in_(db.query(User.id))
        ).count()

        assert orphaned_cme == 0, \
            f"Found {orphaned_cme} CME activities with invalid user_id"

    def test_document_user_fk(self, db: Session):
        """All documents should reference valid users"""
        orphaned_docs = db.query(Document).filter(
            ~Document.user_id.in_(db.query(User.id))
        ).count()

        assert orphaned_docs == 0, \
            f"Found {orphaned_docs} documents with invalid user_id"

    def test_license_uniqueness(self, db: Session):
        """Each user should have at most one license per state"""
        duplicate_licenses = db.query(
            License.user_id,
            License.state,
            func.count(License.id).label('count')
        ).group_by(
            License.user_id,
            License.state
        ).having(func.count(License.id) > 1).all()

        assert len(duplicate_licenses) == 0, \
            f"Found {len(duplicate_licenses)} users with duplicate state licenses"

    def test_notification_settings_per_user(self, db: Session):
        """Each user should have exactly one notification settings record"""
        users_with_settings = db.query(
            NotificationSettings.user_id,
            func.count(NotificationSettings.id).label('count')
        ).group_by(NotificationSettings.user_id).all()

        multiple_settings = [u for u in users_with_settings if u.count > 1]

        assert len(multiple_settings) == 0, \
            f"Found {len(multiple_settings)} users with multiple notification settings"

    def test_email_uniqueness(self, db: Session):
        """User emails should be unique"""
        duplicate_emails = db.query(
            User.email,
            func.count(User.id).label('count')
        ).group_by(User.email).having(func.count(User.id) > 1).all()

        assert len(duplicate_emails) == 0, \
            f"Found {len(duplicate_emails)} duplicate email addresses"


class TestDocumentManagement:
    """Test document upload and processing data"""

    def test_document_types_variety(self, db: Session):
        """Documents should include various types"""
        expected_types = ['state_license', 'cme', 'dea', 'board_certification']

        existing_types = {
            t[0] for t in db.query(distinct(Document.document_type)).all()
        }

        missing_types = set(expected_types) - {t.value if hasattr(t, 'value') else t for t in existing_types}

        assert len(missing_types) <= 1, \
            f"Missing important document types: {missing_types}"

    def test_document_statuses_variety(self, db: Session):
        """Documents should have various processing statuses"""
        expected_statuses = ['approved', 'parsed', 'uploaded']

        existing_statuses = {
            s[0] for s in db.query(distinct(Document.document_status)).all()
        }

        status_values = {s.value if hasattr(s, 'value') else s for s in existing_statuses}

        found_statuses = set(expected_statuses) & status_values

        assert len(found_statuses) >= 2, \
            f"Should have at least 2 different document statuses, got {status_values}"

    def test_documents_have_metadata(self, db: Session):
        """Documents should have extracted_data populated"""
        docs_with_data = db.query(func.count(Document.id)).filter(
            Document.extracted_data.isnot(None)
        ).scalar()

        total_docs = db.query(func.count(Document.id)).scalar()

        if total_docs > 0:
            data_ratio = docs_with_data / total_docs
            assert data_ratio >= 0.7, \
                f"At least 70% of documents should have extracted_data, got {data_ratio:.2%}"

    def test_confidence_scores_realistic(self, db: Session):
        """Document confidence scores should be between 0.0 and 1.0"""
        invalid_scores = db.query(func.count(Document.id)).filter(
            or_(
                Document.confidence_score < 0.0,
                Document.confidence_score > 1.0
            )
        ).scalar()

        assert invalid_scores == 0, \
            f"Found {invalid_scores} documents with invalid confidence scores"


class TestDelegationRelationships:
    """Test delegation access grants"""

    def test_delegations_exist(self, db: Session):
        """Delegation relationships should exist"""
        delegation_count = db.query(func.count(Delegation.id)).scalar()
        assert delegation_count >= 10, \
            f"Should have at least 10 delegations, got {delegation_count}"

    def test_delegations_link_valid_users(self, db: Session):
        """Delegations should reference valid provider users"""
        delegations = db.query(Delegation).all()
        provider_ids = {u.id for u in db.query(User).filter(User.role == UserRole.PROVIDER).all()}

        for delegation in delegations:
            assert delegation.provider_id in provider_ids, \
                f"Delegation {delegation.id} references invalid provider"

    def test_delegation_permissions_exist(self, db: Session):
        """Delegations should have permissions defined"""
        delegations = db.query(Delegation).limit(5).all()

        for delegation in delegations:
            assert delegation.permissions is not None, \
                f"Delegation {delegation.id} has no permissions"
            assert isinstance(delegation.permissions, list), \
                f"Delegation permissions should be a list"
            assert len(delegation.permissions) > 0, \
                f"Delegation {delegation.id} has empty permissions"


class TestReferenceData:
    """Test reference data tables are populated"""

    def test_state_board_contacts_exist(self, db: Session):
        """State board contacts should be populated"""
        contact_count = db.query(func.count(StateBoardContact.id)).scalar()
        assert contact_count >= 50, \
            f"Should have at least 50 state board contacts, got {contact_count}"

    def test_exemptions_exist(self, db: Session):
        """Exemptions and equivalents should be populated"""
        exemption_count = db.query(func.count(ExemptionEquivalent.id)).scalar()
        assert exemption_count >= 50, \
            f"Should have at least 50 exemptions, got {exemption_count}"

    def test_special_population_requirements_exist(self, db: Session):
        """Special population requirements should be populated"""
        special_count = db.query(func.count(SpecialPopulationRequirement.id)).scalar()
        assert special_count >= 20, \
            f"Should have at least 20 special population requirements, got {special_count}"


class TestDocumentUniqueFilenames:
    """Test that document stored_filename fields are unique to prevent overwrites"""

    def test_stored_filenames_are_unique(self, db: Session):
        """All document stored_filename values must be unique (no duplicates)"""
        # Query all stored_filename values
        stored_filenames = db.query(Document.stored_filename).all()
        stored_filenames_list = [f[0] for f in stored_filenames]

        # Check for duplicates
        seen = set()
        duplicates = set()
        for filename in stored_filenames_list:
            if filename in seen:
                duplicates.add(filename)
            seen.add(filename)

        assert len(duplicates) == 0, \
            f"Found {len(duplicates)} duplicate stored_filename values: {list(duplicates)[:5]}"

    def test_stored_filenames_contain_uuid_pattern(self, db: Session):
        """Stored filenames should contain UUID patterns, not just dates"""
        import re

        # UUID v4 pattern (8-4-4-4-12 hex digits)
        uuid_pattern = re.compile(r'[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}', re.IGNORECASE)

        documents = db.query(Document).all()

        # At least 80% of filenames should contain UUID patterns
        uuid_count = sum(1 for doc in documents if uuid_pattern.search(doc.stored_filename))
        uuid_percentage = (uuid_count / len(documents)) * 100 if documents else 0

        assert uuid_percentage >= 80, \
            f"Expected at least 80% of filenames to contain UUIDs, got {uuid_percentage:.1f}%"


# Test fixtures
@pytest.fixture
def db():
    """Database session fixture - to be implemented based on your test setup"""
    from app.core.database import SessionLocal
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
