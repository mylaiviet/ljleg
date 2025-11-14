"""
Type and Foreign Key Validators for CredentialMate
Enforces field types, FK relationships, and data integrity
"""

import re
from datetime import datetime
from typing import Any, List, Dict, Optional, Set
from enum import Enum
from rich.console import Console

console = Console()


class FieldType(Enum):
    """Supported field types"""
    STRING = "string"
    INTEGER = "integer"
    FLOAT = "float"
    BOOLEAN = "boolean"
    DATE = "date"
    DATETIME = "datetime"
    ENUM = "enum"
    EMAIL = "email"
    URL = "url"


class TypeValidator:
    """
    Validates field values against expected types
    """

    @staticmethod
    def validate(value: Any, field_type: FieldType, **kwargs) -> tuple[bool, Optional[str]]:
        """
        Validate value against field type

        Args:
            value: Value to validate
            field_type: Expected field type
            **kwargs: Additional validation parameters (e.g., enum_values, pattern)

        Returns:
            Tuple of (is_valid, error_message)
        """
        if value is None or value == '':
            return True, None  # Empty values handled separately by required field check

        validators = {
            FieldType.STRING: TypeValidator._validate_string,
            FieldType.INTEGER: TypeValidator._validate_integer,
            FieldType.FLOAT: TypeValidator._validate_float,
            FieldType.BOOLEAN: TypeValidator._validate_boolean,
            FieldType.DATE: TypeValidator._validate_date,
            FieldType.DATETIME: TypeValidator._validate_datetime,
            FieldType.ENUM: TypeValidator._validate_enum,
            FieldType.EMAIL: TypeValidator._validate_email,
            FieldType.URL: TypeValidator._validate_url,
        }

        validator = validators.get(field_type)
        if not validator:
            return False, f"Unknown field type: {field_type}"

        return validator(value, **kwargs)

    @staticmethod
    def _validate_string(value: Any, min_length: int = 0, max_length: int = None,
                         pattern: str = None, **kwargs) -> tuple[bool, Optional[str]]:
        """Validate string value"""
        value_str = str(value)

        if min_length and len(value_str) < min_length:
            return False, f"String too short (minimum: {min_length})"

        if max_length and len(value_str) > max_length:
            return False, f"String too long (maximum: {max_length})"

        if pattern:
            if not re.match(pattern, value_str):
                return False, f"String does not match pattern: {pattern}"

        return True, None

    @staticmethod
    def _validate_integer(value: Any, min_value: int = None, max_value: int = None,
                          **kwargs) -> tuple[bool, Optional[str]]:
        """Validate integer value"""
        try:
            int_value = int(value)

            if min_value is not None and int_value < min_value:
                return False, f"Value too small (minimum: {min_value})"

            if max_value is not None and int_value > max_value:
                return False, f"Value too large (maximum: {max_value})"

            return True, None

        except (ValueError, TypeError):
            return False, f"Invalid integer: {value}"

    @staticmethod
    def _validate_float(value: Any, min_value: float = None, max_value: float = None,
                        **kwargs) -> tuple[bool, Optional[str]]:
        """Validate float value"""
        try:
            float_value = float(value)

            if min_value is not None and float_value < min_value:
                return False, f"Value too small (minimum: {min_value})"

            if max_value is not None and float_value > max_value:
                return False, f"Value too large (maximum: {max_value})"

            return True, None

        except (ValueError, TypeError):
            return False, f"Invalid float: {value}"

    @staticmethod
    def _validate_boolean(value: Any, **kwargs) -> tuple[bool, Optional[str]]:
        """Validate boolean value"""
        valid_true = ['true', 't', 'yes', 'y', '1', 'on', True, 1]
        valid_false = ['false', 'f', 'no', 'n', '0', 'off', False, 0]

        value_lower = str(value).lower() if isinstance(value, str) else value

        if value_lower in valid_true or value_lower in valid_false:
            return True, None

        return False, f"Invalid boolean: {value}"

    @staticmethod
    def _validate_date(value: Any, date_format: str = '%Y-%m-%d', **kwargs) -> tuple[bool, Optional[str]]:
        """Validate date value"""
        try:
            datetime.strptime(str(value), date_format)
            return True, None
        except ValueError:
            return False, f"Invalid date format (expected: {date_format})"

    @staticmethod
    def _validate_datetime(value: Any, **kwargs) -> tuple[bool, Optional[str]]:
        """Validate datetime value"""
        formats = [
            '%Y-%m-%d %H:%M:%S',
            '%Y-%m-%dT%H:%M:%S',
            '%Y-%m-%d %H:%M:%S.%f',
            '%Y-%m-%dT%H:%M:%S.%f',
            '%Y-%m-%dT%H:%M:%SZ',
        ]

        for fmt in formats:
            try:
                datetime.strptime(str(value), fmt)
                return True, None
            except ValueError:
                continue

        return False, f"Invalid datetime format (tried: {formats[0]})"

    @staticmethod
    def _validate_enum(value: Any, enum_values: List[str], **kwargs) -> tuple[bool, Optional[str]]:
        """Validate enum value"""
        if not enum_values:
            return False, "No enum values specified"

        if str(value) in [str(v) for v in enum_values]:
            return True, None

        return False, f"Invalid enum value. Allowed: {enum_values}"

    @staticmethod
    def _validate_email(value: Any, **kwargs) -> tuple[bool, Optional[str]]:
        """Validate email address"""
        email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'

        if re.match(email_pattern, str(value)):
            return True, None

        return False, "Invalid email address format"

    @staticmethod
    def _validate_url(value: Any, **kwargs) -> tuple[bool, Optional[str]]:
        """Validate URL"""
        url_pattern = r'^https?://[^\s/$.?#].[^\s]*$'

        if re.match(url_pattern, str(value)):
            return True, None

        return False, "Invalid URL format"


