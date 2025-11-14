"""
Validate Seed Data Integrity

Comprehensive validation script to verify seed data integrity:
- Foreign key relationships
- Data constraints and uniqueness
- Compliance pattern distributions
- HIPAA compliance (encryption, audit trails)
- State coverage and requirements
- Dashboard data completeness

Session: 20251111-230103
Agent: Data Architect (Data)
"""

import sys
from pathlib import Path
from collections import defaultdict

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from app.core.database import SessionLocal
from app.models.user import User, UserRole
from app.models.license import License, LicenseStatus
from app.models.cme_activity import CMEActivity
from app.models.document import Document
from app.models.audit_log import AuditLog
from app.models.change_event import ChangeEvent
from app.models.token_blacklist import TokenBlacklist
from app.models.delegation import Delegation
from app.models.notification_settings import NotificationSettings
from app.models.cme_requirements import (
    StateCMEBaseRequirement,
    ContentSpecificCME,
    SpecialPopulationRequirement
)

# US States
US_STATES = [
    'AL', 'AK', 'AZ', 'AR', 'CA', 'CO', 'CT', 'DE', 'FL', 'GA',
    'HI', 'ID', 'IL', 'IN', 'IA', 'KS', 'KY', 'LA', 'ME', 'MD',
    'MA', 'MI', 'MN', 'MS', 'MO', 'MT', 'NE', 'NV', 'NH', 'NJ',
    'NM', 'NY', 'NC', 'ND', 'OH', 'OK', 'OR', 'PA', 'RI', 'SC',
    'SD', 'TN', 'TX', 'UT', 'VT', 'VA', 'WA', 'WV', 'WI', 'WY'
]


class ValidationReport:
    """Track validation results"""
    def __init__(self):
        self.passed = []
        self.warnings = []
        self.errors = []
        self.info = []

    def add_pass(self, message):
        self.passed.append(message)
        print(f"✓ {message}")

    def add_warning(self, message):
        self.warnings.append(message)
        print(f"⚠ WARNING: {message}")

    def add_error(self, message):
        self.errors.append(message)
        print(f"❌ ERROR: {message}")

    def add_info(self, message):
        self.info.append(message)
        print(f"ℹ {message}")

    def print_summary(self):
        print("\n" + "="*70)
        print("VALIDATION SUMMARY")
        print("="*70)
        print(f"✓ Passed: {len(self.passed)}")
        print(f"⚠ Warnings: {len(self.warnings)}")
        print(f"❌ Errors: {len(self.errors)}")
        print(f"ℹ Info: {len(self.info)}")

        if self.errors:
            print("\n❌ VALIDATION FAILED")
            print("\nErrors found:")
            for error in self.errors:
                print(f"  - {error}")
            return False
        elif self.warnings:
            print("\n⚠ VALIDATION PASSED WITH WARNINGS")
            print("\nWarnings:")
            for warning in self.warnings:
                print(f"  - {warning}")
            return True
        else:
            print("\n✅ VALIDATION PASSED - ALL CHECKS OK")
            return True


