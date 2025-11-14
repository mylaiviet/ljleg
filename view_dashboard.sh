#!/bin/bash
# Quick script to open the latest dashboard in your browser

DASHBOARD_DIR="docs/reports/metrics"
LATEST_DASHBOARD=$(ls -t "$DASHBOARD_DIR"/*.html 2>/dev/null | head -1)

if [ -z "$LATEST_DASHBOARD" ]; then
    echo "No dashboard found. Generating new one..."
    python generate_dashboard.py
    LATEST_DASHBOARD=$(ls -t "$DASHBOARD_DIR"/*.html 2>/dev/null | head -1)
fi

if [ -n "$LATEST_DASHBOARD" ]; then
    echo "Opening dashboard: $LATEST_DASHBOARD"

    # Open in default browser (cross-platform)
    if command -v xdg-open &> /dev/null; then
        xdg-open "$LATEST_DASHBOARD"
    elif command -v open &> /dev/null; then
        open "$LATEST_DASHBOARD"
    elif command -v start &> /dev/null; then
        start "$LATEST_DASHBOARD"
    else
        echo "Please open this file in your browser:"
        echo "file://$(realpath $LATEST_DASHBOARD)"
    fi
else
    echo "Could not find or generate dashboard."
fi
