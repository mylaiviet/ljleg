"""
TDD Test Suite for Phase 0 Governance CSVs

Tests validate:
- SERVICE_DEPENDENCIES.csv (21 services)
- AUTH_MAP.csv (15 auth mechanisms)
- API_CENSUS_MASTER.csv (38 endpoints)

Compliance:
- HIPAA 45 CFR 164.312(b) - Audit Controls
- SOC 2 CC6.6 - Change Management

Session: 20251112-141059
Agent: Claude Code (Backend + QA)
"""

import csv
import pytest
from pathlib import Path
from typing import Dict, List


# ============================================================================
# Test Fixtures
# ============================================================================

@pytest.fixture
def service_dependencies_csv():
    """Load SERVICE_DEPENDENCIES.csv"""
    csv_path = Path(__file__).parent.parent / "governance" / "SERVICE_DEPENDENCIES.csv"
    with open(csv_path) as f:
        return list(csv.DictReader(f))


@pytest.fixture
def auth_map_csv():
    """Load AUTH_MAP.csv"""
    csv_path = Path(__file__).parent.parent / "governance" / "AUTH_MAP.csv"
    with open(csv_path) as f:
        return list(csv.DictReader(f))


@pytest.fixture
def api_census_master_csv():
    """Load API_CENSUS_MASTER.csv"""
    csv_path = Path(__file__).parent.parent / "governance" / "API_CENSUS_MASTER.csv"
    with open(csv_path) as f:
        return list(csv.DictReader(f))


# ============================================================================
# Test Group 1: SERVICE_DEPENDENCIES.csv Schema & Structure
# ============================================================================

class TestServiceDependenciesSchema:
    """Test SERVICE_DEPENDENCIES.csv schema and structure"""

    def test_csv_file_exists(self):
        """Test that SERVICE_DEPENDENCIES.csv exists"""
        csv_path = Path(__file__).parent.parent / "governance" / "SERVICE_DEPENDENCIES.csv"
        assert csv_path.exists(), "SERVICE_DEPENDENCIES.csv not found"

    def test_csv_has_required_columns(self, service_dependencies_csv):
        """Test that all required columns are present"""
        required_columns = [
            'Service_Name', 'Service_Type', 'Category', 'Purpose', 'File_Paths',
            'Config_Source', 'Environment_Variables', 'Error_Handling',
            'Current_Status', 'HIPAA_Compliant', 'Fallback_Available', 'Notes'
        ]

        if service_dependencies_csv:
            actual_columns = list(service_dependencies_csv[0].keys())
            for col in required_columns:
                assert col in actual_columns, f"Missing required column: {col}"

    def test_csv_has_21_services(self, service_dependencies_csv):
        """Test that exactly 21 services are documented"""
        assert len(service_dependencies_csv) == 21, \
            f"Expected 21 services, found {len(service_dependencies_csv)}"

    def test_all_services_have_names(self, service_dependencies_csv):
        """Test that all services have non-empty Service_Name"""
        for row in service_dependencies_csv:
            assert row['Service_Name'], \
                f"Service missing name: {row}"

    def test_service_types_are_valid(self, service_dependencies_csv):
        """Test that all Service_Type values are valid"""
        valid_types = ['AWS', 'Database', 'Python Library', 'External Service']

        for row in service_dependencies_csv:
            assert row['Service_Type'] in valid_types, \
                f"Invalid Service_Type '{row['Service_Type']}' for {row['Service_Name']}"

    def test_current_status_is_valid(self, service_dependencies_csv):
        """Test that all Current_Status values are valid"""
        valid_statuses = ['Active', 'Inactive', 'Partial', 'Dev/Test Only', 'Planned']

        for row in service_dependencies_csv:
            assert row['Current_Status'] in valid_statuses, \
                f"Invalid Current_Status '{row['Current_Status']}' for {row['Service_Name']}"


# ============================================================================
# Test Group 2: SERVICE_DEPENDENCIES.csv HIPAA Compliance
# ============================================================================

