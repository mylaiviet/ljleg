import streamlit as st
import pandas as pd
import os
from pathlib import Path
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta

# IMMUTABLE CONFIGURATION - DO NOT MODIFY
DASHBOARD_PORT = 9501  # Permanent port for CredentialMate Dashboard
# This port is reserved and should not be changed

# Import components
from components import gantt_view, task_table, issue_table, chat_box, roadmap_view

# Page configuration
st.set_page_config(
    page_title="CredentialMate Dashboard",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Define data paths
BASE_DIR = Path(__file__).parent.parent
ORCHESTRATION_DIR = BASE_DIR / ".orchestration"

# CSV file paths
PROJECT_PLAN_PATH = ORCHESTRATION_DIR / "PROJECT_PLAN.csv"
TASK_LOG_PATH = ORCHESTRATION_DIR / "TASK_LOG.csv"
ISSUES_LOG_PATH = ORCHESTRATION_DIR / "ISSUES_LOG.csv"
SESSIONS_PATH = ORCHESTRATION_DIR / "SESSIONS.csv"
CHAT_LOG_PATH = ORCHESTRATION_DIR / "CHAT_LOG.csv"

# Initialize session state
if 'messages' not in st.session_state:
    st.session_state.messages = []
if 'refresh_counter' not in st.session_state:
    st.session_state.refresh_counter = 0

# Helper function to load data with error handling
@st.cache_data(ttl=60)
def load_csv(file_path, default_columns=None):
    """Load CSV with error handling and default columns if file doesn't exist"""
    try:
        if os.path.exists(file_path):
            df = pd.read_csv(file_path)
            return df
        else:
            if default_columns:
                return pd.DataFrame(columns=default_columns)
            return pd.DataFrame()
    except Exception as e:
        st.error(f"Error loading {file_path}: {str(e)}")
        if default_columns:
            return pd.DataFrame(columns=default_columns)
        return pd.DataFrame()

# Sidebar navigation
st.sidebar.title("🏗️ CredentialMate")
st.sidebar.markdown("---")

page = st.sidebar.radio(
    "Navigation",
    ["📊 Overview", "🗺️ Product Roadmap", "🎯 Project Progress", "📈 Gantt Chart", "✅ Task Tracker", "⚠️ Issues Log", "💬 Chat & Notes", "📋 Sessions"]
)

st.sidebar.markdown("---")

# Auto-refresh toggle
auto_refresh = st.sidebar.checkbox("Auto-refresh (60s)", value=False)
if auto_refresh:
    import time
    time.sleep(60)
    st.rerun()

# Manual refresh button
if st.sidebar.button("🔄 Refresh Data"):
    st.cache_data.clear()
    st.rerun()

# Load data
project_plan = load_csv(
    PROJECT_PLAN_PATH,
    default_columns=["Task_ID", "Task_Name", "Start_Date", "End_Date", "Status", "Owner"]
)
task_log = load_csv(
    TASK_LOG_PATH,
    default_columns=["Task_ID", "Task_Name", "Status", "Priority", "Created", "Updated"]
)

# If TASK_LOG is empty but PROJECT_PLAN has data, use PROJECT_PLAN as task source
if len(task_log) == 0 and len(project_plan) > 0:
    task_log = project_plan.copy()
issues_log = load_csv(
    ISSUES_LOG_PATH,
    default_columns=["Issue_ID", "Issue_Title", "Severity", "Status", "Created", "Updated"]
)
sessions = load_csv(
    SESSIONS_PATH,
    default_columns=["Session_ID", "Start_Time", "End_Time", "Status", "Notes"]
)

# Main content area
if page == "📊 Overview":
    st.title("📊 Project Overview")

    # Key metrics
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric("Total Tasks", len(task_log))

    with col2:
        if len(task_log) > 0 and 'Status' in task_log.columns:
            completed = len(task_log[task_log['Status'].str.contains('complete', case=False, na=False)])
            completion_rate = (completed / len(task_log)) * 100 if len(task_log) > 0 else 0
            st.metric("Completion Rate", f"{completion_rate:.1f}%")
        else:
            st.metric("Completion Rate", "0%")

    with col3:
        if len(issues_log) > 0 and 'Status' in issues_log.columns:
            open_issues = len(issues_log[issues_log['Status'].str.contains('open|active', case=False, na=False)])
            st.metric("Open Issues", open_issues)
        else:
            st.metric("Open Issues", 0)

    with col4:
        st.metric("Total Sessions", len(sessions))

    st.markdown("---")

    # Recent activity
    st.subheader("📋 Recent Activity")

    col_left, col_right = st.columns(2)

    with col_left:
        st.markdown("**Recent Tasks**")
        if len(task_log) > 0:
            recent_tasks = task_log.head(5)
            st.dataframe(recent_tasks, use_container_width=True, hide_index=True)
        else:
            st.info("No tasks found")

    with col_right:
        st.markdown("**Recent Issues**")
        if len(issues_log) > 0:
            recent_issues = issues_log.head(5)
            st.dataframe(recent_issues, use_container_width=True, hide_index=True)
        else:
            st.info("No issues found")

    # Project plan summary
    st.markdown("---")
    st.subheader("📈 Project Status Overview")

    if len(project_plan) > 0:
        # Create status distribution visualization
        col_viz1, col_viz2 = st.columns(2)

        with col_viz1:
            if 'Status' in project_plan.columns:
                status_data = project_plan['Status'].value_counts().reset_index()
                status_data.columns = ['Status', 'Count']

                fig = px.funnel(
                    status_data,
                    x='Count',
                    y='Status',
                    title='Project Status Funnel',
                    color='Status',
                    color_discrete_sequence=px.colors.qualitative.Pastel
                )
                fig.update_layout(height=350)
                st.plotly_chart(fig, use_container_width=True)

        with col_viz2:
            if 'Module' in project_plan.columns:
                module_data = project_plan['Module'].value_counts().reset_index()
                module_data.columns = ['Module', 'Count']

                fig = px.treemap(
                    module_data,
                    path=['Module'],
                    values='Count',
                    title='Tasks by Module',
                    color='Count',
                    color_continuous_scale='Blues'
                )
                fig.update_layout(height=350)
                st.plotly_chart(fig, use_container_width=True)

        # Detailed data table with export
        st.markdown("#### Detailed Project Plan")

        col_export1, col_export2, col_export3 = st.columns([6, 1, 1])
        with col_export2:
            csv_data = project_plan.to_csv(index=False).encode('utf-8')
            st.download_button(
                label="📥 Export CSV",
                data=csv_data,
                file_name=f"project_plan_{datetime.now().strftime('%Y%m%d')}.csv",
                mime="text/csv"
            )

        st.dataframe(project_plan, use_container_width=True, hide_index=True, height=400)
    else:
        st.info("No project plan data available")

elif page == "🗺️ Product Roadmap":
    roadmap_view.render(project_plan)

elif page == "🎯 Project Progress":
    st.title("🎯 Project Progress & Milestones")

    if len(project_plan) == 0:
        st.info("No project plan data available")
    else:
        # Extract status information
        df = project_plan.copy()

        # Parse status to determine completion
        completed_tasks = []
        in_progress_tasks = []
        pending_tasks = []

        for idx, row in df.iterrows():
            status = str(row.get('Status', '')).lower()
            if 'complete' in status or '✅' in str(row.get('Status', '')):
                completed_tasks.append(row)
            elif 'progress' in status or 'active' in status:
                in_progress_tasks.append(row)
            else:
                pending_tasks.append(row)

        # Overall metrics
        st.subheader("📈 Overall Progress")
        col1, col2, col3, col4 = st.columns(4)

        total = len(df)
        completed_count = len(completed_tasks)
        in_progress_count = len(in_progress_tasks)
        pending_count = len(pending_tasks)
        completion_pct = (completed_count / total * 100) if total > 0 else 0

        with col1:
            st.metric("Total Tasks", total)
        with col2:
            st.metric("✅ Completed", completed_count, f"{completion_pct:.1f}%")
        with col3:
            st.metric("🔄 In Progress", in_progress_count)
        with col4:
            st.metric("⏸️ Pending", pending_count)

        # Progress bar
        st.progress(completion_pct / 100)
        st.markdown(f"**{completion_pct:.1f}% Complete**")

        st.markdown("---")

        # Breakdown by module
        st.subheader("📦 Progress by Module")
        if 'Module' in df.columns:
            module_stats = []
            for module in df['Module'].dropna().unique():
                module_tasks = df[df['Module'] == module]
                total_mod = len(module_tasks)
                completed_mod = len([t for t in module_tasks.iterrows() if '✅' in str(t[1].get('Status', '')) or 'complete' in str(t[1].get('Status', '')).lower()])
                pct_mod = (completed_mod / total_mod * 100) if total_mod > 0 else 0
                module_stats.append({
                    'Module': module,
                    'Total': total_mod,
                    'Completed': completed_mod,
                    'Progress': f"{pct_mod:.0f}%"
                })

            module_df = pd.DataFrame(module_stats)
            st.dataframe(module_df, use_container_width=True, hide_index=True)

        st.markdown("---")

        # Task breakdown by status
        st.subheader("📊 Task Status Breakdown")
        col1, col2 = st.columns(2)

        with col1:
            st.markdown("**By Status**")
            if 'Status' in df.columns:
                status_counts = df['Status'].value_counts().reset_index()
                status_counts.columns = ['Status', 'Count']

                # Create interactive pie chart
                fig = px.pie(
                    status_counts,
                    values='Count',
                    names='Status',
                    title='Task Distribution by Status',
                    hole=0.4,  # Donut chart
                    color_discrete_sequence=px.colors.qualitative.Set3
                )
                fig.update_traces(textposition='inside', textinfo='percent+label')
                fig.update_layout(height=400, showlegend=True)
                st.plotly_chart(fig, use_container_width=True)

        with col2:
            st.markdown("**By Priority**")
            if 'Priority' in df.columns:
                priority_counts = df['Priority'].value_counts().reset_index()
                priority_counts.columns = ['Priority', 'Count']

                # Create interactive bar chart
                fig = px.bar(
                    priority_counts,
                    x='Priority',
                    y='Count',
                    title='Tasks by Priority',
                    color='Count',
                    color_continuous_scale='Blues',
                    text='Count'
                )
                fig.update_traces(texttemplate='%{text}', textposition='outside')
                fig.update_layout(height=400, showlegend=False)
                st.plotly_chart(fig, use_container_width=True)

        st.markdown("---")

        # Milestones and key tasks
        st.subheader("🎯 Key Milestones")

        # Group by status
        tab1, tab2, tab3 = st.tabs(["✅ Completed", "🔄 In Progress", "⏸️ Pending"])

        with tab1:
            if completed_tasks:
                completed_df = pd.DataFrame(completed_tasks)
                display_cols = [col for col in ['Task_ID', 'Task_Name', 'Status', 'Owner', 'Updated_At'] if col in completed_df.columns]
                st.dataframe(completed_df[display_cols], use_container_width=True, hide_index=True)
            else:
                st.info("No completed tasks yet")

        with tab2:
            if in_progress_tasks:
                in_progress_df = pd.DataFrame(in_progress_tasks)
                display_cols = [col for col in ['Task_ID', 'Task_Name', 'Status', 'Owner', 'Updated_At'] if col in in_progress_df.columns]
                st.dataframe(in_progress_df[display_cols], use_container_width=True, hide_index=True)
            else:
                st.info("No tasks in progress")

        with tab3:
            if pending_tasks:
                pending_df = pd.DataFrame(pending_tasks)
                display_cols = [col for col in ['Task_ID', 'Task_Name', 'Status', 'Priority', 'Dependencies'] if col in pending_df.columns]
                st.dataframe(pending_df[display_cols], use_container_width=True, hide_index=True)
            else:
                st.info("No pending tasks")

        st.markdown("---")

        # Agent/Owner breakdown
        st.subheader("👥 Work Distribution by Agent")
        if 'Agent' in df.columns or 'Owner' in df.columns:
            owner_col = 'Agent' if 'Agent' in df.columns else 'Owner'
            agent_stats = []
            for agent in df[owner_col].dropna().unique():
                agent_tasks = df[df[owner_col] == agent]
                total_agent = len(agent_tasks)
                completed_agent = len([t for t in agent_tasks.iterrows() if '✅' in str(t[1].get('Status', '')) or 'complete' in str(t[1].get('Status', '')).lower()])
                pct_agent = (completed_agent / total_agent * 100) if total_agent > 0 else 0
                agent_stats.append({
                    'Agent': agent,
                    'Total Tasks': total_agent,
                    'Completed': completed_agent,
                    'In Progress': total_agent - completed_agent,
                    'Completion %': f"{pct_agent:.0f}%"
                })

            agent_df = pd.DataFrame(agent_stats).sort_values('Total Tasks', ascending=False)
            st.dataframe(agent_df, use_container_width=True, hide_index=True)

            # Add interactive bar chart for agent distribution
            st.markdown("#### Agent Task Distribution")
            fig = px.bar(
                agent_df,
                x='Agent',
                y=['Completed', 'In Progress'],
                title='Agent Workload Distribution',
                barmode='stack',
                color_discrete_map={'Completed': '#1e7e34', 'In Progress': '#0056b3'},
                labels={'value': 'Number of Tasks', 'variable': 'Status'}
            )
            fig.update_layout(height=400)
            st.plotly_chart(fig, use_container_width=True)

elif page == "📈 Gantt Chart":
    st.title("📈 Gantt Chart")
    gantt_view.render(project_plan)

elif page == "✅ Task Tracker":
    st.title("✅ Task Tracker")
    task_table.render(task_log, TASK_LOG_PATH)

elif page == "⚠️ Issues Log":
    st.title("⚠️ Issues Log")
    issue_table.render(issues_log, ISSUES_LOG_PATH)

elif page == "💬 Chat & Notes":
    st.title("💬 Chat & Notes")
    chat_box.render(CHAT_LOG_PATH)

elif page == "📋 Sessions":
    st.title("📋 Session Log")

    # Filters
    col1, col2 = st.columns([3, 1])
    with col1:
        search_term = st.text_input("🔍 Search sessions", "")
    with col2:
        status_filter = st.selectbox("Filter by status", ["All", "Active", "Completed", "Archived"])

    # Filter sessions
    filtered_sessions = sessions.copy()
    if search_term and len(filtered_sessions) > 0:
        filtered_sessions = filtered_sessions[
            filtered_sessions.astype(str).apply(lambda x: x.str.contains(search_term, case=False, na=False)).any(axis=1)
        ]

    if status_filter != "All" and len(filtered_sessions) > 0 and 'Status' in filtered_sessions.columns:
        filtered_sessions = filtered_sessions[
            filtered_sessions['Status'].str.contains(status_filter, case=False, na=False)
        ]

    # Display sessions
    if len(filtered_sessions) > 0:
        st.dataframe(filtered_sessions, use_container_width=True, hide_index=True)
    else:
        st.info("No sessions found")

# Footer
st.sidebar.markdown("---")
st.sidebar.markdown("**CredentialMate Dashboard v1.0**")
st.sidebar.markdown("Local offline tracking")
