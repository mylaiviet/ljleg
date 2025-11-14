import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime
import re

def parse_dependencies(dep_str):
    """Parse dependency string to extract task IDs and completion status"""
    if pd.isna(dep_str) or str(dep_str).lower() in ['none', 'n/a', '']:
        return []

    # Extract task IDs (e.g., "AUTH-001", "LICENSE-001")
    deps = []
    dep_parts = str(dep_str).split(',')
    for part in dep_parts:
        # Look for pattern like AUTH-001 or LICENSE-002
        match = re.search(r'([A-Z]+-\d+)', part)
        if match:
            task_id = match.group(1)
            is_complete = '✅' in part or 'COMPLETE' in part.upper()
            deps.append({'id': task_id, 'complete': is_complete})

    return deps

def identify_blockers(df):
    """Identify tasks that are blocked by incomplete dependencies"""
    blockers = []

    for idx, row in df.iterrows():
        if pd.isna(row.get('Dependencies')):
            continue

        deps = parse_dependencies(row['Dependencies'])
        incomplete_deps = [d for d in deps if not d['complete']]

        # Check if this task is not complete and has incomplete dependencies
        status = str(row.get('Status', '')).lower()
        is_task_complete = '✅' in str(row.get('Status', '')) or 'complete' in status

        if not is_task_complete and incomplete_deps:
            blockers.append({
                'Task_ID': row.get('Task_ID', 'Unknown'),
                'Task_Name': row.get('Task_Name', 'Unknown'),
                'Module': row.get('Module', 'Unknown'),
                'Status': row.get('Status', 'Unknown'),
                'Blocked_By': ', '.join([d['id'] for d in incomplete_deps]),
                'Blocker_Count': len(incomplete_deps)
            })

    return pd.DataFrame(blockers) if blockers else pd.DataFrame()

def calculate_roadmap_metrics(df):
    """Calculate key roadmap metrics"""
    total_tasks = len(df)

    # Count completed tasks
    completed = len(df[df['Status'].astype(str).str.contains('✅|COMPLETE', case=False, na=False)])

    # Count in-progress tasks
    in_progress = len(df[df['Status'].astype(str).str.contains('progress|active', case=False, na=False, regex=True)])

    # Count backlog tasks
    backlog = len(df[df['Status'].astype(str).str.contains('backlog|pending', case=False, na=False, regex=True)])

    # Calculate completion percentage
    completion_pct = (completed / total_tasks * 100) if total_tasks > 0 else 0

    return {
        'total': total_tasks,
        'completed': completed,
        'in_progress': in_progress,
        'backlog': backlog,
        'completion_pct': completion_pct
    }

