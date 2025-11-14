#!/usr/bin/env python3
"""
Git utilities for orchestration system
Track git commits and link to sessions
"""

import subprocess
from typing import Optional, Tuple


def get_current_commit() -> str:
    """
    Get current git commit hash (short format)

    Returns:
        str: Commit hash like "a1b2c3d" or empty string if error
    """
    try:
        result = subprocess.run(
            ['git', 'rev-parse', '--short', 'HEAD'],
            capture_output=True,
            text=True,
            timeout=5
        )
        if result.returncode == 0:
            return result.stdout.strip()
        return ""
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return ""


def get_commit_message(commit_hash: str) -> str:
    """
    Get commit message for a given hash

    Args:
        commit_hash: Git commit hash

    Returns:
        str: Commit message or empty string if error
    """
    try:
        result = subprocess.run(
            ['git', 'log', '-1', '--format=%s', commit_hash],
            capture_output=True,
            text=True,
            timeout=5
        )
        if result.returncode == 0:
            return result.stdout.strip()
        return ""
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return ""


def count_commits_between(start_hash: str, end_hash: str) -> int:
    """
    Count commits between two hashes

    Args:
        start_hash: Starting commit hash
        end_hash: Ending commit hash

    Returns:
        int: Number of commits between (inclusive)
    """
    if not start_hash or not end_hash:
        return 0

    try:
        result = subprocess.run(
            ['git', 'rev-list', '--count', f'{start_hash}..{end_hash}'],
            capture_output=True,
            text=True,
            timeout=5
        )
        if result.returncode == 0:
            return int(result.stdout.strip())
        return 0
    except (subprocess.TimeoutExpired, FileNotFoundError, ValueError):
        return 0


def get_commit_diff_summary(start_hash: str, end_hash: str) -> Tuple[int, int]:
    """
    Get diff summary (files changed, insertions, deletions) between commits

    Args:
        start_hash: Starting commit hash
        end_hash: Ending commit hash

    Returns:
        tuple: (insertions, deletions) or (0, 0) if error
    """
    if not start_hash or not end_hash:
        return (0, 0)

    try:
        result = subprocess.run(
            ['git', 'diff', '--shortstat', f'{start_hash}..{end_hash}'],
            capture_output=True,
            text=True,
            timeout=5
        )
        if result.returncode == 0:
            output = result.stdout.strip()
            # Parse: "5 files changed, 123 insertions(+), 45 deletions(-)"
            insertions = 0
            deletions = 0

            if 'insertion' in output:
                parts = output.split('insertion')
                ins_part = parts[0].strip().split()[-1]
                insertions = int(ins_part)

            if 'deletion' in output:
                parts = output.split('deletion')
                del_part = parts[0].strip().split()[-1]
                deletions = int(del_part)

            return (insertions, deletions)
        return (0, 0)
    except (subprocess.TimeoutExpired, FileNotFoundError, ValueError, IndexError):
        return (0, 0)


def is_git_repo() -> bool:
    """
    Check if current directory is a git repository

    Returns:
        bool: True if git repo, False otherwise
    """
    try:
        result = subprocess.run(
            ['git', 'rev-parse', '--is-inside-work-tree'],
            capture_output=True,
            text=True,
            timeout=5
        )
        return result.returncode == 0
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return False
