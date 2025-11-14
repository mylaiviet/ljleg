import { describe, it, expect, beforeEach } from '@jest/globals';
import { readFileSync } from 'fs';
import { join } from 'path';

// CSV Parser function (extracted from generate-dashboard.ts for testing)
function parseCSV(content: string): Record<string, string>[] {
  const lines = content.split('\n').filter(l => l.trim());
  if (lines.length < 2) return [];

  const headers = lines[0].split(',');
  const rows = [];

  for (let i = 1; i < lines.length; i++) {
    const values = lines[i].split(',');
    const row: Record<string, string> = {};
    headers.forEach((h, idx) => {
      row[h.trim()] = values[idx] ? values[idx].trim() : '';
    });
    rows.push(row);
  }

  return rows;
}

describe('CSV Parser', () => {
  describe('parseCSV', () => {
    it('should parse valid CSV with headers and data', () => {
      const csv = `Task_ID,Task_Name,Status
TASK-001,Test Task,Completed
TASK-002,Another Task,In Progress`;

      const result = parseCSV(csv);

      expect(result).toHaveLength(2);
      expect(result[0]).toEqual({
        Task_ID: 'TASK-001',
        Task_Name: 'Test Task',
        Status: 'Completed'
      });
      expect(result[1]).toEqual({
        Task_ID: 'TASK-002',
        Task_Name: 'Another Task',
        Status: 'In Progress'
      });
    });

    it('should return empty array for empty CSV', () => {
      const result = parseCSV('');
      expect(result).toEqual([]);
    });

    it('should return empty array for CSV with only headers', () => {
      const result = parseCSV('Task_ID,Task_Name,Status');
      expect(result).toEqual([]);
    });

    it('should handle CSV with empty values', () => {
      const csv = `Task_ID,Task_Name,Status
TASK-001,,Completed`;

      const result = parseCSV(csv);

      expect(result).toHaveLength(1);
      expect(result[0]).toEqual({
        Task_ID: 'TASK-001',
        Task_Name: '',
        Status: 'Completed'
      });
    });

    it('should trim whitespace from headers and values', () => {
      const csv = ` Task_ID , Task_Name , Status
 TASK-001 , Test Task , Completed `;

      const result = parseCSV(csv);

      expect(result).toHaveLength(1);
      expect(result[0]).toEqual({
        Task_ID: 'TASK-001',
        Task_Name: 'Test Task',
        Status: 'Completed'
      });
    });

    it('should filter out empty lines', () => {
      const csv = `Task_ID,Task_Name,Status

TASK-001,Test Task,Completed

TASK-002,Another Task,In Progress

`;

      const result = parseCSV(csv);
      expect(result).toHaveLength(2);
    });
  });

  describe('Real CSV Fixtures', () => {
    it('should parse sample-sessions.csv', () => {
      const content = readFileSync(join(__dirname, 'fixtures', 'sample-sessions.csv'), 'utf-8');
      const sessions = parseCSV(content);

      expect(sessions.length).toBeGreaterThan(0);
      expect(sessions[0]).toHaveProperty('Session_ID');
      expect(sessions[0]).toHaveProperty('Start_DateTime');
      expect(sessions[0]).toHaveProperty('Status');
    });

    it('should parse sample-tasks.csv', () => {
      const content = readFileSync(join(__dirname, 'fixtures', 'sample-tasks.csv'), 'utf-8');
      const tasks = parseCSV(content);

      expect(tasks.length).toBeGreaterThan(0);
      expect(tasks[0]).toHaveProperty('Task_ID');
      expect(tasks[0]).toHaveProperty('Task_Name');
      expect(tasks[0]).toHaveProperty('Status');
    });
  });
});

describe('Dashboard Metrics Calculation', () => {
  let tasks: Record<string, string>[];

  beforeEach(() => {
    const content = readFileSync(join(__dirname, 'fixtures', 'sample-tasks.csv'), 'utf-8');
    tasks = parseCSV(content);
  });

  it('should filter completed tasks correctly', () => {
    const completed = tasks.filter(t =>
      t.Status.includes('Completed') || t.Status.includes('✅')
    );

    expect(completed).toHaveLength(1);
    expect(completed[0].Task_ID).toBe('TASK-001');
  });

  it('should filter in-progress tasks correctly', () => {
    const inProgress = tasks.filter(t =>
      t.Status.includes('In Progress') || t.Status.includes('In_Progress')
    );

    expect(inProgress).toHaveLength(1);
    expect(inProgress[0].Task_ID).toBe('TASK-002');
  });

  it('should filter planned tasks correctly', () => {
    const planned = tasks.filter(t =>
      t.Status.includes('Planned')
    );

    expect(planned).toHaveLength(1);
    expect(planned[0].Task_ID).toBe('TASK-003');
  });

  it('should calculate priority distribution', () => {
    const priorityCounts: Record<string, number> = {};
    tasks.forEach(t => {
      const priority = t.Priority || 'Unknown';
      priorityCounts[priority] = (priorityCounts[priority] || 0) + 1;
    });

    expect(priorityCounts['🔴 Critical']).toBe(1);
    expect(priorityCounts['🟡 High']).toBe(1);
    expect(priorityCounts['🟢 Medium']).toBe(1);
  });

  it('should calculate module distribution', () => {
    const moduleCounts: Record<string, number> = {};
    tasks.forEach(t => {
      const module = t.Module || 'Unknown';
      moduleCounts[module] = (moduleCounts[module] || 0) + 1;
    });

    expect(moduleCounts['Core']).toBe(1);
    expect(moduleCounts['Frontend']).toBe(1);
    expect(moduleCounts['Backend']).toBe(1);
  });
});
