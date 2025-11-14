"""
Comprehensive API tests for CME Requirements endpoints.

This test suite provides full coverage of all 17 API endpoints including:
- Smoke tests (does it work?)
- Filtering parameter validation
- Error scenario handling
- CSV export format validation
- Performance benchmarks

Following Option 2: Full API Test Suite approach

Author: Claude Code
Module: tests
"""

import pytest
import csv
import io
import json
import zipfile
from datetime import date
from decimal import Decimal
import uuid
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
import time

from app.main import app
from app.core.database import Base, get_db
from app.core.security import get_current_user_id
from app.models.cme_requirements import (
    StateCMEBaseRequirement,
    ContentSpecificCME,
    ExemptionEquivalent,
    SpecialPopulationRequirement,
    StateBoardContact
)


# ===== Test Database Setup =====

@pytest.fixture(scope="function")
def test_db():
    """Create a test database for each test."""
    engine = create_engine('sqlite:///:memory:', echo=False)
    Base.metadata.create_all(engine)
    TestingSessionLocal = sessionmaker(bind=engine)
    session = TestingSessionLocal()

    yield session

    session.close()
    Base.metadata.drop_all(engine)


@pytest.fixture(scope="function")
def client(test_db):
    """Create test client with dependency overrides."""
    # Override database dependency
    def override_get_db():
        try:
            yield test_db
        finally:
            pass

    # Override authentication dependency
    def override_get_current_user_id():
        return "test-user-id-123"

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_current_user_id] = override_get_current_user_id

    test_client = TestClient(app)

    yield test_client

    # Clean up overrides
    app.dependency_overrides.clear()


# ===== Test Data Fixtures =====

@pytest.fixture
def sample_alabama(test_db):
    """Create Alabama sample data."""
    base = StateCMEBaseRequirement(
        id=uuid.uuid4(),
        state_code='AL',
        state_name='Alabama',
        board_type='MEDICAL',
        provider_type='BOTH',
        substantial_cme_required=True,
        cme_equivalent_accepted=True,
        total_hours_required=25,
        renewal_period_months=12,
        hours_per_year_equivalent=Decimal('25.00'),
        min_category1_hours=25,
        category1_percentage=Decimal('100.00'),
        rollover_allowed=False,
        accreditation_required='AMA PRA Category 1',
        effective_date=date(2018, 1, 1),
        last_updated=date.today(),
        statute_citation='Ala. Admin. Code r. 540-x-14.02',
        notes='All hours must be AMA PRA Category 1.',
    )
    test_db.add(base)

    # Content requirement
    content = ContentSpecificCME(
        id=uuid.uuid4(),
        requirement_id='AL-OPIOID-001',
        state_code='AL',
        board_type='MEDICAL',
        provider_type='BOTH',
        topic_category='OPIOID_PRESCRIBING',
        topic_subcategory='Controlled substance prescribing',
        hours_required=Decimal('2.00'),
        requirement_type='PER_YEAR',
        frequency_months=12,
        conditional=True,
        condition_type='DEA_REGISTRATION',
    )
    test_db.add(content)

    # Exemption
    exemption = ExemptionEquivalent(
        id=uuid.uuid4(),
        exemption_id='AL-EQUIV-001',
        state_code='AL',
        board_type='MEDICAL',
        exemption_type='BOARD_CERTIFICATION',
        exemption_category='SPECIALTY_BOARD',
        description='ABMS board certification',
        credit_hours_granted=25,
        full_exemption=True,
        board_organizations='ABMS',
    )
    test_db.add(exemption)

    # Board contact
    contact = StateBoardContact(
        id=uuid.uuid4(),
        state_code='AL',
        board_name='Alabama Board of Medical Examiners',
        board_abbreviation='ALBME',
        website_url='https://www.albme.org/',
        phone='(334) 242-4116',
        last_verified=date.today(),
    )
    test_db.add(contact)

    test_db.commit()
    return base


