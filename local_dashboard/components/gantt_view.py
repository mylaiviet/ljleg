import streamlit as st
import plotly.express as px
import pandas as pd
from datetime import datetime

def render(project_plan):
    """Render Gantt chart view of project plan"""

    if len(project_plan) == 0:
        st.info("No project plan data available. Add tasks to PROJECT_PLAN.csv to see the Gantt chart.")
        return

    # Data preparation
    df = project_plan.copy()

    # Adapt to actual column names
    # If Created_At/Updated_At exist but Start_Date/End_Date don't, use them
    if 'Created_At' in df.columns and 'Start_Date' not in df.columns:
        df['Start_Date'] = df['Created_At']
    if 'Updated_At' in df.columns and 'End_Date' not in df.columns:
        df['End_Date'] = df['Updated_At']

    # Check required columns
    required_cols = ['Task_Name', 'Start_Date', 'End_Date']
    missing_cols = [col for col in required_cols if col not in df.columns]

    if missing_cols:
        st.warning(f"Using alternate date columns. Missing: {', '.join(missing_cols)}")
        st.info("For best results, use columns: Task_Name, Start_Date, End_Date")
        # Show the data table instead
        st.dataframe(df, use_container_width=True, hide_index=True)
        return

    # Convert date columns to datetime
    try:
        df['Start_Date'] = pd.to_datetime(df['Start_Date'], errors='coerce')
        df['End_Date'] = pd.to_datetime(df['End_Date'], errors='coerce')
    except Exception as e:
        st.error(f"Error parsing dates: {str(e)}")
        st.info("Ensure dates are in a standard format (YYYY-MM-DD)")
        return

    # Remove rows with invalid dates
    df = df.dropna(subset=['Start_Date', 'End_Date'])

    if len(df) == 0:
        st.warning("No valid date ranges found in project plan")
        return

    # Determine color column
    color_col = None
    if 'Status' in df.columns:
        color_col = 'Status'
    elif 'Priority' in df.columns:
        color_col = 'Priority'
    elif 'Owner' in df.columns:
        color_col = 'Owner'

    # Create Gantt chart
    try:
        fig = px.timeline(
            df,
            x_start="Start_Date",
            x_end="End_Date",
            y="Task_Name",
            color=color_col,
            title="Project Timeline",
            hover_data=df.columns.tolist()
        )

        # Update layout
        fig.update_yaxes(autorange="reversed")
        fig.update_layout(
            height=max(400, len(df) * 40),
            xaxis_title="Timeline",
            yaxis_title="Tasks",
            showlegend=True,
            hovermode='closest'
        )

        # Display chart
        st.plotly_chart(fig, use_container_width=True)

    except Exception as e:
        st.error(f"Error creating Gantt chart: {str(e)}")
        return

    # Statistics
    st.markdown("---")
    st.subheader("📊 Timeline Statistics")

    col1, col2, col3 = st.columns(3)

    with col1:
        earliest_start = df['Start_Date'].min()
        st.metric("Project Start", earliest_start.strftime("%Y-%m-%d") if pd.notna(earliest_start) else "N/A")

    with col2:
        latest_end = df['End_Date'].max()
        st.metric("Project End", latest_end.strftime("%Y-%m-%d") if pd.notna(latest_end) else "N/A")

    with col3:
        if pd.notna(earliest_start) and pd.notna(latest_end):
            duration = (latest_end - earliest_start).days
            st.metric("Total Duration", f"{duration} days")
        else:
            st.metric("Total Duration", "N/A")

    # Task breakdown by status
    if 'Status' in df.columns:
        st.markdown("---")
        st.subheader("📋 Task Breakdown by Status")
        status_counts = df['Status'].value_counts()
        st.bar_chart(status_counts)

    # Detailed data table
    st.markdown("---")
    st.subheader("📝 Detailed Task List")

    # Add filter options
    col1, col2 = st.columns(2)

    with col1:
        if color_col:
            filter_values = ["All"] + sorted(df[color_col].dropna().unique().tolist())
            selected_filter = st.selectbox(f"Filter by {color_col}", filter_values)
        else:
            selected_filter = "All"

    with col2:
        sort_by = st.selectbox("Sort by", ["Task_Name", "Start_Date", "End_Date"])

    # Apply filters
    filtered_df = df.copy()
    if selected_filter != "All" and color_col:
        filtered_df = filtered_df[filtered_df[color_col] == selected_filter]

    # Sort
    filtered_df = filtered_df.sort_values(by=sort_by)

    # Display table
    st.dataframe(filtered_df, use_container_width=True, hide_index=True)
