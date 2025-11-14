#!/usr/bin/env python3
"""
Repository Reorganization Script
Moves files according to REPOSITORY-REORGANIZATION-PLAN.md
"""

import os
import shutil
from pathlib import Path
from datetime import datetime

class RepositoryReorganizer:
    def __init__(self, dry_run=False):
        self.root = Path(__file__).parent.parent
        self.dry_run = dry_run
        self.moves = []

    def move_file(self, source, destination, description=""):
        """Move a file from source to destination."""
        source_path = self.root / source
        dest_path = self.root / destination

        if not source_path.exists():
            print(f"[SKIP] Source not found: {source}")
            return False

        # Create destination directory if it doesn't exist
        dest_path.parent.mkdir(parents=True, exist_ok=True)

        if self.dry_run:
            print(f"[DRY-RUN] Would move: {source} -> {destination}")
            return True
        else:
            try:
                shutil.move(str(source_path), str(dest_path))
                print(f"[OK] Moved: {source} -> {destination}")
                self.moves.append((source, destination, description))
                return True
            except Exception as e:
                print(f"[ERROR] Failed to move {source}: {e}")
                return False

    def phase_4_move_agent_configs(self):
        """Phase 4: Move agent configs to governance/agents/"""
        print("\n" + "="*80)
        print("PHASE 4: Moving Agent Configs to governance/agents/")
        print("="*80)

        moves = [
            ("CHATGPT-CODEX-PROMPT.md", "governance/agents/codex-config.md", "Agent config"),
            ("CURSOR-AI-PROMPT.md", "governance/agents/cursor-ai-config.md", "Agent config"),
            ("CODEX-CURSOR-HANDOFF-PROMPT.md", "governance/agents/codex-cursor-handoff.md", "Handoff protocol"),
            ("CLAUDE.md", "governance/agents/claude-code-config.md", "Agent config"),
            (".orchestration/AGENT-OWNERSHIP.yaml", "governance/AGENT-OWNERSHIP.yaml", "Ownership map"),
            (".orchestration/AGENT-SESSION-STATE.yaml", "governance/AGENT-SESSION-STATE.yaml", "Session state"),
        ]

        for source, dest, desc in moves:
            self.move_file(source, dest, desc)

    def phase_5_move_setup_guides(self):
        """Phase 5: Move setup guides to operations/setup/"""
        print("\n" + "="*80)
        print("PHASE 5: Moving Setup Guides to operations/setup/")
        print("="*80)

        moves = [
            ("AWS_BEDROCK_SETUP_GUIDE.md", "operations/setup/aws-bedrock-setup.md", "Setup guide"),
            ("GITHUB-SETUP.md", "operations/setup/github-setup.md", "Setup guide"),
            ("LOCAL_DEV_GUIDE.md", "operations/setup/local-dev-guide.md", "Dev guide"),
            ("QUICK_START.md", "operations/setup/quick-start.md", "Quick start"),
        ]

        for source, dest, desc in moves:
            self.move_file(source, dest, desc)

    def phase_6_archive_session_reports(self):
        """Phase 6: Archive session reports to docs/sessions/archive/"""
        print("\n" + "="*80)
        print("PHASE 6: Archiving Session Reports")
        print("="*80)

        # Root-level session reports
        session_reports_2025_11_04 = [
            ("COMPLETION_SUMMARY.md", "docs/sessions/archive/2025-11-04/completion-summary.md"),
            ("CURSOR_WORK_ASSESSMENT.md", "docs/sessions/archive/2025-11-04/cursor-work-assessment.md"),
            ("CURSOR-AI-STATUS-REPORT.md", "docs/sessions/archive/2025-11-04/cursor-ai-status-report.md"),
            ("HANDOFF_TO_CURSOR.md", "docs/sessions/archive/2025-11-04/handoff-to-cursor.md"),
        ]

        session_reports_2025_11_05 = [
            ("2025-11-05-cme-state-requirements-session.md", "docs/sessions/archive/2025-11-05/cme-state-requirements-session.md"),
            ("AI-UPLOAD-SUMMARY.md", "docs/sessions/archive/2025-11-05/ai-upload-summary.md"),
            ("CALENDAR_TESTING_SUMMARY.md", "docs/sessions/archive/2025-11-05/calendar-testing-summary.md"),
            ("CURSOR_AI_CALENDAR_INVESTIGATION_REPORT.md", "docs/sessions/archive/2025-11-05/cursor-ai-calendar-investigation-report.md"),
            ("CURSOR_AI_CALENDAR_VERIFICATION_REPORT.md", "docs/sessions/archive/2025-11-05/cursor-ai-calendar-verification-report.md"),
            ("DOCUMENT_PARSER_DIAGNOSTIC.md", "docs/sessions/archive/2025-11-05/document-parser-diagnostic.md"),
            ("DOCUMENTATION-SUMMARY.md", "docs/sessions/archive/2025-11-05/documentation-summary.md"),
            ("FIXED_AND_WORKING.md", "docs/sessions/archive/2025-11-05/fixed-and-working.md"),
            ("FRONTEND_TEST_STATUS.md", "docs/sessions/archive/2025-11-05/frontend-test-status.md"),
            ("INTEGRATION_TEST_RESULTS.md", "docs/sessions/archive/2025-11-05/integration-test-results.md"),
            ("PARSER_STATUS_UPDATE.md", "docs/sessions/archive/2025-11-05/parser-status-update.md"),
            ("PROMPT_REFINEMENT_FINDINGS.md", "docs/sessions/archive/2025-11-05/prompt-refinement-findings.md"),
            ("SERVERS_RUNNING.md", "docs/sessions/archive/2025-11-05/servers-running.md"),
            ("TEST_REPORT_2025-11-05.md", "docs/sessions/archive/2025-11-05/test-report-2025-11-05.md"),
            ("VITEST-FIX-SUMMARY.md", "docs/sessions/archive/2025-11-05/vitest-fix-summary.md"),
        ]

        # Completed tasks
        completed_tasks = [
            ("ANTHROPIC_USE_CASE_SUBMISSION.md", "docs/sessions/archive/completed-tasks/anthropic-use-case-submission.md"),
            ("CLAUDE_MODEL_COMPARISON.md", "docs/sessions/archive/completed-tasks/claude-model-comparison.md"),
            ("ENABLE_BEDROCK_MODEL_ACCESS.md", "docs/sessions/archive/completed-tasks/enable-bedrock-model-access.md"),
            ("SUBMIT_USE_CASE_NOW.md", "docs/sessions/archive/completed-tasks/submit-use-case-now.md"),
            ("TASK_COMPLETE_AWS_BEDROCK.md", "docs/sessions/archive/completed-tasks/task-complete-aws-bedrock.md"),
        ]

        # .orchestration session files
        orchestration_sessions = [
            (".orchestration/AI-UPDATE-STANDARDS-PROMPT-2025-11-05.md", "docs/sessions/archive/2025-11-05/ai-update-standards-prompt.md"),
            (".orchestration/CI-CD-REVIEW.md", "docs/sessions/archive/2025-11-05/ci-cd-review.md"),
            (".orchestration/ISSUE-005-CURSOR-FALSE-POSITIVE.md", "docs/sessions/archive/2025-11-05/issue-005-cursor-false-positive.md"),
            (".orchestration/PARALLEL-WORK-PROMPTS.md", "docs/sessions/archive/2025-11-05/parallel-work-prompts.md"),
            (".orchestration/SCHEMA-COMPARISON.md", "docs/sessions/archive/2025-11-05/schema-comparison.md"),
            (".orchestration/SCHEMA-RESEARCH-COMPARISON.md", "docs/sessions/archive/2025-11-05/schema-research-comparison.md"),
            (".orchestration/SESSION-OPTIMIZATION-SUMMARY.md", "docs/sessions/archive/2025-11-05/session-optimization-summary.md"),
            (".orchestration/TESTING-SESSION-LOG.md", "docs/sessions/archive/2025-11-05/testing-session-log.md"),
            (".orchestration/LOCK_CLEANUP_BATCH_UPDATE.md", "docs/sessions/archive/2025-11-06/lock-cleanup-batch-update.md"),
            (".orchestration/MIGRATION-LOG.md", "docs/sessions/archive/2025-11-06/migration-log.md"),
        ]

        # Active sessions (move to docs/sessions/)
        active_sessions = [
            (".orchestration/SESSION-2025-11-05-ADMIN-DASHBOARD.md", "docs/sessions/2025-11-05-admin-dashboard.md"),
            (".orchestration/TEST_SESSION_UPLOAD_API_2025-11-05.md", "docs/sessions/2025-11-05-upload-api-test.md"),
        ]

        all_moves = session_reports_2025_11_04 + session_reports_2025_11_05 + completed_tasks + orchestration_sessions + active_sessions

        for source, dest in all_moves:
            self.move_file(source, dest, "Session archive")

    def phase_7_move_docs(self):
        """Phase 7: Move miscellaneous docs"""
        print("\n" + "="*80)
        print("PHASE 7: Moving Miscellaneous Documentation")
        print("="*80)

        moves = [
            ("BEST-PRACTICES-SUMMARY.md", "docs/planning/12-BEST-PRACTICES-SUMMARY.md", "Planning doc"),
            ("WEEK-1-KICKOFF.md", "docs/planning/13-WEEK-1-KICKOFF.md", "Planning doc"),
            (".orchestration/LESSON-009-DOCUMENTATION-DRIFT.md", "docs/planning/LESSON-009-documentation-drift.md", "Lesson learned"),
            (".orchestration/SESSION-MANAGEMENT-GUIDE.md", "operations/runbooks/session-management.md", "Runbook"),
            ("INTEGRATION_TESTING_GUIDE.md", "docs/testing/integration-testing-guide.md", "Testing doc"),
            ("TESTING-QUICK-REFERENCE.md", "docs/testing/quick-reference.md", "Testing doc"),
            (".orchestration/TESTING_QUICKREF_FASTAPI.md", "docs/testing/fastapi-quick-reference.md", "Testing doc"),
        ]

        for source, dest, desc in moves:
            self.move_file(source, dest, desc)

    def phase_8_cleanup_temp(self):
        """Phase 8: Move temp directories"""
        print("\n" + "="*80)
        print("PHASE 8: Cleaning Up Temp Directories")
        print("="*80)

        moves = [
            ("tmp", "archive/tmp", "Temp files"),
            ("TEMP", "archive/TEMP", "Temp files"),
        ]

        for source, dest, desc in moves:
            source_path = self.root / source
            if source_path.exists():
                self.move_file(source, dest, desc)

    def generate_summary(self):
        """Generate summary of all moves."""
        print("\n" + "="*80)
        print("REORGANIZATION SUMMARY")
        print("="*80)
        print(f"Total files moved: {len(self.moves)}")
        print(f"Dry run: {self.dry_run}")

        if self.moves:
            print("\nFiles moved by category:")
            categories = {}
            for source, dest, desc in self.moves:
                categories[desc] = categories.get(desc, 0) + 1

            for category, count in sorted(categories.items()):
                print(f"  {category}: {count}")

    def run_all_phases(self):
        """Run all reorganization phases."""
        print("="*80)
        print("REPOSITORY REORGANIZATION")
        print(f"Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"Dry Run: {self.dry_run}")
        print("="*80)

        self.phase_4_move_agent_configs()
        self.phase_5_move_setup_guides()
        self.phase_6_archive_session_reports()
        self.phase_7_move_docs()
        self.phase_8_cleanup_temp()

        self.generate_summary()

def main():
    import argparse
    parser = argparse.ArgumentParser(description='Reorganize repository structure')
    parser.add_argument('--dry-run', action='store_true', help='Show what would be done without doing it')
    parser.add_argument('--execute', action='store_true', help='Actually perform the reorganization')

    args = parser.parse_args()

    if not args.execute and not args.dry_run:
        print("Please use --dry-run or --execute")
        parser.print_help()
        return

    reorganizer = RepositoryReorganizer(dry_run=args.dry_run)
    reorganizer.run_all_phases()

if __name__ == '__main__':
    main()
