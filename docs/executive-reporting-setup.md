# Executive Reporting Setup Guide

## Overview

The CredentialMate executive reporting system provides program/product manager level daily standup reports, KPI metrics dashboards, and trend analysis for project orchestration.

## Features

### 1. Daily Standup Reports
Generate HTML standup reports with:
- Yesterday's progress (completed tasks and resolved issues)
- Today's focus (in-progress tasks)
- Blockers and risks (critical issues, blocked tasks, dependencies)
- Key metrics (completion rate, velocity, open issues)
- Next actions (prioritized recommendations)

### 2. KPI Metrics Dashboard
Visual dashboard with:
- Task completion rates
- Issue resolution metrics
- Velocity trends
- Agent workload distribution
- Quality scores

### 3. Weekly Executive Summary
One-page executive summary with:
- Week-over-week comparisons
- Key trends and progress
- Sprint highlights
- Next week focus areas

### 4. Trend Analysis
Historical tracking:
- Multi-day trend analysis
- Completion rate trends
- Velocity changes
- Issue resolution patterns

## Quick Start

### Generate Daily Standup Report

```bash
# Generate standup report (HTML saved to docs/reports/daily/)
python scripts/credctl.py executive standup

# Generate standup and send email alert if risks detected
python scripts/credctl.py executive standup --email

# Generate with custom output path
python scripts/credctl.py executive standup --output my_report.html
```

### Generate Metrics Dashboard

```bash
# Generate KPI dashboard (HTML saved to docs/reports/metrics/)
python scripts/credctl.py executive metrics

# Generate with custom output path
python scripts/credctl.py executive metrics --output my_dashboard.html
```

### Generate Weekly Summary

```bash
# Generate weekly executive summary (HTML saved to docs/reports/weekly/)
python scripts/credctl.py executive weekly
```

### Analyze Trends

```bash
# View 7-day trends (default)
python scripts/credctl.py executive trends

# View 30-day trends
python scripts/credctl.py executive trends --days 30
```

## Email Alert Configuration

### Setup Steps

1. **Copy the template file:**
   ```bash
   cp .orchestration/email_config.yaml.template .orchestration/email_config.yaml
   ```

2. **Edit the configuration:**
   Open `.orchestration/email_config.yaml` and fill in your SMTP settings.

3. **Test the configuration:**
   ```bash
   python scripts/credctl.py executive test-email
   ```

### Gmail Configuration

If using Gmail, you need to:

1. Enable 2-factor authentication on your Google account
2. Generate an App Password at: https://myaccount.google.com/apppasswords
3. Use the 16-character app password in the configuration

**Example Gmail Configuration:**

```yaml
smtp:
  host: smtp.gmail.com
  port: 587
  use_tls: true
  username: your-gmail@gmail.com
  password: xxxx xxxx xxxx xxxx  # 16-character app password from Google

sender:
  from_email: credentialmate@gmail.com
  from_name: CredentialMate Orchestration

recipients:
  primary: sponsor@example.com

alerts:
  enabled: true
  min_severity: medium
  attach_report: true
```

### Microsoft 365 / Outlook Configuration

**Example Outlook Configuration:**

```yaml
smtp:
  host: smtp.office365.com
  port: 587
  use_tls: true
  username: your-email@outlook.com
  password: your-password

sender:
  from_email: credentialmate@outlook.com
  from_name: CredentialMate Orchestration

recipients:
  primary: sponsor@example.com

alerts:
  enabled: true
  min_severity: medium
  attach_report: true
```

### SendGrid Configuration

**Example SendGrid Configuration:**

```yaml
smtp:
  host: smtp.sendgrid.net
  port: 587
  use_tls: true
  username: apikey
  password: your-sendgrid-api-key

sender:
  from_email: credentialmate@yourdomain.com
  from_name: CredentialMate Orchestration

recipients:
  primary: sponsor@example.com

alerts:
  enabled: true
  min_severity: medium
  attach_report: true
```

## Alert Severity Levels

Email alerts are triggered based on risk severity:

- **HIGH**: Multiple critical issues or blocked tasks (always sends email)
- **MEDIUM**: Some issues requiring attention (configurable)
- **LOW**: Minor issues (configurable)

Configure `min_severity` in `email_config.yaml`:
- `high` - Only send for high-severity risks
- `medium` - Send for medium and high-severity risks (recommended)
- `low` - Send for all detected risks

## Report Locations

Generated reports are saved to:

- **Daily Standup**: `docs/reports/daily/STANDUP_YYYYMMDD_HHMMSS.html`
- **Metrics Dashboard**: `docs/reports/metrics/METRICS_YYYYMMDD_HHMMSS.html`
- **Weekly Summary**: `docs/reports/weekly/SUMMARY_YYYY_WWW.html`

## Metrics History

Historical metrics are tracked in:
- `.orchestration/METRICS_HISTORY.csv`

This file is automatically updated when you run:
- `credctl executive weekly`

You can manually record current metrics at any time by running the weekly command.

## Security Notes

**IMPORTANT**:
- Never commit `.orchestration/email_config.yaml` to version control
- This file is automatically excluded in `.gitignore`
- The template file (`.orchestration/email_config.yaml.template`) is safe to commit

## Troubleshooting

### Email Alerts Not Sending

1. Verify configuration:
   ```bash
   python scripts/credctl.py executive test-email
   ```

2. Common issues:
   - **Gmail**: Ensure 2FA is enabled and you're using an app password (not your regular password)
   - **Outlook**: Check that SMTP is enabled for your account
   - **Firewall**: Ensure port 587 is not blocked
   - **Credentials**: Verify username and password are correct

### No Trend Data Available

Trend analysis requires historical data. Run the weekly command to start recording:
```bash
python scripts/credctl.py executive weekly
```

After recording metrics over several days, trend analysis will show meaningful data.

### HTML Reports Not Opening

If the file path contains spaces or special characters, try:
1. Copy the full path from the command output
2. Open manually in your browser
3. Or use the `--output` option to specify a custom path without spaces

## Integration with Workflows

### Daily Routine

**Morning Standup:**
```bash
# Generate today's standup report
python scripts/credctl.py executive standup --email
```

### Weekly Routine

**End of Week:**
```bash
# Generate weekly summary (also records metrics)
python scripts/credctl.py executive weekly

# View weekly trends
python scripts/credctl.py executive trends --days 7
```

### Monthly Routine

**Monthly Review:**
```bash
# Generate metrics dashboard
python scripts/credctl.py executive metrics

# View monthly trends
python scripts/credctl.py executive trends --days 30
```

## Support

For issues or questions:
1. Check this documentation first
2. Verify your email configuration with `test-email` command
3. Review the generated HTML reports for detailed information
4. Check `.orchestration/METRICS_HISTORY.csv` for data availability

## Architecture

The executive reporting system consists of:

- **standup_generator.py**: Generates daily standup HTML reports
- **kpi_calculator.py**: Calculates key performance indicators
- **risk_analyzer.py**: Analyzes and detects project risks
- **email_sender.py**: Sends email alerts via SMTP
- **metrics_dashboard.py**: Creates visual KPI dashboards
- **trend_analyzer.py**: Tracks and analyzes historical trends

All modules read from the CSV orchestration files:
- `.orchestration/PROJECT_PLAN.csv`
- `.orchestration/ISSUES_LOG.csv`
- `.orchestration/SESSIONS.csv`
- `.orchestration/CHANGES_LOG.csv`
- `.orchestration/METRICS_HISTORY.csv`
