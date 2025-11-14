#!/usr/bin/env python3
"""
Simple Dashboard Generator - Windows Compatible
Generates project metrics dashboard without Rich console output issues
"""

import sys
import os
from pathlib import Path

# Set UTF-8 encoding for Windows
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

sys.path.insert(0, str(Path(__file__).parent / 'scripts'))

def generate_simple_dashboard():
    """Generate dashboard without Rich console (Windows-safe)"""
    from reporting.metrics_dashboard import MetricsDashboard

    print("Generating CredentialMate Metrics Dashboard...")

    try:
        dashboard = MetricsDashboard()
        output_path = dashboard.generate_dashboard()
        print(f"\nSuccess! Dashboard generated at: {output_path}")
        print(f"\nTo view it, open this file in your browser:")
        print(f"  file:///{os.path.abspath(output_path)}")
        return 0
    except Exception as e:
        print(f"\nError generating dashboard: {str(e)}")
        import traceback
        traceback.print_exc()
        return 1

if __name__ == "__main__":
    sys.exit(generate_simple_dashboard())