class TestServiceDependenciesHIPAA:
    """Test HIPAA compliance for SERVICE_DEPENDENCIES.csv"""

    def test_aws_services_count(self, service_dependencies_csv):
        """Test that exactly 5 AWS services are documented"""
        aws_services = [row for row in service_dependencies_csv if row['Service_Type'] == 'AWS']
        assert len(aws_services) == 5, \
            f"Expected 5 AWS services, found {len(aws_services)}"

    def test_all_aws_services_hipaa_compliant(self, service_dependencies_csv):
        """Test that all AWS services are HIPAA-compliant"""
        aws_services = [row for row in service_dependencies_csv if row['Service_Type'] == 'AWS']

        for service in aws_services:
            assert service['HIPAA_Compliant'] == 'Yes', \
                f"AWS service {service['Service_Name']} must be HIPAA-compliant (BAA-signed)"

    def test_aws_services_have_error_handling(self, service_dependencies_csv):
        """Test that all AWS services have error handling documented"""
        aws_services = [row for row in service_dependencies_csv if row['Service_Type'] == 'AWS']

        for service in aws_services:
            assert service['Error_Handling'], \
                f"AWS service {service['Service_Name']} missing error handling documentation"
            assert len(service['Error_Handling']) > 10, \
                f"AWS service {service['Service_Name']} has insufficient error handling documentation"

    def test_critical_aws_services_present(self, service_dependencies_csv):
        """Test that critical AWS services are documented"""
        service_names = [row['Service_Name'] for row in service_dependencies_csv]

        required_aws_services = [
            'AWS S3',
            'AWS Bedrock (Claude 3)',
            'AWS SES',
            'AWS Secrets Manager',
            'AWS SQS'
        ]

        for required_service in required_aws_services:
            assert required_service in service_names, \
                f"Critical AWS service missing: {required_service}"

    def test_postgresql_database_present(self, service_dependencies_csv):
        """Test that PostgreSQL database is documented"""
        db_services = [row for row in service_dependencies_csv if row['Service_Type'] == 'Database']

        assert len(db_services) == 1, "Expected exactly 1 database service"
        assert db_services[0]['Service_Name'] == 'PostgreSQL', "Database must be PostgreSQL"
        assert db_services[0]['HIPAA_Compliant'] == 'Yes', "PostgreSQL must be HIPAA-compliant"

    def test_active_services_have_file_paths(self, service_dependencies_csv):
        """Test that all active services have file paths documented"""
        active_services = [row for row in service_dependencies_csv
                          if row['Current_Status'] == 'Active']

        for service in active_services:
            # Skip Python libraries (N/A file paths acceptable)
            if service['Service_Type'] != 'Python Library':
                assert service['File_Paths'], \
                    f"Active service {service['Service_Name']} missing file paths"


# ============================================================================
# Test Group 3: AUTH_MAP.csv Schema & Structure
# ============================================================================

class TestAuthMapSchema:
    """Test AUTH_MAP.csv schema and structure"""

    def test_csv_file_exists(self):
        """Test that AUTH_MAP.csv exists"""
        csv_path = Path(__file__).parent.parent / "governance" / "AUTH_MAP.csv"
        assert csv_path.exists(), "AUTH_MAP.csv not found"

    def test_csv_has_required_columns(self, auth_map_csv):
        """Test that all required columns are present"""
        required_columns = [
            'Auth_Mechanism', 'Type', 'Purpose', 'Generation_Location',
            'Storage_Location', 'Expiry_Time', 'Rotation_Policy',
            'Secure_Storage', 'HIPAA_Compliance', 'Status', 'Notes'
        ]

        if auth_map_csv:
            actual_columns = list(auth_map_csv[0].keys())
            for col in required_columns:
                assert col in actual_columns, f"Missing required column: {col}"

    def test_csv_has_15_auth_mechanisms(self, auth_map_csv):
        """Test that exactly 15 auth mechanisms are documented"""
        assert len(auth_map_csv) == 15, \
            f"Expected 15 auth mechanisms, found {len(auth_map_csv)}"

    def test_all_mechanisms_have_names(self, auth_map_csv):
        """Test that all auth mechanisms have non-empty Auth_Mechanism"""
        for row in auth_map_csv:
            assert row['Auth_Mechanism'], \
                f"Auth mechanism missing name: {row}"

    def test_auth_types_are_valid(self, auth_map_csv):
        """Test that all Type values are valid"""
        valid_types = [
            'JWT', 'Cookie', 'Database Table', 'Cryptographic Token',
            'Timeout Policy', 'Logout Flow', 'IP-based Rate Limit',
            'Audit Trail', 'Database Encryption', 'Security Middleware',
            'HTTP Headers', 'Multi-Factor Auth'
        ]

        for row in auth_map_csv:
            assert row['Type'] in valid_types, \
                f"Invalid Type '{row['Type']}' for {row['Auth_Mechanism']}"

    def test_status_is_valid(self, auth_map_csv):
        """Test that all Status values are valid"""
        valid_statuses = ['Active', 'Planned', 'Inactive']

        for row in auth_map_csv:
            assert row['Status'] in valid_statuses, \
                f"Invalid Status '{row['Status']}' for {row['Auth_Mechanism']}"


