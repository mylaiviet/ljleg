"""
Tests for schema validator
"""

import pytest
import tempfile
import shutil
from pathlib import Path
import sys
import yaml

sys.path.insert(0, str(Path(__file__).parent.parent.parent / "scripts"))

from core.schema_validator import SchemaValidator
from core.csv_utils import CSVManager


@pytest.fixture
def temp_dir():
    """Create temporary directory"""
    temp_dir = tempfile.mkdtemp()
    yield temp_dir
    shutil.rmtree(temp_dir)


@pytest.fixture
def sample_schema(temp_dir):
    """Create sample schema file"""
    schema = {
        "TEST_TABLE": {
            "columns": {
                "id": {
                    "type": "string",
                    "pattern": "^TEST-\\d+$",
                    "required": True,
                    "primary_key": True
                },
                "name": {
                    "type": "string",
                    "required": True,
                    "max_length": 50
                },
                "age": {
                    "type": "integer",
                    "required": False,
                    "min_value": 0,
                    "max_value": 150
                },
                "status": {
                    "type": "enum",
                    "values": ["Active", "Inactive"],
                    "required": True
                }
            }
        }
    }

    schema_file = Path(temp_dir) / "test_schema.yaml"
    with open(schema_file, 'w') as f:
        yaml.dump(schema, f)

    return str(schema_file)


def test_valid_csv(temp_dir, sample_schema):
    """Test validation of valid CSV"""
    # Create valid CSV
    csv_path = Path(temp_dir) / "test.csv"
    with open(csv_path, 'w', newline='') as f:
        f.write("id,name,age,status\n")
        f.write("TEST-001,Alice,30,Active\n")
        f.write("TEST-002,Bob,25,Inactive\n")

    validator = SchemaValidator(sample_schema)
    is_valid, errors = validator.validate_csv(str(csv_path), "TEST_TABLE")

    assert is_valid
    assert len(errors) == 0


def test_missing_required_field(temp_dir, sample_schema):
    """Test validation catches missing required fields"""
    csv_path = Path(temp_dir) / "test.csv"
    with open(csv_path, 'w', newline='') as f:
        f.write("id,name,age,status\n")
        f.write("TEST-001,,30,Active\n")  # Missing name

    validator = SchemaValidator(sample_schema)
    is_valid, errors = validator.validate_csv(str(csv_path), "TEST_TABLE")

    assert not is_valid
    assert len(errors) > 0
    assert any("Required field 'name' is empty" in e for e in errors)


def test_invalid_pattern(temp_dir, sample_schema):
    """Test validation catches pattern mismatches"""
    csv_path = Path(temp_dir) / "test.csv"
    with open(csv_path, 'w', newline='') as f:
        f.write("id,name,age,status\n")
        f.write("INVALID-ID,Alice,30,Active\n")  # Wrong ID pattern

    validator = SchemaValidator(sample_schema)
    is_valid, errors = validator.validate_csv(str(csv_path), "TEST_TABLE")

    assert not is_valid
    assert any("does not match pattern" in e for e in errors)


def test_invalid_enum_value(temp_dir, sample_schema):
    """Test validation catches invalid enum values"""
    csv_path = Path(temp_dir) / "test.csv"
    with open(csv_path, 'w', newline='') as f:
        f.write("id,name,age,status\n")
        f.write("TEST-001,Alice,30,Pending\n")  # Invalid status

    validator = SchemaValidator(sample_schema)
    is_valid, errors = validator.validate_csv(str(csv_path), "TEST_TABLE")

    assert not is_valid
    assert any("not in allowed values" in e for e in errors)


def test_duplicate_primary_key(temp_dir, sample_schema):
    """Test validation catches duplicate primary keys"""
    csv_path = Path(temp_dir) / "test.csv"
    with open(csv_path, 'w', newline='') as f:
        f.write("id,name,age,status\n")
        f.write("TEST-001,Alice,30,Active\n")
        f.write("TEST-001,Bob,25,Inactive\n")  # Duplicate ID

    validator = SchemaValidator(sample_schema)
    is_valid, errors = validator.validate_csv(str(csv_path), "TEST_TABLE")

    assert not is_valid
    assert any("Duplicate primary key" in e for e in errors)


def test_invalid_integer(temp_dir, sample_schema):
    """Test validation catches invalid integers"""
    csv_path = Path(temp_dir) / "test.csv"
    with open(csv_path, 'w', newline='') as f:
        f.write("id,name,age,status\n")
        f.write("TEST-001,Alice,not-a-number,Active\n")

    validator = SchemaValidator(sample_schema)
    is_valid, errors = validator.validate_csv(str(csv_path), "TEST_TABLE")

    assert not is_valid
    assert any("not of type" in e for e in errors)
