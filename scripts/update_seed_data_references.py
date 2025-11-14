#!/usr/bin/env python3
"""
Update all seed_data references to data
"""

import os
from pathlib import Path

def update_file(filepath):
    """Update seed_data references in a file."""
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()

        if 'seed_data' not in content:
            return False

        # Replace seed_data with data
        new_content = content.replace('seed_data', 'data')

        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(new_content)

        return True
    except Exception as e:
        print(f"Error updating {filepath}: {e}")
        return False

def main():
    root = Path(__file__).parent.parent
    updated_files = []

    # Search in backend, scripts, and root
    for pattern in ['**/*.py', '**/*.md']:
        for filepath in root.glob(pattern):
            # Skip certain directories
            if any(skip in str(filepath) for skip in ['.venv', 'node_modules', '.git', '__pycache__']):
                continue

            if update_file(filepath):
                updated_files.append(filepath)
                print(f"Updated: {filepath.relative_to(root)}")

    print(f"\n{len(updated_files)} files updated")

if __name__ == '__main__':
    main()
