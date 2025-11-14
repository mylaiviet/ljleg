#!/usr/bin/env node
/**
 * Dashboard Generator for CredentialMate Orchestration
 * Generates standalone HTML dashboard with metrics, charts, and tables
 *
 * Usage: npm run dashboard
 */

import { readFileSync, writeFileSync } from 'fs';
import { join } from 'path';

// CSV Parsing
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

// VSCode Deep Link Helpers
function generateVSCodeLink(csvFile: string, lineNumber?: number): string {
  const absPath = join(process.cwd(), '.orchestration', csvFile).replace(/\\/g, '/');
  const line = lineNumber ? `:${lineNumber}` : '';
  return `vscode://file/${absPath}${line}`;
}

function createVSCodeButton(csvFile: string, lineNumber?: number, label: string = '📝'): string {
  const link = generateVSCodeLink(csvFile, lineNumber);
  return `<a href="${link}" class="ml-2 text-blue-400 hover:text-blue-300 text-sm" title="Open in VSCode">${label}</a>`;
}

function createCSVViewerButton(csvFile: string, label: string = '👁'): string {
  return `<button onclick="viewCSV('${csvFile}')" class="ml-2 text-green-400 hover:text-green-300 text-sm" title="View CSV">${label}</button>`;
}

// Load all CSV files
const basePath = join(process.cwd(), '.orchestration');

console.log('[DASHBOARD] Loading CSV files...');

const sessions = parseCSV(readFileSync(join(basePath, 'SESSIONS.csv'), 'utf-8'));
const tasks = parseCSV(readFileSync(join(basePath, 'PROJECT_PLAN.csv'), 'utf-8'));
const trackers = parseCSV(readFileSync(join(basePath, 'TRACKERS.csv'), 'utf-8'));
const issues = parseCSV(readFileSync(join(basePath, 'ISSUES_LOG.csv'), 'utf-8'));

console.log(`[OK] Loaded ${sessions.length} sessions, ${tasks.length} tasks, ${trackers.length} trackers, ${issues.length} issues`);

// Calculate metrics
const dashTasks = tasks.filter(t => t.Task_ID.startsWith('DASH-'));
const dashCompleted = dashTasks.filter(t => t.Status.includes('Completed') || t.Status.includes('✅'));
const dashInProgress = dashTasks.filter(t => t.Status.includes('In Progress') || t.Status.includes('In_Progress'));
const dashPlanned = dashTasks.filter(t => t.Status.includes('Planned'));

const allCompleted = tasks.filter(t => t.Status.includes('Completed') || t.Status.includes('✅'));
const allInProgress = tasks.filter(t => t.Status.includes('In Progress') || t.Status.includes('In_Progress'));

const openIssues = issues.filter(i => i.Status === 'Open' || i.Status === 'Pending').length;

const currentDate = new Date().toLocaleString('en-US', {
  month: 'long',
  day: 'numeric',
  year: 'numeric',
  hour: 'numeric',
  minute: 'numeric',
  second: 'numeric'
});

console.log('[CALC] Metrics calculated');

