#!/usr/bin/env python3
"""Test the converter's pattern matching"""

import re
from pathlib import Path

# Read a sample from CHANGES_LOG.md
changes_md = Path('.orchestration/CHANGES_LOG.md')
with open(changes_md, 'r', encoding='utf-8') as f:
    content = f.read()

# Test pattern matching - UPDATED
change_pattern = r'###\s+(\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2}\s+CST)\s+-\s+(.+?)\n(.*?)(?=\n###\s+\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2}\s+CST|\Z)'

matches = list(re.finditer(change_pattern, content, re.DOTALL))
print(f"Found {len(matches)} change entries\n")

# Test first few matches
for i, match in enumerate(matches[:3], 1):
    timestamp = match.group(1)
    agent = match.group(2).strip()
    change_block = match.group(3)  # The content is in group 3

    print(f"=== Change {i} ===")
    print(f"Timestamp: {timestamp}")
    print(f"Agent: {agent}")

    # Try to extract title
    title_match = re.search(r'####\s+(.+)', change_block)
    if title_match:
        title = title_match.group(1).strip()
        # Remove emoji first
        title_clean = re.sub(r'[\U0001F300-\U0001F9FF]+', '', title).strip()
        print(f"Title (cleaned): {title_clean[:100]}")
    else:
        print("Title: NOT FOUND")

    # Check block length
    print(f"Block length: {len(change_block)} chars")
    print(f"Block preview (first 200 chars):\n{change_block[:200]}")
    print()
