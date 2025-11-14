"""
Tests for type and FK validators
"""

import pytest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent / "scripts"))

from core.validation import TypeValidator, ForeignKeyValidator, FieldType


def test_validate_string():
    """Test string validation"""
    is_valid, error = TypeValidator.validate("hello", FieldType.STRING)
    assert is_valid
    assert error is None


def test_validate_string_min_length():
    """Test string minimum length"""
    is_valid, error = TypeValidator.validate("hi", FieldType.STRING, min_length=5)
    assert not is_valid
    assert "too short" in error.lower()


def test_validate_string_max_length():
    """Test string maximum length"""
    is_valid, error = TypeValidator.validate("hello world", FieldType.STRING, max_length=5)
    assert not is_valid
    assert "too long" in error.lower()


def test_validate_integer():
    """Test integer validation"""
    is_valid, error = TypeValidator.validate("42", FieldType.INTEGER)
    assert is_valid
    assert error is None


def test_validate_integer_invalid():
    """Test invalid integer"""
    is_valid, error = TypeValidator.validate("not-a-number", FieldType.INTEGER)
    assert not is_valid
    assert "integer" in error.lower()


def test_validate_float():
    """Test float validation"""
    is_valid, error = TypeValidator.validate("3.14", FieldType.FLOAT)
    assert is_valid
    assert error is None


def test_validate_boolean():
    """Test boolean validation"""
    valid_true_values = ["true", "True", "1", "yes", "Yes"]
    for val in valid_true_values:
        is_valid, error = TypeValidator.validate(val, FieldType.BOOLEAN)
        assert is_valid, f"Failed for: {val}"

    valid_false_values = ["false", "False", "0", "no", "No"]
    for val in valid_false_values:
        is_valid, error = TypeValidator.validate(val, FieldType.BOOLEAN)
        assert is_valid, f"Failed for: {val}"


def test_validate_date():
    """Test date validation"""
    is_valid, error = TypeValidator.validate("2025-11-08", FieldType.DATE)
    assert is_valid
    assert error is None


def test_validate_date_invalid():
    """Test invalid date"""
    is_valid, error = TypeValidator.validate("2025-13-45", FieldType.DATE)
    assert not is_valid


def test_validate_datetime():
    """Test datetime validation"""
    is_valid, error = TypeValidator.validate("2025-11-08 14:30:00", FieldType.DATETIME)
    assert is_valid
    assert error is None


def test_validate_enum():
    """Test enum validation"""
    is_valid, error = TypeValidator.validate("Active", FieldType.ENUM, enum_values=["Active", "Inactive"])
    assert is_valid
    assert error is None


def test_validate_enum_invalid():
    """Test invalid enum value"""
    is_valid, error = TypeValidator.validate("Pending", FieldType.ENUM, enum_values=["Active", "Inactive"])
    assert not is_valid
    assert "enum" in error.lower()


def test_validate_email():
    """Test email validation"""
    is_valid, error = TypeValidator.validate("user@example.com", FieldType.EMAIL)
    assert is_valid
    assert error is None


def test_validate_email_invalid():
    """Test invalid email"""
    is_valid, error = TypeValidator.validate("not-an-email", FieldType.EMAIL)
    assert not is_valid


def test_validate_url():
    """Test URL validation"""
    is_valid, error = TypeValidator.validate("https://example.com", FieldType.URL)
    assert is_valid
    assert error is None


def test_foreign_key_validator():
    """Test foreign key validator"""
    validator = ForeignKeyValidator()

    # Load reference data
    reference_data = [
        {"id": "1", "name": "Alice"},
        {"id": "2", "name": "Bob"}
    ]
    validator.load_reference_table("users", reference_data, "id")

    # Validate valid FK
    is_valid, error = validator.validate_foreign_key("1", "users", "id")
    assert is_valid

    # Validate invalid FK
    is_valid, error = validator.validate_foreign_key("999", "users", "id")
    assert not is_valid
    assert "not found" in error.lower()
