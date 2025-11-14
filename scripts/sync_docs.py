#!/usr/bin/env python3
"""
Cross-Platform Documentation Synchronization Script
Ensures shared markdown files stay synchronized across all project folders.

Uses symlinks when supported (Linux, macOS, Windows with Developer Mode).
Falls back to copies otherwise.

Usage:
    python scripts/sync_docs.py --sync-all
    python scripts/sync_docs.py --verify
    python scripts/sync_docs.py --log

Target projects: CredentialMate, KareMatch, PerlaHM
"""

import os
import sys
import shutil
import platform
import subprocess
from pathlib import Path
from datetime import datetime
import csv

# Source of truth: /docs/core/ (to be created)
SHARED_DOCS = [
    'AI_GUARDRAILS.md',
    'SESSION-START-PROTOCOL.md',
    'SESSION-END-PROTOCOL.md',
    'TESTING-GUIDE.md',
    'SECURITY-CHECKLIST.md',
    'CHANGE-DASHBOARD.md',
    'KNOWLEDGE_BASE.md',
    'OPERATIONS-HANDOFF.md',
]

# Project-specific docs (always copy, never link)
PROJECT_SPECIFIC_DOCS = [
    'CLAUDE.md',
    'LOCAL_DEV_GUIDE.md',
    'QUICK_START.md',
]

# Target repositories
TARGET_REPOS = [
    '/CredentialMate/docs/',
    '/KareMatch/docs/',
    '/PerlaHM/docs/',
]