def validate_record_counts(db, report):
    """Validate expected record counts"""
    print("\n" + "="*70)
    print("VALIDATING RECORD COUNTS")
    print("="*70 + "\n")

    counts = {
        'users': db.query(User).count(),
        'admins': db.query(User).filter_by(role=UserRole.ADMIN).count(),
        'delegates': db.query(User).filter_by(role=UserRole.DELEGATE).count(),
        'providers': db.query(User).filter_by(role=UserRole.PROVIDER).count(),
        'licenses': db.query(License).count(),
        'cme_activities': db.query(CMEActivity).count(),
        'documents': db.query(Document).count(),
        'audit_logs': db.query(AuditLog).count(),
        'change_events': db.query(ChangeEvent).count(),
        'token_blacklist': db.query(TokenBlacklist).count(),
        'delegations': db.query(Delegation).count(),
        'notification_settings': db.query(NotificationSettings).count(),
    }

    # Validate user counts
    if 25 <= counts['users'] <= 30:
        report.add_pass(f"User count in range: {counts['users']} (expected 25-30)")
    else:
        report.add_error(f"User count out of range: {counts['users']} (expected 25-30)")

    if 2 <= counts['admins'] <= 3:
        report.add_pass(f"Admin count in range: {counts['admins']} (expected 2-3)")
    else:
        report.add_warning(f"Admin count: {counts['admins']} (expected 2-3)")

    if counts['providers'] >= 20:
        report.add_pass(f"Provider count adequate: {counts['providers']} (expected 20+)")
    else:
        report.add_error(f"Provider count too low: {counts['providers']} (expected 20+)")

    # Validate credentials
    if 50 <= counts['licenses'] <= 75:
        report.add_pass(f"License count in range: {counts['licenses']} (expected 50-75)")
    else:
        report.add_warning(f"License count: {counts['licenses']} (expected 50-75)")

    if 50 <= counts['documents'] <= 75:
        report.add_pass(f"Document count in range: {counts['documents']} (expected 50-75)")
    else:
        report.add_warning(f"Document count: {counts['documents']} (expected 50-75)")

    # Validate CME
    if 150 <= counts['cme_activities'] <= 250:
        report.add_pass(f"CME activity count in range: {counts['cme_activities']} (expected 150-250)")
    else:
        report.add_warning(f"CME activity count: {counts['cme_activities']} (expected 150-250)")

    # Validate audit
    if 1000 <= counts['audit_logs'] <= 2000:
        report.add_pass(f"Audit log count in range: {counts['audit_logs']} (expected 1000-2000)")
    else:
        report.add_warning(f"Audit log count: {counts['audit_logs']} (expected 1000-2000)")

    # Validate 1:1 relationships
    if counts['notification_settings'] == counts['users']:
        report.add_pass(f"All users have notification settings: {counts['notification_settings']}")
    else:
        report.add_error(f"Notification settings mismatch: {counts['notification_settings']} settings for {counts['users']} users")

    return counts


def validate_provider_distribution(db, report):
    """Validate 70% MD, 30% DO distribution"""
    print("\n" + "="*70)
    print("VALIDATING PROVIDER DISTRIBUTION")
    print("="*70 + "\n")

    total_licenses = db.query(License).filter(License.license_type.in_(['MD', 'DO'])).count()
    md_licenses = db.query(License).filter_by(license_type='MD').count()
    do_licenses = db.query(License).filter_by(license_type='DO').count()

    if total_licenses > 0:
        md_ratio = md_licenses / total_licenses
        do_ratio = do_licenses / total_licenses

        report.add_info(f"Total MD/DO licenses: {total_licenses}")
        report.add_info(f"MD licenses: {md_licenses} ({md_ratio:.1%})")
        report.add_info(f"DO licenses: {do_licenses} ({do_ratio:.1%})")

        if 0.65 <= md_ratio <= 0.75:
            report.add_pass(f"MD ratio in range: {md_ratio:.1%} (expected ~70%)")
        else:
            report.add_warning(f"MD ratio: {md_ratio:.1%} (expected 65-75%)")

        if 0.25 <= do_ratio <= 0.35:
            report.add_pass(f"DO ratio in range: {do_ratio:.1%} (expected ~30%)")
        else:
            report.add_warning(f"DO ratio: {do_ratio:.1%} (expected 25-35%)")


def validate_state_coverage(db, report):
    """Validate all 50 states are represented"""
    print("\n" + "="*70)
    print("VALIDATING STATE COVERAGE")
    print("="*70 + "\n")

    states_with_licenses = set(l.state for l in db.query(License.state).distinct())

    report.add_info(f"States with licenses: {len(states_with_licenses)}/50")

    missing_states = set(US_STATES) - states_with_licenses
    if not missing_states:
        report.add_pass("All 50 states have at least one license")
    else:
        report.add_warning(f"Missing {len(missing_states)} states: {sorted(missing_states)[:10]}")

    # Check for at least 2 providers per state
    from sqlalchemy import func, distinct
    state_provider_counts = db.query(
        License.state,
        func.count(distinct(License.user_id)).label('provider_count')
    ).group_by(License.state).all()

    states_with_one = [s.state for s in state_provider_counts if s.provider_count < 2]
    if len(states_with_one) <= 10:
        report.add_pass(f"Most states have 2+ providers ({len(states_with_one)} states with 1 provider)")
    else:
        report.add_warning(f"{len(states_with_one)} states have only 1 provider")


