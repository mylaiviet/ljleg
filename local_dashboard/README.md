# CredentialMate Local Dashboard

A comprehensive, **offline-first** project management dashboard built with Streamlit. Track tasks, issues, sessions, and project timelines with interactive Gantt charts and real-time chat capabilities.

## Features

- **Project Overview** - Key metrics and recent activity at a glance
- **Interactive Gantt Charts** - Visualize project timelines with Plotly
- **Task Tracker** - Sortable, filterable task management with status tracking
- **Issue Log** - Color-coded issue tracking by severity and status
- **Chat & Notes** - Context-aware messaging system with persistent history
- **Session Management** - Track work sessions and their outcomes
- **Auto-refresh** - Optional automatic data reloading
- **Offline-first** - All data stored locally in CSV files

## Quick Start

### Prerequisites

- Python 3.8 or higher
- pip (Python package manager)

### Installation

1. **Navigate to the dashboard directory:**
   ```bash
   cd local_dashboard
   ```

2. **Create a virtual environment (recommended):**
   ```bash
   # Windows
   python -m venv venv
   venv\Scripts\activate

   # macOS/Linux
   python3 -m venv venv
   source venv/bin/activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

### Running the Dashboard

**Basic usage:**
```bash
streamlit run app.py
```

The dashboard will be available at: `http://localhost:8501`

**Custom port:**
```bash
streamlit run app.py --server.port 8502
```

**Headless mode (no browser auto-open):**
```bash
streamlit run app.py --server.headless true
```

## Auto-Start Setup

Keep the dashboard running automatically on system startup.

### Windows

1. **Update the PowerShell script:**
   - Edit `scripts/autostart_windows.ps1`
   - Update `$ProjectPath` to your actual project path

2. **Create a Scheduled Task:**
   - Open Task Scheduler
   - Create Basic Task → "CredentialMate Dashboard"
   - Trigger: "When I log on"
   - Action: "Start a program"
   - Program: `powershell.exe`
   - Arguments: `-ExecutionPolicy Bypass -File "C:\path\to\local_dashboard\scripts\autostart_windows.ps1"`
   - Finish and enable the task

3. **Test the script:**
   ```powershell
   powershell -ExecutionPolicy Bypass -File scripts\autostart_windows.ps1
   ```

### macOS

1. **Update the shell script:**
   ```bash
   # Edit scripts/autostart_mac.sh
   # Update PROJECT_PATH to your actual project path
   chmod +x scripts/autostart_mac.sh
   ```

2. **Add to Login Items:**
   - System Preferences → Users & Groups
   - Login Items → Click "+"
   - Navigate to `scripts/autostart_mac.sh` and add it

3. **Test the script:**
   ```bash
   ./scripts/autostart_mac.sh
   ```

### Linux (systemd)

1. **Update the service file:**
   ```bash
   # Edit scripts/credentialmate-dashboard.service
   # Replace YOUR_USERNAME with your actual username
   # Update all paths to match your installation
   ```

2. **Install the service:**
   ```bash
   sudo cp scripts/credentialmate-dashboard.service /etc/systemd/system/
   sudo systemctl daemon-reload
   sudo systemctl enable credentialmate-dashboard.service
   sudo systemctl start credentialmate-dashboard.service
   ```

3. **Check status:**
   ```bash
   sudo systemctl status credentialmate-dashboard.service
   ```

4. **View logs:**
   ```bash
   sudo journalctl -u credentialmate-dashboard.service -f
   ```

## Dashboard Monitoring

The monitoring script ensures the dashboard stays running and automatically restarts if it crashes.

### Running the Monitor

**Foreground:**
```bash
python scripts/monitor_dashboard.py
```

**Background (Linux/macOS):**
```bash
nohup python scripts/monitor_dashboard.py &
```

**Background (Windows):**
```powershell
Start-Process python -ArgumentList "scripts\monitor_dashboard.py" -WindowStyle Hidden
```

### Monitor as a Service

**Linux (cron):**
```bash
# Add to crontab
crontab -e

# Add this line:
@reboot /usr/bin/python3 /path/to/local_dashboard/scripts/monitor_dashboard.py
```

**macOS (launchd):**
Create `~/Library/LaunchAgents/com.credentialmate.monitor.plist`:
```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.credentialmate.monitor</string>
    <key>ProgramArguments</key>
    <array>
        <string>/path/to/venv/bin/python</string>
        <string>/path/to/scripts/monitor_dashboard.py</string>
    </array>
    <key>RunAtLoad</key>
    <true/>
    <key>KeepAlive</key>
    <true/>
</dict>
</plist>
```

Load it:
```bash
launchctl load ~/Library/LaunchAgents/com.credentialmate.monitor.plist
```

## Data Files

The dashboard reads from CSV files in the `.orchestration` directory:

### Required Files

| File | Description | Required Columns |
|------|-------------|------------------|
| `PROJECT_PLAN.csv` | Project timeline | Task_Name, Start_Date, End_Date, Status |
| `TASK_LOG.csv` | Task tracking | Task_ID, Task_Name, Status, Priority |
| `ISSUES_LOG.csv` | Issue tracking | Issue_ID, Issue_Title, Severity, Status |
| `SESSIONS.csv` | Session history | Session_ID, Start_Time, End_Time, Status |
| `CHAT_LOG.csv` | Chat messages | Timestamp, User, Message, Context |

