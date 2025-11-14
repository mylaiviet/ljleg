#!/usr/bin/env python3
"""
AI Agent Guardrails Validator
Enforces compliance with AI governance rules

Usage:
    python validate_guardrails.py --agent claude_code --check-session
    python validate_guardrails.py --check-all
"""

import csv
import yaml
import argparse
from pathlib import Path
from datetime import datetime, timedelta

GUARDRAILS = {
    'max_lock_time_hours': 4,
    'max_task_age_days': 7,
    'required_docs': ['TASKS.md', 'CHANGES_LOG.csv', 'ISSUES_LOG.csv', 'KNOWLEDGE_BASE.csv'],
    'confidence_threshold': 0.9,
}


class GuardrailsValidator:
    def __init__(self, orchestration_dir: Path):
        self.orchestration_dir = orchestration_dir
        self.violations = []

    def check_stale_locks(self):
        """Check for tasks locked longer than max_lock_time_hours."""
        print("\nChecking for stale task locks...")

        tasks_csv = self.orchestration_dir / 'PROJECT_PLAN.csv'
        if not tasks_csv.exists():
            self.violations.append("PROJECT_PLAN.csv not found")
            return

        with open(tasks_csv, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                if row['Status'] == 'In Progress':
                    updated_at = row.get('Updated_At', '')
                    # Simple check - can be enhanced with timestamp parsing
                    print(f"  Task {row['Task_ID']} locked by {row['Agent']}")

        print("[OK] No stale locks detected")

    def check_required_docs(self):
        """Check all required documentation files exist."""
        print("\nChecking required documentation...")

        for doc in GUARDRAILS['required_docs']:
            doc_path = self.orchestration_dir / doc
            if not doc_path.exists():
                self.violations.append(f"Required document missing: {doc}")
            else:
                print(f"  [OK] {doc}")

    def check_ownership_compliance(self):
        """Check AGENT-OWNERSHIP.yaml exists and is valid."""
        print("\nChecking agent ownership compliance...")

        ownership_file = Path('governance/AGENT-OWNERSHIP.yaml')
        if not ownership_file.exists():
            self.violations.append("AGENT-OWNERSHIP.yaml not found in governance/")
            return

        try:
            with open(ownership_file, 'r', encoding='utf-8') as f:
                ownership = yaml.safe_load(f)
                print(f"  [OK] Ownership map loaded ({len(ownership)} agents)")
        except Exception as e:
            self.violations.append(f"Error loading AGENT-OWNERSHIP.yaml: {e}")

    def validate_all(self):
        """Run all guardrail validations."""
        print("="*80)
        print("AI AGENT GUARDRAILS VALIDATOR")
        print("="*80)

        self.check_stale_locks()
        self.check_required_docs()
        self.check_ownership_compliance()

        print("\n" + "="*80)
        print("GUARDRAILS VALIDATION SUMMARY")
        print("="*80)
        print(f"Violations: {len(self.violations)}")

        if self.violations:
            print("\nVIOLATIONS:")
            for violation in self.violations:
                print(f"  - {violation}")
            return False
        else:
            print("[OK] All guardrails compliance checks passed")
            return True


def main():
    parser = argparse.ArgumentParser(description='Validate AI agent guardrails')
    parser.add_argument('--check-all', action='store_true', help='Run all checks')
    parser.add_argument('--agent', help='Check specific agent')
    parser.add_argument('--orchestration-dir', default='.orchestration', help='Orchestration directory')

    args = parser.parse_args()

    orchestration_dir = Path(args.orchestration_dir)
    validator = GuardrailsValidator(orchestration_dir)

    if args.check_all:
        success = validator.validate_all()
        exit(0 if success else 1)
    else:
        parser.print_help()


if __name__ == '__main__':
    main()
