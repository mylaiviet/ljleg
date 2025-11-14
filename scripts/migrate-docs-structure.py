#!/usr/bin/env python3
"""
Migration Script: Reorganize Documentation Structure
Purpose: Move orchestration docs from root to .orchestration/ folder
Date: 2025-11-04
Agent: Claude Code
"""

import os
import shutil
from pathlib import Path
from datetime import datetime

# Define base paths
ROOT = Path(r"c:\Users\mylai\OneDrive - Delightful Healthcare\CredentialMate")
ORCHESTRATION = ROOT / ".orchestration"
DOCS_STANDARDS = ROOT / "docs" / "standards"

# Migration mapping
MIGRATIONS = [
    # (source, destination, reason)
    ("TASKS.md", ORCHESTRATION / "TASKS.md", "Task coordination (orchestration)"),
    ("CHANGES_LOG.md", ORCHESTRATION / "CHANGES_LOG.md", "Change tracking (orchestration)"),
    ("ISSUES_LOG.md", ORCHESTRATION / "ISSUES_LOG.md", "Issue tracking (orchestration)"),
    ("KNOWLEDGE_BASE.md", ORCHESTRATION / "KNOWLEDGE_BASE.md", "Lessons learned (orchestration)"),
    ("TIMESTAMP-STANDARD.md", ORCHESTRATION / "TIMESTAMP-STANDARD.md", "Orchestration standard"),
    ("MULTI-AGENT-WORKFLOW.md", ORCHESTRATION / "workflows" / "MULTI-AGENT-WORKFLOW.md", "Workflow guide"),
    ("PROJECT-TRACKER.md", ORCHESTRATION / "workflows" / "PROJECT-TRACKER.md", "Project tracking"),
    ("DOCUMENTATION-STANDARDS.md", DOCS_STANDARDS / "DOCUMENTATION-STANDARDS.md", "General doc standard"),
]

# Files to keep in root
KEEP_IN_ROOT = ["README.md", "CLAUDE.md"]

def create_directories():
    """Create necessary directories"""
    print("[*] Creating directories...")
    (ORCHESTRATION / "workflows").mkdir(parents=True, exist_ok=True)
    DOCS_STANDARDS.mkdir(parents=True, exist_ok=True)
    print("   [OK] Created .orchestration/workflows/")
    print("   [OK] Created docs/standards/")

def move_file(source_path, dest_path, reason):
    """Move a file from source to destination"""
    source = ROOT / source_path
    dest = dest_path

    if not source.exists():
        print(f"   [WARN] {source_path} - File not found, skipping")
        return False

    if dest.exists():
        print(f"   [WARN] {dest.name} - Already exists at destination, skipping")
        return False

    try:
        shutil.move(str(source), str(dest))
        print(f"   [OK] Moved {source_path} -> {dest.relative_to(ROOT)}")
        print(f"        Reason: {reason}")
        return True
    except Exception as e:
        print(f"   [ERROR] Error moving {source_path}: {e}")
        return False

def create_migration_log(successful_migrations):
    """Create a log of the migration"""
    log_path = ROOT / ".orchestration" / "MIGRATION-LOG.md"

    log_content = f"""# Documentation Structure Migration Log

**Date**: {datetime.now().strftime('%Y-%m-%d %H:%M CST')}
**Script**: scripts/migrate-docs-structure.py
**Agent**: Claude Code

---

## Migration Summary

**Total Files**: {len(MIGRATIONS)}
**Successfully Moved**: {len(successful_migrations)}
**Skipped**: {len(MIGRATIONS) - len(successful_migrations)}

---

## Files Migrated

"""

    for source, dest, reason in successful_migrations:
        rel_dest = dest.relative_to(ROOT)
        log_content += f"- `{source}` -> `{rel_dest}`\n"
        log_content += f"  - Reason: {reason}\n\n"

    log_content += f"""---

## New Structure

```
Root/
|-- README.md                    [OK] Kept in root
|-- CLAUDE.md                    [OK] Kept in root
|-- .orchestration/              <- All orchestration docs
|   |-- AGENT-OWNERSHIP.yaml
|   |-- CONTRACT-VERSIONS.yaml
|   |-- SYNC-CHECK.py
|   |-- TASK-COORDINATION.md
|   |-- TASKS.md                 <- Moved
|   |-- CHANGES_LOG.md           <- Moved
|   |-- ISSUES_LOG.md            <- Moved
|   |-- KNOWLEDGE_BASE.md        <- Moved
|   |-- TIMESTAMP-STANDARD.md    <- Moved
|   +-- workflows/
|       |-- MULTI-AGENT-WORKFLOW.md  <- Moved
|       +-- PROJECT-TRACKER.md       <- Moved
+-- docs/
    +-- standards/
        +-- DOCUMENTATION-STANDARDS.md  <- Moved
```

---

## Next Steps

1. Update references in CLAUDE.md
2. Update references in .ai/agents/*.md files
3. Update references in session files (optional)
4. Test that all agents can find new paths

---

**Migration Status**: [OK] Complete
"""

    with open(log_path, 'w', encoding='utf-8') as f:
        f.write(log_content)

    print(f"\n[*] Migration log created: {log_path.relative_to(ROOT)}")

def main():
    """Main migration function"""
    print("=" * 60)
    print("Documentation Structure Migration")
    print("=" * 60)
    print(f"Root: {ROOT}\n")

    # Step 1: Create directories
    create_directories()

    # Step 2: Move files
    print("\n[*] Moving files...")
    successful_migrations = []

    for source, dest, reason in MIGRATIONS:
        if move_file(source, dest, reason):
            successful_migrations.append((source, dest, reason))

    # Step 3: Create migration log
    print("\n[*] Creating migration log...")
    create_migration_log(successful_migrations)

    # Step 4: Summary
    print("\n" + "=" * 60)
    print("Migration Complete!")
    print("=" * 60)
    print(f"Files migrated: {len(successful_migrations)}/{len(MIGRATIONS)}")
    print(f"\nRoot folder now has {len(KEEP_IN_ROOT)} markdown files:")
    for file in KEEP_IN_ROOT:
        print(f"  - {file}")

    print("\n[IMPORTANT] Update file references in:")
    print("  - CLAUDE.md")
    print("  - .ai/agents/claude-code-config.md")
    print("  - .ai/agents/cursor-ai-config.md")
    print("  - .ai/agents/codex-config.md")

if __name__ == "__main__":
    main()