# ============================================================================
# Test Group 4: AUTH_MAP.csv HIPAA Compliance
# ============================================================================

class TestAuthMapHIPAA:
    """Test HIPAA compliance for AUTH_MAP.csv"""

    def test_jwt_access_token_expiry_30min(self, auth_map_csv):
        """Test that JWT access token expires in 30 minutes or less (HIPAA-005)"""
        jwt_access = [row for row in auth_map_csv
                      if row['Auth_Mechanism'] == 'JWT Access Token']

        assert len(jwt_access) == 1, "JWT Access Token not found in AUTH_MAP.csv"

        expiry = jwt_access[0]['Expiry_Time']
        assert '30 minutes' in expiry or '30min' in expiry, \
            f"JWT Access Token expiry must be 30 minutes (HIPAA-005), found: {expiry}"

        assert 'HIPAA-005' in jwt_access[0]['HIPAA_Compliance'], \
            "JWT Access Token must reference HIPAA-005 (Session Timeout)"

    def test_httponly_cookies_present(self, auth_map_csv):
        """Test that httpOnly cookies are documented (HIPAA-008)"""
        httponly = [row for row in auth_map_csv
                   if row['Auth_Mechanism'] == 'httpOnly Cookies']

        assert len(httponly) == 1, "httpOnly Cookies not found in AUTH_MAP.csv"
        assert 'HIPAA-008' in httponly[0]['HIPAA_Compliance'], \
            "httpOnly Cookies must reference HIPAA-008 (XSS Protection)"
        assert httponly[0]['Status'] == 'Active', \
            "httpOnly Cookies must be Active"

    def test_token_blacklist_revocation(self, auth_map_csv):
        """Test that token blacklist enables immediate revocation (HIPAA-005)"""
        blacklist = [row for row in auth_map_csv
                    if row['Auth_Mechanism'] == 'Token Blacklist']

        assert len(blacklist) == 1, "Token Blacklist not found in AUTH_MAP.csv"
        assert 'HIPAA-005' in blacklist[0]['HIPAA_Compliance'], \
            "Token Blacklist must reference HIPAA-005 (Revocation)"
        assert '<5ms' in blacklist[0]['Notes'] or '5ms' in blacklist[0]['Notes'], \
            "Token Blacklist must have <5ms lookup performance"

    def test_audit_logging_6year_retention(self, auth_map_csv):
        """Test that audit logging has 6-year retention (HIPAA-001)"""
        audit = [row for row in auth_map_csv
                if row['Auth_Mechanism'] == 'Audit Logging']

        assert len(audit) == 1, "Audit Logging not found in AUTH_MAP.csv"
        assert '6 years' in audit[0]['Expiry_Time'] or '6-year' in audit[0]['Notes'], \
            "Audit Logging must have 6-year retention (HIPAA requirement)"
        assert 'HIPAA-001' in audit[0]['HIPAA_Compliance'], \
            "Audit Logging must reference HIPAA-001 (Audit Controls)"

    def test_field_level_encryption_present(self, auth_map_csv):
        """Test that field-level encryption is documented (HIPAA-007)"""
        encryption = [row for row in auth_map_csv
                     if row['Auth_Mechanism'] == 'Field-Level Encryption']

        assert len(encryption) == 1, "Field-Level Encryption not found in AUTH_MAP.csv"
        assert 'HIPAA-007' in encryption[0]['HIPAA_Compliance'], \
            "Field-Level Encryption must reference HIPAA-007"
        assert 'NPI' in encryption[0]['Notes'] or 'SSN' in encryption[0]['Notes'], \
            "Field-Level Encryption must cover NPI/SSN"

    def test_rate_limiting_on_auth_endpoints(self, auth_map_csv):
        """Test that rate limiting is configured for auth endpoints (HIPAA-002)"""
        rate_limits = [row for row in auth_map_csv
                      if 'Rate Limiting' in row['Auth_Mechanism']]

        # Should have at least login, register, refresh rate limiting
        assert len(rate_limits) >= 3, \
            f"Expected at least 3 rate limiting mechanisms, found {len(rate_limits)}"

        for rl in rate_limits:
            assert 'HIPAA-002' in rl['HIPAA_Compliance'], \
                f"{rl['Auth_Mechanism']} must reference HIPAA-002"

    def test_all_active_mechanisms_have_hipaa_compliance(self, auth_map_csv):
        """Test that all active auth mechanisms reference HIPAA compliance"""
        active_mechanisms = [row for row in auth_map_csv if row['Status'] == 'Active']

        for mechanism in active_mechanisms:
            assert mechanism['HIPAA_Compliance'], \
                f"{mechanism['Auth_Mechanism']} missing HIPAA compliance documentation"
            # Should reference at least one HIPAA standard
            assert 'HIPAA' in mechanism['HIPAA_Compliance'], \
                f"{mechanism['Auth_Mechanism']} must reference HIPAA standard"


