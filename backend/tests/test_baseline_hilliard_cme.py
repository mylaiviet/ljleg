"""
Baseline classification accuracy test for Hilliard CME documents.

Tests document type detection on Hilliard's CME files in the root folder
to evaluate CME vs training_certificate classification accuracy.

Author: Claude Code
Created: 2025-11-09
"""

import os
import json
import time
from pathlib import Path
from typing import Dict, List, Tuple
from collections import defaultdict

# Fix Windows console encoding
import sys
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.services.document_type_detector import DocumentTypeDetector, DocumentType
from app.services.document_parser import DocumentParserService
from qa_logger import QALogger, ClassificationLog


# Ground truth labels for Hilliard's CME documents (root folder only)
HILLIARD_CME_LABELS = {
    "_FL CME Broker Instructions.pdf": {
        "expected": "other",  # Instructions document, not a certificate
        "description": "Florida CME Broker Instructions (not a certificate)"
    },
    "_NE-Physician-CE-2024-Nebraska-Medical-Licensure-Program-37318187-certificate.pdf": {
        "expected": "cme",
        "description": "Nebraska Physician CE Certificate 2024"
    },
    "25 CMEs July 2023.pdf": {
        "expected": "cme",
        "description": "25 CME Hours Certificate July 2023"
    },
    "certificate-1157731502 (1).pdf": {
        "expected": "cme",
        "description": "CME Certificate #1157731502"
    },
    "certificate-1157737702.pdf": {
        "expected": "cme",
        "description": "CME Certificate #1157737702"
    },
    "CME 25hrs June 2025.pdf": {
        "expected": "cme",
        "description": "25 CME Hours Certificate June 2025"
    },
    "FL - Presscribing contolled substances CME 2023.pdf": {
        "expected": "cme",
        "description": "Florida Prescribing Controlled Substances CME 2023"
    },
    "Implicit bias CMW.pdf": {
        "expected": "cme",
        "description": "Implicit Bias CME Certificate"
    },
    "PA Child abuse CME 2022.pdf": {
        "expected": "cme",
        "description": "Pennsylvania Child Abuse CME 2022"
    },
    "PA Requirements_Certificate_No_369708.pdf": {
        "expected": "cme",
        "description": "Pennsylvania Requirements CME Certificate"
    },
    "polaris-ht101-certificate-template.png": {
        "expected": "cme",
        "description": "Polaris Human Trafficking CME Certificate"
    },
    "UTD 10 CMEs hilliard.pdf": {
        "expected": "cme",
        "description": "UpToDate 10 CME Hours"
    },
    "UTD 25 CMEs #2 Hilliard.pdf": {
        "expected": "cme",
        "description": "UpToDate 25 CME Hours #2"
    },
    "UTD 25 CMEs Hilliard.pdf": {
        "expected": "cme",
        "description": "UpToDate 25 CME Hours"
    },
}


def load_hilliard_cme_files(test_dir: Path) -> List[Tuple[str, bytes, str, str]]:
    """
    Load Hilliard's CME test files from root folder.

    Returns:
        List of (filename, content, expected_type, description) tuples
    """
    files = []

    for filename, metadata in HILLIARD_CME_LABELS.items():
        file_path = test_dir / filename

        if not file_path.exists():
            print(f"⚠ Warning: File not found: {filename}")
            continue

        try:
            with open(file_path, 'rb') as f:
                content = f.read()

            files.append((
                filename,
                content,
                metadata["expected"],
                metadata["description"]
            ))
        except Exception as e:
            print(f"⚠ Warning: Failed to load {filename}: {e}")

    return files


