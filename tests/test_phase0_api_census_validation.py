"""
TDD: Phase 0 API Census Validation Tests
RED phase - tests that should fail initially, then pass after census is validated
Tests the structure and completeness of API census CSV files
"""

import csv
import pytest
from pathlib import Path

GOVERNANCE_DIR = Path(__file__).parent.parent / "governance"


class TestBackendCensusCSV:
    """Tests for backend API census CSV format and completeness"""

    @pytest.fixture
    def backend_census_path(self):
        return GOVERNANCE_DIR / "API_CENSUS_BACKEND.csv"

    def test_backend_census_exists(self, backend_census_path):
        """RED: Backend census file should exist"""
        assert backend_census_path.exists(), f"Backend census not found at {backend_census_path}"

    def test_backend_census_has_required_columns(self, backend_census_path):
        """RED: Backend census must have all required columns"""
        required_columns = [
            "HTTP_Method",
            "Endpoint_Path",
            "Router_File",
            "Handler_Function",
            "Auth_Required",
            "Auth_Dependency",
            "Request_Model",
            "Response_Model",
            "External_Dependencies",
            "Module_Owner",
            "Line_Number"
        ]

        with open(backend_census_path, 'r') as f:
            reader = csv.DictReader(f)
            assert reader.fieldnames is not None
            for col in required_columns:
                assert col in reader.fieldnames, f"Missing required column: {col}"

    def test_backend_census_has_minimum_endpoints(self, backend_census_path):
        """RED: Backend census must have at least 70 endpoints"""
        with open(backend_census_path, 'r') as f:
            reader = csv.DictReader(f)
            rows = list(reader)
            assert len(rows) >= 70, f"Expected at least 70 endpoints, got {len(rows)}"

    def test_backend_census_no_empty_rows(self, backend_census_path):
        """RED: No completely empty rows in census"""
        with open(backend_census_path, 'r') as f:
            reader = csv.DictReader(f)
            for i, row in enumerate(reader, start=2):
                non_empty_fields = [v for v in row.values() if v and v.strip()]
                assert len(non_empty_fields) > 0, f"Row {i} is completely empty"

    def test_backend_census_endpoint_paths_start_with_slash(self, backend_census_path):
        """RED: All endpoint paths must start with /"""
        with open(backend_census_path, 'r') as f:
            reader = csv.DictReader(f)
            for i, row in enumerate(reader, start=2):
                endpoint = row.get("Endpoint_Path", "").strip()
                assert endpoint.startswith("/"), f"Row {i}: Endpoint '{endpoint}' doesn't start with /"

    def test_backend_census_http_methods_valid(self, backend_census_path):
        """RED: All HTTP methods must be valid"""
        valid_methods = {"GET", "POST", "PUT", "DELETE", "PATCH", "HEAD", "OPTIONS"}
        with open(backend_census_path, 'r') as f:
            reader = csv.DictReader(f)
            for i, row in enumerate(reader, start=2):
                method = row.get("HTTP_Method", "").strip().upper()
                assert method in valid_methods, f"Row {i}: Invalid HTTP method '{method}'"

    def test_backend_census_auth_required_valid(self, backend_census_path):
        """RED: Auth_Required must be 'yes' or 'no'"""
        with open(backend_census_path, 'r') as f:
            reader = csv.DictReader(f)
            for i, row in enumerate(reader, start=2):
                auth = row.get("Auth_Required", "").strip().lower()
                assert auth in ["yes", "no"], f"Row {i}: Auth_Required must be 'yes' or 'no', got '{auth}'"

    def test_backend_census_authenticated_endpoints_have_dependency(self, backend_census_path):
        """RED: If Auth_Required='yes', Auth_Dependency should be specified"""
        with open(backend_census_path, 'r') as f:
            reader = csv.DictReader(f)
            for i, row in enumerate(reader, start=2):
                auth_required = row.get("Auth_Required", "").strip().lower()
                auth_dep = row.get("Auth_Dependency", "").strip()
                if auth_required == "yes":
                    assert auth_dep and auth_dep != "None", \
                        f"Row {i}: Auth_Required='yes' but no Auth_Dependency specified"

    def test_backend_census_router_files_exist(self, backend_census_path):
        """RED: All referenced router files should exist"""
        backend_routers_dir = Path(__file__).parent.parent / "backend" / "app" / "routers"
        with open(backend_census_path, 'r') as f:
            reader = csv.DictReader(f)
            for i, row in enumerate(reader, start=2):
                router_file = row.get("Router_File", "").strip()
                router_path = backend_routers_dir / router_file
                assert router_path.exists(), f"Row {i}: Router file '{router_file}' not found"

    def test_backend_census_unique_endpoints(self, backend_census_path):
        """RED: Each endpoint+method combination should be unique"""
        with open(backend_census_path, 'r') as f:
            reader = csv.DictReader(f)
            seen = set()
            for i, row in enumerate(reader, start=2):
                method = row.get("HTTP_Method", "").strip()
                path = row.get("Endpoint_Path", "").strip()
                key = (method, path)
                assert key not in seen, f"Row {i}: Duplicate endpoint {method} {path}"
                seen.add(key)