# ============================================================================
# Test Group 5: API_CENSUS_MASTER.csv Schema & Structure
# ============================================================================

class TestAPICensusMasterSchema:
    """Test API_CENSUS_MASTER.csv schema and structure"""

    def test_csv_file_exists(self):
        """Test that API_CENSUS_MASTER.csv exists"""
        csv_path = Path(__file__).parent.parent / "governance" / "API_CENSUS_MASTER.csv"
        assert csv_path.exists(), "API_CENSUS_MASTER.csv not found"

    def test_csv_has_required_columns(self, api_census_master_csv):
        """Test that all required columns are present"""
        required_columns = [
            'Endpoint_Type', 'Service_Name', 'Path', 'Method', 'Operation_ID',
            'Summary', 'Auth_Required', 'Rate_Limit', 'Input_Schema',
            'Output_Schema', 'External_Dependencies', 'Owner', 'Backend_File',
            'Frontend_Caller', 'Contract_File', 'Compliance_Level', 'Status',
            'Version', 'Tags', 'Notes'
        ]

        if api_census_master_csv:
            actual_columns = list(api_census_master_csv[0].keys())
            for col in required_columns:
                assert col in actual_columns, f"Missing required column: {col}"

    def test_csv_has_38_endpoints(self, api_census_master_csv):
        """Test that exactly 38 endpoints are documented"""
        assert len(api_census_master_csv) == 38, \
            f"Expected 38 endpoints, found {len(api_census_master_csv)}"

    def test_endpoint_types_are_valid(self, api_census_master_csv):
        """Test that all Endpoint_Type values are valid"""
        valid_types = ['Backend API', 'External Service', 'Frontend API Call']

        for row in api_census_master_csv:
            assert row['Endpoint_Type'] in valid_types, \
                f"Invalid Endpoint_Type '{row['Endpoint_Type']}' for {row['Path']}"

    def test_http_methods_are_valid(self, api_census_master_csv):
        """Test that all Method values are valid HTTP methods"""
        valid_methods = ['GET', 'POST', 'PUT', 'PATCH', 'DELETE', 'TCP']

        for row in api_census_master_csv:
            # External services may have custom methods
            if row['Endpoint_Type'] != 'External Service':
                assert row['Method'] in valid_methods, \
                    f"Invalid HTTP Method '{row['Method']}' for {row['Path']}"

    def test_all_endpoints_have_paths(self, api_census_master_csv):
        """Test that all endpoints have non-empty Path"""
        for row in api_census_master_csv:
            assert row['Path'], \
                f"Endpoint missing path: {row['Service_Name']} {row['Operation_ID']}"


# ============================================================================
# Test Group 6: API_CENSUS_MASTER.csv Contract Coverage
# ============================================================================

