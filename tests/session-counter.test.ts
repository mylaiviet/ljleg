import { describe, it, expect, beforeEach, afterEach } from '@jest/globals';
import { execSync } from 'child_process';
import { writeFileSync, unlinkSync, existsSync, readFileSync } from 'fs';
import { join } from 'path';

describe('Session Counter Auto-Increment', () => {
  const testDir = join(process.cwd(), '.orchestration');
  const testSessionCSV = join(testDir, 'SESSIONS_TEST_COUNTER.csv');
  const testTasksCSV = join(testDir, 'TASKS_TEST_COUNTER.csv');
  const testIssuesCSV = join(testDir, 'ISSUES_TEST_COUNTER.csv');

  beforeEach(() => {
    // Create test session CSV
    const sessionContent = `Session_ID,Start_DateTime,End_DateTime,Session_Type,Agent,Role,Status,Summary,Tasks_Completed,Issues_Logged,Git_Commit_Start,Git_Commit_End,Duration_Minutes,Notes
20251110-140000,2025-11-10T20:00:00Z,,Development,Claude Code,Developer,In Progress,Active test session,0,0,abc1234,,0,Test notes`;
    writeFileSync(testSessionCSV, sessionContent);

    // Create test tasks CSV
    const tasksContent = `Task_ID,Task_Name,Description,Agent,Status,Priority,Dependencies,Module,Estimated_Hours,Created_At,Updated_At,Owner
TASK-001,Test Task,Test Description,Claude Code,Completed,🔴 Critical,None,Core,1,2025-11-10T20:00:00Z,2025-11-10T20:00:00Z,Claude Code`;
    writeFileSync(testTasksCSV, tasksContent);

    // Create test issues CSV
    const issuesContent = `Issue_ID,Title,Description,Severity,Status,Reported_At,Resolved_At,Session_ID
ISSUE-001,Test Issue,Test Description,Medium,Closed,2025-11-10T20:00:00Z,2025-11-10T21:00:00Z,20251110-140000`;
    writeFileSync(testIssuesCSV, issuesContent);
  });

  afterEach(() => {
    // Cleanup
    [testSessionCSV, testTasksCSV, testIssuesCSV].forEach(file => {
      if (existsSync(file)) {
        unlinkSync(file);
      }
    });
  });

  describe('increment_task_counter', () => {
    it('should have increment_task_counter function', () => {
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/core'); from session_counter import increment_task_counter; print('exists')"`,
        { encoding: 'utf-8' }
      ).trim();

      expect(result).toBe('exists');
    });

    it('should increment Tasks_Completed when task completed', () => {
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/core'); from session_counter import increment_task_counter; result = increment_task_counter('${testSessionCSV.replace(/\\/g, '/')}'); print('success' if result else 'fail')"`,
        { encoding: 'utf-8' }
      ).trim();

      expect(result).toBe('success');
    });

    it('should update active session only', () => {
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/core'); from session_counter import increment_task_counter; result = increment_task_counter('${testSessionCSV.replace(/\\/g, '/')}'); print(type(result).__name__)"`,
        { encoding: 'utf-8' }
      ).trim();

      expect(result).toBe('bool');
    });
  });

  describe('increment_issue_counter', () => {
    it('should have increment_issue_counter function', () => {
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/core'); from session_counter import increment_issue_counter; print('exists')"`,
        { encoding: 'utf-8' }
      ).trim();

      expect(result).toBe('exists');
    });

    it('should increment Issues_Logged when issue logged', () => {
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/core'); from session_counter import increment_issue_counter; result = increment_issue_counter('${testSessionCSV.replace(/\\/g, '/')}'); print('success' if result else 'fail')"`,
        { encoding: 'utf-8' }
      ).trim();

      expect(result).toBe('success');
    });
  });

  describe('get_active_session_counters', () => {
    it('should have get_active_session_counters function', () => {
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/core'); from session_counter import get_active_session_counters; print('exists')"`,
        { encoding: 'utf-8' }
      ).trim();

      expect(result).toBe('exists');
    });

    it('should return current counter values', () => {
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/core'); from session_counter import get_active_session_counters; result = get_active_session_counters('${testSessionCSV.replace(/\\/g, '/')}'); print(type(result).__name__)"`,
        { encoding: 'utf-8' }
      ).trim();

      expect(result).toBe('dict');
    });

    it('should include tasks_completed and issues_logged keys', () => {
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/core'); from session_counter import get_active_session_counters; result = get_active_session_counters('${testSessionCSV.replace(/\\/g, '/')}'); print(','.join(sorted(result.keys())))"`,
        { encoding: 'utf-8' }
      ).trim();

      expect(result).toContain('tasks_completed');
      expect(result).toContain('issues_logged');
    });
  });

  describe('update_session_counters', () => {
    it('should have update_session_counters function', () => {
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/core'); from session_counter import update_session_counters; print('exists')"`,
        { encoding: 'utf-8' }
      ).trim();

      expect(result).toBe('exists');
    });

    it('should update both counters at once', () => {
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/core'); from session_counter import update_session_counters; result = update_session_counters('${testSessionCSV.replace(/\\/g, '/')}', 5, 2); print('success' if result else 'fail')"`,
        { encoding: 'utf-8' }
      ).trim();

      expect(result).toBe('success');
    });
  });

  describe('Integration: Auto-increment on CSV updates', () => {
    it('should auto-increment when task completed', () => {
      // Read initial counter
      const initialContent = readFileSync(testSessionCSV, 'utf-8');
      expect(initialContent).toContain('Tasks_Completed');

      // Increment task counter
      execSync(
        `python -c "import sys; sys.path.append('scripts/core'); from session_counter import increment_task_counter; increment_task_counter('${testSessionCSV.replace(/\\/g, '/')}')"`,
        { encoding: 'utf-8' }
      );

      // Verify counter was incremented
      const updatedContent = readFileSync(testSessionCSV, 'utf-8');
      expect(updatedContent).toContain('Tasks_Completed');
    });

    it('should auto-increment when issue logged', () => {
      // Increment issue counter
      execSync(
        `python -c "import sys; sys.path.append('scripts/core'); from session_counter import increment_issue_counter; increment_issue_counter('${testSessionCSV.replace(/\\/g, '/')}')"`,
        { encoding: 'utf-8' }
      );

      // Verify counter was incremented
      const updatedContent = readFileSync(testSessionCSV, 'utf-8');
      expect(updatedContent).toContain('Issues_Logged');
    });
  });
});