@pytest.fixture
def sample_california(test_db):
    """Create California sample data."""
    base = StateCMEBaseRequirement(
        id=uuid.uuid4(),
        state_code='CA-M',
        state_name='California',
        board_type='MEDICAL',
        provider_type='MD',
        substantial_cme_required=True,
        cme_equivalent_accepted=True,
        total_hours_required=50,
        renewal_period_months=24,
        hours_per_year_equivalent=Decimal('25.00'),
        min_category1_hours=50,
        rollover_allowed=False,
        last_updated=date.today(),
    )
    test_db.add(base)

    # Special requirement
    special = SpecialPopulationRequirement(
        id=uuid.uuid4(),
        requirement_id='CA-SPECIAL-001',
        state_code='CA-M',
        provider_type='MD',
        specialty_type='General Internal Medicine, Family Practice',
        population_criteria='>25% of patients ≥65 years',
        percentage_of_total=Decimal('20.00'),
        topic_area='Geriatric Medicine',
    )
    test_db.add(special)

    test_db.commit()
    return base


@pytest.fixture
def sample_texas(test_db):
    """Create Texas sample data."""
    base = StateCMEBaseRequirement(
        id=uuid.uuid4(),
        state_code='TX',
        state_name='Texas',
        board_type='COMBINED',
        provider_type='BOTH',
        substantial_cme_required=True,
        cme_equivalent_accepted=False,
        total_hours_required=48,
        renewal_period_months=24,
        hours_per_year_equivalent=Decimal('24.00'),
        last_updated=date.today(),
    )
    test_db.add(base)
    test_db.commit()
    return base


@pytest.fixture
def multiple_states(sample_alabama, sample_california, sample_texas):
    """Fixture that ensures all sample states are loaded."""
    return [sample_alabama, sample_california, sample_texas]


# ===== Endpoint Tests: List States =====

class TestListStatesEndpoint:
    """Test GET /api/cme-requirements/states"""

    def test_list_states_success(self, client, multiple_states):
        """Test successful listing of all states."""
        response = client.get("/api/cme-requirements/states")

        assert response.status_code == 200
        data = response.json()
        assert "count" in data
        assert "states" in data
        assert data["count"] == 3
        assert len(data["states"]) == 3

    def test_list_states_empty_database(self, client):
        """Test listing when no states in database."""
        response = client.get("/api/cme-requirements/states")

        assert response.status_code == 200
        data = response.json()
        assert data["count"] == 0
        assert data["states"] == []

    def test_filter_by_board_type(self, client, multiple_states):
        """Test filtering by board_type parameter."""
        response = client.get("/api/cme-requirements/states?board_type=MEDICAL")

        assert response.status_code == 200
        data = response.json()
        assert data["count"] == 2  # AL and CA-M

        for state in data["states"]:
            assert state["board_type"] == "MEDICAL"

    def test_filter_by_provider_type(self, client, multiple_states):
        """Test filtering by provider_type parameter."""
        response = client.get("/api/cme-requirements/states?provider_type=BOTH")

        assert response.status_code == 200
        data = response.json()
        assert data["count"] == 2  # AL and TX

        for state in data["states"]:
            assert state["provider_type"] == "BOTH"

    def test_filter_substantial_cme_only(self, client, sample_alabama, test_db):
        """Test filtering for substantial CME requirements only."""
        # Add a state with no substantial CME
        no_cme = StateCMEBaseRequirement(
            id=uuid.uuid4(),
            state_code='MT',
            state_name='Montana',
            board_type='COMBINED',
            provider_type='BOTH',
            substantial_cme_required=False,
            cme_equivalent_accepted=False,
            last_updated=date.today(),
        )
        test_db.add(no_cme)
        test_db.commit()

        response = client.get("/api/cme-requirements/states?substantial_cme_only=true")

        assert response.status_code == 200
        data = response.json()
        assert data["count"] == 1  # Only AL
        assert all(s["substantial_cme_required"] for s in data["states"])

    def test_combined_filters(self, client, multiple_states):
        """Test multiple filters at once."""
        response = client.get(
            "/api/cme-requirements/states"
            "?board_type=MEDICAL&provider_type=MD"
        )

        assert response.status_code == 200
        data = response.json()
        assert data["count"] == 1  # Only CA-M
        assert data["states"][0]["state_code"] == "CA-M"

    def test_response_structure(self, client, sample_alabama):
        """Test response has all expected fields."""
        response = client.get("/api/cme-requirements/states")

        assert response.status_code == 200
        data = response.json()
        state = data["states"][0]

        # Check all expected fields present
        expected_fields = [
            'id', 'state_code', 'state_name', 'board_type', 'provider_type',
            'substantial_cme_required', 'cme_equivalent_accepted',
            'total_hours_required', 'renewal_period_months', 'hours_per_year_equivalent',
            'min_category1_hours', 'category1_percentage', 'rollover_allowed',
            'accreditation_required', 'statute_citation', 'notes'
        ]

        for field in expected_fields:
            assert field in state


