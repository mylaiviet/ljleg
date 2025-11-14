#!/usr/bin/env python3
"""
CSV Integrity Validator
Checks referential integrity and orphaned references across orchestration CSV files
"""

import csv
from pathlib import Path
from typing import List, Dict, Set, Any, Tuple


# Define CSV files and their relationships
CSV_SCHEMAS = {
    'SESSIONS.csv': {
        'id_field': 'Session_ID',
        'required_fields': ['Session_ID', 'Start_DateTime', 'Status', 'Agent']
    },
    'PROJECT_PLAN.csv': {
        'id_field': 'Task_ID',
        'required_fields': ['Task_ID', 'Task_Name', 'Status', 'Agent'],
        'reference_fields': [('Dependencies', 'Task_ID')]
    },
    'ISSUES_LOG.csv': {
        'id_field': 'Issue_ID',
        'required_fields': ['Issue_ID', 'Title', 'Severity', 'Status'],
        'reference_fields': [('Session_ID', 'Session_ID')]
    },
    'KNOWLEDGE_BASE.csv': {
        'id_field': 'KB_ID',
        'required_fields': ['KB_ID', 'Title', 'Category']
    },
    'DEPLOYMENT_LOG.csv': {
        'id_field': 'Deployment_ID',
        'required_fields': ['Deployment_ID', 'Timestamp', 'Status']
    }
}


