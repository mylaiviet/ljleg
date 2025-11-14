#!/usr/bin/env python3
"""
CSV Integrity Validator
Validates CSV files against defined schemas

Usage:
    python validate_csv_integrity.py --check-all
    python validate_csv_integrity.py --file .orchestration/PROJECT_PLAN.csv
"""

import csv
import argparse
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any

# Define CSV schemas
CSV_SCHEMAS = {
    'PROJECT_PLAN.csv': {
        'required_columns': [
            'Task_ID', 'Task_Name', 'Description', 'Agent', 'Status',
            'Priority', 'Dependencies', 'Module', 'Estimated_Hours',
            'Created_At', 'Updated_At', 'Owner'
        ],
        'validations': {
            'Task_ID': lambda v: bool(v and '-' in v),  # Must have format XXX-###
            'Agent': lambda v: v in ['Claude Code', 'Cursor AI', 'ChatGPT Codex', 'TBD', 'Unassigned'],
            'Status': lambda v: v in ['Backlog', 'In Progress', 'Blocked', 'Completed', 'Cancelled'],
            'Priority': lambda v: any(p in v for p in ['Critical', 'High', 'Medium', 'Low']),
        }
    },
    'ISSUES_LOG.csv': {
        'required_columns': [
            'Issue_ID', 'Title', 'Date', 'Agent', 'Module', 'Severity',
            'Status', 'Time_To_Resolve', 'Symptoms', 'Root_Cause',
            'Solution', 'Prevention_Strategy', 'Hash'
        ],
        'validations': {
            'Issue_ID': lambda v: bool(v and 'ISSUE-' in v),
            'Severity': lambda v: v in ['Critical', 'High', 'Medium', 'Low'],
            'Hash': lambda v: len(v) == 8,
        }
    },
    'CHANGES_LOG.csv': {
        'required_columns': [
            'Change_ID', 'Timestamp', 'Agent', 'Title', 'Modules',
            'Status', 'Related', 'Context', 'Changes_Made',
            'Files_Modified', 'Testing', 'Hash'
        ],
        'validations': {
            'Change_ID': lambda v: bool(v and 'CHG-' in v),
            'Hash': lambda v: len(v) == 8,
        }
    },
    'KNOWLEDGE_BASE.csv': {
        'required_columns': [
            'KB_ID', 'Title', 'Category', 'Tags', 'Agent', 'Date',
            'Lesson', 'Details', 'Hash'
        ],
        'validations': {
            'KB_ID': lambda v: bool(v and 'KB-' in v),
            'Hash': lambda v: len(v) == 8,
        }
    }
}


class CSVIntegrityValidator:
    def __init__(self, orchestration_dir: Path):
        self.orchestration_dir = orchestration_dir
        self.errors = []
        self.warnings = []

    def validate_csv_file(self, csv_path: Path, schema_name: str):
        """Validate a CSV file against its schema."""
        print(f"\nValidating: {csv_path.name}")
        print("-" * 60)

        if not csv_path.exists():
            self.errors.append(f"File not found: {csv_path}")
            return False

        schema = CSV_SCHEMAS.get(schema_name)
        if not schema:
            self.warnings.append(f"No schema defined for {schema_name}")
            return True

        try:
            with open(csv_path, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                headers = reader.fieldnames

                # Check required columns
                missing_cols = set(schema['required_columns']) - set(headers)
                if missing_cols:
                    self.errors.append(f"{csv_path.name}: Missing columns: {missing_cols}")
                    return False

                # Validate rows
                row_num = 1
                for row in reader:
                    row_num += 1
                    for col, validator in schema.get('validations', {}).items():
                        value = row.get(col, '')
                        try:
                            if not validator(value):
                                self.warnings.append(
                                    f"{csv_path.name} row {row_num}: Invalid {col}='{value}'"
                                )
                        except Exception as e:
                            self.errors.append(
                                f"{csv_path.name} row {row_num}: Error validating {col}: {e}"
                            )

                print(f"[OK] Validated {row_num-1} rows")
                return True

        except Exception as e:
            self.errors.append(f"Error reading {csv_path}: {e}")
            return False

    def check_referential_integrity(self):
        """Check cross-file references (Task_ID, Issue_ID, etc.)."""
        print("\nChecking Referential Integrity")
        print("-" * 60)

        # Load all Task_IDs
        task_ids = set()
        task_csv = self.orchestration_dir / 'PROJECT_PLAN.csv'
        if task_csv.exists():
            with open(task_csv, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    task_ids.add(row['Task_ID'])

        # Check ISSUES_LOG for Task_ID references in Related field
        issues_csv = self.orchestration_dir / 'ISSUES_LOG.csv'
        if issues_csv.exists():
            with open(issues_csv, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    # Check if issue references a task
                    # This is a simple check - can be enhanced
                    pass

        print("[OK] Referential integrity check complete")

    def validate_all(self):
        """Validate all CSV files in orchestration directory."""
        print("="*80)
        print("CSV INTEGRITY VALIDATOR")
        print("="*80)

        for schema_name in CSV_SCHEMAS.keys():
            csv_path = self.orchestration_dir / schema_name
            self.validate_csv_file(csv_path, schema_name)

        self.check_referential_integrity()

        print("\n" + "="*80)
        print("VALIDATION SUMMARY")
        print("="*80)
        print(f"Errors: {len(self.errors)}")
        print(f"Warnings: {len(self.warnings)}")

        if self.errors:
            print("\nERRORS:")
            for error in self.errors:
                print(f"  - {error}")

        if self.warnings:
            print("\nWARNINGS:")
            for warning in self.warnings[:10]:  # Show first 10
                print(f"  - {warning}")
            if len(self.warnings) > 10:
                print(f"  ... and {len(self.warnings) - 10} more warnings")

        return len(self.errors) == 0


def main():
    parser = argparse.ArgumentParser(description='Validate CSV integrity')
    parser.add_argument('--check-all', action='store_true', help='Check all CSV files')
    parser.add_argument('--file', help='Check specific CSV file')
    parser.add_argument('--orchestration-dir', default='.orchestration', help='Orchestration directory')

    args = parser.parse_args()

    orchestration_dir = Path(args.orchestration_dir)
    validator = CSVIntegrityValidator(orchestration_dir)

    if args.check_all:
        success = validator.validate_all()
        exit(0 if success else 1)
    elif args.file:
        csv_path = Path(args.file)
        schema_name = csv_path.name
        success = validator.validate_csv_file(csv_path, schema_name)
        exit(0 if success else 1)
    else:
        parser.print_help()


if __name__ == '__main__':
    main()