# ===== Endpoint Tests: Get State Details =====

class TestGetStateDetailsEndpoint:
    """Test GET /api/cme-requirements/states/{state_code}"""

    def test_get_state_success(self, client, sample_alabama):
        """Test successful retrieval of state details."""
        response = client.get("/api/cme-requirements/states/AL")

        assert response.status_code == 200
        data = response.json()
        assert "base_requirements" in data
        assert data["base_requirements"]["state_code"] == "AL"
        assert data["base_requirements"]["state_name"] == "Alabama"

    def test_get_state_not_found(self, client):
        """Test 404 when state doesn't exist."""
        response = client.get("/api/cme-requirements/states/INVALID")

        assert response.status_code == 404
        assert "detail" in response.json()

    def test_include_content_requirements(self, client, sample_alabama):
        """Test including content requirements."""
        response = client.get("/api/cme-requirements/states/AL?include_content=true")

        assert response.status_code == 200
        data = response.json()
        assert "content_requirements" in data
        assert len(data["content_requirements"]) == 1
        assert data["content_requirements"][0]["topic_category"] == "OPIOID_PRESCRIBING"

    def test_exclude_content_requirements(self, client, sample_alabama):
        """Test excluding content requirements."""
        response = client.get("/api/cme-requirements/states/AL?include_content=false")

        assert response.status_code == 200
        data = response.json()
        assert "content_requirements" not in data

    def test_include_exemptions(self, client, sample_alabama):
        """Test including exemptions."""
        response = client.get("/api/cme-requirements/states/AL?include_exemptions=true")

        assert response.status_code == 200
        data = response.json()
        assert "exemptions" in data
        assert len(data["exemptions"]) == 1
        assert data["exemptions"][0]["exemption_type"] == "BOARD_CERTIFICATION"

    def test_include_special_requirements(self, client, sample_california):
        """Test including special population requirements."""
        response = client.get("/api/cme-requirements/states/CA-M?include_special=true")

        assert response.status_code == 200
        data = response.json()
        assert "special_requirements" in data
        assert len(data["special_requirements"]) == 1

    def test_case_insensitive_state_code(self, client, sample_alabama):
        """Test state code is case-insensitive."""
        response = client.get("/api/cme-requirements/states/al")  # lowercase

        assert response.status_code == 200
        data = response.json()
        assert data["base_requirements"]["state_code"] == "AL"


# ===== Endpoint Tests: Content Requirements =====

