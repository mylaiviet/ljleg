#!/usr/bin/env python3
"""
Markdown to CSV Converter
Converts orchestration Markdown files to CSV format for AI Build Orchestrator compliance.

Usage:
    python md_to_csv_converter.py --convert-all
    python md_to_csv_converter.py --file TASKS.md --output TASK_LOG.csv
"""

import csv
import re
import yaml
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any
import argparse
import hashlib


class MarkdownToCSVConverter:
    """Converts Markdown orchestration files to CSV format."""

    def __init__(self, orchestration_dir: Path):
        self.orchestration_dir = orchestration_dir
        self.timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S CST")

    def convert_tasks_md_to_csv(self, tasks_md: Path, output_csv: Path):
        """Convert TASKS.md to PROJECT_PLAN.csv and TASK_LOG.csv."""
        print(f"Converting {tasks_md} to {output_csv}...")

        with open(tasks_md, 'r', encoding='utf-8') as f:
            content = f.read()

        # Extract tasks using regex (looking for task blocks)
        # Pattern: ### TASK-ID: Task Name
        task_pattern = r'###\s+([A-Z]+-\d+):\s+(.+?)(?=###|\Z)'
        tasks = []

        for match in re.finditer(task_pattern, content, re.DOTALL):
            task_id = match.group(1)
            task_block = match.group(2)

            # Extract fields
            task_name = self._extract_field(task_block, r'\*\*Task\*\*:\s*(.+)')
            if not task_name:
                # Fallback: use first line after task ID
                lines = [l.strip() for l in task_block.split('\n') if l.strip()]
                task_name = lines[0] if lines else "Unknown Task"

            agent = self._extract_field(task_block, r'\*\*Agent\*\*:\s*(.+)')
            status = self._extract_field(task_block, r'\*\*Status\*\*:\s*(.+)')
            priority = self._extract_field(task_block, r'\*\*Priority\*\*:\s*(.+)')
            dependencies = self._extract_field(task_block, r'\*\*Dependencies\*\*:\s*(.+)')
            module = self._extract_field(task_block, r'\*\*Module\*\*:\s*(.+)')
            estimated_hours = self._extract_field(task_block, r'\*\*Estimated\*\*:\s*(.+)')
            created_at = self._extract_field(task_block, r'\*\*Created\*\*:\s*(.+)')
            updated_at = self._extract_field(task_block, r'\*\*Updated\*\*:\s*(.+)')

            # Parse status emoji
            status_map = {
                '🆕': 'Backlog',
                '🔒': 'In Progress',
                '⏸️': 'Blocked',
                '[OK]': 'Completed',
                '❌': 'Cancelled'
            }
            for emoji, status_text in status_map.items():
                if emoji in status:
                    status = status_text
                    break

            tasks.append({
                'Task_ID': task_id,
                'Task_Name': task_name,
                'Description': task_name,  # Can be enhanced
                'Agent': agent or 'TBD',
                'Status': status or 'Backlog',
                'Priority': priority or 'Medium',
                'Dependencies': dependencies or 'None',
                'Module': module or 'Core',
                'Estimated_Hours': estimated_hours or '0',
                'Created_At': created_at or self.timestamp,
                'Updated_At': updated_at or self.timestamp,
                'Owner': agent or 'Unassigned'
            })

        # Write to CSV
        if tasks:
            with open(output_csv, 'w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=[
                    'Task_ID', 'Task_Name', 'Description', 'Agent', 'Status',
                    'Priority', 'Dependencies', 'Module', 'Estimated_Hours',
                    'Created_At', 'Updated_At', 'Owner'
                ])
                writer.writeheader()
                writer.writerows(tasks)
            print(f"[OK] Converted {len(tasks)} tasks to {output_csv}")
        else:
            print(f"[WARNING] No tasks found in {tasks_md}")

    def convert_issues_log_to_csv(self, issues_md: Path, output_csv: Path):
        """Convert ISSUES_LOG.md to ISSUES_LOG.csv."""
        print(f"Converting {issues_md} to {output_csv}...")

        with open(issues_md, 'r', encoding='utf-8') as f:
            content = f.read()

        # Pattern: ### ISSUE-###: Issue Title
        issue_pattern = r'###\s+(ISSUE-\d+):\s+(.+?)(?=###|\Z)'
        issues = []

        for match in re.finditer(issue_pattern, content, re.DOTALL):
            issue_id = match.group(1)
            issue_block = match.group(2)

            # Extract title (first line)
            lines = [l.strip() for l in issue_block.split('\n') if l.strip()]
            title = lines[0] if lines else "Unknown Issue"

            # Extract fields
            date = self._extract_field(issue_block, r'\*\*Date\*\*:\s*(.+)')
            agent = self._extract_field(issue_block, r'\*\*Agent\*\*:\s*(.+)')
            module = self._extract_field(issue_block, r'\*\*Module\*\*:\s*(.+)')
            severity = self._extract_field(issue_block, r'\*\*Severity\*\*:\s*(.+)')
            status = self._extract_field(issue_block, r'\*\*Status\*\*:\s*(.+)')
            time_to_resolve = self._extract_field(issue_block, r'\*\*Time to Resolve\*\*:\s*(.+)')

            # Extract sections
            symptoms = self._extract_section(issue_block, 'Symptoms')
            root_cause = self._extract_section(issue_block, 'Root Cause')
            solution = self._extract_section(issue_block, 'Solution')
            prevention = self._extract_section(issue_block, 'Prevention Strategy')

            issues.append({
                'Issue_ID': issue_id,
                'Title': title,
                'Date': date or self.timestamp,
                'Agent': agent or 'Unknown',
                'Module': module or 'Unknown',
                'Severity': severity or 'Medium',
                'Status': status or 'Open',
                'Time_To_Resolve': time_to_resolve or '0',
                'Symptoms': symptoms or '',
                'Root_Cause': root_cause or '',
                'Solution': solution or '',
                'Prevention_Strategy': prevention or '',
                'Hash': hashlib.md5(f"{issue_id}{title}".encode()).hexdigest()[:8]
            })

        # Write to CSV
        if issues:
            with open(output_csv, 'w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=[
                    'Issue_ID', 'Title', 'Date', 'Agent', 'Module', 'Severity',
                    'Status', 'Time_To_Resolve', 'Symptoms', 'Root_Cause',
                    'Solution', 'Prevention_Strategy', 'Hash'
                ])
                writer.writeheader()
                writer.writerows(issues)
            print(f"[OK] Converted {len(issues)} issues to {output_csv}")
        else:
            print(f"[WARNING] No issues found in {issues_md}")

    def convert_changes_log_to_csv(self, changes_md: Path, output_csv: Path):
        """Convert CHANGES_LOG.md to CHANGES_LOG.csv."""
        print(f"Converting {changes_md} to {output_csv}...")

        with open(changes_md, 'r', encoding='utf-8') as f:
            content = f.read()

        # Pattern: ### YYYY-MM-DD HH:MM:SS CST - Agent Name
        # Match until next ### with timestamp or end of file
        change_pattern = r'###\s+(\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2}\s+CST)\s+-\s+(.+?)\n(.*?)(?=\n###\s+\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2}\s+CST|\Z)'
        changes = []
        change_id = 1

        for match in re.finditer(change_pattern, content, re.DOTALL):
            timestamp = match.group(1)
            agent = match.group(2).strip()
            change_block = match.group(3)  # The content is in group 3 now

            # Extract title (first #### line or use first line)
            title_match = re.search(r'####\s+(.+)', change_block)
            title = title_match.group(1).strip() if title_match else "Change"
            # Remove emoji and clean up title
            title = re.sub(r'[\U0001F300-\U0001F9FF]+', '', title).strip()

            # Extract fields - try multiple field names
            modules = (self._extract_field(change_block, r'\*\*Modules?\*\*:\s*(.+)') or
                      self._extract_field(change_block, r'\*\*Module\*\*:\s*(.+)'))
            status = self._extract_field(change_block, r'\*\*Status\*\*:\s*(.+)')
            related = self._extract_field(change_block, r'\*\*Related\*\*:\s*(.+)')

            # Extract sections - try multiple section names
            context = (self._extract_section(change_block, 'Context') or
                      self._extract_section(change_block, 'Problem') or
                      self._extract_section(change_block, 'Background'))
            changes_made = (self._extract_section(change_block, 'Changes Made') or
                           self._extract_section(change_block, 'Solution Implemented') or
                           self._extract_section(change_block, 'Solution'))
            files_modified = (self._extract_section(change_block, 'Files Modified') or
                            self._extract_section(change_block, 'Files Changed'))
            testing = (self._extract_section(change_block, 'Testing') or
                      self._extract_section(change_block, 'Impact'))

            changes.append({
                'Change_ID': f"CHG-{change_id:04d}",
                'Timestamp': timestamp,
                'Agent': agent,
                'Title': title,
                'Modules': modules or '',
                'Status': status or 'Completed',
                'Related': related or '',
                'Context': context or '',
                'Changes_Made': changes_made or '',
                'Files_Modified': files_modified or '',
                'Testing': testing or '',
                'Hash': hashlib.md5(f"{timestamp}{agent}{title}".encode()).hexdigest()[:8]
            })
            change_id += 1

        # Write to CSV
        if changes:
            with open(output_csv, 'w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=[
                    'Change_ID', 'Timestamp', 'Agent', 'Title', 'Modules',
                    'Status', 'Related', 'Context', 'Changes_Made',
                    'Files_Modified', 'Testing', 'Hash'
                ])
                writer.writeheader()
                writer.writerows(changes)
            print(f"[OK] Converted {len(changes)} changes to {output_csv}")
        else:
            print(f"[WARNING] No changes found in {changes_md}")

    def convert_knowledge_base_to_csv(self, kb_md: Path, output_csv: Path):
        """Convert KNOWLEDGE_BASE.md to KNOWLEDGE_BASE.csv."""
        print(f"Converting {kb_md} to {output_csv}...")

        with open(kb_md, 'r', encoding='utf-8') as f:
            content = f.read()

        # Pattern: ### KB-###: Knowledge Title or ### Title (with tags)
        kb_pattern = r'###\s+(?:(KB-\d+):\s+)?(.+?)(?=###|\Z)'
        knowledge_items = []
        kb_id = 1

        for match in re.finditer(kb_pattern, content, re.DOTALL):
            existing_id = match.group(1)
            title = match.group(2).strip() if not existing_id else match.group(2)
            kb_block = match.group(0)

            # Skip if it's just a section header
            if title.lower() in ['overview', 'quick search', 'by category']:
                continue

            # Extract fields
            category = self._extract_field(kb_block, r'\*\*Category\*\*:\s*(.+)')
            tags = self._extract_field(kb_block, r'\*\*Tags\*\*:\s*(.+)')
            agent = self._extract_field(kb_block, r'\*\*Agent\*\*:\s*(.+)')
            date = self._extract_field(kb_block, r'\*\*Date\*\*:\s*(.+)')

            # Extract lesson/description
            lesson_match = re.search(r'\*\*Lesson\*\*:\s*(.+?)(?=\*\*|\Z)', kb_block, re.DOTALL)
            lesson = lesson_match.group(1).strip() if lesson_match else ''

            # Extract details
            details_match = re.search(r'\*\*Details\*\*:\s*(.+?)(?=\*\*|\Z)', kb_block, re.DOTALL)
            details = details_match.group(1).strip() if details_match else ''

            knowledge_items.append({
                'KB_ID': existing_id or f"KB-{kb_id:03d}",
                'Title': title.split('\n')[0][:200],  # First line, max 200 chars
                'Category': category or 'General',
                'Tags': tags or '',
                'Agent': agent or 'Unknown',
                'Date': date or self.timestamp,
                'Lesson': lesson,
                'Details': details,
                'Hash': hashlib.md5(f"{title}".encode()).hexdigest()[:8]
            })
            kb_id += 1

        # Write to CSV
        if knowledge_items:
            with open(output_csv, 'w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=[
                    'KB_ID', 'Title', 'Category', 'Tags', 'Agent', 'Date',
                    'Lesson', 'Details', 'Hash'
                ])
                writer.writeheader()
                writer.writerows(knowledge_items)
            print(f"[OK] Converted {len(knowledge_items)} knowledge items to {output_csv}")
        else:
            print(f"[WARNING] No knowledge items found in {kb_md}")

    def _extract_field(self, text: str, pattern: str) -> str:
        """Extract a field using regex pattern."""
        match = re.search(pattern, text, re.MULTILINE)
        return match.group(1).strip() if match else ''

    def _extract_section(self, text: str, section_name: str) -> str:
        """Extract a section from markdown text."""
        pattern = rf'\*\*{section_name}\*\*:?\s*(.+?)(?=\*\*[A-Z]|$)'
        match = re.search(pattern, text, re.DOTALL | re.MULTILINE)
        if match:
            return match.group(1).strip()
        return ''

    def convert_all(self):
        """Convert all Markdown files to CSV."""
        print("=" * 80)
        print("MARKDOWN TO CSV CONVERTER")
        print("=" * 80)

        orchestration = self.orchestration_dir

        conversions = [
            (orchestration / 'TASKS.md', orchestration / 'PROJECT_PLAN.csv', self.convert_tasks_md_to_csv),
            (orchestration / 'ISSUES_LOG.md', orchestration / 'ISSUES_LOG.csv', self.convert_issues_log_to_csv),
            (orchestration / 'CHANGES_LOG.md', orchestration / 'CHANGES_LOG.csv', self.convert_changes_log_to_csv),
            (orchestration / 'KNOWLEDGE_BASE.md', orchestration / 'KNOWLEDGE_BASE.csv', self.convert_knowledge_base_to_csv),
        ]

        for source, target, converter_func in conversions:
            if source.exists():
                converter_func(source, target)
            else:
                print(f"[WARNING] Source file not found: {source}")

        print("\n" + "=" * 80)
        print("CONVERSION COMPLETE")
        print("=" * 80)


def main():
    parser = argparse.ArgumentParser(description='Convert Markdown orchestration files to CSV')
    parser.add_argument('--convert-all', action='store_true', help='Convert all MD files to CSV')
    parser.add_argument('--file', help='Specific MD file to convert')
    parser.add_argument('--output', help='Output CSV file')
    parser.add_argument('--orchestration-dir', default='.orchestration', help='Orchestration directory')

    args = parser.parse_args()

    orchestration_dir = Path(args.orchestration_dir)
    converter = MarkdownToCSVConverter(orchestration_dir)

    if args.convert_all:
        converter.convert_all()
    elif args.file and args.output:
        source = Path(args.file)
        target = Path(args.output)

        if 'TASKS' in args.file:
            converter.convert_tasks_md_to_csv(source, target)
        elif 'ISSUES' in args.file:
            converter.convert_issues_log_to_csv(source, target)
        elif 'CHANGES' in args.file:
            converter.convert_changes_log_to_csv(source, target)
        elif 'KNOWLEDGE' in args.file:
            converter.convert_knowledge_base_to_csv(source, target)
        else:
            print(f"Unknown file type: {args.file}")
    else:
        parser.print_help()


if __name__ == '__main__':
    main()
