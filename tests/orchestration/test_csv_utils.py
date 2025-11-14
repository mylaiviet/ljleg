"""
Tests for CSV utilities
"""

import pytest
import tempfile
import shutil
from pathlib import Path
import sys

# Add scripts to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "scripts"))

from core.csv_utils import CSVManager


@pytest.fixture
def temp_csv_dir():
    """Create temporary directory for CSV files"""
    temp_dir = tempfile.mkdtemp()
    yield temp_dir
    shutil.rmtree(temp_dir)


@pytest.fixture
def csv_manager(temp_csv_dir):
    """Create CSVManager with temporary directory"""
    return CSVManager(base_path=temp_csv_dir)


def test_write_and_read_csv(csv_manager):
    """Test writing and reading CSV files"""
    data = [
        {"name": "Alice", "age": "30", "city": "NYC"},
        {"name": "Bob", "age": "25", "city": "LA"}
    ]

    # Write CSV
    success = csv_manager.write_csv("test.csv", data, create_backup=False)
    assert success

    # Read CSV
    read_data = csv_manager.read_csv("test.csv")
    assert len(read_data) == 2
    assert read_data[0]["name"] == "Alice"
    assert read_data[1]["name"] == "Bob"


def test_append_row(csv_manager):
    """Test appending a row to CSV"""
    initial_data = [{"name": "Alice", "age": "30"}]
    csv_manager.write_csv("test.csv", initial_data, create_backup=False)

    # Append new row
    new_row = {"name": "Bob", "age": "25"}
    success = csv_manager.append_row("test.csv", new_row)
    assert success

    # Verify
    data = csv_manager.read_csv("test.csv")
    assert len(data) == 2


def test_update_row(csv_manager):
    """Test updating a row"""
    data = [
        {"id": "1", "name": "Alice", "age": "30"},
        {"id": "2", "name": "Bob", "age": "25"}
    ]
    csv_manager.write_csv("test.csv", data, create_backup=False)

    # Update Bob's age
    success = csv_manager.update_row("test.csv", "2", "id", {"age": "26"})
    assert success

    # Verify
    updated_data = csv_manager.read_csv("test.csv")
    bob = next(r for r in updated_data if r["id"] == "2")
    assert bob["age"] == "26"


def test_query_rows(csv_manager):
    """Test querying rows with filters"""
    data = [
        {"name": "Alice", "city": "NYC", "age": "30"},
        {"name": "Bob", "city": "LA", "age": "25"},
        {"name": "Charlie", "city": "NYC", "age": "35"}
    ]
    csv_manager.write_csv("test.csv", data, create_backup=False)

    # Query NYC residents
    results = csv_manager.query_rows("test.csv", {"city": "NYC"})
    assert len(results) == 2
    assert all(r["city"] == "NYC" for r in results)


def test_get_column_values(csv_manager):
    """Test extracting column values"""
    data = [
        {"name": "Alice", "city": "NYC"},
        {"name": "Bob", "city": "LA"},
        {"name": "Charlie", "city": "NYC"}
    ]
    csv_manager.write_csv("test.csv", data, create_backup=False)

    # Get all cities
    cities = csv_manager.get_column_values("test.csv", "city")
    assert len(cities) == 3

    # Get unique cities
    unique_cities = csv_manager.get_column_values("test.csv", "city", unique=True)
    assert len(unique_cities) == 2
    assert "NYC" in unique_cities
    assert "LA" in unique_cities


def test_delete_row(csv_manager):
    """Test deleting a row"""
    data = [
        {"id": "1", "name": "Alice"},
        {"id": "2", "name": "Bob"},
        {"id": "3", "name": "Charlie"}
    ]
    csv_manager.write_csv("test.csv", data, create_backup=False)

    # Delete Bob
    success = csv_manager.delete_row("test.csv", "2", "id")
    assert success

    # Verify
    remaining = csv_manager.read_csv("test.csv")
    assert len(remaining) == 2
    assert all(r["id"] != "2" for r in remaining)


def test_filter_rows_single_condition(csv_manager):
    """Test filtering rows with single condition"""
    data = [
        {"status": "active", "priority": "high", "task": "DASH-001"},
        {"status": "active", "priority": "low", "task": "DASH-002"},
        {"status": "completed", "priority": "high", "task": "DASH-003"}
    ]
    csv_manager.write_csv("test.csv", data, create_backup=False)

    # Filter by single condition
    results = csv_manager.filter_rows("test.csv", {"status": "active"})
    assert len(results) == 2
    assert all(r["status"] == "active" for r in results)