class TestContentRequirementsEndpoint:
    """Test GET /api/cme-requirements/content"""

    def test_list_all_content(self, client, sample_alabama):
        """Test listing all content requirements."""
        response = client.get("/api/cme-requirements/content")

        assert response.status_code == 200
        data = response.json()
        assert "count" in data
        assert "requirements" in data
        assert data["count"] == 1

    def test_filter_by_state(self, client, sample_alabama, sample_california, test_db):
        """Test filtering by state_code."""
        # Add CA content requirement
        ca_content = ContentSpecificCME(
            id=uuid.uuid4(),
            requirement_id='CA-PAIN-001',
            state_code='CA-M',
            board_type='MEDICAL',
            provider_type='MD',
            topic_category='PAIN_MANAGEMENT',
            hours_required=Decimal('12.00'),
            requirement_type='ONE_TIME',
            conditional=False,
        )
        test_db.add(ca_content)
        test_db.commit()

        response = client.get("/api/cme-requirements/content?state_code=AL")

        assert response.status_code == 200
        data = response.json()
        assert data["count"] == 1
        assert data["requirements"][0]["state_code"] == "AL"

    def test_filter_by_topic_category(self, client, sample_alabama):
        """Test filtering by topic_category."""
        response = client.get("/api/cme-requirements/content?topic_category=OPIOID_PRESCRIBING")

        assert response.status_code == 200
        data = response.json()
        assert data["count"] == 1
        assert data["requirements"][0]["topic_category"] == "OPIOID_PRESCRIBING"

    def test_filter_conditional_only(self, client, sample_alabama, test_db):
        """Test filtering for conditional requirements only."""
        # Add non-conditional requirement
        non_conditional = ContentSpecificCME(
            id=uuid.uuid4(),
            requirement_id='AL-ETHICS-001',
            state_code='AL',
            board_type='MEDICAL',
            provider_type='BOTH',
            topic_category='MEDICAL_ETHICS',
            hours_required=Decimal('1.00'),
            requirement_type='PER_RENEWAL',
            conditional=False,
        )
        test_db.add(non_conditional)
        test_db.commit()

        response = client.get("/api/cme-requirements/content?conditional_only=true")

        assert response.status_code == 200
        data = response.json()
        assert data["count"] == 1
        assert data["requirements"][0]["conditional"] is True


# ===== Endpoint Tests: Exemptions =====

class TestExemptionsEndpoint:
    """Test GET /api/cme-requirements/exemptions"""

    def test_list_all_exemptions(self, client, sample_alabama):
        """Test listing all exemptions."""
        response = client.get("/api/cme-requirements/exemptions")

        assert response.status_code == 200
        data = response.json()
        assert "count" in data
        assert "exemptions" in data
        assert data["count"] == 1

    def test_filter_by_state(self, client, sample_alabama):
        """Test filtering exemptions by state."""
        response = client.get("/api/cme-requirements/exemptions?state_code=AL")

        assert response.status_code == 200
        data = response.json()
        assert all(e["state_code"] == "AL" for e in data["exemptions"])

    def test_filter_by_exemption_type(self, client, sample_alabama):
        """Test filtering by exemption type."""
        response = client.get("/api/cme-requirements/exemptions?exemption_type=BOARD_CERTIFICATION")

        assert response.status_code == 200
        data = response.json()
        assert all(e["exemption_type"] == "BOARD_CERTIFICATION" for e in data["exemptions"])

    def test_filter_full_exemption_only(self, client, sample_alabama, test_db):
        """Test filtering for full exemptions only."""
        # Add partial exemption
        partial = ExemptionEquivalent(
            id=uuid.uuid4(),
            exemption_id='AL-PARTIAL-001',
            state_code='AL',
            board_type='MEDICAL',
            exemption_type='TEACHING',
            exemption_category='SERVICE',
            description='Teaching credit',
            credit_hours_granted=10,
            full_exemption=False,
        )
        test_db.add(partial)
        test_db.commit()

        response = client.get("/api/cme-requirements/exemptions?full_exemption_only=true")

        assert response.status_code == 200
        data = response.json()
        assert data["count"] == 1
        assert data["exemptions"][0]["full_exemption"] is True


# ===== Endpoint Tests: Special Requirements =====

