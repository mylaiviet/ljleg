import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime

def render(issues_log, issues_log_path):
    """Render interactive issues table with color coding and filtering"""

    if len(issues_log) == 0:
        st.info("No issues found. Add issues to ISSUES_LOG.csv to get started.")

        # Show example format
        with st.expander("📄 Expected CSV Format"):
            st.code("""Issue_ID,Issue_Title,Severity,Status,Category,Created,Updated,Owner,Description
1,Database connection timeout,Critical,Open,Backend,2025-01-01,2025-01-08,John,Connection fails
2,UI layout broken on mobile,High,In Progress,Frontend,2025-01-02,2025-01-05,Jane,Responsive issue
3,Slow API response,Medium,Resolved,Backend,2025-01-03,2025-01-06,Bob,Performance fix""")
        return

    # Adapt column names if needed
    df = issues_log.copy()
    if 'Title' in df.columns and 'Issue_Title' not in df.columns:
        df['Issue_Title'] = df['Title']
    if 'Date' in df.columns and 'Created' not in df.columns:
        df['Created'] = df['Date']
    if 'Module' in df.columns and 'Category' not in df.columns:
        df['Category'] = df['Module']

    # Filter section
    st.subheader("🔍 Filters")

    col1, col2, col3 = st.columns(3)

    with col1:
        # Severity filter
        if 'Severity' in df.columns:
            severities = ["All"] + sorted(df['Severity'].dropna().unique().tolist())
            severity_filter = st.selectbox("Severity", severities)
        else:
            severity_filter = "All"

    with col2:
        # Status filter
        if 'Status' in df.columns:
            statuses = ["All"] + sorted(df['Status'].dropna().unique().tolist())
            status_filter = st.selectbox("Status", statuses)
        else:
            status_filter = "All"

    with col3:
        # Category filter
        if 'Category' in df.columns:
            categories = ["All"] + sorted(df['Category'].dropna().unique().tolist())
            category_filter = st.selectbox("Category", categories)
        else:
            category_filter = "All"

    # Search bar
    search_term = st.text_input("🔍 Search issues", "")

    # Apply filters
    filtered_issues = df.copy()

    if severity_filter != "All" and 'Severity' in filtered_issues.columns:
        filtered_issues = filtered_issues[filtered_issues['Severity'] == severity_filter]

    if status_filter != "All" and 'Status' in filtered_issues.columns:
        filtered_issues = filtered_issues[filtered_issues['Status'] == status_filter]

    if category_filter != "All" and 'Category' in filtered_issues.columns:
        filtered_issues = filtered_issues[filtered_issues['Category'] == category_filter]

    if search_term:
        mask = filtered_issues.astype(str).apply(
            lambda x: x.str.contains(search_term, case=False, na=False)
        ).any(axis=1)
        filtered_issues = filtered_issues[mask]

    # Statistics
    st.markdown("---")
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric("Total Issues", len(df))

    with col2:
        st.metric("Filtered Issues", len(filtered_issues))

    with col3:
        if 'Status' in df.columns:
            open_issues = len(df[df['Status'].str.contains('open|active', case=False, na=False)])
            st.metric("Open Issues", open_issues)
        else:
            st.metric("Open Issues", "N/A")

    with col4:
        if 'Severity' in df.columns:
            critical = len(df[df['Severity'].str.contains('critical', case=False, na=False)])
            st.metric("Critical", critical)
        else:
            st.metric("Critical", "N/A")

    # Issue table
    st.markdown("---")
    st.subheader("⚠️ Issue List")

    # Sorting options
    col1, col2 = st.columns([3, 1])
    with col1:
        if len(filtered_issues.columns) > 0:
            sort_by = st.selectbox("Sort by", filtered_issues.columns.tolist())
        else:
            sort_by = None

    with col2:
        sort_order = st.radio("Order", ["Ascending", "Descending"], horizontal=True)

    # Apply sorting
    if sort_by and len(filtered_issues) > 0:
        filtered_issues = filtered_issues.sort_values(
            by=sort_by,
            ascending=(sort_order == "Ascending")
        )

    # Display table with color coding
    if len(filtered_issues) > 0:
        # Color code by severity - using darker colors for better readability
        def highlight_severity(row):
            if 'Severity' not in row:
                return [''] * len(row)

            severity = str(row['Severity']).lower()
            status = str(row.get('Status', '')).lower()

            # Check if resolved - use green regardless of severity
            if 'resolved' in status or '✅' in str(row.get('Status', '')):
                return ['background-color: #1e7e34; color: white; font-weight: 500'] * len(row)

            # Color by severity for open issues
            if 'critical' in severity:
                return ['background-color: #bd2130; color: white; font-weight: 500'] * len(row)
            elif 'high' in severity:
                return ['background-color: #e67e22; color: white; font-weight: 500'] * len(row)
            elif 'medium' in severity:
                return ['background-color: #0056b3; color: white; font-weight: 500'] * len(row)
            elif 'low' in severity:
                return ['background-color: #5a6268; color: white; font-weight: 500'] * len(row)
            else:
                return [''] * len(row)

        styled_df = filtered_issues.style.apply(highlight_severity, axis=1)
        st.dataframe(styled_df, use_container_width=True, hide_index=True, height=600)

        # Issue details expander
        st.markdown("---")
        st.subheader("📝 Issue Details")

        if 'Issue_ID' in filtered_issues.columns or 'Issue_Title' in filtered_issues.columns:
            # Create selection dropdown
            if 'Issue_Title' in filtered_issues.columns:
                issue_options = filtered_issues['Issue_Title'].tolist()
                selected_issue_name = st.selectbox("Select issue to view details", ["Select..."] + issue_options)

                if selected_issue_name != "Select...":
                    issue_row = filtered_issues[filtered_issues['Issue_Title'] == selected_issue_name].iloc[0]

                    col1, col2 = st.columns(2)

                    with col1:
                        for col in issue_row.index[:len(issue_row.index)//2]:
                            st.text(f"{col}: {issue_row[col]}")

                    with col2:
                        for col in issue_row.index[len(issue_row.index)//2:]:
                            st.text(f"{col}: {issue_row[col]}")

    else:
        st.info("No issues match the selected filters")

    # Issue breakdown visualizations
    if len(filtered_issues) > 0:
        st.markdown("---")
        st.subheader("📊 Issue Analytics")

        col1, col2 = st.columns(2)

        with col1:
            if 'Severity' in filtered_issues.columns:
                st.markdown("**Issues by Severity**")
                severity_counts = filtered_issues['Severity'].value_counts().reset_index()
                severity_counts.columns = ['Severity', 'Count']

                # Color map for severity
                severity_colors = {'Critical': '#bd2130', 'High': '#e67e22', 'Medium': '#0056b3', 'Low': '#5a6268'}

                fig = px.bar(
                    severity_counts,
                    x='Severity',
                    y='Count',
                    color='Severity',
                    color_discrete_map=severity_colors,
                    text='Count'
                )
                fig.update_traces(texttemplate='%{text}', textposition='outside')
                fig.update_layout(height=300, showlegend=False)
                st.plotly_chart(fig, use_container_width=True)

        with col2:
            if 'Status' in filtered_issues.columns:
                st.markdown("**Issues by Status**")
                status_counts = filtered_issues['Status'].value_counts().reset_index()
                status_counts.columns = ['Status', 'Count']

                fig = px.pie(
                    status_counts,
                    values='Count',
                    names='Status',
                    hole=0.4,
                    color_discrete_sequence=px.colors.qualitative.Set2
                )
                fig.update_traces(textposition='inside', textinfo='percent+label')
                fig.update_layout(height=300, showlegend=True)
                st.plotly_chart(fig, use_container_width=True)

        # Category breakdown if available
        if 'Category' in filtered_issues.columns:
            st.markdown("---")
            st.markdown("**Issues by Category**")
            category_counts = filtered_issues['Category'].value_counts().reset_index()
            category_counts.columns = ['Category', 'Count']

            fig = px.bar(
                category_counts,
                y='Category',
                x='Count',
                orientation='h',
                color='Count',
                color_continuous_scale='Reds',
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
            csv = filtered_issues.to_csv(index=False)
            st.download_button(
                label="Download Filtered Issues",
                data=csv,
                file_name=f"issues_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                mime="text/csv"
            )

    # Add new issue form
    st.markdown("---")
    st.subheader("➕ Add New Issue")

    with st.expander("Create New Issue"):
        with st.form("new_issue_form"):
            issue_title = st.text_input("Issue Title")
            issue_severity = st.selectbox("Severity", ["Low", "Medium", "High", "Critical"])
            issue_status = st.selectbox("Status", ["Open", "In Progress", "Resolved", "Closed"])
            issue_category = st.text_input("Category", "General")
            issue_owner = st.text_input("Owner")
            issue_description = st.text_area("Description")

            submitted = st.form_submit_button("Add Issue")

            if submitted and issue_title:
                # Create new issue entry
                new_issue = {
                    'Issue_ID': len(issues_log) + 1,
                    'Issue_Title': issue_title,
                    'Severity': issue_severity,
                    'Status': issue_status,
                    'Category': issue_category,
                    'Owner': issue_owner,
                    'Description': issue_description,
                    'Created': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                    'Updated': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                }

                # Append to CSV
                try:
                    new_df = pd.DataFrame([new_issue])
                    # Check if file exists to determine if we need headers
                    import os
                    file_exists = os.path.exists(issues_log_path) and os.path.getsize(issues_log_path) > 0
                    new_df.to_csv(issues_log_path, mode='a', header=not file_exists, index=False)
                    st.success(f"✅ Issue '{issue_title}' added successfully!")
                    st.rerun()
                except Exception as e:
                    st.error(f"Error adding issue: {str(e)}")
