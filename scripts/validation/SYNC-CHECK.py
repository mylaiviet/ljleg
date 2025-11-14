#!/usr/bin/env python3
"""
SYNC-CHECK.py
Validates task/file integrity and synchronization across orchestration system

Usage:
    python SYNC-CHECK.py --check-refs
    python SYNC-CHECK.py --check-all
"""

import csv
import argparse
from pathlib import Path
from collections import defaultdict

class SyncChecker:
    def __init__(self, orchestration_dir: Path, root_dir: Path):
        self.orchestration_dir = orchestration_dir
        self.root_dir = root_dir
        self.issues = []

    def check_task_references(self):
        """Verify all Task_IDs are referenced correctly."""
        print("\nChecking Task ID references...")

        # Load all tasks
        tasks_csv = self.orchestration_dir / 'PROJECT_PLAN.csv'
        if not tasks_csv.exists():
            self.issues.append("PROJECT_PLAN.csv not found")
            return

        task_ids = {}
        with open(tasks_csv, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                task_ids[row['Task_ID']] = row

        print(f"  Loaded {len(task_ids)} tasks")

        # Check dependencies
        for task_id, task in task_ids.items():
            deps = task.get('Dependencies', 'None')
            if deps and deps != 'None':
                # Extract task IDs from dependencies (simple regex would be better)
                for dep_id in deps.split(','):
                    dep_id = dep_id.strip().split()[0]  # Get first word
                    if '-' in dep_id and dep_id not in task_ids:
                        self.issues.append(f"Task {task_id} depends on non-existent {dep_id}")

        print("[OK] Task references checked")

    def check_file_integrity(self):
        """Check that key files exist in expected locations."""
        print("\nChecking file integrity...")

        required_files = [
            '.orchestration/TASKS.md',
            '.orchestration/PROJECT_PLAN.csv',
            '.orchestration/ISSUES_LOG.csv',
            '.orchestration/CHANGES_LOG.csv',
            '.orchestration/KNOWLEDGE_BASE.csv',
            'governance/AGENT-OWNERSHIP.yaml',
            'README.md',
        ]

        for filepath in required_files:
            full_path = self.root_dir / filepath
            if not full_path.exists():
                self.issues.append(f"Required file missing: {filepath}")
            else:
                print(f"  [OK] {filepath}")

        print("[OK] File integrity checked")

    def check_csv_md_sync(self):
        """Check that CSV and MD files are in sync."""
        print("\nChecking CSV/MD synchronization...")

        # Compare PROJECT_PLAN.csv row count with TASKS.md task count
        tasks_csv = self.orchestration_dir / 'PROJECT_PLAN.csv'
        tasks_md = self.orchestration_dir / 'TASKS.md'

        if tasks_csv.exists() and tasks_md.exists():
            with open(tasks_csv, 'r', encoding='utf-8') as f:
                csv_count = sum(1 for _ in csv.DictReader(f))

            with open(tasks_md, 'r', encoding='utf-8') as f:
                md_count = sum(1 for line in f if line.startswith('###') and '-' in line and ':' in line)

            if csv_count != md_count:
                self.issues.append(
                    f"Task count mismatch: CSV={csv_count}, MD={md_count}. "
                    "Run md_to_csv_converter.py to re-sync."
                )
            else:
                print(f"  [OK] {csv_count} tasks in sync between CSV and MD")

        print("[OK] CSV/MD sync checked")

    def check_all(self):
        """Run all sync checks."""
        print("="*80)
        print("SYNC-CHECK: Task/File Integrity Validator")
        print("="*80)

        self.check_task_references()
        self.check_file_integrity()
        self.check_csv_md_sync()

        print("\n" + "="*80)
        print("SYNC-CHECK SUMMARY")
        print("="*80)
        print(f"Issues: {len(self.issues)}")

        if self.issues:
            print("\nISSUES FOUND:")
            for issue in self.issues:
                print(f"  - {issue}")
            return False
        else:
            print("[OK] All sync checks passed")
            return True


def main():
    parser = argparse.ArgumentParser(description='Check orchestration sync integrity')
    parser.add_argument('--check-all', action='store_true', help='Run all checks')
    parser.add_argument('--check-refs', action='store_true', help='Check task references only')
    parser.add_argument('--orchestration-dir', default='.orchestration', help='Orchestration directory')
    parser.add_argument('--root-dir', default='.', help='Repository root directory')

    args = parser.parse_args()

    orchestration_dir = Path(args.orchestration_dir)
    root_dir = Path(args.root_dir)
    checker = SyncChecker(orchestration_dir, root_dir)

    if args.check_all or args.check_refs:
        success = checker.check_all()
        exit(0 if success else 1)
    else:
        parser.print_help()


if __name__ == '__main__':
    main()