def run_classification_test(
    detector: DocumentTypeDetector,
    parser: DocumentParserService,
    test_files: List[Tuple[str, bytes, str, str]],
    enable_qa_logging: bool = True
) -> Dict:
    """
    Run classification test on Hilliard's CME files.

    Args:
        detector: Document type detector instance
        parser: Document parser instance
        test_files: List of (filename, content, expected_type, description) tuples
        enable_qa_logging: Enable QA logging to CSV

    Returns:
        Dict with test results
    """
    # Initialize QA logger
    qa_logger = QALogger() if enable_qa_logging else None

    if qa_logger:
        print("✓ QA logging enabled - results will be saved to qa_logs/\n")

    results = {
        "total": len(test_files),
        "correct": 0,
        "incorrect": 0,
        "errors": 0,
        "details": [],
        "confusion_matrix": defaultdict(lambda: defaultdict(int)),
        "by_type": defaultdict(lambda: {"correct": 0, "total": 0}),
        "processing_times": []
    }

    for idx, (filename, content, expected_type, description) in enumerate(test_files, 1):
        print(f"[{idx}/{len(test_files)}] {filename}")
        print(f"  Description: {description}")
        print(f"  Expected: {expected_type}")

        start_time = time.time()

        try:
            # Classify document
            classification = detector.classify_document_type(content)

            processing_time = time.time() - start_time
            results["processing_times"].append(processing_time)

            predicted_type = classification.document_type
            confidence = classification.confidence
            reasoning = classification.reasoning

            # Extract keywords for display
            keywords = classification.visual_features.get("detected_keywords", [])
            keywords_str = ", ".join(keywords[:3]) if keywords else "None"

            # Check correctness
            is_correct = (predicted_type == expected_type)

            if is_correct:
                results["correct"] += 1
                print(f"  ✓ CORRECT: {predicted_type} (confidence: {confidence:.2%})")
                status = "success"
                error_flag = None
            else:
                results["incorrect"] += 1
                print(f"  ✗ INCORRECT:")
                print(f"    Predicted: {predicted_type} (confidence: {confidence:.2%})")
                print(f"    Expected:  {expected_type}")
                status = "success"  # Successful classification, just wrong prediction
                error_flag = "misclassification"

            print(f"  Reasoning: {reasoning[:100]}...")
            print(f"  Keywords: {keywords_str}")
            print(f"  Processing time: {processing_time:.2f}s")

            # Update confusion matrix
            results["confusion_matrix"][expected_type][predicted_type] += 1

            # Update per-type accuracy
            results["by_type"][expected_type]["total"] += 1
            if is_correct:
                results["by_type"][expected_type]["correct"] += 1

            # Store details
            results["details"].append({
                "filename": filename,
                "expected": expected_type,
                "predicted": predicted_type,
                "confidence": confidence,
                "correct": is_correct,
                "reasoning": reasoning,
                "processing_time": processing_time
            })

            # Log to QA system
            if qa_logger:
                qa_logger.log_classification(ClassificationLog(
                    timestamp_cst=time.strftime('%Y-%m-%d %H:%M:%S'),
                    document_id=f"hilliard_cme_{idx}",
                    filename=filename,
                    expected_type=expected_type,
                    predicted_type=predicted_type,
                    confidence=confidence,
                    status=status,
                    error_flag=error_flag,
                    message=reasoning,
                    processing_time=processing_time,
                    model_used="haiku",
                    secondary_type=classification.secondary_type,
                    secondary_confidence=classification.secondary_confidence
                ))

        except Exception as e:
            results["errors"] += 1
            processing_time = time.time() - start_time

            print(f"  ⚠ ERROR: {str(e)}")

            # Determine error type
            error_msg = str(e).lower()
            if "json" in error_msg or "visual_features" in error_msg:
                error_flag = "json_error"
            elif "image" in error_msg and "5" in error_msg and "mb" in error_msg:
                error_flag = "image_size"
            else:
                error_flag = "other_error"

            results["details"].append({
                "filename": filename,
                "expected": expected_type,
                "predicted": None,
                "confidence": 0.0,
                "correct": False,
                "reasoning": f"Error: {str(e)}",
                "processing_time": processing_time
            })

            # Log error to QA system
            if qa_logger:
                qa_logger.log_classification(ClassificationLog(
                    timestamp_cst=time.strftime('%Y-%m-%d %H:%M:%S'),
                    document_id=f"hilliard_cme_{idx}",
                    filename=filename,
                    expected_type=expected_type,
                    predicted_type="error",
                    confidence=0.0,
                    status="failure",
                    error_flag=error_flag,
                    message=str(e),
                    processing_time=processing_time,
                    model_used="haiku"
                ))

        print()  # Blank line between tests

    # Generate aggregate summary if QA logging enabled
    if qa_logger:
        print("\n" + "=" * 80)
        print("Generating QA Dashboard Summary...")
        print("=" * 80 + "\n")
        summary_df = qa_logger.generate_aggregate_summary()
        if summary_df is not None:
            print("\nAggregate Summary:")
            print(summary_df.to_string(index=False))

        print(f"\n✓ QA logs saved to: {qa_logger.log_dir}")
        print(f"  - Classification log: {qa_logger.classification_log}")
        print(f"  - Aggregate summary: {qa_logger.aggregate_summary}")
        print(f"\nTo view dashboard:")
        print(f"  streamlit run backend/tests/qa_dashboard.py --server.port 8505")
        print(f"  Then open: http://localhost:8505")

    return results


