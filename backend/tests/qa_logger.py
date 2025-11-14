"""
QA Logger for Document Classification and Parsing.

Logs classification and parsing results to CSV files for QA dashboard analysis.
HIPAA-safe: All data stays local, no external transmission.

Author: Claude Code
Created: 2025-11-08
"""

import os
import csv
import json
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Optional
from dataclasses import dataclass, asdict


@dataclass
class ClassificationLog:
    """Log entry for document classification."""
    timestamp_cst: str
    document_id: str
    filename: str
    expected_type: str
    predicted_type: str
    confidence: float
    status: str  # 'success' or 'failure'
    error_flag: Optional[str]  # 'json_error', 'image_size', 'misclassification', None
    message: str
    processing_time: float
    model_used: str
    secondary_type: Optional[str] = None
    secondary_confidence: Optional[float] = None


@dataclass
class ParsingLog:
    """Log entry for document parsing."""
    timestamp_cst: str
    document_id: str
    filename: str
    document_type: str
    parsing_status: str  # 'success' or 'failure'
    confidence_score: float
    fields_extracted: int
    missing_fields: str
    warnings: str
    processing_time: float
    model_used: str
    error_message: Optional[str] = None


class QALogger:
    """
    Logger for QA metrics tracking.

    Creates and maintains CSV logs for classification and parsing tasks.
    """

    def __init__(self, log_dir: Optional[str] = None):
        """
        Initialize QA logger.

        Args:
            log_dir: Directory to store QA log files (default: qa_logs/ next to this file)
        """
        if log_dir is None:
            # Use absolute path relative to this file's location
            log_dir = Path(__file__).parent / "qa_logs"

        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(parents=True, exist_ok=True)

        self.classification_log = self.log_dir / "CLASSIFICATION_LOG.csv"
        self.parsing_log = self.log_dir / "PARSING_LOG.csv"
        self.aggregate_summary = self.log_dir / "AGGREGATE_SUMMARY.csv"

        # Initialize CSV files with headers if they don't exist
        self._init_classification_log()
        self._init_parsing_log()

    def _init_classification_log(self):
        """Initialize classification log CSV with headers."""
        if not self.classification_log.exists():
            with open(self.classification_log, 'w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=[
                    'timestamp_cst', 'document_id', 'filename', 'expected_type',
                    'predicted_type', 'confidence', 'status', 'error_flag',
                    'message', 'processing_time', 'model_used', 'secondary_type',
                    'secondary_confidence'
                ])
                writer.writeheader()

    def _init_parsing_log(self):
        """Initialize parsing log CSV with headers."""
        if not self.parsing_log.exists():
            with open(self.parsing_log, 'w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=[
                    'timestamp_cst', 'document_id', 'filename', 'document_type',
                    'parsing_status', 'confidence_score', 'fields_extracted',
                    'missing_fields', 'warnings', 'processing_time', 'model_used',
                    'error_message'
                ])
                writer.writeheader()

    def log_classification(self, log_entry: ClassificationLog):
        """
        Log a classification result.

        Args:
            log_entry: ClassificationLog instance
        """
        with open(self.classification_log, 'a', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=[
                'timestamp_cst', 'document_id', 'filename', 'expected_type',
                'predicted_type', 'confidence', 'status', 'error_flag',
                'message', 'processing_time', 'model_used', 'secondary_type',
                'secondary_confidence'
            ])
            writer.writerow(asdict(log_entry))

    def log_parsing(self, log_entry: ParsingLog):
        """
        Log a parsing result.

        Args:
            log_entry: ParsingLog instance
        """
        with open(self.parsing_log, 'a', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=[
                'timestamp_cst', 'document_id', 'filename', 'document_type',
                'parsing_status', 'confidence_score', 'fields_extracted',
                'missing_fields', 'warnings', 'processing_time', 'model_used',
                'error_message'
            ])
            writer.writerow(asdict(log_entry))

    def generate_aggregate_summary(self):
        """
        Generate aggregate summary from classification logs.

        Creates AGGREGATE_SUMMARY.csv with per-document-type metrics.
        """
        import pandas as pd

        if not self.classification_log.exists():
            print("No classification log found. Nothing to aggregate.")
            return

        # Read classification log
        df = pd.read_csv(self.classification_log)

        if df.empty:
            print("Classification log is empty. Nothing to aggregate.")
            return

        # Group by document type
        summary_rows = []

        for doc_type in df['expected_type'].unique():
            type_df = df[df['expected_type'] == doc_type]

            total = len(type_df)
            successes = len(type_df[type_df['status'] == 'success'])
            failures = len(type_df[type_df['status'] == 'failure'])

            # Calculate accuracy (correct predictions / total attempts)
            correct = len(type_df[
                (type_df['status'] == 'success') &
                (type_df['expected_type'] == type_df['predicted_type'])
            ])
            accuracy = (correct / total * 100) if total > 0 else 0

            # Average confidence
            avg_confidence = type_df['confidence'].mean()

            # Common errors
            error_flags = type_df['error_flag'].value_counts()
            common_error = error_flags.index[0] if len(error_flags) > 0 else 'None'

            # Average processing time
            avg_time = type_df['processing_time'].mean()

            summary_rows.append({
                'document_type': doc_type,
                'total_attempts': total,
                'successes': successes,
                'failures': failures,
                'accuracy': f"{accuracy:.1f}%",
                'avg_confidence': f"{avg_confidence:.2f}",
                'avg_processing_time': f"{avg_time:.2f}s",
                'common_error': common_error
            })

        # Overall summary
        total_all = len(df)
        successes_all = len(df[df['status'] == 'success'])
        failures_all = len(df[df['status'] == 'failure'])
        correct_all = len(df[
            (df['status'] == 'success') &
            (df['expected_type'] == df['predicted_type'])
        ])
        accuracy_all = (correct_all / total_all * 100) if total_all > 0 else 0

        summary_rows.append({
            'document_type': 'OVERALL',
            'total_attempts': total_all,
            'successes': successes_all,
            'failures': failures_all,
            'accuracy': f"{accuracy_all:.1f}%",
            'avg_confidence': f"{df['confidence'].mean():.2f}",
            'avg_processing_time': f"{df['processing_time'].mean():.2f}s",
            'common_error': df['error_flag'].value_counts().index[0] if len(df['error_flag'].value_counts()) > 0 else 'None'
        })

        # Write aggregate summary
        summary_df = pd.DataFrame(summary_rows)
        summary_df.to_csv(self.aggregate_summary, index=False)

        print(f"✓ Aggregate summary saved to: {self.aggregate_summary}")
        return summary_df

    def get_summary_stats(self) -> Dict[str, Any]:
        """
        Get quick summary statistics.

        Returns:
            Dict with overall accuracy, error rate, avg confidence, etc.
        """
        import pandas as pd

        if not self.classification_log.exists():
            return {"error": "No classification log found"}

        df = pd.read_csv(self.classification_log)

        if df.empty:
            return {"error": "Classification log is empty"}

        total = len(df)
        successes = len(df[df['status'] == 'success'])
        failures = len(df[df['status'] == 'failure'])
        correct = len(df[
            (df['status'] == 'success') &
            (df['expected_type'] == df['predicted_type'])
        ])

        accuracy = (correct / total * 100) if total > 0 else 0
        success_rate = (successes / total * 100) if total > 0 else 0

        return {
            'total_classifications': total,
            'accuracy': f"{accuracy:.1f}%",
            'success_rate': f"{success_rate:.1f}%",
            'failures': failures,
            'avg_confidence': f"{df['confidence'].mean():.2f}",
            'avg_processing_time': f"{df['processing_time'].mean():.2f}s"
        }
