#!/usr/bin/env python3
"""
Utility to annotate TASKS.md with the current TDD phase for a task.

Examples:
    # Mark LICENSE-001, Phase 1 as complete (with emoji)
    python scripts/track_tdd_phase.py LICENSE-001 1 "RED – Complete ✅"

    # Update multiple phases in one run
    python scripts/track_tdd_phase.py LICENSE-001 1 "RED – Complete ✅" LICENSE-001 2 "GREEN – In Progress 🔄"

Features:
    • Idempotent updates – re-running with the same status will not duplicate text
    • Robust pattern matching for "TASK-ID Phase N" regardless of surrounding formatting
    • Optional --dry-run mode to preview changes
    • Supports custom task files via --task-file
"""

from __future__ import annotations

import argparse
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable, List, Tuple

DEFAULT_TASK_FILE = Path("TASKS.md")
PHASE_PATTERN_TEMPLATE = r"({task_id}\s+Phase\s+{phase})(\s*\((?P<status>[^)]*)\))?"


def parse_args(argv: List[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Update TASKS.md with the current TDD phase for one or more tasks."
    )
    parser.add_argument(
        "updates",
        nargs="+",
        help="Sequence of triples: TASK_ID PHASE STATUS (repeatable).",
    )
    parser.add_argument(
        "--task-file",
        type=Path,
        default=DEFAULT_TASK_FILE,
        help="Path to the task coordination markdown file (default: TASKS.md).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show the proposed changes without writing to disk.",
    )
    parser.add_argument(
        "--stamp",
        action="store_true",
        help="Append an 'updated at' timestamp after the status.",
    )
    return parser.parse_args(argv)


def chunk_updates(items: Iterable[str]) -> List[Tuple[str, str, str]]:
    """Parse user input (TASK PHASE STATUS ...) into structured triples."""
    pieces = list(items)
    if len(pieces) % 3 != 0:
        raise ValueError(
            "Updates must be provided in triples: TASK_ID PHASE STATUS. "
            "Example: LICENSE-001 1 \"RED – In Progress 🔄\""
        )

    triples: List[Tuple[str, str, str]] = []
    for idx in range(0, len(pieces), 3):
        task_id, phase, status = pieces[idx : idx + 3]
        triples.append((task_id.strip(), phase.strip(), status.strip()))
    return triples


def build_status(status: str, add_timestamp: bool) -> str:
    if not add_timestamp:
        return status
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    return f"{status} • updated {now}"


def apply_update(content: str, task_id: str, phase: str, status: str) -> Tuple[str, bool]:
    """Insert or replace the status for the given task/phase combination."""
    phase_pattern = PHASE_PATTERN_TEMPLATE.format(
        task_id=re.escape(task_id),
        phase=re.escape(str(phase)),
    )
    regex = re.compile(phase_pattern)

    def replacement(match: re.Match[str]) -> str:
        prefix = match.group(1)
        current_status = match.groupdict().get("status")
        if current_status == status:
            return f"{prefix} ({current_status})"
        return f"{prefix} ({status})"

    new_content, count = regex.subn(replacement, content)
    return new_content, count > 0


def main(argv: List[str]) -> int:
    args = parse_args(argv)
    task_file = args.task_file

    if not task_file.exists():
        print(f"Task file '{task_file}' does not exist.", file=sys.stderr)
        return 2

    try:
        updates = chunk_updates(args.updates)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2

    original = task_file.read_text(encoding="utf-8")
    updated_content = original
    applied_any = False

    for task_id, phase, status in updates:
        target_status = build_status(status, args.stamp)
        updated_content, applied = apply_update(updated_content, task_id, phase, target_status)
        if not applied:
            print(f"⚠️  Pattern not found for {task_id} Phase {phase}. Verify TASKS.md formatting.", file=sys.stderr)
        else:
            applied_any = True
            print(f"✅ Updated {task_id} Phase {phase} → {target_status}")

    if not applied_any:
        print("No changes applied.", file=sys.stderr)
        return 1

    if args.dry_run:
        print("--- DRY RUN OUTPUT (not written) ---")
        print(updated_content)
        return 0

    task_file.write_text(updated_content, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
