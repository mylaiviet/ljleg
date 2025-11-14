import { describe, it, expect } from '@jest/globals';
import { execSync } from 'child_process';

describe('Git Utils', () => {
  describe('get_current_commit', () => {
    it('should return current git commit hash in short format', () => {
      const result = execSync(
        'python -c "import sys; sys.path.append(\'scripts/core\'); from git_utils import get_current_commit; print(get_current_commit())"',
        { encoding: 'utf-8' }
      ).trim();

      // Should be 7-character short hash
      expect(result).toMatch(/^[a-f0-9]{7}$/);
    });

    it('should match git rev-parse --short HEAD', () => {
      const pythonResult = execSync(
        'python -c "import sys; sys.path.append(\'scripts/core\'); from git_utils import get_current_commit; print(get_current_commit())"',
        { encoding: 'utf-8' }
      ).trim();

      const gitResult = execSync('git rev-parse --short HEAD', { encoding: 'utf-8' }).trim();

      expect(pythonResult).toBe(gitResult);
    });
  });

  describe('get_commit_message', () => {
    it('should get commit message for HEAD', () => {
      const currentCommit = execSync('git rev-parse --short HEAD', { encoding: 'utf-8' }).trim();

      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/core'); from git_utils import get_commit_message; print(get_commit_message('${currentCommit}'))"`,
        { encoding: 'utf-8' }
      ).trim();

      // Should return non-empty commit message
      expect(result.length).toBeGreaterThan(0);
    });

    it('should return empty string for invalid commit', () => {
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/core'); from git_utils import get_commit_message; print(get_commit_message('invalid123'))"`,
        { encoding: 'utf-8' }
      ).trim();

      expect(result).toBe('');
    });
  });

  describe('is_git_repo', () => {
    it('should return true when in git repository', () => {
      const result = execSync(
        'python -c "import sys; sys.path.append(\'scripts/core\'); from git_utils import is_git_repo; print(is_git_repo())"',
        { encoding: 'utf-8' }
      ).trim();

      expect(result).toBe('True');
    });
  });

  describe('count_commits_between', () => {
    it('should return 0 for same commit', () => {
      const commit = execSync('git rev-parse --short HEAD', { encoding: 'utf-8' }).trim();

      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/core'); from git_utils import count_commits_between; print(count_commits_between('${commit}', '${commit}'))"`,
        { encoding: 'utf-8' }
      ).trim();

      expect(parseInt(result)).toBe(0);
    });

    it('should return 0 for empty hashes', () => {
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/core'); from git_utils import count_commits_between; print(count_commits_between('', ''))"`,
        { encoding: 'utf-8' }
      ).trim();

      expect(parseInt(result)).toBe(0);
    });
  });

  describe('get_commit_diff_summary', () => {
    it('should return tuple of (insertions, deletions)', () => {
      const commit = execSync('git rev-parse --short HEAD', { encoding: 'utf-8' }).trim();

      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/core'); from git_utils import get_commit_diff_summary; ins, dels = get_commit_diff_summary('${commit}', '${commit}'); print(f'{ins},{dels}')"`,
        { encoding: 'utf-8' }
      ).trim();

      const [insertions, deletions] = result.split(',').map(Number);
      expect(insertions).toBeGreaterThanOrEqual(0);
      expect(deletions).toBeGreaterThanOrEqual(0);
    });

    it('should return (0, 0) for empty hashes', () => {
      const result = execSync(
        `python -c "import sys; sys.path.append('scripts/core'); from git_utils import get_commit_diff_summary; ins, dels = get_commit_diff_summary('', ''); print(f'{ins},{dels}')"`,
        { encoding: 'utf-8' }
      ).trim();

      expect(result).toBe('0,0');
    });
  });
});