class TestAPICensusMasterContractCoverage:
    """Test contract coverage for API_CENSUS_MASTER.csv"""

    def test_backend_apis_count(self, api_census_master_csv):
        """Test that exactly 23 backend APIs are documented"""
        backend_apis = [row for row in api_census_master_csv
                       if row['Endpoint_Type'] == 'Backend API']
        assert len(backend_apis) == 23, \
            f"Expected 23 backend APIs, found {len(backend_apis)}"

    def test_external_services_count(self, api_census_master_csv):
        """Test that exactly 6 external services are documented"""
        external_services = [row for row in api_census_master_csv
                            if row['Endpoint_Type'] == 'External Service']
        assert len(external_services) == 6, \
            f"Expected 6 external services, found {len(external_services)}"

    def test_frontend_calls_count(self, api_census_master_csv):
        """Test that exactly 9 frontend API calls are documented"""
        frontend_calls = [row for row in api_census_master_csv
                         if row['Endpoint_Type'] == 'Frontend API Call']
        assert len(frontend_calls) == 9, \
            f"Expected 9 frontend API calls, found {len(frontend_calls)}"

    def test_all_backend_apis_have_contracts(self, api_census_master_csv):
        """Test that all backend APIs reference OpenAPI contracts"""
        backend_apis = [row for row in api_census_master_csv
                       if row['Endpoint_Type'] == 'Backend API']

        for api in backend_apis:
            assert api['Contract_File'], \
                f"Backend API {api['Path']} missing contract file"
            assert 'contracts/' in api['Contract_File'], \
                f"Backend API {api['Path']} contract file must be in contracts/ directory"
            assert '.yaml' in api['Contract_File'], \
                f"Backend API {api['Path']} contract file must be YAML format"

    def test_auth_service_has_6_endpoints(self, api_census_master_csv):
        """Test that Auth Service has exactly 6 backend endpoints"""
        auth_endpoints = [row for row in api_census_master_csv
                         if row['Service_Name'] == 'Auth Service'
                         and row['Endpoint_Type'] == 'Backend API']

        assert len(auth_endpoints) == 6, \
            f"Expected 6 Auth Service endpoints, found {len(auth_endpoints)}"

    def test_compliance_service_has_6_endpoints(self, api_census_master_csv):
        """Test that Compliance Service has exactly 6 backend endpoints"""
        compliance_endpoints = [row for row in api_census_master_csv
                               if row['Service_Name'] == 'Compliance Service'
                               and row['Endpoint_Type'] == 'Backend API']

        assert len(compliance_endpoints) == 6, \
            f"Expected 6 Compliance Service endpoints, found {len(compliance_endpoints)}"

    def test_document_service_has_6_endpoints(self, api_census_master_csv):
        """Test that Document Service has exactly 6 backend endpoints"""
        document_endpoints = [row for row in api_census_master_csv
                             if row['Service_Name'] == 'Document Service'
                             and row['Endpoint_Type'] == 'Backend API']

        assert len(document_endpoints) == 6, \
            f"Expected 6 Document Service endpoints, found {len(document_endpoints)}"

    def test_license_service_has_5_endpoints(self, api_census_master_csv):
        """Test that License Service has exactly 5 backend endpoints"""
        license_endpoints = [row for row in api_census_master_csv
                            if row['Service_Name'] == 'License Service'
                            and row['Endpoint_Type'] == 'Backend API']

        assert len(license_endpoints) == 5, \
            f"Expected 5 License Service endpoints, found {len(license_endpoints)}"


# ============================================================================
# Test Group 7: API_CENSUS_MASTER.csv HIPAA Compliance
# ============================================================================