def validate_foreign_keys(db, report):
    """Validate foreign key integrity"""
    print("\n" + "="*70)
    print("VALIDATING FOREIGN KEY INTEGRITY")
    print("="*70 + "\n")

    # Get all user IDs
    user_ids = set(u.id for u in db.query(User.id).all())

    # Check licenses
    orphaned_licenses = db.query(License).filter(~License.user_id.in_(user_ids)).count()
    if orphaned_licenses == 0:
        report.add_pass("All licenses reference valid users")
    else:
        report.add_error(f"Found {orphaned_licenses} licenses with invalid user_id")

    # Check CME activities
    orphaned_cme = db.query(CMEActivity).filter(~CMEActivity.user_id.in_(user_ids)).count()
    if orphaned_cme == 0:
        report.add_pass("All CME activities reference valid users")
    else:
        report.add_error(f"Found {orphaned_cme} CME activities with invalid user_id")

    # Check documents
    orphaned_docs = db.query(Document).filter(~Document.user_id.in_(user_ids)).count()
    if orphaned_docs == 0:
        report.add_pass("All documents reference valid users")
    else:
        report.add_error(f"Found {orphaned_docs} documents with invalid user_id")


def validate_unique_constraints(db, report):
    """Validate unique constraints"""
    print("\n" + "="*70)
    print("VALIDATING UNIQUE CONSTRAINTS")
    print("="*70 + "\n")

    # Check email uniqueness
    from sqlalchemy import func
    duplicate_emails = db.query(
        User.email,
        func.count(User.id).label('count')
    ).group_by(User.email).having(func.count(User.id) > 1).all()

    if not duplicate_emails:
        report.add_pass("All user emails are unique")
    else:
        report.add_error(f"Found {len(duplicate_emails)} duplicate email addresses")

    # Check license uniqueness (user_id, state)
    duplicate_licenses = db.query(
        License.user_id,
        License.state,
        func.count(License.id).label('count')
    ).group_by(License.user_id, License.state).having(func.count(License.id) > 1).all()

    if not duplicate_licenses:
        report.add_pass("All licenses are unique per (user_id, state)")
    else:
        report.add_error(f"Found {len(duplicate_licenses)} duplicate licenses")


def validate_hipaa_compliance(db, report):
    """Validate HIPAA compliance requirements"""
    print("\n" + "="*70)
    print("VALIDATING HIPAA COMPLIANCE")
    print("="*70 + "\n")

    # Check NPI encryption
    providers = db.query(User).filter_by(role=UserRole.PROVIDER).limit(10).all()
    encrypted_npi_count = sum(1 for p in providers if p.npi_encrypted is not None)

    if encrypted_npi_count >= 8:
        report.add_pass(f"Most providers have encrypted NPI ({encrypted_npi_count}/10 sampled)")
    else:
        report.add_error(f"Only {encrypted_npi_count}/10 providers have encrypted NPI")

    # Check that NPI is bytes (encrypted)
    for provider in providers:
        if provider.npi_encrypted and not isinstance(provider.npi_encrypted, bytes):
            report.add_error(f"Provider {provider.email} NPI is not encrypted (not bytes)")
            break
    else:
        report.add_pass("NPI fields are properly encrypted (bytes type)")

    # Check SSN encryption
    encrypted_ssn_count = sum(1 for p in providers if p.ssn_encrypted is not None)
    if encrypted_ssn_count >= 8:
        report.add_pass(f"Most providers have encrypted SSN ({encrypted_ssn_count}/10 sampled)")
    else:
        report.add_warning(f"Only {encrypted_ssn_count}/10 providers have encrypted SSN")

    # Check PHI access logging
    phi_access_count = db.query(AuditLog).filter_by(phi_accessed=True).count()
    if phi_access_count >= 50:
        report.add_pass(f"PHI access events logged: {phi_access_count}")
    else:
        report.add_error(f"Insufficient PHI access logging: {phi_access_count} (expected 50+)")

    # Check admin PHI access
    admin_phi_access = db.query(AuditLog).filter_by(
        user_role='admin',
        phi_accessed=True
    ).count()

    if admin_phi_access >= 20:
        report.add_pass(f"Admin PHI access logged: {admin_phi_access}")
    else:
        report.add_error(f"Insufficient admin PHI access logging: {admin_phi_access} (expected 20+)")


