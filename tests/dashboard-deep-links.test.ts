import { describe, it, expect } from '@jest/globals';
import { readFileSync, existsSync } from 'fs';
import { join } from 'path';

describe('Dashboard Deep Links', () => {
  const dashboardPath = join(process.cwd(), 'dashboard.html');

  // Helper to check if dashboard exists and contains content
  const getDashboardContent = (): string => {
    if (!existsSync(dashboardPath)) {
      throw new Error('Dashboard not generated yet - run npm run dashboard first');
    }
    return readFileSync(dashboardPath, 'utf-8');
  };

  describe('VSCode Deep Links', () => {
    it('should include VSCode protocol links for CSV files', () => {
      const content = getDashboardContent();

      // Check for vscode:// protocol links
      expect(content).toMatch(/vscode:\/\/file\//);
    });

    it('should have clickable links to open SESSIONS.csv in VSCode', () => {
      const content = getDashboardContent();

      // Check for SESSIONS.csv VSCode link
      expect(content).toMatch(/vscode:\/\/file\/.*SESSIONS\.csv/);
    });

    it('should have clickable links to open PROJECT_PLAN.csv in VSCode', () => {
      const content = getDashboardContent();

      // Check for PROJECT_PLAN.csv VSCode link
      expect(content).toMatch(/vscode:\/\/file\/.*PROJECT_PLAN\.csv/);
    });

    it('should have clickable links to open ISSUES_LOG.csv in VSCode', () => {
      const content = getDashboardContent();

      // Check for ISSUES_LOG.csv VSCode link
      expect(content).toMatch(/vscode:\/\/file\/.*ISSUES_LOG\.csv/);
    });

    it('should include file path with line number for specific rows', () => {
      const content = getDashboardContent();

      // Check for line number syntax (vscode://file/path:line)
      expect(content).toMatch(/vscode:\/\/file\/.*:\d+/);
    });
  });

  describe('CSV Viewer Integration', () => {
    it('should include CSV viewer modal', () => {
      const content = getDashboardContent();

      // Check for CSV viewer modal element
      expect(content).toMatch(/csvViewerModal|viewCSV|csv-viewer/i);
    });

    it('should have view CSV buttons for each CSV file', () => {
      const content = getDashboardContent();

      // Check for view CSV functionality
      expect(content).toMatch(/view.*csv|View CSV/i);
    });

    it('should include CSV table renderer', () => {
      const content = getDashboardContent();

      // Check for CSV rendering function
      expect(content).toMatch(/renderCSV|displayCSV|showCSV/i);
    });
  });

  describe('Enhanced Drill-Down Features', () => {
    it('should include session drill-down with file links', () => {
      const content = getDashboardContent();

      // Session modal should exist (already implemented in DASH-024)
      expect(content).toMatch(/sessionModal|Session Details/);
    });

    it('should link to specific CSV rows from dashboard tables', () => {
      const content = getDashboardContent();

      // Check for data-row or row-link attributes
      expect(content).toMatch(/data-row|data-csv-row|row-\d+/);
    });

    it('should include quick action buttons for common operations', () => {
      const content = getDashboardContent();

      // Check for action buttons
      expect(content).toMatch(/Open in VSCode|View CSV|Edit/i);
    });
  });

  describe('File Path Generation', () => {
    it('should use absolute file paths for VSCode links', () => {
      const content = getDashboardContent();

      // VSCode links should use absolute paths
      const vscodeLinks = content.match(/vscode:\/\/file\/[^"'\s]+/g);

      if (vscodeLinks && vscodeLinks.length > 0) {
        // At least one link should exist
        expect(vscodeLinks.length).toBeGreaterThan(0);

        // Links should contain absolute path indicators (C:/ or c:/ or /)
        const hasAbsolutePath = vscodeLinks.some(link =>
          link.includes('C:/') || link.includes('c:/') || link.match(/vscode:\/\/file\/\//)
        );
        expect(hasAbsolutePath).toBe(true);
      }
    });
  });

  describe('CSV Data Attributes', () => {
    it('should include data attributes for CSV file paths', () => {
      const content = getDashboardContent();

      // Check for data-csv-path attributes
      expect(content).toMatch(/data-csv-path|data-file|data-csv/);
    });

    it('should include data attributes for row numbers', () => {
      const content = getDashboardContent();

      // Check for data-row attributes
      expect(content).toMatch(/data-row="\d+"|data-line="\d+"/);
    });
  });
});