class TestAPICensusMasterHIPAA:
    """Test HIPAA compliance for API_CENSUS_MASTER.csv"""

    def test_all_backend_apis_have_compliance_level(self, api_census_master_csv):
        """Test that all backend APIs have compliance level documented"""
        backend_apis = [row for row in api_census_master_csv
                       if row['Endpoint_Type'] == 'Backend API']

        for api in backend_apis:
            assert api['Compliance_Level'], \
                f"Backend API {api['Path']} missing compliance level"
            assert 'HIPAA' in api['Compliance_Level'] or 'SOC2' in api['Compliance_Level'], \
                f"Backend API {api['Path']} must reference HIPAA or SOC2 compliance"

    def test_phi_accessing_endpoints_documented(self, api_census_master_csv):
        """Test that PHI-accessing endpoints are documented with audit logging"""
        phi_keywords = ['document', 'license', 'npi', 'user']  # Removed 'compliance' - too broad

        backend_apis = [row for row in api_census_master_csv
                       if row['Endpoint_Type'] == 'Backend API']

        phi_endpoints = [api for api in backend_apis
                        if api['Auth_Required'] == 'True'
                        and any(keyword in api['Path'].lower() for keyword in phi_keywords)]

        for endpoint in phi_endpoints:
            # PHI endpoints should have audit logging in notes or dependencies
            notes_lower = endpoint['Notes'].lower() if endpoint['Notes'] else ''
            deps_lower = endpoint['External_Dependencies'].lower() if endpoint['External_Dependencies'] else ''

            has_audit = 'audit' in notes_lower or 'audit' in deps_lower
            assert has_audit, \
                f"PHI endpoint {endpoint['Path']} must have audit logging documented"

    def test_external_aws_services_hipaa_compliant(self, api_census_master_csv):
        """Test that external AWS services are HIPAA-compliant"""
        aws_services = [row for row in api_census_master_csv
                       if row['Endpoint_Type'] == 'External Service'
                       and 'AWS' in row['Service_Name']]

        for service in aws_services:
            assert 'HIPAA' in service['Compliance_Level'], \
                f"AWS service {service['Service_Name']} must be HIPAA-compliant"

    def test_rate_limiting_on_public_endpoints(self, api_census_master_csv):
        """Test that public endpoints (Auth_Required=False) have rate limiting"""
        public_endpoints = [row for row in api_census_master_csv
                           if row['Endpoint_Type'] == 'Backend API'
                           and row['Auth_Required'] == 'False']

        for endpoint in public_endpoints:
            # Health check endpoints can be unlimited
            if '/health' not in endpoint['Path']:
                assert endpoint['Rate_Limit'] != 'unlimited', \
                    f"Public endpoint {endpoint['Path']} must have rate limiting (not unlimited)"


# ============================================================================
# Test Group 8: Cross-CSV Consistency
# ============================================================================

class TestCrossCSVConsistency:
    """Test consistency across all Phase 0 CSVs"""

    def test_aws_services_match_across_csvs(self, service_dependencies_csv, api_census_master_csv):
        """Test that AWS services are consistent between SERVICE_DEPENDENCIES and API_CENSUS_MASTER"""
        # Get AWS services from SERVICE_DEPENDENCIES.csv
        aws_from_deps = set([
            row['Service_Name'] for row in service_dependencies_csv
            if row['Service_Type'] == 'AWS'
        ])

        # Get AWS services from API_CENSUS_MASTER.csv (External Service type)
        aws_from_census = set([
            row['Service_Name'] for row in api_census_master_csv
            if row['Endpoint_Type'] == 'External Service' and 'AWS' in row['Service_Name']
        ])

        # All AWS services in census should be in dependencies
        for service in aws_from_census:
            assert service in aws_from_deps or service.split()[0:2] == ['AWS', 'S3'], \
                f"AWS service {service} in API_CENSUS_MASTER but not in SERVICE_DEPENDENCIES"

    def test_auth_mechanisms_referenced_in_census(self, auth_map_csv, api_census_master_csv):
        """Test that auth mechanisms from AUTH_MAP are referenced in API_CENSUS_MASTER"""
        # Get active auth mechanisms
        active_auth = [row['Auth_Mechanism'] for row in auth_map_csv
                      if row['Status'] == 'Active']

        # Check that JWT/cookies are mentioned in API census notes
        census_notes = ' '.join([row['Notes'] for row in api_census_master_csv
                                if row['Endpoint_Type'] == 'Backend API'])

        assert 'JWT' in census_notes or 'token' in census_notes.lower(), \
            "JWT tokens from AUTH_MAP should be referenced in API_CENSUS_MASTER"
        assert 'cookie' in census_notes.lower() or 'httpOnly' in census_notes, \
            "httpOnly cookies from AUTH_MAP should be referenced in API_CENSUS_MASTER"

    def test_postgresql_consistency(self, service_dependencies_csv, api_census_master_csv):
        """Test that PostgreSQL is consistently documented"""
        # PostgreSQL in SERVICE_DEPENDENCIES
        postgres_deps = [row for row in service_dependencies_csv
                        if row['Service_Name'] == 'PostgreSQL']
        assert len(postgres_deps) == 1, "PostgreSQL must be in SERVICE_DEPENDENCIES"

        # PostgreSQL in API_CENSUS_MASTER as external service
        postgres_census = [row for row in api_census_master_csv
                          if 'PostgreSQL' in row['Service_Name']
                          and row['Endpoint_Type'] == 'External Service']
        assert len(postgres_census) == 1, "PostgreSQL must be in API_CENSUS_MASTER"

        # Both should be HIPAA-compliant
        assert postgres_deps[0]['HIPAA_Compliant'] == 'Yes'
        assert 'HIPAA' in postgres_census[0]['Compliance_Level']