class ForeignKeyValidator:
    """
    Validates foreign key relationships between CSV files
    """

    def __init__(self):
        self.reference_data: Dict[str, Dict[str, Set[str]]] = {}
        console.print("[blue]Initialized ForeignKeyValidator[/blue]")

    def load_reference_table(self, table_name: str, csv_data: List[Dict[str, Any]],
                             key_column: str):
        """
        Load reference data from a table for FK validation

        Args:
            table_name: Name of the reference table
            csv_data: Data from the CSV file
            key_column: Column name containing primary keys
        """
        if table_name not in self.reference_data:
            self.reference_data[table_name] = {}

        # Extract unique key values
        key_values = {row[key_column] for row in csv_data if key_column in row and row[key_column]}

        self.reference_data[table_name][key_column] = key_values
        console.print(f"[green]✓[/green] Loaded {len(key_values)} reference keys from {table_name}.{key_column}")

    def validate_foreign_key(self, value: Any, ref_table: str, ref_column: str) -> tuple[bool, Optional[str]]:
        """
        Validate a foreign key value

        Args:
            value: Foreign key value to validate
            ref_table: Reference table name
            ref_column: Reference column name

        Returns:
            Tuple of (is_valid, error_message)
        """
        if not value or value == '':
            return True, None  # Empty FK values handled by required field check

        # Check if reference table is loaded
        if ref_table not in self.reference_data:
            return False, f"Reference table '{ref_table}' not loaded"

        # Check if reference column exists
        if ref_column not in self.reference_data[ref_table]:
            return False, f"Reference column '{ref_column}' not found in '{ref_table}'"

        # Validate FK value exists in reference table
        valid_keys = self.reference_data[ref_table][ref_column]

        if str(value) in [str(k) for k in valid_keys]:
            return True, None

        return False, f"Foreign key value '{value}' not found in {ref_table}.{ref_column}"

    def get_orphaned_records(self, csv_data: List[Dict[str, Any]], fk_column: str,
                             ref_table: str, ref_column: str) -> List[Dict[str, Any]]:
        """
        Find records with invalid foreign keys (orphaned records)

        Args:
            csv_data: Data to check
            fk_column: Foreign key column name
            ref_table: Reference table name
            ref_column: Reference column name

        Returns:
            List of orphaned records
        """
        orphaned = []

        for row in csv_data:
            fk_value = row.get(fk_column)
            if fk_value:
                is_valid, _ = self.validate_foreign_key(fk_value, ref_table, ref_column)
                if not is_valid:
                    orphaned.append(row)

        return orphaned

    def print_fk_summary(self):
        """Print summary of loaded reference data"""
        console.print("\n[bold]Foreign Key Reference Summary:[/bold]")

        for table_name, columns in self.reference_data.items():
            for col_name, key_values in columns.items():
                console.print(f"  • {table_name}.{col_name}: {len(key_values)} unique keys")

        console.print()


class DataIntegrityValidator:
    """
    Validates overall data integrity across related tables
    """

    @staticmethod
    def check_referential_integrity(csv_files: Dict[str, List[Dict[str, Any]]],
                                    fk_definitions: Dict[str, Dict[str, tuple]]) -> List[str]:
        """
        Check referential integrity across all CSV files

        Args:
            csv_files: Dictionary mapping table names to CSV data
            fk_definitions: Dictionary mapping table.column to (ref_table, ref_column)

        Returns:
            List of integrity violation messages
        """
        violations = []
        fk_validator = ForeignKeyValidator()

        # Load all reference tables
        for table_name, data in csv_files.items():
            # Assume first column is primary key (or could be specified)
            if data and len(data) > 0:
                pk_column = list(data[0].keys())[0]
                fk_validator.load_reference_table(table_name, data, pk_column)

        # Validate foreign keys
        for table_fk, (ref_table, ref_column) in fk_definitions.items():
            table_name, fk_column = table_fk.split('.')

            if table_name not in csv_files:
                continue

            data = csv_files[table_name]
            orphaned = fk_validator.get_orphaned_records(data, fk_column, ref_table, ref_column)

            if orphaned:
                violations.append(
                    f"{table_name}.{fk_column}: {len(orphaned)} orphaned records (FK not found in {ref_table}.{ref_column})"
                )

        return violations

    @staticmethod
    def check_unique_constraints(csv_data: List[Dict[str, Any]], unique_columns: List[str]) -> List[str]:
        """
        Check unique constraints on columns

        Args:
            csv_data: CSV data to check
            unique_columns: List of column names that should have unique values

        Returns:
            List of constraint violation messages
        """
        violations = []

        for col in unique_columns:
            values = [row.get(col) for row in csv_data if row.get(col)]
            duplicates = [val for val in values if values.count(val) > 1]

            if duplicates:
                unique_duplicates = list(set(duplicates))
                violations.append(f"Duplicate values in unique column '{col}': {unique_duplicates}")

        return violations