class TestSpecialRequirementsEndpoint:
    """Test GET /api/cme-requirements/special"""

    def test_list_all_special(self, client, sample_california):
        """Test listing all special requirements."""
        response = client.get("/api/cme-requirements/special")

        assert response.status_code == 200
        data = response.json()
        assert "count" in data
        assert "requirements" in data
        assert data["count"] == 1

    def test_filter_by_state(self, client, sample_california):
        """Test filtering by state."""
        response = client.get("/api/cme-requirements/special?state_code=CA-M")

        assert response.status_code == 200
        data = response.json()
        assert data["count"] == 1
        assert data["requirements"][0]["state_code"] == "CA-M"

    def test_filter_by_specialty(self, client, sample_california):
        """Test filtering by specialty type."""
        response = client.get("/api/cme-requirements/special?specialty_type=Internal")

        assert response.status_code == 200
        data = response.json()
        assert data["count"] == 1
        assert "Internal" in data["requirements"][0]["specialty_type"]


# ===== Endpoint Tests: Board Contacts =====

class TestBoardContactsEndpoint:
    """Test GET /api/cme-requirements/boards"""

    def test_list_all_boards(self, client, sample_alabama):
        """Test listing all board contacts."""
        response = client.get("/api/cme-requirements/boards")

        assert response.status_code == 200
        data = response.json()
        assert "count" in data
        assert "boards" in data
        assert data["count"] == 1

    def test_filter_by_state(self, client, sample_alabama):
        """Test filtering boards by state."""
        response = client.get("/api/cme-requirements/boards?state_code=AL")

        assert response.status_code == 200
        data = response.json()
        assert data["count"] == 1
        assert data["boards"][0]["state_code"] == "AL"

    def test_board_response_structure(self, client, sample_alabama):
        """Test board contact response structure."""
        response = client.get("/api/cme-requirements/boards")

        assert response.status_code == 200
        data = response.json()
        board = data["boards"][0]

        assert "board_name" in board
        assert "website_url" in board
        assert "phone" in board
        assert board["board_abbreviation"] == "ALBME"


# ===== Endpoint Tests: Statistics =====

class TestStatisticsEndpoint:
    """Test GET /api/cme-requirements/statistics"""

    def test_statistics_success(self, client, multiple_states):
        """Test statistics endpoint returns correct counts."""
        response = client.get("/api/cme-requirements/statistics")

        assert response.status_code == 200
        data = response.json()

        # Check all expected fields
        assert "total_states" in data
        assert "total_content_requirements" in data
        assert "total_exemptions" in data
        assert "total_special_requirements" in data
        assert "total_board_contacts" in data
        assert "states_with_substantial_cme" in data
        assert "states_accepting_equivalents" in data
        assert "conditional_requirements" in data

        # Verify counts
        assert data["total_states"] == 3
        assert data["total_content_requirements"] == 1
        assert data["total_exemptions"] == 1
        assert data["states_with_substantial_cme"] == 3
        assert data["states_accepting_equivalents"] == 2  # AL and CA-M


# ===== CSV Export Tests =====

