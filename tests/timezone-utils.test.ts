import { describe, it, expect, jest } from '@jest/globals';
import { execSync } from 'child_process';

describe('Timezone Utils', () => {
  // Test the actual Python implementation
  describe('get_local_session_id', () => {
    it('should generate session ID in YYYYMMDD-HHMMSS format', () => {
      const result = execSync(
        'python -c "import sys; sys.path.append(\'scripts/core\'); from timezone_utils import get_local_session_id; print(get_local_session_id())"',
        { encoding: 'utf-8' }
      ).trim();

      // Validate format: YYYYMMDD-HHMMSS
      expect(result).toMatch(/^\d{8}-\d{6}$/);

      // Parse components
      const [datePart, timePart] = result.split('-');
      expect(datePart).toHaveLength(8); // YYYYMMDD
      expect(timePart).toHaveLength(6); // HHMMSS

      // Validate date components
      const year = parseInt(datePart.substring(0, 4));
      const month = parseInt(datePart.substring(4, 6));
      const day = parseInt(datePart.substring(6, 8));

      expect(year).toBeGreaterThanOrEqual(2025);
      expect(month).toBeGreaterThanOrEqual(1);
      expect(month).toBeLessThanOrEqual(12);
      expect(day).toBeGreaterThanOrEqual(1);
      expect(day).toBeLessThanOrEqual(31);

      // Validate time components
      const hour = parseInt(timePart.substring(0, 2));
      const minute = parseInt(timePart.substring(2, 4));
      const second = parseInt(timePart.substring(4, 6));

      expect(hour).toBeGreaterThanOrEqual(0);
      expect(hour).toBeLessThanOrEqual(23);
      expect(minute).toBeGreaterThanOrEqual(0);
      expect(minute).toBeLessThanOrEqual(59);
      expect(second).toBeGreaterThanOrEqual(0);
      expect(second).toBeLessThanOrEqual(59);
    });
  });

  describe('get_utc_timestamp', () => {
    it('should generate UTC timestamp with Z suffix', () => {
      const result = execSync(
        'python -c "import sys; sys.path.append(\'scripts/core\'); from timezone_utils import get_utc_timestamp; print(get_utc_timestamp())"',
        { encoding: 'utf-8' }
      ).trim();

      // Validate format: YYYY-MM-DDTHH:MM:SS.FFFFFFZ (with optional microseconds)
      expect(result).toMatch(/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d+)?Z$/);
      expect(result.endsWith('Z')).toBe(true);
    });
  });

  describe('calculate_duration_minutes', () => {
    it('should calculate duration between two timestamps', () => {
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/core'); from timezone_utils import calculate_duration_minutes; print(calculate_duration_minutes('2025-11-10T10:00:00Z', '2025-11-10T11:30:00Z'))"`,
        { encoding: 'utf-8' }
      ).trim();

      expect(parseFloat(result)).toBe(90.0);
    });

    it('should return 0 for invalid timestamps', () => {
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/core'); from timezone_utils import calculate_duration_minutes; print(calculate_duration_minutes('invalid', 'invalid'))"`,
        { encoding: 'utf-8' }
      ).trim();

      expect(parseFloat(result)).toBe(0.0);
    });

    it('should handle empty timestamps', () => {
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/core'); from timezone_utils import calculate_duration_minutes; print(calculate_duration_minutes('', ''))"`,
        { encoding: 'utf-8' }
      ).trim();

      expect(parseFloat(result)).toBe(0.0);
    });
  });

  describe('format_duration', () => {
    it('should format minutes under 60 as Xm', () => {
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/core'); from timezone_utils import format_duration; print(format_duration(45))"`,
        { encoding: 'utf-8' }
      ).trim();

      expect(result).toBe('45m');
    });

    it('should format minutes over 60 as Xh Ym', () => {
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/core'); from timezone_utils import format_duration; print(format_duration(153))"`,
        { encoding: 'utf-8' }
      ).trim();

      expect(result).toBe('2h 33m');
    });

    it('should format exactly 60 minutes as 1h 0m', () => {
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/core'); from timezone_utils import format_duration; print(format_duration(60))"`,
        { encoding: 'utf-8' }
      ).trim();

      expect(result).toBe('1h 0m');
    });
  });

  describe('parse_session_id_to_datetime', () => {
    it('should parse valid session ID', () => {
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/core'); from timezone_utils import parse_session_id_to_datetime; dt, err = parse_session_id_to_datetime('20251110-143000'); print('success' if dt and not err else 'fail')"`,
        { encoding: 'utf-8' }
      ).trim();

      expect(result).toBe('success');
    });

    it('should return error for invalid session ID', () => {
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/core'); from timezone_utils import parse_session_id_to_datetime; dt, err = parse_session_id_to_datetime('invalid'); print('error' if err else 'no_error')"`,
        { encoding: 'utf-8' }
      ).trim();

      expect(result).toBe('error');
    });
  });
});