class TestFrontendCensusCSV:
    """Tests for frontend API census CSV format and completeness"""

    @pytest.fixture
    def frontend_census_path(self):
        return GOVERNANCE_DIR / "API_CENSUS_FRONTEND.csv"

    def test_frontend_census_exists(self, frontend_census_path):
        """RED: Frontend census file should exist"""
        assert frontend_census_path.exists(), f"Frontend census not found at {frontend_census_path}"

    def test_frontend_census_has_required_columns(self, frontend_census_path):
        """RED: Frontend census must have all required columns"""
        required_columns = [
            "Component_File",
            "Line_Number",
            "HTTP_Method",
            "API_Endpoint",
            "Component_Function",
            "Purpose",
            "Has_Error_Handling",
            "Response_Type"
        ]

        with open(frontend_census_path, 'r') as f:
            reader = csv.DictReader(f)
            assert reader.fieldnames is not None
            for col in required_columns:
                assert col in reader.fieldnames, f"Missing required column: {col}"

    def test_frontend_census_has_minimum_endpoints(self, frontend_census_path):
        """RED: Frontend census must have at least 30 endpoints"""
        with open(frontend_census_path, 'r') as f:
            reader = csv.DictReader(f)
            rows = list(reader)
            assert len(rows) >= 30, f"Expected at least 30 endpoints, got {len(rows)}"

    def test_frontend_census_http_methods_valid(self, frontend_census_path):
        """RED: All HTTP methods must be valid"""
        valid_methods = {"GET", "POST", "PUT", "DELETE", "PATCH"}
        with open(frontend_census_path, 'r') as f:
            reader = csv.DictReader(f)
            for i, row in enumerate(reader, start=2):
                method = row.get("HTTP_Method", "").strip().upper()
                assert method in valid_methods, f"Row {i}: Invalid HTTP method '{method}'"

    def test_frontend_census_endpoints_start_with_api(self, frontend_census_path):
        """RED: All API endpoints should start with /api"""
        with open(frontend_census_path, 'r') as f:
            reader = csv.DictReader(f)
            for i, row in enumerate(reader, start=2):
                endpoint = row.get("API_Endpoint", "").strip()
                assert endpoint.startswith("/api"), f"Row {i}: Endpoint '{endpoint}' doesn't start with /api"

    def test_frontend_census_error_handling_valid(self, frontend_census_path):
        """RED: Has_Error_Handling must be 'yes' or 'no'"""
        with open(frontend_census_path, 'r') as f:
            reader = csv.DictReader(f)
            for i, row in enumerate(reader, start=2):
                error_handling = row.get("Has_Error_Handling", "").strip().lower()
                assert error_handling in ["yes", "no"], \
                    f"Row {i}: Has_Error_Handling must be 'yes' or 'no', got '{error_handling}'"


class TestCensusCompleteness:
    """Tests ensuring backend and frontend census endpoints match"""

    @pytest.fixture
    def backend_endpoints(self):
        backend_path = GOVERNANCE_DIR / "API_CENSUS_BACKEND.csv"
        with open(backend_path, 'r') as f:
            reader = csv.DictReader(f)
            return {row["Endpoint_Path"].strip() for row in reader if row["Endpoint_Path"]}

    @pytest.fixture
    def frontend_endpoints(self):
        frontend_path = GOVERNANCE_DIR / "API_CENSUS_FRONTEND.csv"
        with open(frontend_path, 'r') as f:
            reader = csv.DictReader(f)
            return {row["API_Endpoint"].strip() for row in reader if row["API_Endpoint"]}

    def test_frontend_endpoints_exist_in_backend(self, backend_endpoints, frontend_endpoints):
        """RED: All frontend API calls should reference backend endpoints"""
        # Allow some frontend endpoints that might be parameterized differently
        frontend_base = {e.split('{')[0].rstrip('/') for e in frontend_endpoints}
        backend_base = {e.split('{')[0].rstrip('/') for e in backend_endpoints}

        missing = frontend_base - backend_base
        assert len(missing) == 0, f"Frontend calls undefined backend endpoints: {missing}"

    def test_no_orphaned_backend_endpoints(self, backend_endpoints, frontend_endpoints):
        """RED: Backend endpoints should be called from frontend or be internal"""
        # Some endpoints like /api/auth/register might not be called from UI during census
        # This test ensures we're aware of backend-only endpoints
        backend_base = {e.split('{')[0].rstrip('/') for e in backend_endpoints}
        frontend_base = {e.split('{')[0].rstrip('/') for e in frontend_endpoints}

        # This is informational - we log but don't fail
        orphaned = backend_base - frontend_base
        if orphaned:
            print(f"\nBackend endpoints not called in frontend census (may be internal): {orphaned}")