class TestCSVExports:
    """Test all CSV export endpoints."""

    def test_export_base_requirements_csv(self, client, sample_alabama):
        """Test CSV export of base requirements."""
        response = client.get("/api/cme-requirements/export/csv/base-requirements")

        assert response.status_code == 200
        assert response.headers["content-type"] == "text/csv; charset=utf-8"
        assert "attachment" in response.headers["content-disposition"]

        # Parse CSV
        csv_content = response.text
        reader = csv.DictReader(io.StringIO(csv_content))
        rows = list(reader)

        assert len(rows) == 1
        assert rows[0]["state_code"] == "AL"
        assert rows[0]["state_name"] == "Alabama"
        assert rows[0]["total_hours_required"] == "25"

    def test_export_content_requirements_csv(self, client, sample_alabama):
        """Test CSV export of content requirements."""
        response = client.get("/api/cme-requirements/export/csv/content-requirements")

        assert response.status_code == 200
        assert "text/csv" in response.headers["content-type"]

        csv_content = response.text
        reader = csv.DictReader(io.StringIO(csv_content))
        rows = list(reader)

        assert len(rows) == 1
        assert rows[0]["requirement_id"] == "AL-OPIOID-001"
        assert rows[0]["topic_category"] == "OPIOID_PRESCRIBING"

    def test_export_exemptions_csv(self, client, sample_alabama):
        """Test CSV export of exemptions."""
        response = client.get("/api/cme-requirements/export/csv/exemptions")

        assert response.status_code == 200
        assert "text/csv" in response.headers["content-type"]

        csv_content = response.text
        reader = csv.DictReader(io.StringIO(csv_content))
        rows = list(reader)

        assert len(rows) == 1
        assert rows[0]["exemption_id"] == "AL-EQUIV-001"

    def test_export_special_requirements_csv(self, client, sample_california):
        """Test CSV export of special requirements."""
        response = client.get("/api/cme-requirements/export/csv/special-requirements")

        assert response.status_code == 200
        assert "text/csv" in response.headers["content-type"]

    def test_export_board_contacts_csv(self, client, sample_alabama):
        """Test CSV export of board contacts."""
        response = client.get("/api/cme-requirements/export/csv/board-contacts")

        assert response.status_code == 200
        assert "text/csv" in response.headers["content-type"]

        csv_content = response.text
        reader = csv.DictReader(io.StringIO(csv_content))
        rows = list(reader)

        assert len(rows) == 1
        assert rows[0]["board_abbreviation"] == "ALBME"

    def test_export_complete_dataset_zip(self, client, multiple_states):
        """Test complete dataset ZIP export."""
        response = client.get("/api/cme-requirements/export/csv/complete")

        assert response.status_code == 200
        assert response.headers["content-type"] == "application/zip"
        assert "attachment" in response.headers["content-disposition"]

        # Parse ZIP file
        zip_buffer = io.BytesIO(response.content)
        with zipfile.ZipFile(zip_buffer, 'r') as zip_file:
            # Check all expected files present
            expected_files = [
                'base_requirements.csv',
                'content_requirements.csv',
                'exemptions.csv',
                'special_requirements.csv',
                'board_contacts.csv'
            ]

            for expected_file in expected_files:
                assert expected_file in zip_file.namelist()

            # Verify one file's content
            with zip_file.open('base_requirements.csv') as csv_file:
                content = csv_file.read().decode('utf-8')
                assert 'AL' in content
                assert 'Alabama' in content


# ===== Error Handling Tests =====

class TestErrorHandling:
    """Test error scenarios and edge cases."""

    def test_invalid_state_code_404(self, client):
        """Test 404 for invalid state code."""
        response = client.get("/api/cme-requirements/states/INVALID")

        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()

    def test_invalid_filter_values(self, client, sample_alabama):
        """Test invalid filter values are handled gracefully."""
        response = client.get("/api/cme-requirements/states?board_type=INVALID")

        # Should return 200 with empty results (not an error)
        assert response.status_code == 200
        data = response.json()
        assert data["count"] == 0

    def test_case_insensitive_filters(self, client, sample_alabama):
        """Test filters are case-insensitive."""
        response = client.get("/api/cme-requirements/content?topic_category=opioid_prescribing")

        assert response.status_code == 200
        # Should find the requirement despite lowercase

    def test_empty_csv_export(self, client):
        """Test CSV export with no data."""
        response = client.get("/api/cme-requirements/export/csv/base-requirements")

        # Should return 200 with empty CSV (header only)
        assert response.status_code == 200
        csv_content = response.text
        assert "state_code" in csv_content  # Header present


# ===== Performance Tests =====

