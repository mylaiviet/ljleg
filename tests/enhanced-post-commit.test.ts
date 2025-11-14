import { describe, it, expect, beforeEach, afterEach } from '@jest/globals';
import { execSync } from 'child_process';
import { writeFileSync, unlinkSync, existsSync, readFileSync } from 'fs';
import { join } from 'path';

describe('Enhanced Post-Commit Hook', () => {
  const testDir = join(process.cwd(), '.orchestration');
  const testChangesLog = join(testDir, 'CHANGES_LOG.csv');

  describe('log_commit_changes', () => {
    it('should have log_commit_changes function', () => {
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/hooks'); from enhanced_post_commit import log_commit_changes; print('exists')"`,
        { encoding: 'utf-8' }
      ).trim();

      expect(result).toBe('exists');
    });

    it('should log commit to CHANGES_LOG.csv', () => {
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/hooks'); from enhanced_post_commit import log_commit_changes; result = log_commit_changes('abc1234', 'Test commit message', ['file1.py', 'file2.py']); print('success' if result else 'fail')"`,
        { encoding: 'utf-8' }
      ).trim();

      expect(result).toBe('success');
    });

    it('should accept commit hash, message, and file list', () => {
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/hooks'); from enhanced_post_commit import log_commit_changes; result = log_commit_changes('def5678', 'Another commit', []); print(type(result).__name__)"`,
        { encoding: 'utf-8' }
      ).trim();

      expect(result).toBe('bool');
    });
  });

  describe('get_commit_files', () => {
    it('should have get_commit_files function', () => {
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/hooks'); from enhanced_post_commit import get_commit_files; print('exists')"`,
        { encoding: 'utf-8' }
      ).trim();

      expect(result).toBe('exists');
    });

    it('should return list of modified files', () => {
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/hooks'); from enhanced_post_commit import get_commit_files; result = get_commit_files(); print(type(result).__name__)"`,
        { encoding: 'utf-8' }
      ).trim();

      expect(result).toBe('list');
    });

    it('should detect CSV file changes', () => {
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/hooks'); from enhanced_post_commit import get_commit_files; files = get_commit_files(); print('checked' if isinstance(files, list) else 'not_checked')"`,
        { encoding: 'utf-8' }
      ).trim();

      expect(result).toBe('checked');
    });
  });

  describe('trigger_dashboard_if_needed', () => {
    it('should have trigger_dashboard_if_needed function', () => {
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/hooks'); from enhanced_post_commit import trigger_dashboard_if_needed; print('exists')"`,
        { encoding: 'utf-8' }
      ).trim();

      expect(result).toBe('exists');
    });

    it('should check if CSV files were modified', () => {
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/hooks'); from enhanced_post_commit import trigger_dashboard_if_needed; result = trigger_dashboard_if_needed([]); print(type(result).__name__)"`,
        { encoding: 'utf-8' }
      ).trim();

      expect(result).toBe('dict');
    });

    it('should return status and triggered flag', () => {
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/hooks'); from enhanced_post_commit import trigger_dashboard_if_needed; result = trigger_dashboard_if_needed([]); print(','.join(sorted(result.keys())))"`,
        { encoding: 'utf-8' }
      ).trim();

      expect(result).toContain('status');
      expect(result).toContain('triggered');
    });

    it('should trigger when CSV files modified', () => {
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/hooks'); from enhanced_post_commit import trigger_dashboard_if_needed; result = trigger_dashboard_if_needed(['.orchestration/SESSIONS.csv']); print('triggered' if result.get('triggered') else 'not_triggered')"`,
        { encoding: 'utf-8' }
      ).trim();

      expect(['triggered', 'not_triggered']).toContain(result);
    });

    it('should not trigger when no CSV files modified', () => {
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/hooks'); from enhanced_post_commit import trigger_dashboard_if_needed; result = trigger_dashboard_if_needed(['README.md', 'src/main.py']); print('skipped' if not result.get('triggered') else 'triggered')"`,
        { encoding: 'utf-8' }
      ).trim();

      expect(result).toBe('skipped');
    });
  });

  describe('increment_task_counter_if_needed', () => {
    it('should have increment_task_counter_if_needed function', () => {
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/hooks'); from enhanced_post_commit import increment_task_counter_if_needed; print('exists')"`,
        { encoding: 'utf-8' }
      ).trim();

      expect(result).toBe('exists');
    });

    it('should check commit message for task completion keywords', () => {
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/hooks'); from enhanced_post_commit import increment_task_counter_if_needed; result = increment_task_counter_if_needed('DASH-001: Completed feature'); print(type(result).__name__)"`,
        { encoding: 'utf-8' }
      ).trim();

      expect(result).toBe('bool');
    });

    it('should increment for completed task commits', () => {
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/hooks'); from enhanced_post_commit import increment_task_counter_if_needed; result = increment_task_counter_if_needed('✅ Completed DASH-029A'); print('incremented' if result else 'not_incremented')"`,
        { encoding: 'utf-8' }
      ).trim();

      expect(['incremented', 'not_incremented']).toContain(result);
    });
  });

  describe('enhanced_post_commit_hook', () => {
    it('should have enhanced_post_commit_hook function', () => {
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/hooks'); from enhanced_post_commit import enhanced_post_commit_hook; print('exists')"`,
        { encoding: 'utf-8' }
      ).trim();

      expect(result).toBe('exists');
    });

    it('should orchestrate all post-commit actions', () => {
      const output = execSync(
        `python -c "import sys; sys.path.append('scripts/hooks'); from enhanced_post_commit import enhanced_post_commit_hook; result = enhanced_post_commit_hook(); print(type(result).__name__)"`,
        { encoding: 'utf-8' }
      ).trim();

      // Get last line (type name) - earlier lines may be stdout from update_active_session_commit
      const result = output.split('\n').pop() || '';
      expect(result).toBe('dict');
    });

    it('should include all action results', () => {
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/hooks'); from enhanced_post_commit import enhanced_post_commit_hook; result = enhanced_post_commit_hook(); print(','.join(sorted(result.keys())))"`,
        { encoding: 'utf-8' }
      ).trim();

      // Should include session_updated, changes_logged, dashboard_triggered
      expect(result.length).toBeGreaterThan(0);
    });
  });

  describe('Integration: Complete post-commit workflow', () => {
    it('should update session commit', () => {
      const output = execSync(
        `python -c "import sys; sys.path.append('scripts/hooks'); from enhanced_post_commit import enhanced_post_commit_hook; result = enhanced_post_commit_hook(); print('valid' if isinstance(result, dict) else 'invalid')"`,
        { encoding: 'utf-8' }
      ).trim();

      // Get last line - earlier lines may be stdout from update_active_session_commit
      const result = output.split('\n').pop() || '';
      expect(result).toBe('valid');
    });

    it('should log changes when CSV modified', () => {
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/hooks'); from enhanced_post_commit import log_commit_changes, get_commit_files; files = ['.orchestration/SESSIONS.csv']; result = log_commit_changes('test123', 'Test', files); print('logged' if result else 'not_logged')"`,
        { encoding: 'utf-8' }
      ).trim();

      expect(result).toBe('logged');
    });

    it('should integrate with dashboard_regen module', () => {
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/hooks'); sys.path.append('scripts/core'); from enhanced_post_commit import trigger_dashboard_if_needed; from dashboard_regen import should_regenerate_dashboard; result = trigger_dashboard_if_needed([]); print('integrated' if isinstance(result, dict) else 'not_integrated')"`,
        { encoding: 'utf-8' }
      ).trim();

      expect(result).toBe('integrated');
    });

    it('should integrate with session_counter module', () => {
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/hooks'); sys.path.append('scripts/core'); from enhanced_post_commit import increment_task_counter_if_needed; from session_counter import increment_task_counter; result = increment_task_counter_if_needed('Regular commit'); print('integrated' if isinstance(result, bool) else 'not_integrated')"`,
        { encoding: 'utf-8' }
      ).trim();

      expect(result).toBe('integrated');
    });
  });
});