def render(project_plan):
    """Render comprehensive product roadmap view"""

    if len(project_plan) == 0:
        st.info("No roadmap data available. Add tasks to PROJECT_PLAN.csv to see the roadmap.")
        return

    df = project_plan.copy()

    # Identify newly added tasks (today's date in Created_At)
    today = datetime.now().strftime('%Y-%m-%d')
    df['Is_New'] = df['Created_At'].astype(str).str.contains(today, na=False)

    # Identify priority upgrades (Updated_At is today but Created_At is not)
    df['Is_Upgraded'] = (
        df['Updated_At'].astype(str).str.contains(today, na=False) &
        ~df['Is_New']
    )

    # Calculate metrics
    metrics = calculate_roadmap_metrics(df)

    # Header
    st.markdown("## 🗺️ Product Roadmap")
    st.markdown("Complete view of product development progress, dependencies, and blockers")

    # Highlight new additions
    new_tasks = df[df['Is_New']]
    upgraded_tasks = df[df['Is_Upgraded']]

    if len(new_tasks) > 0 or len(upgraded_tasks) > 0:
        st.markdown("---")
        st.markdown("### 🆕 **Recent Updates**")

        col_update1, col_update2 = st.columns(2)

        with col_update1:
            if len(new_tasks) > 0:
                st.success(f"✨ **{len(new_tasks)} New Tasks Added**")
                for _, task in new_tasks.iterrows():
                    st.markdown(f"- **{task['Task_ID']}**: {task['Task_Name']} ({task['Priority']})")

        with col_update2:
            if len(upgraded_tasks) > 0:
                st.warning(f"⬆️ **{len(upgraded_tasks)} Tasks Priority Upgraded**")
                for _, task in upgraded_tasks.iterrows():
                    st.markdown(f"- **{task['Task_ID']}**: {task['Task_Name']} → {task['Priority']}")

    # Key Metrics
    st.markdown("---")
    st.subheader("📊 Roadmap Overview")

    col1, col2, col3, col4, col5 = st.columns(5)

    with col1:
        st.metric("Total Tasks", metrics['total'])

    with col2:
        st.metric("✅ Completed", metrics['completed'],
                 delta=f"{metrics['completion_pct']:.1f}%", delta_color="normal")

    with col3:
        st.metric("🔄 In Progress", metrics['in_progress'])

    with col4:
        st.metric("📋 Backlog", metrics['backlog'])

    with col5:
        # Calculate at-risk tasks (high priority + not complete)
        at_risk = len(df[
            (df['Priority'].astype(str).str.contains('Critical|High', case=False, na=False)) &
            (~df['Status'].astype(str).str.contains('✅|COMPLETE', case=False, na=False))
        ])
        st.metric("⚠️ At Risk", at_risk)

    # Overall progress bar
    st.progress(metrics['completion_pct'] / 100)
    st.markdown(f"**Overall Progress: {metrics['completion_pct']:.1f}% Complete**")

    # Module Progress
    st.markdown("---")
    st.subheader("📦 Progress by Module")

    if 'Module' in df.columns:
        module_stats = []
        for module in df['Module'].dropna().unique():
            module_tasks = df[df['Module'] == module]
            total_mod = len(module_tasks)
            completed_mod = len(module_tasks[module_tasks['Status'].astype(str).str.contains('✅|COMPLETE', case=False, na=False)])
            in_progress_mod = len(module_tasks[module_tasks['Status'].astype(str).str.contains('progress|active', case=False, na=False, regex=True)])
            backlog_mod = total_mod - completed_mod - in_progress_mod
            pct_mod = (completed_mod / total_mod * 100) if total_mod > 0 else 0

            module_stats.append({
                'Module': module,
                'Total': total_mod,
                'Completed': completed_mod,
                'In Progress': in_progress_mod,
                'Backlog': backlog_mod,
                'Progress %': f"{pct_mod:.0f}%"
            })

        module_df = pd.DataFrame(module_stats).sort_values('Total', ascending=False)

        # Display as interactive chart
        col_chart1, col_chart2 = st.columns(2)

        with col_chart1:
            # Stacked bar chart of module progress
            fig = go.Figure()

            fig.add_trace(go.Bar(
                name='Completed',
                x=module_df['Module'],
                y=module_df['Completed'],
                marker_color='#1e7e34'
            ))

            fig.add_trace(go.Bar(
                name='In Progress',
                x=module_df['Module'],
                y=module_df['In Progress'],
                marker_color='#0056b3'
            ))

            fig.add_trace(go.Bar(
                name='Backlog',
                x=module_df['Module'],
                y=module_df['Backlog'],
                marker_color='#5a6268'
            ))

            fig.update_layout(
                barmode='stack',
                title='Module Progress Breakdown',
                xaxis_title='Module',
                yaxis_title='Task Count',
                height=400
            )

            st.plotly_chart(fig, use_container_width=True)

        with col_chart2:
            # Progress percentage by module
            fig = px.bar(
                module_df,
                x='Module',
                y='Total',
                color='Progress %',
                title='Module Completion Rate',
                text='Progress %',
                color_continuous_scale='Blues'
            )
            fig.update_traces(textposition='outside')
            fig.update_layout(height=400)
            st.plotly_chart(fig, use_container_width=True)

        # Detailed module table
        st.markdown("#### Module Details")
        st.dataframe(module_df, use_container_width=True, hide_index=True)

    # Dependencies & Blockers
    st.markdown("---")
    st.subheader("🔗 Dependencies & Blockers")

    # Identify blocked tasks
    blockers_df = identify_blockers(df)

    col_dep1, col_dep2 = st.columns(2)

    with col_dep1:
        st.metric("🚫 Blocked Tasks", len(blockers_df))

        if len(blockers_df) > 0:
            st.markdown("**Currently Blocked:**")
            # Color-code by blocker count
            def highlight_blockers(row):
                if row['Blocker_Count'] >= 3:
                    return ['background-color: #bd2130; color: white; font-weight: 500'] * len(row)
                elif row['Blocker_Count'] == 2:
                    return ['background-color: #e67e22; color: white; font-weight: 500'] * len(row)
                else:
                    return ['background-color: #0056b3; color: white; font-weight: 500'] * len(row)

            styled_blockers = blockers_df.style.apply(highlight_blockers, axis=1)
            st.dataframe(styled_blockers, use_container_width=True, hide_index=True, height=300)
        else:
            st.success("✅ No blocked tasks!")

    with col_dep2:
        # Dependency network visualization
        st.markdown("**Dependency Complexity**")

        # Count tasks by dependency count
        dep_counts = []
        for idx, row in df.iterrows():
            deps = parse_dependencies(row.get('Dependencies', ''))
            dep_counts.append(len(deps))

        df['Dependency_Count'] = dep_counts

        # Create histogram
        fig = px.histogram(
            df,
            x='Dependency_Count',
            title='Tasks by Dependency Count',
            labels={'Dependency_Count': 'Number of Dependencies', 'count': 'Task Count'},
            color_discrete_sequence=['#0066cc']
        )
        fig.update_layout(height=300)
        st.plotly_chart(fig, use_container_width=True)

    # Critical Path Analysis
    st.markdown("---")
    st.subheader("🎯 Critical Path & Priorities")

    # High priority incomplete tasks
    critical_tasks = df[
        (df['Priority'].astype(str).str.contains('Critical|🔴', case=False, na=False)) &
        (~df['Status'].astype(str).str.contains('✅|COMPLETE', case=False, na=False))
    ]

    high_priority_tasks = df[
        (df['Priority'].astype(str).str.contains('High|🟡', case=False, na=False)) &
        (~df['Status'].astype(str).str.contains('✅|COMPLETE', case=False, na=False))
    ]

    col_pri1, col_pri2 = st.columns(2)

    with col_pri1:
        st.markdown(f"**🔴 Critical Tasks ({len(critical_tasks)})**")
        if len(critical_tasks) > 0:
            display_cols = [col for col in ['Task_ID', 'Task_Name', 'Status', 'Agent', 'Dependencies'] if col in critical_tasks.columns]
            st.dataframe(
                critical_tasks[display_cols],
                use_container_width=True,
                hide_index=True,
                height=250
            )
        else:
            st.success("✅ No critical tasks pending!")

    with col_pri2:
        st.markdown(f"**🟡 High Priority Tasks ({len(high_priority_tasks)})**")
        if len(high_priority_tasks) > 0:
            display_cols = [col for col in ['Task_ID', 'Task_Name', 'Status', 'Agent', 'Dependencies'] if col in high_priority_tasks.columns]
            st.dataframe(
                high_priority_tasks[display_cols],
                use_container_width=True,
                hide_index=True,
                height=250
            )
        else:
            st.success("✅ No high priority tasks pending!")

    # Timeline View
    st.markdown("---")
    st.subheader("📅 Timeline & Status")

    if 'Created_At' in df.columns and 'Updated_At' in df.columns:
        # Parse dates
        df['Created_Date'] = pd.to_datetime(df['Created_At'], errors='coerce')
        df['Updated_Date'] = pd.to_datetime(df['Updated_At'], errors='coerce')

        # Create timeline scatter plot
        timeline_df = df.dropna(subset=['Created_Date', 'Updated_Date'])

        if len(timeline_df) > 0:
            # Color by status
            timeline_df['Status_Color'] = timeline_df['Status'].apply(
                lambda x: 'Completed' if '✅' in str(x) or 'COMPLETE' in str(x).upper()
                else 'In Progress' if 'progress' in str(x).lower()
                else 'Backlog'
            )

            fig = px.scatter(
                timeline_df,
                x='Created_Date',
                y='Module',
                size='Dependency_Count',
                color='Status_Color',
                hover_data=['Task_ID', 'Task_Name', 'Agent', 'Dependencies'],
                title='Task Timeline by Module',
                color_discrete_map={
                    'Completed': '#1e7e34',
                    'In Progress': '#0056b3',
                    'Backlog': '#5a6268'
                }
            )
            fig.update_layout(height=500)
            st.plotly_chart(fig, use_container_width=True)

    # Agent Workload
    st.markdown("---")
    st.subheader("👥 Team Workload Distribution")

    if 'Agent' in df.columns:
        agent_stats = []
        for agent in df['Agent'].dropna().unique():
            agent_tasks = df[df['Agent'] == agent]
            total_agent = len(agent_tasks)
            completed_agent = len(agent_tasks[agent_tasks['Status'].astype(str).str.contains('✅|COMPLETE', case=False, na=False)])
            in_progress_agent = len(agent_tasks[agent_tasks['Status'].astype(str).str.contains('progress|active', case=False, na=False, regex=True)])
            backlog_agent = total_agent - completed_agent - in_progress_agent
            pct_agent = (completed_agent / total_agent * 100) if total_agent > 0 else 0

            agent_stats.append({
                'Agent': agent,
                'Total Tasks': total_agent,
                'Completed': completed_agent,
                'In Progress': in_progress_agent,
                'Backlog': backlog_agent,
                'Completion %': f"{pct_agent:.0f}%"
            })

        agent_df = pd.DataFrame(agent_stats).sort_values('Total Tasks', ascending=False)

        col_agent1, col_agent2 = st.columns([2, 1])

        with col_agent1:
            # Stacked bar for agent workload
            fig = go.Figure()

            fig.add_trace(go.Bar(
                name='Completed',
                y=agent_df['Agent'],
                x=agent_df['Completed'],
                orientation='h',
                marker_color='#1e7e34'
            ))

            fig.add_trace(go.Bar(
                name='In Progress',
                y=agent_df['Agent'],
                x=agent_df['In Progress'],
                orientation='h',
                marker_color='#0056b3'
            ))

            fig.add_trace(go.Bar(
                name='Backlog',
                y=agent_df['Agent'],
                x=agent_df['Backlog'],
                orientation='h',
                marker_color='#5a6268'
            ))

            fig.update_layout(
                barmode='stack',
                title='Agent Workload',
                xaxis_title='Task Count',
                yaxis_title='Agent',
                height=400
            )

            st.plotly_chart(fig, use_container_width=True)

        with col_agent2:
            st.markdown("**Agent Summary**")
            st.dataframe(agent_df, use_container_width=True, hide_index=True, height=400)

    # Full Roadmap Table
    st.markdown("---")
    st.subheader("📋 Complete Roadmap")

    # Filter options
    col_filter1, col_filter2, col_filter3 = st.columns(3)

    with col_filter1:
        status_filter = st.multiselect(
            "Filter by Status",
            options=df['Status'].unique().tolist(),
            default=None
        )

    with col_filter2:
        if 'Module' in df.columns:
            module_filter = st.multiselect(
                "Filter by Module",
                options=df['Module'].unique().tolist(),
                default=None
            )
        else:
            module_filter = []

    with col_filter3:
        if 'Agent' in df.columns:
            agent_filter = st.multiselect(
                "Filter by Agent",
                options=df['Agent'].unique().tolist(),
                default=None
            )
        else:
            agent_filter = []

    # Apply filters
    filtered_df = df.copy()

    if status_filter:
        filtered_df = filtered_df[filtered_df['Status'].isin(status_filter)]

    if module_filter:
        filtered_df = filtered_df[filtered_df['Module'].isin(module_filter)]

    if agent_filter:
        filtered_df = filtered_df[filtered_df['Agent'].isin(agent_filter)]

    # Display filtered roadmap
    st.markdown(f"**Showing {len(filtered_df)} of {len(df)} tasks**")

    # Legend for highlighting
    st.markdown("""
    **Legend**:
    🟡 Gold = New Task Added Today |
    🟠 Orange = Priority Upgraded Today |
    🟢 Green = Completed |
    🔵 Blue = In Progress |
    ⚪ Gray = Backlog |
    🔴 Red = Blocked
    """)

    # Export button
    col_export1, col_export2 = st.columns([6, 1])
    with col_export2:
        csv_data = filtered_df.to_csv(index=False).encode('utf-8')
        st.download_button(
            label="📥 Export",
            data=csv_data,
            file_name=f"roadmap_{datetime.now().strftime('%Y%m%d')}.csv",
            mime="text/csv"
        )

    # Display with color coding
    if len(filtered_df) > 0:
        def highlight_roadmap(row):
            # Priority: New tasks get gold highlight
            if row.get('Is_New', False):
                return ['background-color: #fff3cd; color: #856404; font-weight: bold; border-left: 4px solid #ffc107'] * len(row)
            # Priority: Upgraded tasks get orange highlight
            elif row.get('Is_Upgraded', False):
                return ['background-color: #ffe5cc; color: #cc5200; font-weight: bold; border-left: 4px solid #ff8800'] * len(row)
            # Standard status colors
            status = str(row.get('Status', '')).lower()
            if '✅' in str(row.get('Status', '')) or 'complete' in status:
                return ['background-color: #d4edda; color: #155724'] * len(row)
            elif 'progress' in status or 'active' in status:
                return ['background-color: #d1ecf1; color: #0c5460'] * len(row)
            elif 'backlog' in status:
                return ['background-color: #e2e3e5; color: #383d41'] * len(row)
            elif 'blocked' in status:
                return ['background-color: #f8d7da; color: #721c24'] * len(row)
            return [''] * len(row)

        styled_roadmap = filtered_df.style.apply(highlight_roadmap, axis=1)
        st.dataframe(styled_roadmap, use_container_width=True, hide_index=True, height=600)
    else:
        st.info("No tasks match the selected filters")