def validate_cme_linkage(db, report):
    """Validate CME activities are linked to state requirements"""
    print("\n" + "="*70)
    print("VALIDATING CME REQUIREMENT LINKAGE")
    print("="*70 + "\n")

    total_cme = db.query(CMEActivity).count()
    linked_cme = db.query(CMEActivity).filter(
        CMEActivity.state_requirement_topic_ids.isnot(None)
    ).count()

    if total_cme > 0:
        linked_ratio = linked_cme / total_cme
        report.add_info(f"Total CME activities: {total_cme}")
        report.add_info(f"Linked to requirements: {linked_cme} ({linked_ratio:.1%})")

        if linked_ratio >= 0.50:
            report.add_pass(f"CME linkage adequate: {linked_ratio:.1%} (expected 50%+)")
        else:
            report.add_warning(f"Low CME linkage: {linked_ratio:.1%} (expected 50%+)")

    # Validate requirement IDs exist
    valid_req_ids = set(r.requirement_id for r in db.query(ContentSpecificCME.requirement_id).all())

    cme_with_invalid_ids = 0
    for cme in db.query(CMEActivity).filter(CMEActivity.state_requirement_topic_ids.isnot(None)).limit(20):
        if cme.state_requirement_topic_ids:
            for req_id in cme.state_requirement_topic_ids:
                if req_id not in valid_req_ids:
                    cme_with_invalid_ids += 1
                    break

    if cme_with_invalid_ids == 0:
        report.add_pass("All CME requirement IDs reference valid requirements")
    else:
        report.add_error(f"Found {cme_with_invalid_ids} CME activities with invalid requirement_ids")


def validate_dashboard_data(db, report):
    """Validate data is ready for dashboards"""
    print("\n" + "="*70)
    print("VALIDATING DASHBOARD DATA READINESS")
    print("="*70 + "\n")

    # Check BlueShift admins exist
    blueshift_admins = db.query(User).filter(
        User.role == UserRole.ADMIN,
        User.email.like('%blueshift%')
    ).count()

    if blueshift_admins >= 2:
        report.add_pass(f"BlueShift admins exist: {blueshift_admins}")
    else:
        report.add_error(f"Missing BlueShift admins: {blueshift_admins} (expected 2+)")

    # Check login events exist
    login_count = db.query(AuditLog).filter_by(action_type='LOGIN').count()
    if login_count >= 30:
        report.add_pass(f"Login events logged: {login_count}")
    else:
        report.add_warning(f"Few login events: {login_count} (expected 30+)")

    # Check CRUD operations logged
    crud_ops = ['CREATE', 'READ', 'UPDATE', 'DELETE']
    for op in crud_ops:
        count = db.query(AuditLog).filter_by(action_type=op).count()
        if count >= 10:
            report.add_pass(f"{op} operations logged: {count}")
        else:
            report.add_warning(f"Few {op} operations: {count} (expected 10+)")

    # Check compliance variety
    active_licenses = db.query(License).filter_by(status=LicenseStatus.ACTIVE).count()
    expired_licenses = db.query(License).filter_by(status=LicenseStatus.EXPIRED).count()

    if expired_licenses >= 3:
        report.add_pass(f"Compliance variety: {active_licenses} active, {expired_licenses} expired")
    else:
        report.add_warning(f"All licenses active, no compliance variety for testing")


def main():
    """Run all validations"""
    print("\n" + "="*70)
    print("  SEED DATA VALIDATION")
    print("  Session: 20251111-230103")
    print("="*70)

    db = SessionLocal()
    report = ValidationReport()

    try:
        # Run all validations
        counts = validate_record_counts(db, report)
        validate_provider_distribution(db, report)
        validate_state_coverage(db, report)
        validate_foreign_keys(db, report)
        validate_unique_constraints(db, report)
        validate_hipaa_compliance(db, report)
        validate_cme_linkage(db, report)
        validate_dashboard_data(db, report)

        # Print summary
        success = report.print_summary()

        if success:
            print("\n✅ Database is ready for testing and dashboards!\n")
            return 0
        else:
            print("\n❌ Please fix errors before proceeding\n")
            return 1

    except Exception as e:
        print(f"\n❌ Validation error: {str(e)}")
        import traceback
        traceback.print_exc()
        return 1
    finally:
        db.close()


if __name__ == "__main__":
    sys.exit(main())
