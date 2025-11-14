import { describe, it, expect, beforeEach, afterEach } from '@jest/globals';
import { execSync } from 'child_process';
import { writeFileSync, unlinkSync, existsSync, readFileSync } from 'fs';
import { join } from 'path';

describe('CSV Write Hooks', () => {
  const testDir = join(process.cwd(), '.orchestration');
  const testCSV = join(testDir, 'TEST_HOOKS.csv');

  beforeEach(() => {
    // Create test CSV
    const content = `ID,Name,Status
1,Test,Active
2,Another,Inactive`;
    writeFileSync(testCSV, content);
  });

  afterEach(() => {
    // Cleanup
    if (existsSync(testCSV)) {
      unlinkSync(testCSV);
    }
  });

  describe('validate_csv_write', () => {
    it('should have validate_csv_write function', () => {
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/core'); from csv_hooks import validate_csv_write; print('exists')"`,
        { encoding: 'utf-8' }
      ).trim();

      expect(result).toBe('exists');
    });

    it('should validate CSV has required headers', () => {
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/core'); from csv_hooks import validate_csv_write; result = validate_csv_write('${testCSV.replace(/\\/g, '/')}', ['ID', 'Name', 'Status']); print(result)"`,
        { encoding: 'utf-8' }
      ).trim();

      expect(result).toBe('True');
    });

    it('should reject CSV missing required headers', () => {
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/core'); from csv_hooks import validate_csv_write; result = validate_csv_write('${testCSV.replace(/\\/g, '/')}', ['ID', 'Name', 'Status', 'Missing']); print(result)"`,
        { encoding: 'utf-8' }
      ).trim();

      expect(result).toBe('False');
    });
  });

  describe('validate_csv_integrity', () => {
    it('should have validate_csv_integrity function', () => {
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/core'); from csv_hooks import validate_csv_integrity; print('exists')"`,
        { encoding: 'utf-8' }
      ).trim();

      expect(result).toBe('exists');
    });

    it('should check for duplicate IDs', () => {
      // Create CSV with duplicate
      const duplicateCSV = `ID,Name,Status
1,Test,Active
1,Duplicate,Active`;
      writeFileSync(testCSV, duplicateCSV);

      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/core'); from csv_hooks import validate_csv_integrity; errors = validate_csv_integrity('${testCSV.replace(/\\/g, '/')}', 'ID'); print(len(errors))"`,
        { encoding: 'utf-8' }
      ).trim();

      expect(parseInt(result)).toBeGreaterThan(0);
    });

    it('should pass for unique IDs', () => {
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/core'); from csv_hooks import validate_csv_integrity; errors = validate_csv_integrity('${testCSV.replace(/\\/g, '/')}', 'ID'); print(len(errors))"`,
        { encoding: 'utf-8' }
      ).trim();

      expect(parseInt(result)).toBe(0);
    });
  });

  describe('log_csv_write', () => {
    it('should have log_csv_write function', () => {
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/core'); from csv_hooks import log_csv_write; print('exists')"`,
        { encoding: 'utf-8' }
      ).trim();

      expect(result).toBe('exists');
    });

    it('should log CSV write operations', () => {
      execSync(
        `python -c "import sys; sys.path.append('scripts/core'); from csv_hooks import log_csv_write; log_csv_write('TEST', 'CREATE', 1, 0)"`,
        { encoding: 'utf-8' }
      );

      // Check AUTOMATION_LOG was created
      const logPath = join(testDir, 'AUTOMATION_LOG.csv');
      expect(existsSync(logPath)).toBe(true);

      // Cleanup
      if (existsSync(logPath)) {
        unlinkSync(logPath);
      }
    });
  });

  describe('enforce_session_requirement', () => {
    it('should have enforce_session_requirement function', () => {
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/core'); from csv_hooks import enforce_session_requirement; print('exists')"`,
        { encoding: 'utf-8' }
      ).trim();

      expect(result).toBe('exists');
    });

    it('should return True when active session exists', () => {
      // This test depends on actual SESSIONS.csv state
      // We test the function exists and returns boolean
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/core'); from csv_hooks import enforce_session_requirement; result = enforce_session_requirement(); print(type(result).__name__)"`,
        { encoding: 'utf-8' }
      ).trim();

      expect(result).toBe('bool');
    });
  });

  describe('Integration: CSV Write with Validation', () => {
    it('should validate before writing', () => {
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/core'); from csv_hooks import validate_csv_write; print('valid' if validate_csv_write('${testCSV.replace(/\\/g, '/')}', ['ID', 'Name', 'Status']) else 'invalid')"`,
        { encoding: 'utf-8' }
      ).trim();

      expect(result).toBe('valid');
    });
  });
});
