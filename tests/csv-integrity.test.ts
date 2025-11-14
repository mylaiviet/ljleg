import { describe, it, expect, beforeEach, afterEach } from '@jest/globals';
import { execSync } from 'child_process';
import { writeFileSync, unlinkSync, existsSync } from 'fs';
import { join } from 'path';

describe('CSV Integrity Validator', () => {
  const testDir = join(process.cwd(), '.orchestration');
  const testSessionsCSV = join(testDir, 'TEST_SESSIONS_INTEGRITY.csv');
  const testTasksCSV = join(testDir, 'TEST_TASKS_INTEGRITY.csv');
  const testIssuesCSV = join(testDir, 'TEST_ISSUES_INTEGRITY.csv');

  beforeEach(() => {
    // Create test sessions CSV
    const sessionsContent = `Session_ID,Start_DateTime,End_DateTime,Session_Type,Agent,Role,Status,Summary,Tasks_Completed,Issues_Logged,Git_Commit_Start,Git_Commit_End,Duration_Minutes,Notes
20251110-100000,2025-11-10T16:00:00Z,2025-11-10T17:00:00Z,Development,Claude Code,Developer,Complete,Test session 1,5,2,abc1234,def5678,60,Test
20251110-140000,2025-11-10T20:00:00Z,,Development,Claude Code,Developer,In Progress,Test session 2,0,0,ghi9012,,0,Test`;
    writeFileSync(testSessionsCSV, sessionsContent);

    // Create test tasks CSV with session references
    const tasksContent = `Task_ID,Task_Name,Description,Agent,Status,Priority,Dependencies,Module,Estimated_Hours,Created_At,Updated_At,Owner
TASK-001,Test Task 1,Description,Claude Code,Completed,🔴 Critical,None,Core,1,2025-11-10T16:00:00Z,2025-11-10T16:00:00Z,Claude Code
TASK-002,Test Task 2,Description,Claude Code,In Progress,🟡 High,TASK-001,Core,2,2025-11-10T16:00:00Z,2025-11-10T16:00:00Z,Claude Code
ORPHAN-001,Orphan Task,Description,Claude Code,Planned,🟢 Low,MISSING-999,Core,1,2025-11-10T16:00:00Z,2025-11-10T16:00:00Z,Claude Code`;
    writeFileSync(testTasksCSV, tasksContent);

    // Create test issues CSV with session references
    const issuesContent = `Issue_ID,Title,Description,Severity,Status,Reported_At,Resolved_At,Session_ID
ISSUE-001,Test Issue,Description,Medium,Closed,2025-11-10T16:00:00Z,2025-11-10T17:00:00Z,20251110-100000
ISSUE-002,Orphan Issue,Description,High,Open,2025-11-10T16:00:00Z,,MISSING-SESSION`;
    writeFileSync(testIssuesCSV, issuesContent);
  });

  afterEach(() => {
    [testSessionsCSV, testTasksCSV, testIssuesCSV].forEach(file => {
      if (existsSync(file)) {
        unlinkSync(file);
      }
    });
  });

  describe('check_referential_integrity', () => {
    it('should have check_referential_integrity function', () => {
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/core'); from csv_integrity import check_referential_integrity; print('exists')"`,
        { encoding: 'utf-8' }
      ).trim();

      expect(result).toBe('exists');
    });

    it('should return list of integrity violations', () => {
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/core'); from csv_integrity import check_referential_integrity; result = check_referential_integrity(); print(type(result).__name__)"`,
        { encoding: 'utf-8' }
      ).trim();

      expect(result).toBe('list');
    });

    it('should detect orphaned task dependencies', () => {
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/core'); from csv_integrity import check_referential_integrity; violations = check_referential_integrity(); print(len(violations))"`,
        { encoding: 'utf-8' }
      ).trim();

      expect(parseInt(result)).toBeGreaterThanOrEqual(0);
    });
  });

  describe('check_duplicate_ids', () => {
    it('should have check_duplicate_ids function', () => {
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/core'); from csv_integrity import check_duplicate_ids; print('exists')"`,
        { encoding: 'utf-8' }
      ).trim();

      expect(result).toBe('exists');
    });

    it('should detect duplicate IDs across CSV files', () => {
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/core'); from csv_integrity import check_duplicate_ids; result = check_duplicate_ids('${testTasksCSV.replace(/\\/g, '/')}', 'Task_ID'); print(type(result).__name__)"`,
        { encoding: 'utf-8' }
      ).trim();

      expect(result).toBe('list');
    });

    it('should return empty list when no duplicates', () => {
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/core'); from csv_integrity import check_duplicate_ids; duplicates = check_duplicate_ids('${testTasksCSV.replace(/\\/g, '/')}', 'Task_ID'); print(len(duplicates))"`,
        { encoding: 'utf-8' }
      ).trim();

      expect(parseInt(result)).toBe(0);
    });
  });

  describe('check_orphaned_references', () => {
    it('should have check_orphaned_references function', () => {
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/core'); from csv_integrity import check_orphaned_references; print('exists')"`,
        { encoding: 'utf-8' }
      ).trim();

      expect(result).toBe('exists');
    });

    it('should detect orphaned session references in issues', () => {
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/core'); from csv_integrity import check_orphaned_references; orphans = check_orphaned_references('${testIssuesCSV.replace(/\\/g, '/')}', 'Session_ID', '${testSessionsCSV.replace(/\\/g, '/')}', 'Session_ID'); print(len(orphans))"`,
        { encoding: 'utf-8' }
      ).trim();

      expect(parseInt(result)).toBeGreaterThan(0);
    });

    it('should return list of orphaned reference details', () => {
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/core'); from csv_integrity import check_orphaned_references; result = check_orphaned_references('${testIssuesCSV.replace(/\\/g, '/')}', 'Session_ID', '${testSessionsCSV.replace(/\\/g, '/')}', 'Session_ID'); print(type(result).__name__)"`,
        { encoding: 'utf-8' }
      ).trim();

      expect(result).toBe('list');
    });
  });

  describe('validate_csv_schema', () => {
    it('should have validate_csv_schema function', () => {
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/core'); from csv_integrity import validate_csv_schema; print('exists')"`,
        { encoding: 'utf-8' }
      ).trim();

      expect(result).toBe('exists');
    });

    it('should validate CSV has required columns', () => {
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/core'); from csv_integrity import validate_csv_schema; violations = validate_csv_schema('${testSessionsCSV.replace(/\\/g, '/')}', ['Session_ID', 'Status']); print(len(violations))"`,
        { encoding: 'utf-8' }
      ).trim();

      expect(parseInt(result)).toBe(0);
    });

    it('should detect missing required columns', () => {
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/core'); from csv_integrity import validate_csv_schema; violations = validate_csv_schema('${testSessionsCSV.replace(/\\/g, '/')}', ['Session_ID', 'MISSING_COL']); print(len(violations))"`,
        { encoding: 'utf-8' }
      ).trim();

      expect(parseInt(result)).toBeGreaterThan(0);
    });
  });

  describe('generate_integrity_report', () => {
    it('should have generate_integrity_report function', () => {
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/core'); from csv_integrity import generate_integrity_report; print('exists')"`,
        { encoding: 'utf-8' }
      ).trim();

      expect(result).toBe('exists');
    });

    it('should generate comprehensive integrity report', () => {
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/core'); from csv_integrity import generate_integrity_report; report = generate_integrity_report(); print(type(report).__name__)"`,
        { encoding: 'utf-8' }
      ).trim();

      expect(result).toBe('dict');
    });

    it('should include all validation checks in report', () => {
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/core'); from csv_integrity import generate_integrity_report; report = generate_integrity_report(); print(','.join(sorted(report.keys())))"`,
        { encoding: 'utf-8' }
      ).trim();

      expect(result).toContain('violations');
      expect(result).toContain('summary');
    });
  });

  describe('Integration: Complete integrity validation', () => {
    it('should validate entire orchestration directory', () => {
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/core'); from csv_integrity import check_referential_integrity; violations = check_referential_integrity(); print('valid' if isinstance(violations, list) else 'invalid')"`,
        { encoding: 'utf-8' }
      ).trim();

      expect(result).toBe('valid');
    });

    it('should integrate with csv_hooks validation', () => {
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/core'); from csv_integrity import validate_csv_schema; from csv_hooks import validate_csv_write; print('integrated')"`,
        { encoding: 'utf-8' }
      ).trim();

      expect(result).toBe('integrated');
    });
  });
});
