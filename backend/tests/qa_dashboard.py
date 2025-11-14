"""
CredentialMate QA Dashboard (Local Streamlit Version with Auto-Refresh)

Visualizes classification & parsing QA metrics generated from test runs.
HIPAA-safe: All data stays local on your machine.

Usage:
    streamlit run backend/tests/qa_dashboard.py

Then open: http://localhost:8501

Author: Claude Code
Created: 2025-11-08
"""

import os
import sys
import time
from pathlib import Path
import pandas as pd
import streamlit as st
import matplotlib.pyplot as plt
import seaborn as sns

# Add backend to path
backend_path = Path(__file__).parent.parent
sys.path.insert(0, str(backend_path))

# ---------------------- FILE LOCATIONS ----------------------
QA_LOG_DIR = Path(__file__).parent / "qa_logs"
CLASSIFICATION_LOG = QA_LOG_DIR / "CLASSIFICATION_LOG.csv"
PARSING_LOG = QA_LOG_DIR / "PARSING_LOG.csv"
AGGREGATE_SUMMARY = QA_LOG_DIR / "AGGREGATE_SUMMARY.csv"
REFRESH_INTERVAL = 120  # seconds (2 minutes)

# ---------------------- LOAD DATA ----------------------

def load_csv_data(file_path):
    """Load CSV data with error handling."""
    if not os.path.exists(file_path):
        st.warning(f"File not found: {file_path}")
        return pd.DataFrame()
    try:
        return pd.read_csv(file_path)
    except Exception as e:
        st.error(f"Failed to read {file_path}: {e}")
        return pd.DataFrame()

# ---------------------- STREAMLIT CONFIG ----------------------