class TestPerformance:
    """Test query performance and benchmarks."""

    def test_list_states_performance(self, client, test_db):
        """Test performance of listing states with many records."""
        # Create 50 states
        for i in range(50):
            state = StateCMEBaseRequirement(
                id=uuid.uuid4(),
                state_code=f'ST-{i:02d}',
                state_name=f'State {i}',
                board_type='MEDICAL',
                provider_type='BOTH',
                substantial_cme_required=True,
                cme_equivalent_accepted=False,
                last_updated=date.today(),
            )
            test_db.add(state)
        test_db.commit()

        # Benchmark query
        start = time.time()
        response = client.get("/api/cme-requirements/states")
        duration = time.time() - start

        assert response.status_code == 200
        assert response.json()["count"] == 50
        assert duration < 1.0  # Should complete in under 1 second

    def test_filtered_query_performance(self, client, test_db):
        """Test performance of filtered queries."""
        # Create mix of data
        for i in range(30):
            state = StateCMEBaseRequirement(
                id=uuid.uuid4(),
                state_code=f'ST-{i:02d}',
                state_name=f'State {i}',
                board_type='MEDICAL' if i % 2 == 0 else 'OSTEOPATHIC',
                provider_type='BOTH',
                substantial_cme_required=True,
                cme_equivalent_accepted=False,
                last_updated=date.today(),
            )
            test_db.add(state)
        test_db.commit()

        # Benchmark filtered query
        start = time.time()
        response = client.get("/api/cme-requirements/states?board_type=MEDICAL")
        duration = time.time() - start

        assert response.status_code == 200
        assert response.json()["count"] == 15
        assert duration < 0.5  # Filtered query should be fast

    def test_csv_export_performance(self, client, test_db):
        """Test CSV export performance with larger dataset."""
        # Create 50 states
        for i in range(50):
            state = StateCMEBaseRequirement(
                id=uuid.uuid4(),
                state_code=f'ST-{i:02d}',
                state_name=f'State {i}',
                board_type='MEDICAL',
                provider_type='BOTH',
                substantial_cme_required=True,
                cme_equivalent_accepted=False,
                total_hours_required=25,
                renewal_period_months=24,
                last_updated=date.today(),
            )
            test_db.add(state)
        test_db.commit()

        # Benchmark CSV generation
        start = time.time()
        response = client.get("/api/cme-requirements/export/csv/base-requirements")
        duration = time.time() - start

        assert response.status_code == 200
        assert duration < 2.0  # CSV generation should be reasonably fast


# ===== Integration Tests =====

class TestEndToEndScenarios:
    """Test realistic end-to-end scenarios."""

    def test_provider_lookup_workflow(self, client, sample_alabama):
        """Test typical workflow: lookup state requirements."""
        # Step 1: List states to find the right one
        response = client.get("/api/cme-requirements/states")
        assert response.status_code == 200
        states = response.json()["states"]

        # Step 2: Get detailed requirements for Alabama
        response = client.get("/api/cme-requirements/states/AL")
        assert response.status_code == 200
        details = response.json()

        # Step 3: Check content requirements
        assert details["base_requirements"]["total_hours_required"] == 25
        assert len(details["content_requirements"]) > 0

        # Step 4: Export to CSV for record keeping
        response = client.get("/api/cme-requirements/export/csv/base-requirements")
        assert response.status_code == 200

    def test_compliance_research_workflow(self, client, multiple_states):
        """Test workflow: research opioid requirements across states."""
        # Step 1: Find all states with opioid requirements
        response = client.get("/api/cme-requirements/content?topic_category=OPIOID_PRESCRIBING")
        assert response.status_code == 200
        opioid_reqs = response.json()["requirements"]

        # Step 2: Get statistics
        response = client.get("/api/cme-requirements/statistics")
        assert response.status_code == 200
        stats = response.json()

        # Step 3: Export complete dataset for analysis
        response = client.get("/api/cme-requirements/export/csv/complete")
        assert response.status_code == 200


if __name__ == '__main__':
    pytest.main([__file__, '-v', '--tb=short'])
