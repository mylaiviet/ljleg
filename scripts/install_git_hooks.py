#!/usr/bin/env python3
"""
Install git hooks for orchestration enforcement

Copies hook scripts to .git/hooks/ directory
Sets executable permissions (Unix/Linux/Mac)

Usage: python scripts/install_git_hooks.py
"""

import os
import shutil
import stat
import sys
from pathlib import Path


def install_hooks():
    """
    Install pre-commit and post-commit hooks
    """
    git_hooks_dir = Path('.git/hooks')
    scripts_hooks_dir = Path('scripts/hooks')

    if not git_hooks_dir.exists():
        print("[ERROR] .git/hooks directory not found")
        print("[ERROR] Are you in a git repository?")
        return False

    if not scripts_hooks_dir.exists():
        print("[ERROR] scripts/hooks directory not found")
        return False

    print("[INSTALL] Installing git hooks...")

    # Pre-commit hook
    pre_commit_content = """#!/bin/sh
# Pre-commit hook: Check for active session

python scripts/hooks/check_active_session.py
exit $?
"""

    pre_commit_path = git_hooks_dir / 'pre-commit'
    with open(pre_commit_path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(pre_commit_content)

    # Make executable (Unix/Linux/Mac)
    if os.name != 'nt':  # Not Windows
        st = os.stat(pre_commit_path)
        os.chmod(pre_commit_path, st.st_mode | stat.S_IEXEC)

    print(f"[OK] Installed: {pre_commit_path}")

    # Post-commit hook
    post_commit_content = """#!/bin/sh
# Post-commit hook: Update session git commit

python scripts/hooks/update_session_commit.py
exit 0
"""

    post_commit_path = git_hooks_dir / 'post-commit'
    with open(post_commit_path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(post_commit_content)

    # Make executable (Unix/Linux/Mac)
    if os.name != 'nt':  # Not Windows
        st = os.stat(post_commit_path)
        os.chmod(post_commit_path, st.st_mode | stat.S_IEXEC)

    print(f"[OK] Installed: {post_commit_path}")

    print("")
    print("[OK] Git hooks installed successfully!")
    print("")
    print("Hooks installed:")
    print("  - pre-commit:  Blocks commits without active session")
    print("  - post-commit: Auto-updates Git_Commit_End in SESSIONS.csv")
    print("")
    print("To bypass hooks (emergency only): git commit --no-verify")
    print("")

    return True


def main():
    """
    Main entry point
    """
    success = install_hooks()
    sys.exit(0 if success else 1)


if __name__ == '__main__':
    main()