### Example: PROJECT_PLAN.csv

```csv
Task_ID,Task_Name,Start_Date,End_Date,Status,Owner
1,Authentication Module,2025-01-01,2025-01-15,In Progress,Alice
2,Database Schema,2025-01-05,2025-01-20,Pending,Bob
3,API Endpoints,2025-01-10,2025-01-25,Pending,Charlie
```

### Example: TASK_LOG.csv

```csv
Task_ID,Task_Name,Status,Priority,Created,Updated,Owner,Description
1,Implement login,In Progress,High,2025-01-01,2025-01-08,Alice,User authentication
2,Setup PostgreSQL,Completed,High,2025-01-02,2025-01-05,Bob,Database setup
3,Create REST API,Pending,Medium,2025-01-03,2025-01-03,Charlie,API endpoints
```

### Example: ISSUES_LOG.csv

```csv
Issue_ID,Issue_Title,Severity,Status,Category,Created,Updated,Owner,Description
1,Database timeout,Critical,Open,Backend,2025-01-01,2025-01-08,Alice,Connection issues
2,UI layout broken,High,In Progress,Frontend,2025-01-02,2025-01-05,Bob,Mobile responsive
3,Slow API,Medium,Resolved,Backend,2025-01-03,2025-01-06,Charlie,Performance fix
```

## Dashboard Pages

### 1. Overview
- Key project metrics
- Recent tasks and issues
- Project plan summary

### 2. Gantt Chart
- Visual timeline of all tasks
- Filter by status, priority, or owner
- Interactive hover details
- Timeline statistics

### 3. Task Tracker
- Filterable task list
- Color-coded by status
- Sortable columns
- Add new tasks inline
- Export to CSV

### 4. Issues Log
- Severity-based color coding:
  - **Critical**: Red
  - **High**: Orange
  - **Medium**: Blue
  - **Low**: Green
- Filter and sort capabilities
- Detailed issue view
- Add new issues inline

### 5. Chat & Notes
- Context-aware messaging (General, Task, Issue, Session)
- Persistent chat history
- Quick notes feature
- Search functionality
- Export chat logs

### 6. Sessions
- Session tracking and history
- Filter by status
- Search sessions

## Customization

### Change Port

Edit the auto-start scripts and update the `PORT` variable, or run manually:
```bash
streamlit run app.py --server.port YOUR_PORT
```

### Modify Themes

Create `.streamlit/config.toml` in the project directory:
```toml
[theme]
primaryColor = "#0066cc"
backgroundColor = "#ffffff"
secondaryBackgroundColor = "#f0f2f6"
textColor = "#262730"
font = "sans serif"
```

### Add Custom Pages

1. Create a new component in `components/`
2. Import it in `app.py`
3. Add a new page option in the sidebar navigation

## Troubleshooting

### Dashboard won't start

1. **Check Python version:**
   ```bash
   python --version  # Should be 3.8+
   ```

2. **Verify dependencies:**
   ```bash
   pip install -r requirements.txt --upgrade
   ```

3. **Check port availability:**
   ```bash
   # Windows
   netstat -ano | findstr :8501

   # Linux/macOS
   lsof -i :8501
   ```

### Data not loading

1. **Verify CSV file paths:**
   - Ensure `.orchestration` directory exists
   - Check file permissions

2. **Check CSV format:**
   - Ensure headers match expected columns
   - Verify date formats (YYYY-MM-DD)

3. **Clear cache:**
   - Click "Refresh Data" in sidebar
   - Or restart the dashboard

### Auto-start not working

**Windows:**
- Check Task Scheduler logs
- Verify PowerShell execution policy
- Check log file: `logs/dashboard_startup.log`

**macOS/Linux:**
- Check script permissions: `chmod +x scripts/autostart_*.sh`
- Verify paths in scripts
- Check system logs

## Performance Tips

1. **Large datasets:** Enable pagination in components
2. **Auto-refresh:** Use sparingly for better performance
3. **Virtual environment:** Always use for isolated dependencies
4. **Log rotation:** Periodically archive old log files

## Security Notes

- Dashboard is designed for **local use only**
- No external API calls
- All data stored locally
- No authentication by default (add if exposing to network)

## Development

### Project Structure

```
local_dashboard/
├── app.py                  # Main application
├── requirements.txt        # Python dependencies
├── components/             # Dashboard components
│   ├── __init__.py
│   ├── gantt_view.py      # Gantt chart
│   ├── task_table.py      # Task tracker
│   ├── issue_table.py     # Issue log
│   └── chat_box.py        # Chat interface
├── scripts/               # Automation scripts
│   ├── autostart_windows.ps1
│   ├── autostart_mac.sh
│   ├── autostart_linux.sh
│   ├── monitor_dashboard.py
│   └── credentialmate-dashboard.service
└── logs/                  # Application logs
```

### Adding New Features

1. Create component in `components/`
2. Import in `app.py`
3. Add to navigation
4. Update this README

## Support

For issues or questions:
- Check logs in `logs/` directory
- Review CSV file formats
- Verify system requirements
- Check port availability

## License

This dashboard is part of the CredentialMate project.

## Version

**v1.0.0** - Initial Release

---

**Built with:** Streamlit, Pandas, Plotly
**Platform:** Windows, macOS, Linux
**License:** MIT