def print_results(results: Dict):
    """Print formatted test results."""
    print("\n" + "=" * 80)
    print("BASELINE ACCURACY TEST RESULTS - HILLIARD CME DOCUMENTS")
    print("=" * 80 + "\n")

    print(f"Total files tested: {results['total']}")
    print(f"Correct classifications: {results['correct']}")
    print(f"Incorrect classifications: {results['incorrect']}")
    print(f"Errors: {results['errors']}")

    # Calculate accuracy (excluding errors)
    successful_tests = results['correct'] + results['incorrect']
    if successful_tests > 0:
        accuracy = (results['correct'] / successful_tests) * 100
    else:
        accuracy = 0.0

    print(f"\n{'=' * 80}")
    print(f"BASELINE ACCURACY: {accuracy:.2f}%")
    print(f"TARGET ACCURACY:   95.00%")

    if accuracy >= 95.0:
        print("Status: ✓ TARGET MET")
    else:
        print("Status: ✗ NEEDS IMPROVEMENT")

    print("=" * 80 + "\n")

    # Accuracy by document type
    if results['by_type']:
        print("\nAccuracy by Document Type:")
        print("-" * 80)

        for doc_type in sorted(results['by_type'].keys()):
            stats = results['by_type'][doc_type]
            type_accuracy = (stats['correct'] / stats['total'] * 100) if stats['total'] > 0 else 0

            status_icon = "✓" if type_accuracy == 100 else "✗"
            print(f"  {status_icon} {doc_type:20s}: {stats['correct']:2d}/{stats['total']:2d} = {type_accuracy:6.2f}%")

    # Confusion matrix
    if results['confusion_matrix']:
        print("\nConfusion Matrix (Expected → Predicted):")
        print("-" * 80)

        # Get all types
        all_types = sorted(set(
            list(results['confusion_matrix'].keys()) +
            [pred for preds in results['confusion_matrix'].values() for pred in preds.keys()]
        ))

        # Print header
        print(f"{'Expected':<20s} | ", end="")
        for pred_type in all_types:
            print(f"{pred_type[:12]:<12s} ", end="")
        print()
        print("-" * 80)

        # Print rows
        for exp_type in all_types:
            print(f"{exp_type:<20s} | ", end="")
            for pred_type in all_types:
                count = results['confusion_matrix'].get(exp_type, {}).get(pred_type, 0)
                print(f"{count:>12d} ", end="")
            print()

    # Misclassification details
    misclassifications = [d for d in results['details'] if not d['correct'] and d['predicted'] is not None]
    if misclassifications:
        print("\nMisclassification Details:")
        print("-" * 80)
        for detail in misclassifications:
            print(f"✗ {detail['filename']}")
            print(f"  Expected: {detail['expected']} | Predicted: {detail['predicted']} (conf: {detail['confidence']:.2%})")
            print(f"  Reason: {detail['reasoning'][:100]}...")
            print()

    # Processing performance
    if results['processing_times']:
        avg_time = sum(results['processing_times']) / len(results['processing_times'])
        min_time = min(results['processing_times'])
        max_time = max(results['processing_times'])

        print("\nProcessing Performance:")
        print(f"  Average: {avg_time:.2f}s per document")
        print(f"  Min:     {min_time:.2f}s")
        print(f"  Max:     {max_time:.2f}s")

    # Save results to JSON
    output_file = Path(__file__).parent / "baseline_hilliard_cme_results.json"
    with open(output_file, 'w') as f:
        # Convert defaultdict to regular dict for JSON serialization
        json_results = {
            **results,
            "confusion_matrix": {k: dict(v) for k, v in results['confusion_matrix'].items()},
            "by_type": dict(results['by_type'])
        }
        json.dump(json_results, f, indent=2)

    print(f"\n✓ Detailed results saved to: {output_file}")

    # Improvement recommendations
    if accuracy < 95.0:
        gap = 95.0 - accuracy
        print(f"\n⚠ Baseline accuracy below target ({accuracy:.2f}% < 95%)")
        print(f"  Gap: {gap:.1f} percentage points")


def main():
    """Main test execution."""
    # Test directory
    test_dir = Path(__file__).parent.parent.parent / ".test_files" / "training_data" / "Hilliard_MD" / "CME info"

    print(f"Loading Hilliard's CME files from: {test_dir}")

    # Load test files
    test_files = load_hilliard_cme_files(test_dir)

    print(f"Found {len(test_files)}/{len(HILLIARD_CME_LABELS)} files\n")

    if not test_files:
        print("❌ No test files found. Exiting.")
        return

    # Initialize services
    print("Initializing AWS Bedrock services...\n")
    detector = DocumentTypeDetector(aws_region="us-east-1")
    parser = DocumentParserService(aws_region="us-east-1")

    print("=" * 80)
    print("BASELINE CLASSIFICATION TEST - HILLIARD CME DOCUMENTS")
    print("=" * 80 + "\n")
    print(f"Testing {len(test_files)} documents...\n")

    # Run test
    results = run_classification_test(
        detector=detector,
        parser=parser,
        test_files=test_files,
        enable_qa_logging=True
    )

    # Print results
    print_results(results)


if __name__ == "__main__":
    main()