def check_duplicate_ids(csv_path: str, id_field: str) -> List[Dict[str, Any]]:
    """
    Check for duplicate IDs in a CSV file

    Args:
        csv_path: Path to CSV file
        id_field: Name of ID field to check

    Returns:
        list: List of duplicate ID violations
    """
    violations = []
    path_obj = Path(csv_path)

    if not path_obj.exists():
        return violations

    try:
        with open(csv_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            ids_seen = {}

            for row_num, row in enumerate(reader, start=2):
                row_id = row.get(id_field, '')
                if not row_id:
                    continue

                if row_id in ids_seen:
                    violations.append({
                        'type': 'duplicate_id',
                        'file': str(path_obj.name),
                        'id_field': id_field,
                        'id_value': row_id,
                        'rows': [ids_seen[row_id], row_num],
                        'message': f"Duplicate {id_field} '{row_id}' at rows {ids_seen[row_id]} and {row_num}"
                    })
                else:
                    ids_seen[row_id] = row_num

    except Exception as e:
        violations.append({
            'type': 'read_error',
            'file': str(path_obj.name),
            'message': f"Error reading CSV: {str(e)}"
        })

    return violations


def check_orphaned_references(
    source_csv: str,
    source_field: str,
    target_csv: str,
    target_field: str
) -> List[Dict[str, Any]]:
    """
    Check for orphaned references between CSV files

    Args:
        source_csv: Path to source CSV file
        source_field: Field name containing reference
        target_csv: Path to target CSV file
        target_field: Field name being referenced

    Returns:
        list: List of orphaned reference violations
    """
    violations = []
    source_path = Path(source_csv)
    target_path = Path(target_csv)

    if not source_path.exists() or not target_path.exists():
        return violations

    try:
        # Read target IDs
        target_ids = set()
        with open(target_csv, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                target_id = row.get(target_field, '')
                if target_id:
                    target_ids.add(target_id)

        # Check source references
        with open(source_csv, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row_num, row in enumerate(reader, start=2):
                ref_value = row.get(source_field, '')
                if not ref_value or ref_value.lower() in ['none', 'null', '']:
                    continue

                # Handle comma-separated references (like Dependencies)
                refs = [r.strip() for r in ref_value.split(',')]

                for ref in refs:
                    if ref and ref not in target_ids and ref.lower() not in ['none', 'null']:
                        violations.append({
                            'type': 'orphaned_reference',
                            'source_file': str(source_path.name),
                            'source_field': source_field,
                            'target_file': str(target_path.name),
                            'target_field': target_field,
                            'orphaned_value': ref,
                            'row': row_num,
                            'message': f"Orphaned {source_field} '{ref}' at row {row_num} - not found in {target_path.name}"
                        })

    except Exception as e:
        violations.append({
            'type': 'reference_check_error',
            'message': f"Error checking references: {str(e)}"
        })

    return violations


def validate_csv_schema(csv_path: str, required_fields: List[str]) -> List[Dict[str, Any]]:
    """
    Validate CSV has required fields

    Args:
        csv_path: Path to CSV file
        required_fields: List of required field names

    Returns:
        list: List of schema violations
    """
    violations = []
    path_obj = Path(csv_path)

    if not path_obj.exists():
        violations.append({
            'type': 'missing_file',
            'file': str(path_obj.name),
            'message': f"CSV file does not exist: {csv_path}"
        })
        return violations

    try:
        with open(csv_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            actual_fields = set(reader.fieldnames or [])
            required = set(required_fields)
            missing = required - actual_fields

            for field in missing:
                violations.append({
                    'type': 'missing_field',
                    'file': str(path_obj.name),
                    'field': field,
                    'message': f"Required field '{field}' missing in {path_obj.name}"
                })

    except Exception as e:
        violations.append({
            'type': 'schema_check_error',
            'file': str(path_obj.name),
            'message': f"Error validating schema: {str(e)}"
        })

    return violations


def check_referential_integrity() -> List[Dict[str, Any]]:
    """
    Check referential integrity across all orchestration CSV files

    Returns:
        list: List of all integrity violations found
    """
    violations = []
    orch_dir = Path('.orchestration')

    if not orch_dir.exists():
        return [{
            'type': 'missing_directory',
            'message': '.orchestration directory does not exist'
        }]

    # Check each CSV file
    for csv_name, schema in CSV_SCHEMAS.items():
        csv_path = orch_dir / csv_name

        if not csv_path.exists():
            continue

        # Check for duplicate IDs
        id_field = schema.get('id_field')
        if id_field:
            dup_violations = check_duplicate_ids(str(csv_path), id_field)
            violations.extend(dup_violations)

        # Check schema
        required_fields = schema.get('required_fields', [])
        if required_fields:
            schema_violations = validate_csv_schema(str(csv_path), required_fields)
            violations.extend(schema_violations)

        # Check orphaned references
        reference_fields = schema.get('reference_fields', [])
        for ref_field, target_id_field in reference_fields:
            # Find target CSV by id_field
            target_csv = None
            for target_name, target_schema in CSV_SCHEMAS.items():
                if target_schema.get('id_field') == target_id_field:
                    target_csv = str(orch_dir / target_name)
                    break

            if target_csv:
                ref_violations = check_orphaned_references(
                    str(csv_path),
                    ref_field,
                    target_csv,
                    target_id_field
                )
                violations.extend(ref_violations)

    return violations


def generate_integrity_report() -> Dict[str, Any]:
    """
    Generate comprehensive integrity report

    Returns:
        dict: {
            'summary': {'total_violations': int, 'by_type': dict},
            'violations': list,
            'timestamp': str
        }
    """
    from datetime import datetime, timezone

    violations = check_referential_integrity()

    # Summarize by type
    by_type = {}
    for violation in violations:
        vtype = violation.get('type', 'unknown')
        by_type[vtype] = by_type.get(vtype, 0) + 1

    report = {
        'summary': {
            'total_violations': len(violations),
            'by_type': by_type,
            'status': 'clean' if len(violations) == 0 else 'violations_found'
        },
        'violations': violations,
        'timestamp': datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')
    }

    return report


if __name__ == '__main__':
    # Quick test
    print("CSV Integrity Validator module loaded successfully")
    report = generate_integrity_report()
    print(f"Integrity Check: {report['summary']['status']}")
    print(f"Total violations: {report['summary']['total_violations']}")
    if report['violations']:
        print("\nViolations found:")
        for v in report['violations'][:5]:  # Show first 5
            print(f"  - {v.get('type')}: {v.get('message')}")