class DocSyncer:
    def __init__(self, source_dir: Path, log_file: Path):
        self.source_dir = source_dir
        self.log_file = log_file
        self.operations = []
        self.os_type = platform.system()

    def can_create_symlinks(self):
        """Detect if symlinks are supported on this system."""
        if self.os_type in ['Linux', 'Darwin']:  # macOS is Darwin
            return True

        if self.os_type == 'Windows':
            # Check if Windows Developer Mode is enabled
            try:
                # Try creating a test symlink
                test_source = Path('test_symlink_source.tmp')
                test_link = Path('test_symlink_link.tmp')

                test_source.write_text('test')
                try:
                    os.symlink(str(test_source), str(test_link))
                    test_link.unlink()
                    test_source.unlink()
                    return True
                except OSError:
                    if test_source.exists():
                        test_source.unlink()
                    return False
            except Exception:
                return False

        return False

    def sync_file(self, filename: str, source_path: Path, target_path: Path, use_symlink: bool = True):
        """Sync a single file (symlink or copy)."""
        method = 'symlink' if use_symlink and self.can_create_symlinks() else 'copy'

        # Create target directory if doesn't exist
        target_path.parent.mkdir(parents=True, exist_ok=True)

        # Remove existing file/link if exists
        if target_path.exists() or target_path.is_symlink():
            target_path.unlink()

        try:
            if method == 'symlink':
                # Create relative symlink
                rel_source = os.path.relpath(source_path, target_path.parent)
                os.symlink(rel_source, target_path)
                status = 'SUCCESS'
            else:
                # Copy file
                shutil.copy2(source_path, target_path)
                status = 'SUCCESS'

            self.operations.append({
                'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S CST'),
                'file': filename,
                'method_used': method,
                'source_path': str(source_path),
                'target_path': str(target_path),
                'status': status,
                'agent': 'sync_docs.py'
            })

            print(f"[{method.upper()}] {filename} -> {target_path}")
            return True

        except Exception as e:
            self.operations.append({
                'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S CST'),
                'file': filename,
                'method_used': method,
                'source_path': str(source_path),
                'target_path': str(target_path),
                'status': f'FAILED: {e}',
                'agent': 'sync_docs.py'
            })
            print(f"[ERROR] Failed to sync {filename}: {e}")
            return False

    def sync_all(self):
        """Sync all shared documentation files."""
        print("="*80)
        print("CROSS-PLATFORM DOCUMENTATION SYNC")
        print("="*80)
        print(f"OS: {self.os_type}")
        print(f"Symlinks supported: {self.can_create_symlinks()}")
        print("="*80)

        # Sync shared docs (use symlinks if possible)
        for doc in SHARED_DOCS:
            source_path = self.source_dir / doc
            if not source_path.exists():
                print(f"[SKIP] Source not found: {doc}")
                continue

            for repo in TARGET_REPOS:
                target_path = Path(repo) / doc
                self.sync_file(doc, source_path, target_path, use_symlink=True)

        # Sync project-specific docs (always copy)
        for doc in PROJECT_SPECIFIC_DOCS:
            source_path = self.source_dir / doc
            if not source_path.exists():
                print(f"[SKIP] Source not found: {doc}")
                continue

            for repo in TARGET_REPOS:
                target_path = Path(repo) / doc
                self.sync_file(doc, source_path, target_path, use_symlink=False)

        print("\n" + "="*80)
        print("SYNC SUMMARY")
        print("="*80)

        symlinks = sum(1 for op in self.operations if op['method_used'] == 'symlink' and op['status'] == 'SUCCESS')
        copies = sum(1 for op in self.operations if op['method_used'] == 'copy' and op['status'] == 'SUCCESS')
        failures = sum(1 for op in self.operations if 'FAILED' in op['status'])

        print(f"Symlinks created: {symlinks}")
        print(f"Files copied: {copies}")
        print(f"Failures: {failures}")

        return failures == 0

    def write_log(self):
        """Write operations log to TASK_LOG.csv."""
        if not self.operations:
            print("No operations to log")
            return

        file_exists = self.log_file.exists()

        with open(self.log_file, 'a', newline='', encoding='utf-8') as f:
            fieldnames = ['timestamp', 'file', 'method_used', 'source_path', 'target_path', 'status', 'agent']
            writer = csv.DictWriter(f, fieldnames=fieldnames)

            if not file_exists:
                writer.writeheader()

            writer.writerows(self.operations)

        print(f"\nLogged {len(self.operations)} operations to {self.log_file}")

    def verify(self):
        """Verify all symlinks and copies are intact."""
        print("="*80)
        print("VERIFYING DOCUMENTATION SYNC")
        print("="*80)

        broken = []
        intact = []

        for doc in SHARED_DOCS + PROJECT_SPECIFIC_DOCS:
            for repo in TARGET_REPOS:
                target_path = Path(repo) / doc
                if not target_path.exists():
                    broken.append(str(target_path))
                else:
                    intact.append(str(target_path))

        print(f"Intact: {len(intact)}")
        print(f"Broken: {len(broken)}")

        if broken:
            print("\nBROKEN LINKS/FILES:")
            for path in broken:
                print(f"  - {path}")
            return False
        else:
            print("\n[OK] All documentation links/copies intact")
            return True


def main():
    import argparse
    parser = argparse.ArgumentParser(description='Cross-platform documentation synchronization')
    parser.add_argument('--sync-all', action='store_true', help='Sync all shared docs')
    parser.add_argument('--verify', action='store_true', help='Verify sync integrity')
    parser.add_argument('--log', action='store_true', help='Write log to TASK_LOG.csv')
    parser.add_argument('--source-dir', default='docs/core', help='Source directory for shared docs')
    parser.add_argument('--log-file', default='.orchestration/TASK_LOG.csv', help='Log file path')

    args = parser.parse_args()

    source_dir = Path(args.source_dir)
    log_file = Path(args.log_file)

    syncer = DocSyncer(source_dir, log_file)

    if args.sync_all:
        success = syncer.sync_all()
        if args.log:
            syncer.write_log()
        exit(0 if success else 1)
    elif args.verify:
        success = syncer.verify()
        exit(0 if success else 1)
    else:
        parser.print_help()


if __name__ == '__main__':
    main()