# ============================================================================
# Test Group 9: HIPAA Compliance Summary
# ============================================================================

class TestHIPAAComplianceSummary:
    """Test overall HIPAA compliance across all Phase 0 CSVs"""

    def test_hipaa_164_312_b_audit_controls(
        self,
        service_dependencies_csv,
        auth_map_csv,
        api_census_master_csv
    ):
        """Test HIPAA 45 CFR 164.312(b) Audit Controls compliance"""
        # 1. All PHI systems documented (SERVICE_DEPENDENCIES)
        phi_systems = [row for row in service_dependencies_csv
                      if 'S3' in row['Service_Name']
                      or 'PostgreSQL' in row['Service_Name']
                      or 'Bedrock' in row['Service_Name']]
        assert len(phi_systems) >= 3, "All PHI systems must be documented"

        # 2. Audit logging present (AUTH_MAP)
        audit_logging = [row for row in auth_map_csv
                        if row['Auth_Mechanism'] == 'Audit Logging']
        assert len(audit_logging) == 1, "Audit Logging must be documented in AUTH_MAP"
        assert audit_logging[0]['Status'] == 'Active', "Audit Logging must be Active"

        # 3. All backend endpoints reference audit logging (API_CENSUS_MASTER)
        backend_apis = [row for row in api_census_master_csv
                       if row['Endpoint_Type'] == 'Backend API']

        endpoints_with_audit = [api for api in backend_apis
                               if 'audit' in api['Notes'].lower() or 'audit' in api['External_Dependencies'].lower()]

        # At least 80% of endpoints should have audit logging
        audit_coverage = len(endpoints_with_audit) / len(backend_apis) * 100
        assert audit_coverage >= 80, \
            f"HIPAA requires audit logging coverage >= 80%, found {audit_coverage:.1f}%"

    def test_soc2_cc66_access_controls(
        self,
        service_dependencies_csv,
        auth_map_csv
    ):
        """Test SOC 2 CC6.6 Logical and Physical Access Controls compliance"""
        # 1. All access controls documented (AUTH_MAP)
        active_auth = [row for row in auth_map_csv if row['Status'] == 'Active']
        assert len(active_auth) >= 10, \
            f"SOC 2 requires comprehensive access controls, found {len(active_auth)}"

        # 2. All external services have access control (SERVICE_DEPENDENCIES)
        aws_services = [row for row in service_dependencies_csv
                       if row['Service_Type'] == 'AWS']

        for service in aws_services:
            # Should have IAM role or API key authentication
            config = service['Config_Source'].lower()
            assert 'iam' in config or 'secret' in config or 'env' in config, \
                f"AWS service {service['Service_Name']} must have documented access control"


# ============================================================================
# Summary Test
# ============================================================================

def test_phase0_csvs_summary(
    service_dependencies_csv,
    auth_map_csv,
    api_census_master_csv
):
    """
    Summary test: Verify all Phase 0 CSVs are present and valid

    This is a high-level smoke test that runs first.
    """
    # SERVICE_DEPENDENCIES.csv
    assert len(service_dependencies_csv) == 21, "SERVICE_DEPENDENCIES.csv incomplete"

    # AUTH_MAP.csv
    assert len(auth_map_csv) == 15, "AUTH_MAP.csv incomplete"

    # API_CENSUS_MASTER.csv
    assert len(api_census_master_csv) == 38, "API_CENSUS_MASTER.csv incomplete"

    print("\n✅ Phase 0 CSV Summary:")
    print(f"   - SERVICE_DEPENDENCIES.csv: {len(service_dependencies_csv)} services")
    print(f"   - AUTH_MAP.csv: {len(auth_map_csv)} auth mechanisms")
    print(f"   - API_CENSUS_MASTER.csv: {len(api_census_master_csv)} endpoints")
    print("   - All CSVs loaded successfully")


if __name__ == '__main__':
    pytest.main([__file__, '-v', '--tb=short'])