def test_filter_rows_multiple_conditions(csv_manager):
    """Test filtering rows with multiple conditions (AND logic)"""
    data = [
        {"status": "active", "priority": "high", "task": "DASH-001"},
        {"status": "active", "priority": "low", "task": "DASH-002"},
        {"status": "completed", "priority": "high", "task": "DASH-003"}
    ]
    csv_manager.write_csv("test.csv", data, create_backup=False)

    # Filter by multiple conditions
    results = csv_manager.filter_rows("test.csv", {"status": "active", "priority": "high"})
    assert len(results) == 1
    assert results[0]["task"] == "DASH-001"


def test_filter_rows_with_operators(csv_manager):
    """Test filtering rows with comparison operators"""
    data = [
        {"id": "1", "hours": "5", "status": "done"},
        {"id": "2", "hours": "10", "status": "done"},
        {"id": "3", "hours": "15", "status": "pending"}
    ]
    csv_manager.write_csv("test.csv", data, create_backup=False)

    # Filter with greater than operator
    results = csv_manager.filter_rows("test.csv", {"hours": {"gt": "8"}})
    assert len(results) == 2
    assert all(int(r["hours"]) > 8 for r in results)

    # Filter with less than operator
    results = csv_manager.filter_rows("test.csv", {"hours": {"lt": "12"}})
    assert len(results) == 2
    assert all(int(r["hours"]) < 12 for r in results)


def test_filter_rows_empty_result(csv_manager):
    """Test filtering that returns no results"""
    data = [
        {"status": "active", "priority": "high"},
        {"status": "active", "priority": "low"}
    ]
    csv_manager.write_csv("test.csv", data, create_backup=False)

    # Filter with no matches
    results = csv_manager.filter_rows("test.csv", {"status": "completed"})
    assert len(results) == 0


def test_filter_rows_missing_column(csv_manager):
    """Test filtering on non-existent column"""
    data = [
        {"status": "active", "priority": "high"},
        {"status": "active", "priority": "low"}
    ]
    csv_manager.write_csv("test.csv", data, create_backup=False)

    # Filter on missing column should return empty
    results = csv_manager.filter_rows("test.csv", {"nonexistent": "value"})
    assert len(results) == 0


def test_query_rows_advanced(csv_manager):
    """Test advanced query with filtering"""
    data = [
        {"id": "1", "name": "Alice", "department": "Engineering", "salary": "100000"},
        {"id": "2", "name": "Bob", "department": "Engineering", "salary": "95000"},
        {"id": "3", "name": "Charlie", "department": "Sales", "salary": "80000"}
    ]
    csv_manager.write_csv("test.csv", data, create_backup=False)

    # Query with multiple conditions
    results = csv_manager.query_rows("test.csv", {"department": "Engineering"})
    assert len(results) == 2
    assert all(r["department"] == "Engineering" for r in results)


def test_validate_file_exists(csv_manager):
    """Test file existence validation"""
    data = [{"id": "1", "name": "Test"}]
    csv_manager.write_csv("existing.csv", data, create_backup=False)

    assert csv_manager.validate_file_exists("existing.csv")
    assert not csv_manager.validate_file_exists("nonexistent.csv")


def test_get_row_count(csv_manager):
    """Test getting row count"""
    data = [
        {"id": "1", "name": "Alice"},
        {"id": "2", "name": "Bob"},
        {"id": "3", "name": "Charlie"}
    ]
    csv_manager.write_csv("test.csv", data, create_backup=False)

    count = csv_manager.get_row_count("test.csv")
    assert count == 3


def test_export_to_dict(csv_manager):
    """Test exporting CSV to dictionary"""
    data = [
        {"id": "1", "name": "Alice", "city": "NYC"},
        {"id": "2", "name": "Bob", "city": "LA"}
    ]
    csv_manager.write_csv("test.csv", data, create_backup=False)

    # Export with ID as key
    result_dict = csv_manager.export_to_dict("test.csv", "id")
    assert len(result_dict) == 2
    assert result_dict["1"]["name"] == "Alice"
    assert result_dict["2"]["name"] == "Bob"
