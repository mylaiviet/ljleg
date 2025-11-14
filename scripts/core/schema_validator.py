"""
Schema Validator for CredentialMate CSV Files
Validates CSV files against YAML schema definitions
"""

import csv
import re
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple
import yaml
from rich.console import Console
from rich.table import Table

console = Console()


class SchemaValidator:
    """
    Validates CSV files against YAML schema definitions
    """

    def __init__(self, schema_path: str = "operations/orchestration/SCHEMA_DEFINITIONS.yaml"):
        self.schema_path = Path(schema_path)
        self.schemas = self._load_schemas()

    def _load_schemas(self) -> Dict[str, Any]:
        """Load schema definitions from YAML file"""
        if not self.schema_path.exists():
            console.print(f"[red]Error: Schema file not found: {self.schema_path}[/red]")
            return {}

        try:
            with open(self.schema_path, 'r', encoding='utf-8') as f:
                schemas = yaml.safe_load(f)
                console.print(f"[green]✓[/green] Loaded {len(schemas)} schemas from {self.schema_path.name}")
                return schemas
        except Exception as e:
            console.print(f"[red]Error loading schemas: {str(e)}[/red]")
            return {}

    def validate_csv(self, csv_file: str, schema_name: str) -> Tuple[bool, List[str]]:
        """
        Validate a CSV file against its schema

        Args:
            csv_file: Path to CSV file
            schema_name: Name of schema to validate against

        Returns:
            Tuple of (is_valid, list of error messages)
        """
        errors = []

        # Check if schema exists
        if schema_name not in self.schemas:
            errors.append(f"Schema '{schema_name}' not found in definitions")
            return False, errors

        schema = self.schemas[schema_name]

        # Check if file exists
        csv_path = Path(csv_file)
        if not csv_path.exists():
            errors.append(f"CSV file not found: {csv_file}")
            return False, errors

        # Read CSV
        try:
            with open(csv_path, 'r', newline='', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                rows = list(reader)
                fieldnames = reader.fieldnames

            if not fieldnames:
                errors.append("CSV file is empty or has no header")
                return False, errors

            # Validate columns
            schema_columns = schema.get('columns', {})
            required_columns = [col for col, props in schema_columns.items()
                                if props.get('required', False)]

            # Check for missing required columns
            missing_columns = set(required_columns) - set(fieldnames)
            if missing_columns:
                errors.append(f"Missing required columns: {', '.join(missing_columns)}")

            # Validate each row
            for row_idx, row in enumerate(rows, start=2):  # Start at 2 (header is row 1)
                row_errors = self._validate_row(row, schema_columns, row_idx)
                errors.extend(row_errors)

            # Check for duplicate primary keys
            pk_errors = self._check_primary_keys(rows, schema_columns)
            errors.extend(pk_errors)

            is_valid = len(errors) == 0
            return is_valid, errors

        except Exception as e:
            errors.append(f"Error reading CSV: {str(e)}")
            return False, errors

    def _validate_row(self, row: Dict[str, Any], schema_columns: Dict[str, Any],
                      row_idx: int) -> List[str]:
        """
        Validate a single row against schema

        Args:
            row: Row data as dictionary
            schema_columns: Schema column definitions
            row_idx: Row index (for error reporting)

        Returns:
            List of error messages
        """
        errors = []

        for col_name, col_schema in schema_columns.items():
            value = row.get(col_name, '')

            # Check required fields
            if col_schema.get('required', False) and not value:
                errors.append(f"Row {row_idx}: Required field '{col_name}' is empty")
                continue

            if not value:  # Skip validation for empty optional fields
                continue

            # Validate type
            expected_type = col_schema.get('type')
            if expected_type:
                type_error = self._validate_type(value, expected_type, col_name, row_idx)
                if type_error:
                    errors.append(type_error)

            # Validate pattern (regex)
            pattern = col_schema.get('pattern')
            if pattern and not re.match(pattern, str(value)):
                errors.append(f"Row {row_idx}: Field '{col_name}' value '{value}' does not match pattern '{pattern}'")

            # Validate enum values
            allowed_values = col_schema.get('values')
            if allowed_values and value not in allowed_values:
                errors.append(f"Row {row_idx}: Field '{col_name}' value '{value}' not in allowed values: {allowed_values}")

            # Validate min/max length
            min_length = col_schema.get('min_length')
            max_length = col_schema.get('max_length')
            if min_length and len(str(value)) < min_length:
                errors.append(f"Row {row_idx}: Field '{col_name}' is shorter than minimum length {min_length}")
            if max_length and len(str(value)) > max_length:
                errors.append(f"Row {row_idx}: Field '{col_name}' exceeds maximum length {max_length}")

        return errors

    def _validate_type(self, value: Any, expected_type: str, col_name: str,
                       row_idx: int) -> Optional[str]:
        """
        Validate value against expected type

        Args:
            value: Value to validate
            expected_type: Expected type (string, integer, float, boolean, date, datetime)
            col_name: Column name (for error reporting)
            row_idx: Row index (for error reporting)

        Returns:
            Error message if validation fails, None otherwise
        """
        try:
            if expected_type == 'string':
                return None  # All values can be strings

            elif expected_type == 'integer':
                int(value)

            elif expected_type == 'float':
                float(value)

            elif expected_type == 'boolean':
                if str(value).lower() not in ['true', 'false', '1', '0', 'yes', 'no']:
                    return f"Row {row_idx}: Field '{col_name}' must be boolean (true/false)"

            elif expected_type == 'date':
                from datetime import datetime
                datetime.strptime(str(value), '%Y-%m-%d')

            elif expected_type == 'datetime':
                from datetime import datetime
                # Try multiple datetime formats
                for fmt in ['%Y-%m-%d %H:%M:%S', '%Y-%m-%dT%H:%M:%S', '%Y-%m-%d %H:%M:%S.%f']:
                    try:
                        datetime.strptime(str(value), fmt)
                        break
                    except ValueError:
                        continue
                else:
                    return f"Row {row_idx}: Field '{col_name}' is not a valid datetime"

            return None

        except (ValueError, TypeError):
            return f"Row {row_idx}: Field '{col_name}' value '{value}' is not of type '{expected_type}'"

    def _check_primary_keys(self, rows: List[Dict[str, Any]],
                            schema_columns: Dict[str, Any]) -> List[str]:
        """
        Check for duplicate primary key values

        Args:
            rows: All rows from CSV
            schema_columns: Schema column definitions

        Returns:
            List of error messages
        """
        errors = []

        # Find primary key column(s)
        pk_columns = [col for col, props in schema_columns.items()
                      if props.get('primary_key', False)]

        if not pk_columns:
            return errors

        # Check for duplicates
        for pk_col in pk_columns:
            values = [row.get(pk_col) for row in rows if row.get(pk_col)]
            duplicates = [val for val in values if values.count(val) > 1]

            if duplicates:
                unique_duplicates = list(set(duplicates))
                errors.append(f"Duplicate primary key values in '{pk_col}': {unique_duplicates}")

        return errors

    def validate_foreign_keys(self, csv_files: Dict[str, str]) -> Tuple[bool, List[str]]:
        """
        Validate foreign key relationships across CSV files

        Args:
            csv_files: Dictionary mapping schema names to CSV file paths

        Returns:
            Tuple of (is_valid, list of error messages)
        """
        errors = []

        # Build a map of primary keys for each table
        pk_map = {}
        for schema_name, csv_file in csv_files.items():
            if schema_name not in self.schemas:
                continue

            schema = self.schemas[schema_name]
            schema_columns = schema.get('columns', {})

            # Find primary key column
            pk_columns = [col for col, props in schema_columns.items()
                          if props.get('primary_key', False)]

            if not pk_columns:
                continue

            pk_col = pk_columns[0]  # Use first primary key

            # Read CSV and collect primary key values
            csv_path = Path(csv_file)
            if csv_path.exists():
                with open(csv_path, 'r', newline='', encoding='utf-8') as f:
                    reader = csv.DictReader(f)
                    pk_values = [row.get(pk_col) for row in reader if row.get(pk_col)]
                    pk_map[schema_name] = set(pk_values)

        # Validate foreign keys
        for schema_name, csv_file in csv_files.items():
            if schema_name not in self.schemas:
                continue

            schema = self.schemas[schema_name]
            schema_columns = schema.get('columns', {})

            # Find foreign key columns
            for col_name, col_props in schema_columns.items():
                foreign_key = col_props.get('foreign_key')
                if not foreign_key:
                    continue

                # Parse foreign key reference (e.g., "SESSIONS.Session_ID")
                try:
                    ref_table, ref_column = foreign_key.split('.')
                except ValueError:
                    errors.append(f"Invalid foreign key format in {schema_name}.{col_name}: {foreign_key}")
                    continue

                if ref_table not in pk_map:
                    errors.append(f"Foreign key reference table '{ref_table}' not found for {schema_name}.{col_name}")
                    continue

                # Validate foreign key values
                csv_path = Path(csv_file)
                if csv_path.exists():
                    with open(csv_path, 'r', newline='', encoding='utf-8') as f:
                        reader = csv.DictReader(f)
                        for row_idx, row in enumerate(reader, start=2):
                            fk_value = row.get(col_name)
                            if fk_value and fk_value not in pk_map[ref_table]:
                                errors.append(
                                    f"Row {row_idx} in {schema_name}: Foreign key '{col_name}' value '{fk_value}' "
                                    f"not found in {ref_table}.{ref_column}"
                                )

        is_valid = len(errors) == 0
        return is_valid, errors

    def print_validation_report(self, results: Dict[str, Tuple[bool, List[str]]]):
        """
        Print a formatted validation report

        Args:
            results: Dictionary mapping file names to (is_valid, errors) tuples
        """
        table = Table(title="CSV Validation Report")
        table.add_column("File", style="cyan")
        table.add_column("Status", style="bold")
        table.add_column("Errors", style="red")

        total_errors = 0
        for file_name, (is_valid, errors) in results.items():
            status = "[green]✓ PASS[/green]" if is_valid else "[red]✗ FAIL[/red]"
            error_count = len(errors)
            total_errors += error_count

            error_summary = f"{error_count} errors" if error_count > 0 else "-"
            table.add_row(file_name, status, error_summary)

        console.print(table)

        if total_errors > 0:
            console.print(f"\n[red]Total errors: {total_errors}[/red]")
            console.print("\nError Details:")
            for file_name, (is_valid, errors) in results.items():
                if errors:
                    console.print(f"\n[yellow]{file_name}:[/yellow]")
                    for error in errors:
                        console.print(f"  • {error}")
        else:
            console.print("\n[green]✓ All validations passed successfully![/green]")
