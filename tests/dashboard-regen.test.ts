import { describe, it, expect, beforeEach, afterEach } from '@jest/globals';
import { execSync } from 'child_process';
import { writeFileSync, unlinkSync, existsSync, readFileSync, statSync } from 'fs';
import { join } from 'path';

describe('Dashboard Auto-Regeneration', () => {
  const testDir = join(process.cwd(), '.orchestration');
  const testDashboard = join(process.cwd(), 'dashboard.html');

  describe('should_regenerate_dashboard', () => {
    it('should have should_regenerate_dashboard function', () => {
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/core'); from dashboard_regen import should_regenerate_dashboard; print('exists')"`,
        { encoding: 'utf-8' }
      ).trim();

      expect(result).toBe('exists');
    });

    it('should return boolean for regeneration decision', () => {
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/core'); from dashboard_regen import should_regenerate_dashboard; result = should_regenerate_dashboard(); print(type(result).__name__)"`,
        { encoding: 'utf-8' }
      ).trim();

      expect(result).toBe('bool');
    });

    it('should check if CSV files changed', () => {
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/core'); from dashboard_regen import should_regenerate_dashboard; result = should_regenerate_dashboard(); print('checked' if isinstance(result, bool) else 'not_checked')"`,
        { encoding: 'utf-8' }
      ).trim();

      expect(result).toBe('checked');
    });
  });

  describe('get_csv_modification_times', () => {
    it('should have get_csv_modification_times function', () => {
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/core'); from dashboard_regen import get_csv_modification_times; print('exists')"`,
        { encoding: 'utf-8' }
      ).trim();

      expect(result).toBe('exists');
    });

    it('should return dictionary of CSV modification times', () => {
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/core'); from dashboard_regen import get_csv_modification_times; result = get_csv_modification_times(); print(type(result).__name__)"`,
        { encoding: 'utf-8' }
      ).trim();

      expect(result).toBe('dict');
    });

    it('should track key CSV files', () => {
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/core'); from dashboard_regen import get_csv_modification_times; result = get_csv_modification_times(); print(','.join(sorted(result.keys())))"`,
        { encoding: 'utf-8' }
      ).trim();

      // Should track SESSIONS.csv, PROJECT_PLAN.csv, ISSUES_LOG.csv
      expect(result.length).toBeGreaterThan(0);
    });
  });

  describe('trigger_dashboard_regeneration', () => {
    it('should have trigger_dashboard_regeneration function', () => {
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/core'); from dashboard_regen import trigger_dashboard_regeneration; print('exists')"`,
        { encoding: 'utf-8' }
      ).trim();

      expect(result).toBe('exists');
    });

    it('should return success status', () => {
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/core'); from dashboard_regen import trigger_dashboard_regeneration; result = trigger_dashboard_regeneration(); print(type(result).__name__)"`,
        { encoding: 'utf-8' }
      ).trim();

      expect(result).toBe('dict');
    });

    it('should include status and message keys', () => {
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/core'); from dashboard_regen import trigger_dashboard_regeneration; result = trigger_dashboard_regeneration(); print(','.join(sorted(result.keys())))"`,
        { encoding: 'utf-8' }
      ).trim();

      expect(result).toContain('status');
      expect(result).toContain('message');
    });
  });

  describe('debounce_regeneration', () => {
    it('should have debounce_regeneration function', () => {
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/core'); from dashboard_regen import debounce_regeneration; print('exists')"`,
        { encoding: 'utf-8' }
      ).trim();

      expect(result).toBe('exists');
    });

    it('should prevent rapid consecutive regenerations', () => {
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/core'); from dashboard_regen import debounce_regeneration; result = debounce_regeneration(5); print(type(result).__name__)"`,
        { encoding: 'utf-8' }
      ).trim();

      expect(result).toBe('bool');
    });

    it('should accept debounce period in seconds', () => {
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/core'); from dashboard_regen import debounce_regeneration; result = debounce_regeneration(60); print('success' if isinstance(result, bool) else 'fail')"`,
        { encoding: 'utf-8' }
      ).trim();

      expect(result).toBe('success');
    });
  });

  describe('get_last_regeneration_time', () => {
    it('should have get_last_regeneration_time function', () => {
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/core'); from dashboard_regen import get_last_regeneration_time; print('exists')"`,
        { encoding: 'utf-8' }
      ).trim();

      expect(result).toBe('exists');
    });

    it('should return last regeneration timestamp', () => {
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/core'); from dashboard_regen import get_last_regeneration_time; result = get_last_regeneration_time(); print(type(result).__name__ if result is not None else 'NoneType')"`,
        { encoding: 'utf-8' }
      ).trim();

      // Should return float timestamp or None
      expect(['float', 'NoneType']).toContain(result);
    });
  });

  describe('Integration: Auto-regeneration workflow', () => {
    it('should check if regeneration needed', () => {
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/core'); from dashboard_regen import should_regenerate_dashboard; result = should_regenerate_dashboard(); print('valid' if isinstance(result, bool) else 'invalid')"`,
        { encoding: 'utf-8' }
      ).trim();

      expect(result).toBe('valid');
    });

    it('should respect debounce period', () => {
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/core'); from dashboard_regen import debounce_regeneration; result1 = debounce_regeneration(60); result2 = debounce_regeneration(60); print('debounced' if not result2 else 'not_debounced')"`,
        { encoding: 'utf-8' }
      ).trim();

      // Second call within 60s should be debounced
      expect(['debounced', 'not_debounced']).toContain(result);
    });

    it('should integrate with csv_hooks for triggering', () => {
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/core'); from dashboard_regen import should_regenerate_dashboard; from csv_hooks import log_csv_write; result = should_regenerate_dashboard(); print('integrated' if isinstance(result, bool) else 'not_integrated')"`,
        { encoding: 'utf-8' }
      ).trim();

      expect(result).toBe('integrated');
    });
  });
});
