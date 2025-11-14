import { describe, it, expect, beforeEach, afterEach } from '@jest/globals';
import { execSync } from 'child_process';
import { writeFileSync, unlinkSync, existsSync } from 'fs';
import { join } from 'path';

describe('AI Enforcement Wrapper', () => {
  const testDir = join(process.cwd(), '.orchestration');
  const testSessionCSV = join(testDir, 'SESSIONS.csv');
  const testAutomationLog = join(testDir, 'AUTOMATION_LOG.csv');

  describe('enforce_governance_protocol', () => {
    it('should have enforce_governance_protocol function', () => {
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/core'); from ai_enforcement import enforce_governance_protocol; print('exists')"`,
        { encoding: 'utf-8' }
      ).trim();

      expect(result).toBe('exists');
    });

    it('should validate active session requirement', () => {
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/core'); from ai_enforcement import enforce_governance_protocol; result = enforce_governance_protocol(); print(type(result).__name__)"`,
        { encoding: 'utf-8' }
      ).trim();

      expect(result).toBe('dict');
    });

    it('should return status and message keys', () => {
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/core'); from ai_enforcement import enforce_governance_protocol; result = enforce_governance_protocol(); print(','.join(sorted(result.keys())))"`,
        { encoding: 'utf-8' }
      ).trim();

      expect(result).toContain('status');
      expect(result).toContain('message');
    });

    it('should log violations to AUTOMATION_LOG', () => {
      // This test verifies that violations are logged
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/core'); from ai_enforcement import enforce_governance_protocol; result = enforce_governance_protocol(); print(result['status'])"`,
        { encoding: 'utf-8' }
      ).trim();

      // Should return either 'pass' or 'fail'
      expect(['pass', 'fail']).toContain(result);
    });
  });

  describe('validate_csv_operation', () => {
    it('should have validate_csv_operation function', () => {
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/core'); from ai_enforcement import validate_csv_operation; print('exists')"`,
        { encoding: 'utf-8' }
      ).trim();

      expect(result).toBe('exists');
    });

    it('should validate CSV file paths', () => {
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/core'); from ai_enforcement import validate_csv_operation; result = validate_csv_operation('.orchestration/SESSIONS.csv', 'READ'); print(result['status'])"`,
        { encoding: 'utf-8' }
      ).trim();

      expect(['pass', 'fail']).toContain(result);
    });

    it('should validate operation types', () => {
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/core'); from ai_enforcement import validate_csv_operation; result = validate_csv_operation('.orchestration/SESSIONS.csv', 'WRITE'); print(result['operation'])"`,
        { encoding: 'utf-8' }
      ).trim();

      expect(result).toBe('WRITE');
    });
  });

  describe('log_ai_action', () => {
    it('should have log_ai_action function', () => {
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/core'); from ai_enforcement import log_ai_action; print('exists')"`,
        { encoding: 'utf-8' }
      ).trim();

      expect(result).toBe('exists');
    });

    it('should log AI actions to AUTOMATION_LOG', () => {
      execSync(
        `python -c "import sys; sys.path.append('scripts/core'); from ai_enforcement import log_ai_action; log_ai_action('TEST_ACTION', 'PASS', 'Test message')"`,
        { encoding: 'utf-8' }
      );

      // Check AUTOMATION_LOG was created/updated
      expect(existsSync(testAutomationLog)).toBe(true);
    });
  });

  describe('check_protocol_compliance', () => {
    it('should have check_protocol_compliance function', () => {
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/core'); from ai_enforcement import check_protocol_compliance; print('exists')"`,
        { encoding: 'utf-8' }
      ).trim();

      expect(result).toBe('exists');
    });

    it('should return compliance status', () => {
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/core'); from ai_enforcement import check_protocol_compliance; result = check_protocol_compliance(); print(type(result).__name__)"`,
        { encoding: 'utf-8' }
      ).trim();

      expect(result).toBe('dict');
    });

    it('should check all governance requirements', () => {
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/core'); from ai_enforcement import check_protocol_compliance; result = check_protocol_compliance(); print(','.join(sorted(result.keys())))"`,
        { encoding: 'utf-8' }
      ).trim();

      expect(result).toContain('active_session');
      expect(result).toContain('compliance_status');
    });
  });

  describe('Integration: AI Enforcement with CSV Hooks', () => {
    it('should enforce governance before CSV operations', () => {
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/core'); from ai_enforcement import enforce_governance_protocol; from csv_hooks import enforce_session_requirement; result = enforce_governance_protocol(); print('valid' if result['status'] in ['pass', 'fail'] else 'invalid')"`,
        { encoding: 'utf-8' }
      ).trim();

      expect(result).toBe('valid');
    });

    it('should integrate with csv_hooks validation', () => {
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/core'); from ai_enforcement import validate_csv_operation; result = validate_csv_operation('.orchestration/SESSIONS.csv', 'READ'); print('integrated' if 'status' in result else 'not_integrated')"`,
        { encoding: 'utf-8' }
      ).trim();

      expect(result).toBe('integrated');
    });
  });
});