st.set_page_config(
    page_title="CredentialMate QA Dashboard",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Dashboard runs on port 8505 (not 8501 - that's for main dashboard)

# Sidebar Controls
st.sidebar.title("⚙️ Settings")
auto_refresh = st.sidebar.checkbox("Auto-refresh every 2 minutes", value=False)
manual_refresh = st.sidebar.button("🔄 Manual Refresh Now")

# Title
st.title("📊 CredentialMate QA Dashboard")
st.markdown("""
This dashboard visualizes model classification and parsing performance from local QA logs.
**HIPAA-safe:** All data stays on your machine — no external transmission.

**Running on port 8505** (Main dashboard is on 8501)
""")

# ---------------------- LOAD + REFRESH LOOP ----------------------

@st.cache_data(ttl=REFRESH_INTERVAL)
def get_data():
    """Load all QA data with caching."""
    classification_df = load_csv_data(CLASSIFICATION_LOG)
    parsing_df = load_csv_data(PARSING_LOG)
    aggregate_df = load_csv_data(AGGREGATE_SUMMARY)
    return classification_df, parsing_df, aggregate_df

def refresh_data():
    """Force refresh data by clearing cache."""
    st.cache_data.clear()
    return get_data()

if manual_refresh:
    classification_df, parsing_df, aggregate_df = refresh_data()
    st.sidebar.success("✓ Data refreshed!")
else:
    classification_df, parsing_df, aggregate_df = get_data()

if auto_refresh:
    st.sidebar.info(f"⏱️ Auto-refreshing every {REFRESH_INTERVAL} seconds.")
    time.sleep(REFRESH_INTERVAL)
    st.rerun()

# ---------------------- DATA VALIDATION ----------------------

if classification_df.empty and parsing_df.empty and aggregate_df.empty:
    st.warning("⚠️ No QA data available yet. Run baseline tests to generate logs.")
    st.info("""
    **To generate QA data:**
    1. Run: `cd backend && python tests/test_baseline_tricia_nguyen.py`
    2. Logs will be created in `backend/tests/qa_logs/`
    3. Refresh this dashboard to view results
    """)
    st.stop()

# ---------------------- KEY METRICS (TOP) ----------------------

st.header("🎯 Key Metrics")

if not aggregate_df.empty:
    # Get overall row
    overall = aggregate_df[aggregate_df['document_type'] == 'OVERALL']

    if not overall.empty:
        col1, col2, col3, col4 = st.columns(4)

        with col1:
            st.metric(
                "Overall Accuracy",
                overall['accuracy'].values[0],
                delta=None
            )

        with col2:
            st.metric(
                "Total Tests",
                overall['total_attempts'].values[0],
                delta=None
            )

        with col3:
            st.metric(
                "Avg Confidence",
                overall['avg_confidence'].values[0],
                delta=None
            )

        with col4:
            failures = int(overall['failures'].values[0])
            st.metric(
                "Failures",
                failures,
                delta=None,
                delta_color="inverse"
            )

# ---------------------- AGGREGATE OVERVIEW ----------------------

st.header("📋 Summary by Document Type")
if not aggregate_df.empty:
    # Display all except OVERALL row
    display_df = aggregate_df[aggregate_df['document_type'] != 'OVERALL'].copy()

    if not display_df.empty:
        st.dataframe(
            display_df,
            use_container_width=True,
            hide_index=True
        )
    else:
        st.info("No per-type breakdown available yet.")
else:
    st.info("Run tests with QA logging enabled to generate aggregate summary.")

# ---------------------- PERFORMANCE CHARTS ----------------------

st.header("📈 Performance Visualizations")

col1, col2 = st.columns(2)

with col1:
    st.subheader("Accuracy by Document Type")
    if not aggregate_df.empty:
        plot_df = aggregate_df[aggregate_df['document_type'] != 'OVERALL'].copy()

        if not plot_df.empty:
            # Convert accuracy to numeric
            plot_df['accuracy_num'] = plot_df['accuracy'].str.replace('%', '').astype(float)

            fig, ax = plt.subplots(figsize=(8, 5))
            bars = ax.bar(
                plot_df['document_type'],
                plot_df['accuracy_num'],
                color=['green' if x >= 95 else 'orange' if x >= 80 else 'red'
                       for x in plot_df['accuracy_num']]
            )
            ax.axhline(y=95, color='green', linestyle='--', label='Target (95%)')
            ax.set_title('Classification Accuracy by Type')
            ax.set_xlabel('Document Type')
            ax.set_ylabel('Accuracy (%)')
            ax.set_ylim(0, 100)
            plt.xticks(rotation=45, ha='right')
            plt.legend()
            plt.tight_layout()
            st.pyplot(fig)
        else:
            st.info("No data to plot.")
    else:
        st.info("No aggregate data available.")

with col2:
    st.subheader("Success vs Failure Rate")
    if not aggregate_df.empty:
        overall = aggregate_df[aggregate_df['document_type'] == 'OVERALL']

        if not overall.empty:
            successes = int(overall['successes'].values[0])
            failures = int(overall['failures'].values[0])

            fig, ax = plt.subplots(figsize=(6, 6))
            ax.pie(
                [successes, failures],
                labels=['Successes', 'Failures'],
                autopct='%1.1f%%',
                colors=['#2ecc71', '#e74c3c'],
                startangle=90
            )
            ax.set_title('Overall Success Rate')
            st.pyplot(fig)

# ---------------------- CONFIDENCE DISTRIBUTION ----------------------

st.header("🎯 Confidence Distribution")
if not classification_df.empty and 'confidence' in classification_df.columns:
    classification_df['confidence'] = pd.to_numeric(
        classification_df['confidence'],
        errors='coerce'
    )

    fig, ax = plt.subplots(figsize=(10, 5))
    classification_df['confidence'].hist(
        bins=20,
        ax=ax,
        color='mediumseagreen',
        edgecolor='black'
    )
    ax.axvline(
        x=0.95,
        color='green',
        linestyle='--',
        label='High Confidence (95%)'
    )
    ax.axvline(
        x=0.70,
        color='orange',
        linestyle='--',
        label='Medium Confidence (70%)'
    )
    ax.set_title('Classification Confidence Distribution')
    ax.set_xlabel('Confidence Score')
    ax.set_ylabel('Frequency')
    ax.legend()
    st.pyplot(fig)
else:
    st.info("No confidence data found in classification logs.")

# ---------------------- ERROR ANALYSIS ----------------------

st.header("⚠️ Error and Failure Analysis")
if not classification_df.empty:
    error_df = classification_df[classification_df['status'] == 'failure'].copy()

    if not error_df.empty:
        st.subheader(f"❌ Failures Logged: {len(error_df)}")

        # Error breakdown
        col1, col2 = st.columns(2)

        with col1:
            st.write("**Error Types:**")
            error_counts = error_df['error_flag'].value_counts()
            st.bar_chart(error_counts)

        with col2:
            st.write("**Failed Document Types:**")
            type_counts = error_df['expected_type'].value_counts()
            st.bar_chart(type_counts)

        # Detailed error table
        st.subheader("Error Details")
        display_errors = error_df[[
            'timestamp_cst',
            'filename',
            'expected_type',
            'predicted_type',
            'error_flag',
            'message'
        ]].copy()
        st.dataframe(display_errors, use_container_width=True, hide_index=True)

    else:
        st.success("✅ No errors found — all classifications succeeded!")
else:
    st.info("No classification log found.")

# ---------------------- MISCLASSIFICATION ANALYSIS ----------------------

st.header("🔍 Misclassification Analysis")
if not classification_df.empty:
    # Find misclassifications (status=success but wrong type)
    misclass_df = classification_df[
        (classification_df['status'] == 'success') &
        (classification_df['expected_type'] != classification_df['predicted_type'])
    ].copy()

    if not misclass_df.empty:
        st.subheader(f"🚨 Misclassifications Found: {len(misclass_df)}")

        # Confusion pairs
        st.write("**Common Confusion Pairs:**")
        confusion_pairs = misclass_df.groupby(
            ['expected_type', 'predicted_type']
        ).size().reset_index(name='count')
        confusion_pairs = confusion_pairs.sort_values('count', ascending=False)
        st.dataframe(confusion_pairs, use_container_width=True, hide_index=True)

        # Detailed misclassifications
        st.subheader("Misclassification Details")
        display_misclass = misclass_df[[
            'timestamp_cst',
            'filename',
            'expected_type',
            'predicted_type',
            'confidence',
            'message'
        ]].copy()
        st.dataframe(display_misclass, use_container_width=True, hide_index=True)

    else:
        st.success("✅ No misclassifications — all correct predictions!")

# ---------------------- PROCESSING TIME ANALYSIS ----------------------

st.header("⏱️ Processing Time Analysis")
if not classification_df.empty and 'processing_time' in classification_df.columns:
    classification_df['processing_time'] = pd.to_numeric(
        classification_df['processing_time'],
        errors='coerce'
    )

    col1, col2 = st.columns(2)

    with col1:
        st.metric(
            "Average Processing Time",
            f"{classification_df['processing_time'].mean():.2f}s"
        )
        st.metric(
            "Median Processing Time",
            f"{classification_df['processing_time'].median():.2f}s"
        )

    with col2:
        st.metric(
            "Min Processing Time",
            f"{classification_df['processing_time'].min():.2f}s"
        )
        st.metric(
            "Max Processing Time",
            f"{classification_df['processing_time'].max():.2f}s"
        )

    # Time distribution
    fig, ax = plt.subplots(figsize=(10, 4))
    classification_df['processing_time'].hist(
        bins=15,
        ax=ax,
        color='skyblue',
        edgecolor='black'
    )
    ax.set_title('Processing Time Distribution')
    ax.set_xlabel('Time (seconds)')
    ax.set_ylabel('Frequency')
    st.pyplot(fig)

# ---------------------- RAW LOG VIEWER ----------------------

st.header("📄 Detailed Log Viewer")
with st.expander("View / Filter Raw Classification Logs"):
    if not classification_df.empty:
        # Filters
        col1, col2, col3 = st.columns(3)

        with col1:
            doc_types = ['All'] + classification_df['expected_type'].dropna().unique().tolist()
            selected_type = st.selectbox("Filter by Document Type", options=doc_types)

        with col2:
            statuses = ['All', 'success', 'failure']
            selected_status = st.selectbox("Filter by Status", options=statuses)

        with col3:
            error_flags = ['All'] + classification_df['error_flag'].dropna().unique().tolist()
            selected_error = st.selectbox("Filter by Error Type", options=error_flags)

        # Apply filters
        filtered_df = classification_df.copy()

        if selected_type != 'All':
            filtered_df = filtered_df[filtered_df['expected_type'] == selected_type]

        if selected_status != 'All':
            filtered_df = filtered_df[filtered_df['status'] == selected_status]

        if selected_error != 'All':
            filtered_df = filtered_df[filtered_df['error_flag'] == selected_error]

        st.write(f"**Showing {len(filtered_df)} of {len(classification_df)} records**")
        st.dataframe(filtered_df, use_container_width=True, hide_index=True)
    else:
        st.info("No classification logs available.")

# ---------------------- EXPORT OPTIONS ----------------------

st.sidebar.markdown("---")
st.sidebar.subheader("📥 Export Options")

if st.sidebar.button("📊 Download Summary CSV"):
    if not aggregate_df.empty:
        csv = aggregate_df.to_csv(index=False)
        st.sidebar.download_button(
            label="Download AGGREGATE_SUMMARY.csv",
            data=csv,
            file_name="aggregate_summary.csv",
            mime="text/csv"
        )

if st.sidebar.button("📋 Download Full Classification Log"):
    if not classification_df.empty:
        csv = classification_df.to_csv(index=False)
        st.sidebar.download_button(
            label="Download CLASSIFICATION_LOG.csv",
            data=csv,
            file_name="classification_log.csv",
            mime="text/csv"
        )

# ---------------------- FOOTER ----------------------

st.markdown("---")
st.caption(f"""
CredentialMate QA Dashboard v1.1 — Localhost only (HIPAA-safe) — **Port 8505**
Auto-refresh interval: {REFRESH_INTERVAL}s | Last loaded: {time.strftime('%Y-%m-%d %H:%M:%S')}
""")