// Generate HTML
const html = `<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>CredentialMate Orchestration Dashboard</title>
  <script src="https://cdn.tailwindcss.com"></script>
  <script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.0/dist/chart.umd.min.js"></script>
  <script src="https://cdn.jsdelivr.net/npm/fuse.js@7.0.0"></script>
  <style>
    body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; }
    .metric-card { transition: transform 0.2s; }
    .metric-card:hover { transform: translateY(-2px); }
    .tab-button { transition: all 0.2s; cursor: pointer; }
    .tab-button.active { background-color: #3b82f6; color: white; }
    .tab-content { display: none; }
    .tab-content.active { display: block; }
    .search-highlight { background-color: #fbbf24; color: #000; }
    .modal { display: none; position: fixed; z-index: 50; inset: 0; background-color: rgba(0,0,0,0.75); }
    .modal.active { display: flex; align-items: center; justify-content: center; }
    .sortable { cursor: pointer; user-select: none; }
    .sortable:hover { background-color: #374151; }
  </style>
</head>
<body class="bg-gray-900 text-gray-100">
  <nav class="bg-gray-800 border-b border-gray-700 p-4">
    <div class="max-w-7xl mx-auto flex flex-col md:flex-row justify-between items-start md:items-center gap-4">
      <div>
        <h1 class="text-3xl font-bold">🎯 CredentialMate Orchestration Dashboard</h1>
        <div class="text-sm text-gray-400 mt-2">Last updated: ${currentDate}</div>
      </div>
      <div class="relative w-full md:w-96">
        <input
          type="text"
          id="globalSearch"
          placeholder="🔍 Search tasks, sessions, issues..."
          class="w-full px-4 py-2 bg-gray-700 border border-gray-600 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
        />
        <div id="searchResults" class="hidden absolute mt-2 w-full bg-gray-800 border border-gray-600 rounded-lg shadow-lg max-h-96 overflow-y-auto z-10"></div>
      </div>
    </div>
  </nav>

  <!-- Tab Navigation -->
  <div class="bg-gray-800 border-b border-gray-700">
    <div class="max-w-7xl mx-auto px-4">
      <div class="flex flex-wrap gap-2 py-3">
        <button class="tab-button active px-4 py-2 rounded-lg bg-gray-700" data-tab="overview">Overview</button>
        <button class="tab-button px-4 py-2 rounded-lg bg-gray-700" data-tab="active">Active Work</button>
        <button class="tab-button px-4 py-2 rounded-lg bg-gray-700" data-tab="blocked">Blocked</button>
        <button class="tab-button px-4 py-2 rounded-lg bg-gray-700" data-tab="completed">Completed</button>
        <button class="tab-button px-4 py-2 rounded-lg bg-gray-700" data-tab="issues">Issues</button>
        <button class="tab-button px-4 py-2 rounded-lg bg-gray-700" data-tab="sessions">Sessions</button>
        <button class="tab-button px-4 py-2 rounded-lg bg-gray-700" data-tab="compliance">Compliance</button>
      </div>
    </div>
  </div>

  <div class="max-w-7xl mx-auto px-4 py-8">

    <!-- OVERVIEW TAB -->
    <div class="tab-content active" data-tab="overview">
      <!-- Dashboard Enhancement Progress -->
      <div class="bg-blue-900 border-l-4 border-blue-500 p-6 mb-8 rounded">
      <h2 class="text-2xl font-bold mb-4">📊 Dashboard Enhancement Initiative (Session: 20251110-185214)</h2>
      <div class="grid grid-cols-1 md:grid-cols-4 gap-4">
        <div>
          <div class="text-3xl font-bold text-blue-300">${dashCompleted.length}/${dashTasks.length}</div>
          <div class="text-sm text-gray-300">Tasks Completed</div>
        </div>
        <div>
          <div class="text-3xl font-bold text-yellow-300">${dashInProgress.length}</div>
          <div class="text-sm text-gray-300">In Progress</div>
        </div>
        <div>
          <div class="text-3xl font-bold text-gray-300">${dashPlanned.length}</div>
          <div class="text-sm text-gray-300">Planned</div>
        </div>
        <div>
          <div class="text-3xl font-bold text-green-300">${Math.round(dashCompleted.length / dashTasks.length * 100)}%</div>
          <div class="text-sm text-gray-300">Progress</div>
        </div>
      </div>
      <div class="mt-4 bg-gray-800 rounded-full h-4">
        <div class="bg-blue-500 h-4 rounded-full" style="width: ${dashCompleted.length / dashTasks.length * 100}%"></div>
      </div>
    </div>

    <!-- Overall Metrics Cards -->
    <div class="grid grid-cols-1 md:grid-cols-4 gap-4 mb-8">
      <div class="metric-card bg-gray-800 rounded-lg p-6 border-l-4 border-blue-500">
        <div class="text-gray-400 text-sm font-medium uppercase">Total Tasks</div>
        <div class="text-4xl font-bold mt-2">${tasks.length}</div>
        <div class="text-sm text-gray-400 mt-2">${allCompleted.length} completed</div>
      </div>
      <div class="metric-card bg-gray-800 rounded-lg p-6 border-l-4 border-yellow-500">
        <div class="text-gray-400 text-sm font-medium uppercase">In Progress</div>
        <div class="text-4xl font-bold mt-2">${allInProgress.length}</div>
        <div class="text-sm text-gray-400 mt-2">Active work items</div>
      </div>
      <div class="metric-card bg-gray-800 rounded-lg p-6 border-l-4 border-green-500">
        <div class="text-gray-400 text-sm font-medium uppercase">Sessions</div>
        <div class="text-4xl font-bold mt-2">${sessions.length}</div>
        <div class="text-sm text-gray-400 mt-2">Work sessions logged</div>
      </div>
      <div class="metric-card bg-gray-800 rounded-lg p-6 border-l-4 border-red-500">
        <div class="text-gray-400 text-sm font-medium uppercase">Open Issues</div>
        <div class="text-4xl font-bold mt-2">${openIssues}</div>
        <div class="text-sm text-gray-400 mt-2">Needs resolution</div>
      </div>
    </div>

    <!-- Charts Row 1 -->
    <div class="grid grid-cols-1 md:grid-cols-2 gap-6 mb-8">
      <div class="bg-gray-800 rounded-lg p-6">
        <h3 class="text-xl font-bold mb-4">Task Status Distribution</h3>
        <canvas id="statusChart" height="200"></canvas>
      </div>
      <div class="bg-gray-800 rounded-lg p-6">
        <h3 class="text-xl font-bold mb-4">Dashboard Tasks Progress</h3>
        <canvas id="dashProgressChart" height="200"></canvas>
      </div>
    </div>

    <!-- Charts Row 2 -->
    <div class="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
      <div class="bg-gray-800 rounded-lg p-6">
        <h3 class="text-xl font-bold mb-4">Priority Distribution</h3>
        <canvas id="priorityChart" height="200"></canvas>
      </div>
      <div class="bg-gray-800 rounded-lg p-6">
        <h3 class="text-xl font-bold mb-4">Module Distribution</h3>
        <canvas id="moduleChart" height="200"></canvas>
      </div>
      <div class="bg-gray-800 rounded-lg p-6">
        <h3 class="text-xl font-bold mb-4">Agent Workload</h3>
        <canvas id="workloadChart" height="200"></canvas>
      </div>
    </div>

    <!-- Charts Row 3 -->
    <div class="grid grid-cols-1 md:grid-cols-2 gap-6 mb-8">
      <div class="bg-gray-800 rounded-lg p-6">
        <h3 class="text-xl font-bold mb-4">Completion Velocity (Last 10 Sessions)</h3>
        <canvas id="velocityChart" height="200"></canvas>
      </div>
      <div class="bg-gray-800 rounded-lg p-6">
        <h3 class="text-xl font-bold mb-4">Session Duration Trend</h3>
        <canvas id="durationChart" height="200"></canvas>
      </div>
    </div>

    <!-- Recent Sessions Table -->
    <div class="bg-gray-800 rounded-lg p-6 mb-8">
      <h2 class="text-xl font-bold mb-4">Recent Sessions</h2>
      <div class="overflow-x-auto">
        <table class="w-full text-sm">
          <thead>
            <tr class="border-b border-gray-700">
              <th class="text-left p-3">Session ID</th>
              <th class="text-left p-3">Agent</th>
              <th class="text-left p-3">Type</th>
              <th class="text-left p-3">Status</th>
              <th class="text-left p-3">Summary</th>
            </tr>
          </thead>
          <tbody>
            ${sessions.slice(-10).reverse().map(s => `
              <tr class="border-b border-gray-700 hover:bg-gray-700">
                <td class="p-3 font-mono text-blue-400">${s.Session_ID}</td>
                <td class="p-3">${s.Agent}</td>
                <td class="p-3">${s.Session_Type}</td>
                <td class="p-3">
                  <span class="px-2 py-1 rounded text-xs ${s.Status === 'Complete' ? 'bg-green-900 text-green-300' : 'bg-blue-900 text-blue-300'}">
                    ${s.Status}
                  </span>
                </td>
                <td class="p-3 text-gray-300">${s.Summary.substring(0, 100)}${s.Summary.length > 100 ? '...' : ''}</td>
              </tr>
            `).join('')}
          </tbody>
        </table>
      </div>
    </div>

    <!-- DASH Tasks Table -->
    <div class="bg-gray-800 rounded-lg p-6">
      <h2 class="text-xl font-bold mb-4">Dashboard Enhancement Tasks (DASH-001 to DASH-038)</h2>
      <div class="overflow-x-auto">
        <table class="w-full text-sm">
          <thead>
            <tr class="border-b border-gray-700">
              <th class="text-left p-3">Task ID</th>
              <th class="text-left p-3">Name</th>
              <th class="text-left p-3">Status</th>
              <th class="text-left p-3">Priority</th>
              <th class="text-left p-3">Estimated Hours</th>
            </tr>
          </thead>
          <tbody>
            ${dashTasks.map((t, idx) => `
              <tr class="border-b border-gray-700 hover:bg-gray-700" data-csv-path="PROJECT_PLAN.csv" data-row="${tasks.findIndex(task => task.Task_ID === t.Task_ID) + 2}">
                <td class="p-3 font-mono text-blue-400">
                  ${t.Task_ID}
                  ${createVSCodeButton('PROJECT_PLAN.csv', tasks.findIndex(task => task.Task_ID === t.Task_ID) + 2)}
                  ${createCSVViewerButton('PROJECT_PLAN.csv')}
                </td>
                <td class="p-3">${t.Task_Name}</td>
                <td class="p-3">
                  <span class="px-2 py-1 rounded text-xs ${
                    t.Status.includes('Completed') || t.Status.includes('✅')
                      ? 'bg-green-900 text-green-300'
                      : t.Status.includes('In Progress') || t.Status.includes('In_Progress')
                      ? 'bg-yellow-900 text-yellow-300'
                      : 'bg-gray-700 text-gray-300'
                  }">
                    ${t.Status}
                  </span>
                </td>
                <td class="p-3">${t.Priority}</td>
                <td class="p-3">${t.Estimated_Hours}h</td>
              </tr>
            `).join('')}
          </tbody>
        </table>
      </div>
    </div>
    </div> <!-- End Overview Tab -->

    <!-- ACTIVE WORK TAB -->
    <div class="tab-content" data-tab="active">
      <div class="bg-gray-800 rounded-lg p-6">
        <h2 class="text-xl font-bold mb-4">Active Work Items</h2>
        <div class="overflow-x-auto">
          <table class="w-full text-sm">
            <thead>
              <tr class="border-b border-gray-700">
                <th class="text-left p-3 sortable" data-sort="Task_ID">Task ID ↕</th>
                <th class="text-left p-3 sortable" data-sort="Task_Name">Task Name ↕</th>
                <th class="text-left p-3 sortable" data-sort="Priority">Priority ↕</th>
                <th class="text-left p-3 sortable" data-sort="Agent">Agent ↕</th>
                <th class="text-left p-3">Est. Hours</th>
              </tr>
            </thead>
            <tbody id="activeTasksBody">
              ${allInProgress.map(t => `
                <tr class="border-b border-gray-700 hover:bg-gray-700">
                  <td class="p-3 font-mono text-blue-400">${t.Task_ID}</td>
                  <td class="p-3">${t.Task_Name}</td>
                  <td class="p-3">${t.Priority}</td>
                  <td class="p-3">${t.Agent}</td>
                  <td class="p-3">${t.Estimated_Hours}h</td>
                </tr>
              `).join('')}
            </tbody>
          </table>
        </div>
      </div>
    </div>

    <!-- BLOCKED TAB -->
    <div class="tab-content" data-tab="blocked">
      <div class="bg-gray-800 rounded-lg p-6">
        <h2 class="text-xl font-bold mb-4">Blocked Tasks</h2>
        <div class="overflow-x-auto">
          <table class="w-full text-sm">
            <thead>
              <tr class="border-b border-gray-700">
                <th class="text-left p-3">Task ID</th>
                <th class="text-left p-3">Task Name</th>
                <th class="text-left p-3">Blocked By</th>
                <th class="text-left p-3">Dependencies</th>
              </tr>
            </thead>
            <tbody>
              ${tasks.filter(t => t.Status.includes('Blocked') || t.Status.includes('Backlog')).map(t => `
                <tr class="border-b border-gray-700 hover:bg-gray-700">
                  <td class="p-3 font-mono text-blue-400">${t.Task_ID}</td>
                  <td class="p-3">${t.Task_Name}</td>
                  <td class="p-3"><span class="px-2 py-1 bg-red-900 text-red-300 rounded text-xs">${t.Status}</span></td>
                  <td class="p-3 text-sm text-gray-400">${t.Dependencies || 'None'}</td>
                </tr>
              `).join('')}
            </tbody>
          </table>
        </div>
      </div>
    </div>

    <!-- COMPLETED TAB -->
    <div class="tab-content" data-tab="completed">
      <div class="bg-gray-800 rounded-lg p-6">
        <h2 class="text-xl font-bold mb-4">Completed Tasks (${allCompleted.length} total)</h2>
        <div class="overflow-x-auto">
          <table class="w-full text-sm">
            <thead>
              <tr class="border-b border-gray-700">
                <th class="text-left p-3">Task ID</th>
                <th class="text-left p-3">Task Name</th>
                <th class="text-left p-3">Agent</th>
                <th class="text-left p-3">Module</th>
                <th class="text-left p-3">Completed</th>
              </tr>
            </thead>
            <tbody>
              ${allCompleted.slice(-50).reverse().map(t => `
                <tr class="border-b border-gray-700 hover:bg-gray-700">
                  <td class="p-3 font-mono text-blue-400">${t.Task_ID}</td>
                  <td class="p-3">${t.Task_Name}</td>
                  <td class="p-3">${t.Agent}</td>
                  <td class="p-3"><span class="px-2 py-1 bg-purple-900 text-purple-300 rounded text-xs">${t.Module}</span></td>
                  <td class="p-3 text-green-400">✓</td>
                </tr>
              `).join('')}
            </tbody>
          </table>
        </div>
      </div>
    </div>

    <!-- ISSUES TAB -->
    <div class="tab-content" data-tab="issues">
      <div class="bg-gray-800 rounded-lg p-6">
        <h2 class="text-xl font-bold mb-4">Issues Log (${issues.length} total, ${openIssues} open)</h2>
        <div class="overflow-x-auto">
          <table class="w-full text-sm">
            <thead>
              <tr class="border-b border-gray-700">
                <th class="text-left p-3">Issue ID</th>
                <th class="text-left p-3">Title</th>
                <th class="text-left p-3">Status</th>
                <th class="text-left p-3">Severity</th>
                <th class="text-left p-3">Created</th>
              </tr>
            </thead>
            <tbody>
              ${issues.slice(-30).reverse().map((i, idx) => `
                <tr class="border-b border-gray-700 hover:bg-gray-700" data-csv-path="ISSUES_LOG.csv" data-row="${issues.length - idx + 1}">
                  <td class="p-3 font-mono text-blue-400">
                    ${i.Issue_ID}
                    ${createVSCodeButton('ISSUES_LOG.csv', issues.length - idx + 1)}
                    ${createCSVViewerButton('ISSUES_LOG.csv')}
                  </td>
                  <td class="p-3">${i.Title || i.Description?.substring(0, 50) || 'N/A'}</td>
                  <td class="p-3">
                    <span class="px-2 py-1 rounded text-xs ${
                      i.Status === 'Open' || i.Status === 'Pending'
                        ? 'bg-red-900 text-red-300'
                        : 'bg-green-900 text-green-300'
                    }">
                      ${i.Status}
                    </span>
                  </td>
                  <td class="p-3">${i.Severity || 'N/A'}</td>
                  <td class="p-3 text-gray-400">${i.Created_At || 'N/A'}</td>
                </tr>
              `).join('')}
            </tbody>
          </table>
        </div>
      </div>
    </div>

    <!-- SESSIONS TAB -->
    <div class="tab-content" data-tab="sessions">
      <div class="bg-gray-800 rounded-lg p-6">
        <h2 class="text-xl font-bold mb-4">All Sessions (${sessions.length} total)</h2>
        <div class="overflow-x-auto">
          <table class="w-full text-sm">
            <thead>
              <tr class="border-b border-gray-700">
                <th class="text-left p-3">Session ID</th>
                <th class="text-left p-3">Agent</th>
                <th class="text-left p-3">Type</th>
                <th class="text-left p-3">Status</th>
                <th class="text-left p-3">Duration</th>
                <th class="text-left p-3">Summary</th>
              </tr>
            </thead>
            <tbody>
              ${sessions.reverse().map((s, idx) => `
                <tr class="border-b border-gray-700 hover:bg-gray-700 cursor-pointer session-row" data-session-id="${s.Session_ID}" data-csv-path="SESSIONS.csv" data-row="${sessions.length - idx + 1}">
                  <td class="p-3 font-mono text-blue-400">
                    ${s.Session_ID}
                    ${createVSCodeButton('SESSIONS.csv', sessions.length - idx + 1)}
                    ${createCSVViewerButton('SESSIONS.csv')}
                  </td>
                  <td class="p-3">${s.Agent}</td>
                  <td class="p-3">${s.Session_Type}</td>
                  <td class="p-3">
                    <span class="px-2 py-1 rounded text-xs ${s.Status === 'Complete' ? 'bg-green-900 text-green-300' : 'bg-blue-900 text-blue-300'}">
                      ${s.Status}
                    </span>
                  </td>
                  <td class="p-3">${s.Duration_Minutes ? parseFloat(s.Duration_Minutes).toFixed(0) + 'm' : 'N/A'}</td>
                  <td class="p-3 text-gray-300">${s.Summary.substring(0, 80)}${s.Summary.length > 80 ? '...' : ''}</td>
                </tr>
              `).join('')}
            </tbody>
          </table>
        </div>
      </div>
    </div>

    <!-- COMPLIANCE TAB -->
    <div class="tab-content" data-tab="compliance">
      <div class="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
        <div class="bg-gray-800 rounded-lg p-6 border-l-4 border-green-500">
          <div class="text-gray-400 text-sm font-medium uppercase">Total Tasks</div>
          <div class="text-4xl font-bold mt-2">${tasks.length}</div>
          <div class="text-sm text-gray-400 mt-2">All tracked tasks</div>
        </div>
        <div class="bg-gray-800 rounded-lg p-6 border-l-4 border-blue-500">
          <div class="text-gray-400 text-sm font-medium uppercase">Completion Rate</div>
          <div class="text-4xl font-bold mt-2">${Math.round(allCompleted.length / tasks.length * 100)}%</div>
          <div class="text-sm text-gray-400 mt-2">${allCompleted.length} / ${tasks.length} tasks</div>
        </div>
        <div class="bg-gray-800 rounded-lg p-6 border-l-4 border-yellow-500">
          <div class="text-gray-400 text-sm font-medium uppercase">Work Sessions</div>
          <div class="text-4xl font-bold mt-2">${sessions.length}</div>
          <div class="text-sm text-gray-400 mt-2">Tracked sessions</div>
        </div>
      </div>

      <div class="bg-gray-800 rounded-lg p-6">
        <h2 class="text-xl font-bold mb-4">Recent Activity Compliance</h2>
        <div class="space-y-4">
          <div class="flex items-center justify-between p-4 bg-gray-700 rounded">
            <span>Session Documentation</span>
            <span class="text-green-400">✓ ${sessions.length} sessions logged</span>
          </div>
          <div class="flex items-center justify-between p-4 bg-gray-700 rounded">
            <span>Task Tracking</span>
            <span class="text-green-400">✓ ${tasks.length} tasks tracked</span>
          </div>
          <div class="flex items-center justify-between p-4 bg-gray-700 rounded">
            <span>Issue Management</span>
            <span class="${openIssues > 0 ? 'text-yellow-400' : 'text-green-400'}">${openIssues > 0 ? '⚠' : '✓'} ${openIssues} open issues</span>
          </div>
        </div>
      </div>
    </div>

  </div> <!-- End max-w-7xl container -->

  <!-- Session Detail Modal -->
  <div id="sessionModal" class="modal">
    <div class="bg-gray-800 rounded-lg p-6 max-w-4xl w-full mx-4 max-h-[90vh] overflow-y-auto">
      <div class="flex justify-between items-start mb-4">
        <h2 class="text-2xl font-bold" id="modalTitle">Session Details</h2>
        <button onclick="closeModal()" class="text-gray-400 hover:text-white text-2xl">&times;</button>
      </div>
      <div id="modalContent"></div>
    </div>
  </div>

  <!-- CSV Viewer Modal -->
  <div id="csvViewerModal" class="modal">
    <div class="bg-gray-800 rounded-lg p-6 max-w-6xl w-full mx-4 max-h-[90vh] overflow-y-auto">
      <div class="flex justify-between items-start mb-4">
        <h2 class="text-2xl font-bold" id="csvModalTitle">CSV Viewer</h2>
        <button onclick="closeCSVViewer()" class="text-gray-400 hover:text-white text-2xl">&times;</button>
      </div>
      <div id="csvModalContent" class="overflow-x-auto"></div>
    </div>
  </div>

  <script>
    // ========== DATA ==========
    const allTasks = ${JSON.stringify(tasks)};
    const allSessions = ${JSON.stringify(sessions)};
    const allIssues = ${JSON.stringify(issues)};

    // ========== TAB SWITCHING ==========
    document.querySelectorAll('.tab-button').forEach(btn => {
      btn.addEventListener('click', () => {
        const targetTab = btn.dataset.tab;

        // Update button states
        document.querySelectorAll('.tab-button').forEach(b => b.classList.remove('active'));
        btn.classList.add('active');

        // Update content visibility
        document.querySelectorAll('.tab-content').forEach(content => {
          content.classList.remove('active');
        });
        document.querySelector(\`.tab-content[data-tab="\${targetTab}"]\`).classList.add('active');
      });
    });

    // ========== CHARTS ==========
    // 1. Task Status Distribution (Doughnut)
    const statusCtx = document.getElementById('statusChart').getContext('2d');
    new Chart(statusCtx, {
      type: 'doughnut',
      data: {
        labels: ['Completed', 'In Progress', 'Planned/Backlog'],
        datasets: [{
          data: [${allCompleted.length}, ${allInProgress.length}, ${tasks.length - allCompleted.length - allInProgress.length}],
          backgroundColor: ['#10b981', '#f59e0b', '#6b7280']
        }]
      },
      options: {
        responsive: true,
        plugins: {
          legend: { labels: { color: '#fff' } }
        }
      }
    });

    // 2. Dashboard Tasks Progress (Bar)
    const dashCtx = document.getElementById('dashProgressChart').getContext('2d');
    new Chart(dashCtx, {
      type: 'bar',
      data: {
        labels: ['Completed', 'In Progress', 'Planned'],
        datasets: [{
          label: 'Dashboard Tasks',
          data: [${dashCompleted.length}, ${dashInProgress.length}, ${dashPlanned.length}],
          backgroundColor: ['#3b82f6', '#fbbf24', '#9ca3af']
        }]
      },
      options: {
        responsive: true,
        plugins: {
          legend: { labels: { color: '#fff' } }
        },
        scales: {
          y: {
            beginAtZero: true,
            ticks: { color: '#fff' }
          },
          x: {
            ticks: { color: '#fff' }
          }
        }
      }
    });

    // 3. Priority Distribution (Pie)
    const priorityCounts = {};
    allTasks.forEach(t => {
      const priority = t.Priority || 'Unknown';
      priorityCounts[priority] = (priorityCounts[priority] || 0) + 1;
    });
    const priorityCtx = document.getElementById('priorityChart').getContext('2d');
    new Chart(priorityCtx, {
      type: 'pie',
      data: {
        labels: Object.keys(priorityCounts),
        datasets: [{
          data: Object.values(priorityCounts),
          backgroundColor: ['#ef4444', '#f59e0b', '#10b981', '#6b7280']
        }]
      },
      options: {
        responsive: true,
        plugins: {
          legend: { labels: { color: '#fff' } }
        }
      }
    });

    // 4. Module Distribution (Doughnut)
    const moduleCounts = {};
    allTasks.forEach(t => {
      const module = t.Module || 'Unknown';
      moduleCounts[module] = (moduleCounts[module] || 0) + 1;
    });
    const moduleCtx = document.getElementById('moduleChart').getContext('2d');
    new Chart(moduleCtx, {
      type: 'doughnut',
      data: {
        labels: Object.keys(moduleCounts).slice(0, 10),
        datasets: [{
          data: Object.values(moduleCounts).slice(0, 10),
          backgroundColor: ['#3b82f6', '#8b5cf6', '#ec4899', '#f59e0b', '#10b981', '#06b6d4', '#6366f1', '#f43f5e', '#84cc16', '#6b7280']
        }]
      },
      options: {
        responsive: true,
        plugins: {
          legend: { labels: { color: '#fff' } }
        }
      }
    });

    // 5. Agent Workload (Bar)
    const agentCounts = {};
    allTasks.forEach(t => {
      const agent = t.Agent || 'Unknown';
      agentCounts[agent] = (agentCounts[agent] || 0) + 1;
    });
    const workloadCtx = document.getElementById('workloadChart').getContext('2d');
    new Chart(workloadCtx, {
      type: 'bar',
      data: {
        labels: Object.keys(agentCounts),
        datasets: [{
          label: 'Tasks',
          data: Object.values(agentCounts),
          backgroundColor: '#3b82f6'
        }]
      },
      options: {
        responsive: true,
        plugins: {
          legend: { labels: { color: '#fff' } }
        },
        scales: {
          y: {
            beginAtZero: true,
            ticks: { color: '#fff' }
          },
          x: {
            ticks: { color: '#fff', maxRotation: 45, minRotation: 45 }
          }
        }
      }
    });

    // 6. Completion Velocity (Line)
    const recentSessions = allSessions.slice(-10).reverse();
    const velocityCtx = document.getElementById('velocityChart').getContext('2d');
    new Chart(velocityCtx, {
      type: 'line',
      data: {
        labels: recentSessions.map(s => s.Session_ID.split('-')[1] || s.Session_ID),
        datasets: [{
          label: 'Tasks Completed',
          data: recentSessions.map(s => parseInt(s.Tasks_Completed) || 0),
          borderColor: '#10b981',
          backgroundColor: 'rgba(16, 185, 129, 0.1)',
          tension: 0.4,
          fill: true
        }]
      },
      options: {
        responsive: true,
        plugins: {
          legend: { labels: { color: '#fff' } }
        },
        scales: {
          y: {
            beginAtZero: true,
            ticks: { color: '#fff' }
          },
          x: {
            ticks: { color: '#fff', maxRotation: 45, minRotation: 45 }
          }
        }
      }
    });

    // 7. Session Duration Trend (Line)
    const durationCtx = document.getElementById('durationChart').getContext('2d');
    new Chart(durationCtx, {
      type: 'line',
      data: {
        labels: recentSessions.map(s => s.Session_ID.split('-')[1] || s.Session_ID),
        datasets: [{
          label: 'Duration (minutes)',
          data: recentSessions.map(s => parseFloat(s.Duration_Minutes) || 0),
          borderColor: '#f59e0b',
          backgroundColor: 'rgba(245, 158, 11, 0.1)',
          tension: 0.4,
          fill: true
        }]
      },
      options: {
        responsive: true,
        plugins: {
          legend: { labels: { color: '#fff' } }
        },
        scales: {
          y: {
            beginAtZero: true,
            ticks: { color: '#fff' }
          },
          x: {
            ticks: { color: '#fff', maxRotation: 45, minRotation: 45 }
          }
        }
      }
    });

    // ========== FUZZY SEARCH ==========
    const fuse = new Fuse(allTasks.concat(allSessions.map(s => ({...s, _type: 'session'}))).concat(allIssues.map(i => ({...i, _type: 'issue'}))), {
      keys: ['Task_ID', 'Task_Name', 'Description', 'Session_ID', 'Summary', 'Issue_ID', 'Title'],
      threshold: 0.3
    });

    const searchInput = document.getElementById('globalSearch');
    const searchResults = document.getElementById('searchResults');

    searchInput.addEventListener('input', (e) => {
      const query = e.target.value.trim();

      if (query.length < 2) {
        searchResults.classList.add('hidden');
        return;
      }

      const results = fuse.search(query).slice(0, 10);

      if (results.length === 0) {
        searchResults.innerHTML = '<div class="p-4 text-gray-400">No results found</div>';
        searchResults.classList.remove('hidden');
        return;
      }

      searchResults.innerHTML = results.map(result => {
        const item = result.item;
        const type = item._type || 'task';
        const id = item.Task_ID || item.Session_ID || item.Issue_ID;
        const title = item.Task_Name || item.Summary || item.Title || 'N/A';

        return \`
          <div class="p-3 hover:bg-gray-700 border-b border-gray-700 cursor-pointer">
            <div class="flex items-center gap-2">
              <span class="text-blue-400 font-mono text-sm">\${id}</span>
              <span class="px-2 py-1 bg-gray-600 text-xs rounded">\${type}</span>
            </div>
            <div class="text-gray-300 mt-1">\${title.substring(0, 80)}</div>
          </div>
        \`;
      }).join('');

      searchResults.classList.remove('hidden');
    });

    // Close search results when clicking outside
    document.addEventListener('click', (e) => {
      if (!searchInput.contains(e.target) && !searchResults.contains(e.target)) {
        searchResults.classList.add('hidden');
      }
    });

    // ========== SESSION MODAL ==========
    document.querySelectorAll('.session-row').forEach(row => {
      row.addEventListener('click', () => {
        const sessionId = row.dataset.sessionId;
        const session = allSessions.find(s => s.Session_ID === sessionId);

        if (!session) return;

        document.getElementById('modalTitle').textContent = \`Session: \${sessionId}\`;
        document.getElementById('modalContent').innerHTML = \`
          <div class="space-y-4">
            <div class="grid grid-cols-2 gap-4">
              <div><strong class="text-gray-400">Agent:</strong> \${session.Agent}</div>
              <div><strong class="text-gray-400">Type:</strong> \${session.Session_Type}</div>
              <div><strong class="text-gray-400">Status:</strong> \${session.Status}</div>
              <div><strong class="text-gray-400">Duration:</strong> \${session.Duration_Minutes ? parseFloat(session.Duration_Minutes).toFixed(0) + ' minutes' : 'N/A'}</div>
              <div><strong class="text-gray-400">Started:</strong> \${session.Start_DateTime || 'N/A'}</div>
              <div><strong class="text-gray-400">Ended:</strong> \${session.End_DateTime || 'N/A'}</div>
            </div>
            <div>
              <strong class="text-gray-400">Summary:</strong>
              <p class="mt-2 text-gray-300">\${session.Summary}</p>
            </div>
            <div class="grid grid-cols-2 gap-4">
              <div><strong class="text-gray-400">Tasks Completed:</strong> \${session.Tasks_Completed || '0'}</div>
              <div><strong class="text-gray-400">Issues Logged:</strong> \${session.Issues_Logged || '0'}</div>
              <div><strong class="text-gray-400">Git Start:</strong> <span class="font-mono text-sm">\${session.Git_Commit_Start || 'N/A'}</span></div>
              <div><strong class="text-gray-400">Git End:</strong> <span class="font-mono text-sm">\${session.Git_Commit_End || 'N/A'}</span></div>
            </div>
            <div><strong class="text-gray-400">Notes:</strong><p class="mt-2 text-gray-300">\${session.Notes || 'No notes'}</p></div>
          </div>
        \`;

        document.getElementById('sessionModal').classList.add('active');
      });
    });

    function closeModal() {
      document.getElementById('sessionModal').classList.remove('active');
    }

    // Close modal on background click
    document.getElementById('sessionModal').addEventListener('click', (e) => {
      if (e.target.id === 'sessionModal') {
        closeModal();
      }
    });

    // CSV Viewer Functions
    function closeCSVViewer() {
      const modal = document.getElementById('csvViewerModal');
      if (modal) {
        modal.classList.remove('active');
      }
    }

    async function viewCSV(csvFile) {
      try {
        const modal = document.getElementById('csvViewerModal');
        const title = document.getElementById('csvModalTitle');
        const content = document.getElementById('csvModalContent');

        // Show loading state
        title.textContent = \`Loading \${csvFile}...\`;
        content.innerHTML = '<p class="text-gray-400">Loading CSV data...</p>';
        modal.classList.add('active');

        // Note: In production, this would fetch from server
        // For static dashboard, we'll show a message about VSCode links
        title.textContent = \`\${csvFile}\`;
        content.innerHTML = \`
          <div class="bg-gray-700 p-4 rounded">
            <p class="text-yellow-400 mb-2">📋 CSV File: <strong>\${csvFile}</strong></p>
            <p class="text-gray-300 mb-4">This is a static HTML dashboard. Use the VSCode link buttons (📝) to open CSV files directly in your editor.</p>
            <p class="text-gray-400 text-sm">In a server environment, CSV contents would be displayed here.</p>
          </div>
        \`;
      } catch (error) {
        console.error('Error viewing CSV:', error);
        const content = document.getElementById('csvModalContent');
        if (content) {
          content.innerHTML = \`<p class="text-red-400">Error loading CSV: \${error.message}</p>\`;
        }
      }
    }

    function renderCSV(csvData, title) {
      const modal = document.getElementById('csvViewerModal');
      const modalTitle = document.getElementById('csvModalTitle');
      const content = document.getElementById('csvModalContent');

      if (!csvData || csvData.length === 0) {
        content.innerHTML = '<p class="text-gray-400">No data available</p>';
        return;
      }

      modalTitle.textContent = title || 'CSV Data';

      // Parse CSV data (assume first row is headers)
      const rows = csvData.split('\\n').filter(row => row.trim());
      if (rows.length === 0) {
        content.innerHTML = '<p class="text-gray-400">Empty CSV file</p>';
        return;
      }

      const headers = rows[0].split(',').map(h => h.trim());
      const dataRows = rows.slice(1);

      let tableHTML = \`
        <table class="w-full text-sm">
          <thead>
            <tr class="bg-gray-700">
              \${headers.map(h => \`<th class="p-2 text-left border border-gray-600">\${h}</th>\`).join('')}
            </tr>
          </thead>
          <tbody>
      \`;

      dataRows.forEach((row, idx) => {
        const cells = row.split(',').map(c => c.trim());
        tableHTML += \`
          <tr class="\${idx % 2 === 0 ? 'bg-gray-800' : 'bg-gray-750'}">
            \${cells.map(c => \`<td class="p-2 border border-gray-600">\${c}</td>\`).join('')}
          </tr>
        \`;
      });

      tableHTML += \`
          </tbody>
        </table>
      \`;

      content.innerHTML = tableHTML;
      modal.classList.add('active');
    }

    // Close CSV viewer modal on background click
    document.getElementById('csvViewerModal').addEventListener('click', (e) => {
      if (e.target.id === 'csvViewerModal') {
        closeCSVViewer();
      }
    });
  </script>
</body>
</html>`;

// Write dashboard
const outputPath = join(process.cwd(), 'dashboard.html');
writeFileSync(outputPath, html);

console.log(`[OK] Dashboard generated: dashboard.html (${html.length} bytes)`);
console.log(`[OK] Open dashboard: open dashboard.html`);
