import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import datetime

def render(task_log, task_log_path):
    """Render interactive task table with filtering and sorting"""

    if len(task_log) == 0:
        st.info("No tasks found. Add tasks to TASK_LOG.csv to get started.")

        # Show example format
        with st.expander("📄 Expected CSV Format"):
            st.code("""Task_ID,Task_Name,Status,Priority,Created,Updated,Owner,Description
1,Implement authentication,In Progress,High,2025-01-01,2025-01-08,John,Add user auth
2,Setup database,Completed,High,2025-01-02,2025-01-05,Jane,PostgreSQL setup
3,Create API endpoints,Pending,Medium,2025-01-03,2025-01-03,Bob,REST API""")
        return

    # Filter section
    st.subheader("🔍 Filters")

    col1, col2, col3 = st.columns(3)

    with col1:
        # Status filter
        if 'Status' in task_log.columns:
            statuses = ["All"] + sorted(task_log['Status'].dropna().unique().tolist())
            status_filter = st.selectbox("Status", statuses)
        else:
            status_filter = "All"

    with col2:
        # Priority filter
        if 'Priority' in task_log.columns:
            priorities = ["All"] + sorted(task_log['Priority'].dropna().unique().tolist())
            priority_filter = st.selectbox("Priority", priorities)
        else:
            priority_filter = "All"

    with col3:
        # Owner filter
        if 'Owner' in task_log.columns:
            owners = ["All"] + sorted(task_log['Owner'].dropna().unique().tolist())
            owner_filter = st.selectbox("Owner", owners)
        else:
            owner_filter = "All"

    # Search bar
    search_term = st.text_input("🔍 Search tasks", "")

    # Apply filters
    filtered_tasks = task_log.copy()

    if status_filter != "All" and 'Status' in filtered_tasks.columns:
        filtered_tasks = filtered_tasks[filtered_tasks['Status'] == status_filter]

    if priority_filter != "All" and 'Priority' in filtered_tasks.columns:
        filtered_tasks = filtered_tasks[filtered_tasks['Priority'] == priority_filter]

    if owner_filter != "All" and 'Owner' in filtered_tasks.columns:
        filtered_tasks = filtered_tasks[filtered_tasks['Owner'] == owner_filter]

    if search_term:
        mask = filtered_tasks.astype(str).apply(
            lambda x: x.str.contains(search_term, case=False, na=False)
        ).any(axis=1)
        filtered_tasks = filtered_tasks[mask]

    # Statistics
    st.markdown("---")
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric("Total Tasks", len(task_log))

    with col2:
        st.metric("Filtered Tasks", len(filtered_tasks))

    with col3:
        if 'Status' in task_log.columns:
            completed = len(task_log[task_log['Status'].str.contains('complete', case=False, na=False)])
            st.metric("Completed", completed)
        else:
            st.metric("Completed", "N/A")

    with col4:
        if 'Status' in task_log.columns:
            in_progress = len(task_log[task_log['Status'].str.contains('progress|active', case=False, na=False)])
            st.metric("In Progress", in_progress)
        else:
            st.metric("In Progress", "N/A")

    # Task table
    st.markdown("---")
    st.subheader("📋 Task List")

    # Sorting options
    col1, col2 = st.columns([3, 1])
    with col1:
        if len(filtered_tasks.columns) > 0:
            sort_by = st.selectbox("Sort by", filtered_tasks.columns.tolist())
        else:
            sort_by = None

    with col2:
        sort_order = st.radio("Order", ["Ascending", "Descending"], horizontal=True)

    # Apply sorting
    if sort_by and len(filtered_tasks) > 0:
        filtered_tasks = filtered_tasks.sort_values(
            by=sort_by,
            ascending=(sort_order == "Ascending")
        )

    # Display table with color coding
    if len(filtered_tasks) > 0:
        # Color code by status if available - using darker colors for better readability
        def highlight_status(row):
            if 'Status' not in row:
                return [''] * len(row)

            status = str(row['Status']).lower()
            # Check for emoji indicators too
            status_str = str(row['Status'])

            if 'complete' in status or 'done' in status or '✅' in status_str:
                # Dark green background with white text for completed
                return ['background-color: #1e7e34; color: white; font-weight: 500'] * len(row)
            elif 'progress' in status or 'active' in status:
                # Dark blue background with white text for in progress
                return ['background-color: #0056b3; color: white; font-weight: 500'] * len(row)
            elif 'blocked' in status or 'issue' in status:
                # Dark red background with white text for blocked
                return ['background-color: #bd2130; color: white; font-weight: 500'] * len(row)
            elif 'backlog' in status or 'pending' in status:
                # Dark gray background with white text for backlog
                return ['background-color: #5a6268; color: white; font-weight: 500'] * len(row)
            else:
                return [''] * len(row)

        styled_df = filtered_tasks.style.apply(highlight_status, axis=1)
        st.dataframe(styled_df, use_container_width=True, hide_index=True, height=600)
    else:
        st.info("No tasks match the selected filters")

    # Task breakdown visualizations
    if len(filtered_tasks) > 0:
        st.markdown("---")
        st.subheader("📊 Task Analytics")

        col1, col2 = st.columns(2)

        with col1:
            if 'Status' in filtered_tasks.columns:
                st.markdown("**Tasks by Status**")
                status_counts = filtered_tasks['Status'].value_counts().reset_index()
                status_counts.columns = ['Status', 'Count']

                fig = px.pie(
                    status_counts,
                    values='Count',
                    names='Status',
                    hole=0.4,
                    color_discrete_sequence=px.colors.qualitative.Pastel
                )
                fig.update_traces(textposition='inside', textinfo='percent+label')
                fig.update_layout(height=300, showlegend=True)
                st.plotly_chart(fig, use_container_width=True)

        with col2:
            if 'Priority' in filtered_tasks.columns:
                st.markdown("**Tasks by Priority**")
                priority_counts = filtered_tasks['Priority'].value_counts().reset_index()
                priority_counts.columns = ['Priority', 'Count']

                # Color map for priority
                color_map = {'Low': '#90EE90', 'Medium': '#FFD700', 'High': '#FF8C00', 'Critical': '#FF0000'}

                fig = px.bar(
                    priority_counts,
                    x='Priority',
                    y='Count',
                    color='Priority',
                    color_discrete_map=color_map,
                    text='Count'
                )
                fig.update_traces(texttemplate='%{text}', textposition='outside')
                fig.update_layout(height=300, showlegend=False)
                st.plotly_chart(fig, use_container_width=True)

    # Export options
    st.markdown("---")
    st.subheader("💾 Export")

    col1, col2 = st.columns([1, 3])

    with col1:
        if st.button("📥 Download CSV"):
            csv = filtered_tasks.to_csv(index=False)
            st.download_button(
                label="Download Filtered Tasks",
                data=csv,
                file_name=f"tasks_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                mime="text/csv"
            )

    # Add new task form
    st.markdown("---")
    st.subheader("➕ Add New Task")

    with st.expander("Create New Task"):
        with st.form("new_task_form"):
            task_name = st.text_input("Task Name")
            task_status = st.selectbox("Status", ["Pending", "In Progress", "Completed", "Blocked"])
            task_priority = st.selectbox("Priority", ["Low", "Medium", "High", "Critical"])
            task_owner = st.text_input("Owner")
            task_description = st.text_area("Description")

            submitted = st.form_submit_button("Add Task")

            if submitted and task_name:
                # Create new task entry
                new_task = {
                    'Task_ID': len(task_log) + 1,
                    'Task_Name': task_name,
                    'Status': task_status,
                    'Priority': task_priority,
                    'Owner': task_owner,
                    'Description': task_description,
                    'Created': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                    'Updated': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                }

                # Append to CSV
                try:
                    new_df = pd.DataFrame([new_task])
                    new_df.to_csv(task_log_path, mode='a', header=False, index=False)
                    st.success(f"✅ Task '{task_name}' added successfully!")
                    st.rerun()
                except Exception as e:
                    st.error(f"Error adding task: {str(e)}")
