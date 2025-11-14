# CredentialMate Dashboard - Quick Start Guide

## Installation (5 Minutes)

### Step 1: Install Dependencies

Open your terminal in the `local_dashboard` directory and run:

**Windows:**
```cmd
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

**macOS/Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### Step 2: Start the Dashboard

**Option A: Use the Quick Start Script**

Windows:
```cmd
start_dashboard.bat
```

macOS/Linux:
```bash
chmod +x start_dashboard.sh
./start_dashboard.sh
```

**Option B: Manual Start**

```bash
streamlit run app.py
```

### Step 3: Access the Dashboard

Open your browser and navigate to:
```
http://localhost:8501
```

## Features at a Glance

1. **Overview Page** - Project metrics and recent activity
2. **Gantt Chart** - Visual timeline of project tasks
3. **Task Tracker** - Manage and filter tasks
4. **Issues Log** - Track bugs and issues with severity coding
5. **Chat & Notes** - Context-aware messaging system
6. **Sessions** - Session history and tracking

## Data Files

The dashboard reads from CSV files in `.orchestration/`:

- `PROJECT_PLAN.csv` - Project timeline data
- `TASK_LOG.csv` - Task tracking
- `ISSUES_LOG.csv` - Issue tracking
- `SESSIONS.csv` - Session history
- `CHAT_LOG.csv` - Chat messages (auto-created)

## Auto-Start Setup (Optional)

To keep the dashboard running on system startup:

### Windows
1. Run PowerShell as Administrator
2. Execute:
   ```powershell
   # Update paths in scripts/autostart_windows.ps1 first!
   powershell -ExecutionPolicy Bypass -File scripts\autostart_windows.ps1
   ```
3. Set up Task Scheduler (see [README.md](README.md) for details)

### macOS
1. Update paths in `scripts/autostart_mac.sh`
2. Make executable: `chmod +x scripts/autostart_mac.sh`
3. Add to Login Items in System Preferences

### Linux
1. Update paths in `scripts/credentialmate-dashboard.service`
2. Install service:
   ```bash
   sudo cp scripts/credentialmate-dashboard.service /etc/systemd/system/
   sudo systemctl daemon-reload
   sudo systemctl enable credentialmate-dashboard.service
   sudo systemctl start credentialmate-dashboard.service
   ```

## Dashboard Monitoring (Optional)

Keep the dashboard running with automatic restart on failure:

```bash
python scripts/monitor_dashboard.py
```

For background execution:
```bash
# Linux/macOS
nohup python scripts/monitor_dashboard.py &

# Windows
Start-Process python -ArgumentList "scripts\monitor_dashboard.py" -WindowStyle Hidden
```

## Troubleshooting

### Port Already in Use
Change the port by editing start scripts or running:
```bash
streamlit run app.py --server.port 8502
```

### Dependencies Missing
Re-install dependencies:
```bash
pip install -r requirements.txt --upgrade
```

### Data Not Loading
1. Verify `.orchestration` directory exists
2. Check CSV file formats match examples in README
3. Click "Refresh Data" in the dashboard sidebar

### Permission Errors
**macOS/Linux:**
```bash
chmod +x start_dashboard.sh
chmod +x scripts/*.sh
chmod +x scripts/*.py
```

## Next Steps

1. Review the full [README.md](README.md) for comprehensive documentation
2. Customize the dashboard by editing components in `components/`
3. Set up auto-start for continuous availability
4. Configure monitoring for production use

## Support

For detailed documentation, see [README.md](README.md)

For issues:
- Check `logs/` directory for error messages
- Verify CSV file formats
- Ensure port 8501 is available

---

**Version:** 1.0.0
**Built with:** Streamlit, Pandas, Plotly
**Platform:** Windows, macOS, Linux
