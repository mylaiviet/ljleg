"""
CSV Utilities for CredentialMate Orchestration
Handles CSV read/write operations with error handling and validation
"""

import csv
import os
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any, Optional
from rich.console import Console

console = Console()


class CSVManager:
    """Centralized CSV operations manager"""

    def __init__(self, base_path: str = ".orchestration"):
        self.base_path = Path(base_path)
        self.base_path.mkdir(parents=True, exist_ok=True)

    def read_csv(self, filename: str, skip_header: bool = False) -> List[Dict[str, Any]]:
        """
        Read CSV file and return list of dictionaries

        Args:
            filename: CSV filename (relative to base_path)
            skip_header: If True, skip the header row

        Returns:
            List of dictionaries with column names as keys
        """
        filepath = self.base_path / filename

        if not filepath.exists():
            console.print(f"[yellow]Warning: CSV file not found: {filepath}[/yellow]")
            return []

        try:
            with open(filepath, 'r', newline='', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                data = list(reader)

                if skip_header and data:
                    data = data[1:]

                console.print(f"[green]Read {len(data)} rows from {filename}[/green]")
                return data

        except Exception as e:
            console.print(f"[red]Error reading {filename}: {str(e)}[/red]")
            return []

    def write_csv(self, filename: str, data: List[Dict[str, Any]],
                  mode: str = 'w', create_backup: bool = True) -> bool:
        """
        Write data to CSV file

        Args:
            filename: CSV filename (relative to base_path)
            data: List of dictionaries to write
            mode: 'w' for write (overwrite), 'a' for append
            create_backup: If True, backup existing file before overwriting

        Returns:
            True if successful, False otherwise
        """
        if not data:
            console.print(f"[yellow]Warning: No data to write to {filename}[/yellow]")
            return False

        filepath = self.base_path / filename

        # Create backup if file exists and we're overwriting
        if create_backup and mode == 'w' and filepath.exists():
            backup_path = filepath.with_suffix(f'.backup_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv')
            filepath.rename(backup_path)
            console.print(f"[blue]ℹ[/blue] Backup created: {backup_path.name}")

        try:
            fieldnames = list(data[0].keys())

            with open(filepath, mode, newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=fieldnames)

                # Write header only if creating new file or overwriting
                if mode == 'w' or (mode == 'a' and not filepath.exists()):
                    writer.writeheader()

                writer.writerows(data)

            console.print(f"[green]Wrote {len(data)} rows to {filename}[/green]")
            return True

        except Exception as e:
            console.print(f"[red]Error writing {filename}: {str(e)}[/red]")
            return False

    def append_row(self, filename: str, row: Dict[str, Any]) -> bool:
        """
        Append a single row to CSV file

        Args:
            filename: CSV filename (relative to base_path)
            row: Dictionary representing the row to append

        Returns:
            True if successful, False otherwise
        """
        filepath = self.base_path / filename

        try:
            file_exists = filepath.exists()

            with open(filepath, 'a', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=row.keys())

                # Write header if file doesn't exist
                if not file_exists:
                    writer.writeheader()

                writer.writerow(row)

            console.print(f"[green]Appended row to {filename}[/green]")
            return True

        except Exception as e:
            console.print(f"[red]Error appending to {filename}: {str(e)}[/red]")
            return False

    def update_row(self, filename: str, row_id: str, id_column: str,
                   updates: Dict[str, Any]) -> bool:
        """
        Update specific fields in a row identified by ID

        Args:
            filename: CSV filename (relative to base_path)
            row_id: ID value to match
            id_column: Column name containing IDs
            updates: Dictionary of field updates

        Returns:
            True if successful, False otherwise
        """
        data = self.read_csv(filename)

        if not data:
            return False

        updated = False
        for row in data:
            if row.get(id_column) == row_id:
                row.update(updates)
                updated = True
                break

        if updated:
            return self.write_csv(filename, data, mode='w', create_backup=True)
        else:
            console.print(f"[yellow]Warning: Row with {id_column}={row_id} not found in {filename}[/yellow]")
            return False

    def delete_row(self, filename: str, row_id: str, id_column: str) -> bool:
        """
        Delete a row identified by ID

        Args:
            filename: CSV filename (relative to base_path)
            row_id: ID value to match
            id_column: Column name containing IDs

        Returns:
            True if successful, False otherwise
        """
        data = self.read_csv(filename)

        if not data:
            return False

        original_count = len(data)
        data = [row for row in data if row.get(id_column) != row_id]

        if len(data) < original_count:
            return self.write_csv(filename, data, mode='w', create_backup=True)
        else:
            console.print(f"[yellow]Warning: Row with {id_column}={row_id} not found in {filename}[/yellow]")
            return False

    def query_rows(self, filename: str, filters: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Query rows matching filter criteria

        Args:
            filename: CSV filename (relative to base_path)
            filters: Dictionary of column:value filters (AND logic)

        Returns:
            List of matching rows
        """
        data = self.read_csv(filename)

        if not filters:
            return data

        results = []
        for row in data:
            match = True
            for key, value in filters.items():
                if row.get(key) != value:
                    match = False
                    break
            if match:
                results.append(row)

        console.print(f"[green]Found {len(results)} matching rows in {filename}[/green]")
        return results

    def get_column_values(self, filename: str, column: str, unique: bool = False) -> List[Any]:
        """
        Extract all values from a specific column

        Args:
            filename: CSV filename (relative to base_path)
            column: Column name
            unique: If True, return only unique values

        Returns:
            List of column values
        """
        data = self.read_csv(filename)
        values = [row.get(column) for row in data if column in row]

        if unique:
            values = list(set(values))

        return values

    def validate_file_exists(self, filename: str) -> bool:
        """Check if CSV file exists"""
        filepath = self.base_path / filename
        return filepath.exists()

    def get_row_count(self, filename: str) -> int:
        """Get number of rows in CSV (excluding header)"""
        data = self.read_csv(filename)
        return len(data)

    def export_to_dict(self, filename: str, key_column: str) -> Dict[str, Dict[str, Any]]:
        """
        Export CSV to dictionary indexed by key column

        Args:
            filename: CSV filename (relative to base_path)
            key_column: Column to use as dictionary keys

        Returns:
            Dictionary with key_column values as keys
        """
        data = self.read_csv(filename)
        return {row[key_column]: row for row in data if key_column in row}

    def filter_rows(self, filename: str, filters: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Filter rows with support for simple conditions and comparison operators

        Args:
            filename: CSV filename (relative to base_path)
            filters: Dictionary of filters where values can be:
                - Simple values: exact match
                - Dicts with operators: {"gt": "10"}, {"lt": "20"}, {"gte": "15"}, {"lte": "25"},
                                        {"contains": "text"}, {"startswith": "prefix"}

        Returns:
            List of matching rows
        """
        data = self.read_csv(filename)

        if not filters:
            return data

        results = []
        for row in data:
            match = True
            for key, filter_value in filters.items():
                if key not in row:
                    match = False
                    break

                row_value = row[key]

                # Handle operator-based filters
                if isinstance(filter_value, dict):
                    for operator, compare_value in filter_value.items():
                        try:
                            if operator == "gt":
                                if not (float(row_value) > float(compare_value)):
                                    match = False
                            elif operator == "gte":
                                if not (float(row_value) >= float(compare_value)):
                                    match = False
                            elif operator == "lt":
                                if not (float(row_value) < float(compare_value)):
                                    match = False
                            elif operator == "lte":
                                if not (float(row_value) <= float(compare_value)):
                                    match = False
                            elif operator == "contains":
                                if compare_value not in row_value:
                                    match = False
                            elif operator == "startswith":
                                if not row_value.startswith(compare_value):
                                    match = False
                            elif operator == "endswith":
                                if not row_value.endswith(compare_value):
                                    match = False
                            elif operator == "ne":
                                if row_value == compare_value:
                                    match = False
                        except (ValueError, TypeError):
                            # If conversion fails, try string comparison
                            if operator == "gt" or operator == "lt":
                                match = False
                    if not match:
                        break
                else:
                    # Simple exact match
                    if row_value != filter_value:
                        match = False
                        break

            if match:
                results.append(row)

        console.print(f"[green]Filtered to {len(results)} matching rows in {filename}[/green]")
        return results
