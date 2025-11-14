"""
Test document classification accuracy on real dataset.

This script tests the DocumentTypeDetector on the 76-file test dataset
to measure classification accuracy (target: >95%).

Requires:
- AWS credentials configured
- Access to AWS Bedrock
- Test files in .test_files/ directory

Usage:
    python test_classification_accuracy.py

Author: Claude Code
Created: 2025-11-06
"""

import os
import json
import time
from pathlib import Path
from typing import Dict, List, Tuple
from collections import Counter, defaultdict

from app.services.document_type_detector import DocumentTypeDetector, DocumentType


# Ground truth labels for test dataset
# Map filename patterns to expected document types
GROUND_TRUTH_LABELS = {
    # CME certificates (most common in test set)
    "cme": [
        "Certificate_",
        "CME",
        "cme",
        "Continuing Medical Education",
        "ACP Online",
        "UpToDate",
        "certificates_",
    ],

    # DEA registrations
    "dea": [
        "DEA",
        "20251029_DEA",
        "20251030_DEA",
    ],

    # State licenses
    "state_license": [
        "BNDD",  # California license
    ],

    # Driver's licenses (uploaded by mistake)
    "drivers_license": [
        "Drivers License",
        "Driver License",
    ],

    # Diplomas
    "diploma": [
        "UNIVERSITY OF TENNESSEE",
        "UTHSC",
    ],
}


def get_expected_type(filename: str) -> str:
    """
    Determine expected document type from filename.

    Args:
        filename: Document filename

    Returns:
        Expected document type (or "unknown" if can't determine)
    """
    for doc_type, patterns in GROUND_TRUTH_LABELS.items():
        for pattern in patterns:
            if pattern in filename:
                return doc_type

    # Default to "other" for unknown
    return "other"


def load_test_files(test_dir: Path) -> List[Tuple[str, bytes, str]]:
    """
    Load all PDF test files from directory.

    Args:
        test_dir: Path to test files directory

    Returns:
        List of (filename, file_content, expected_type) tuples
    """
    test_files = []

    # Recursively find all PDFs
    for pdf_path in test_dir.rglob("*.pdf"):
        try:
            with open(pdf_path, "rb") as f:
                content = f.read()

            filename = pdf_path.name
            expected_type = get_expected_type(filename)

            test_files.append((filename, content, expected_type))

        except Exception as e:
            print(f"Warning: Could not load {pdf_path.name}: {e}")
            continue

    return test_files


def run_accuracy_test(detector: DocumentTypeDetector, test_files: List[Tuple[str, bytes, str]]) -> Dict:
    """
    Run classification accuracy test on all files.

    Args:
        detector: DocumentTypeDetector instance
        test_files: List of (filename, content, expected_type) tuples

    Returns:
        Dict with accuracy metrics and detailed results
    """
    results = {
        "total_files": len(test_files),
        "correct": 0,
        "incorrect": 0,
        "errors": 0,
        "accuracy": 0.0,
        "by_document_type": defaultdict(lambda: {"correct": 0, "total": 0}),
        "confusion_matrix": defaultdict(lambda: defaultdict(int)),
        "detailed_results": [],
        "processing_times": [],
    }

    print(f"\nTesting {len(test_files)} files...\n")

    for i, (filename, content, expected_type) in enumerate(test_files, 1):
        print(f"[{i}/{len(test_files)}] Testing {filename}...")

        start_time = time.time()

        try:
            # For PDF files, we need to convert to image first
            # The detector expects image bytes, so use the parser's PDF conversion
            from app.services.document_parser import DocumentParserService
            parser = DocumentParserService(use_mock=False)

            if filename.lower().endswith('.pdf'):
                image_bytes, media_type = parser._convert_pdf_to_image(content)
            else:
                image_bytes = content
                media_type = 'image/jpeg' if filename.lower().endswith(('.jpg', '.jpeg')) else 'image/png'

            # Classify document
            classification = detector.classify_document_type(
                image_bytes=image_bytes,
                media_type=media_type
            )

            processing_time = time.time() - start_time
            results["processing_times"].append(processing_time)

            # Check if correct
            predicted_type = classification.document_type
            is_correct = (predicted_type == expected_type)

            if is_correct:
                results["correct"] += 1
                print(f"  ✓ Correct: {predicted_type} (confidence: {classification.confidence:.2f})")
            else:
                results["incorrect"] += 1
                print(f"  ✗ Incorrect: predicted={predicted_type}, expected={expected_type} "
                      f"(confidence: {classification.confidence:.2f})")

            # Track by document type
            results["by_document_type"][expected_type]["total"] += 1
            if is_correct:
                results["by_document_type"][expected_type]["correct"] += 1

            # Update confusion matrix
            results["confusion_matrix"][expected_type][predicted_type] += 1

            # Store detailed result
            results["detailed_results"].append({
                "filename": filename,
                "expected": expected_type,
                "predicted": predicted_type,
                "confidence": classification.confidence,
                "reasoning": classification.reasoning,
                "correct": is_correct,
                "processing_time": processing_time
            })

        except Exception as e:
            results["errors"] += 1
            print(f"  ⚠ Error: {str(e)}")
            results["detailed_results"].append({
                "filename": filename,
                "expected": expected_type,
                "predicted": None,
                "confidence": 0.0,
                "reasoning": f"Error: {str(e)}",
                "correct": False,
                "processing_time": time.time() - start_time
            })

    # Calculate overall accuracy
    total_classified = results["correct"] + results["incorrect"]
    if total_classified > 0:
        results["accuracy"] = results["correct"] / total_classified

    # Calculate per-type accuracy
    for doc_type, stats in results["by_document_type"].items():
        if stats["total"] > 0:
            stats["accuracy"] = stats["correct"] / stats["total"]

    # Calculate avg processing time
    if results["processing_times"]:
        results["avg_processing_time"] = sum(results["processing_times"]) / len(results["processing_times"])

    return results


def print_summary(results: Dict):
    """Print test summary."""
    print("\n" + "="*80)
    print("CLASSIFICATION ACCURACY TEST RESULTS")
    print("="*80 + "\n")

    print(f"Total files tested: {results['total_files']}")
    print(f"Correct classifications: {results['correct']}")
    print(f"Incorrect classifications: {results['incorrect']}")
    print(f"Errors: {results['errors']}")
    print(f"\nOverall Accuracy: {results['accuracy']:.2%}")
    print(f"Target Accuracy: 95.00%")
    print(f"Status: {'✓ PASS' if results['accuracy'] >= 0.95 else '✗ FAIL'}\n")

    # Per-document-type accuracy
    print("\nAccuracy by Document Type:")
    print("-" * 80)
    for doc_type, stats in sorted(results["by_document_type"].items()):
        accuracy = stats.get("accuracy", 0.0)
        print(f"  {doc_type:20s}: {stats['correct']:3d}/{stats['total']:3d} = {accuracy:.2%}")

    # Confusion matrix
    print("\nConfusion Matrix:")
    print("-" * 80)
    all_types = sorted(set(
        list(results["confusion_matrix"].keys()) +
        [pred for preds in results["confusion_matrix"].values() for pred in preds.keys()]
    ))

    # Header
    print(f"{'Expected':20s} | ", end="")
    for pred_type in all_types:
        print(f"{pred_type:15s} ", end="")
    print()
    print("-" * 80)

    # Rows
    for expected in all_types:
        print(f"{expected:20s} | ", end="")
        for predicted in all_types:
            count = results["confusion_matrix"][expected].get(predicted, 0)
            print(f"{count:15d} ", end="")
        print()

    # Performance metrics
    if results.get("avg_processing_time"):
        print(f"\nAverage processing time: {results['avg_processing_time']:.2f}s per document")


def main():
    """Main test execution."""
    print("Document Type Classification Accuracy Test")
    print("=" * 80)

    # Locate test files
    test_dir = Path(__file__).parent.parent / ".test_files"
    if not test_dir.exists():
        print(f"Error: Test directory not found: {test_dir}")
        print("Please ensure .test_files/ directory exists with test PDFs")
        return

    # Load test files
    print(f"\nLoading test files from: {test_dir}")
    test_files = load_test_files(test_dir)
    print(f"Found {len(test_files)} test files")

    # Show distribution
    type_counts = Counter(expected for _, _, expected in test_files)
    print("\nTest set distribution:")
    for doc_type, count in type_counts.most_common():
        print(f"  {doc_type:20s}: {count:3d} files")

    # Initialize detector (non-mock mode for real testing)
    print("\nInitializing DocumentTypeDetector (AWS Bedrock)...")
    try:
        detector = DocumentTypeDetector(use_mock=False)
        if detector.use_mock:
            print("Warning: Detector is in mock mode. Results will not be accurate.")
            print("Ensure AWS credentials are configured for real testing.")
            response = input("Continue with mock mode? (y/n): ")
            if response.lower() != 'y':
                return
    except Exception as e:
        print(f"Error initializing detector: {e}")
        return

    # Run accuracy test
    results = run_accuracy_test(detector, test_files)

    # Print summary
    print_summary(results)

    # Save detailed results to JSON
    output_file = Path(__file__).parent / "classification_accuracy_results.json"
    with open(output_file, "w") as f:
        # Convert defaultdict to dict for JSON serialization
        results_clean = {
            "total_files": results["total_files"],
            "correct": results["correct"],
            "incorrect": results["incorrect"],
            "errors": results["errors"],
            "accuracy": results["accuracy"],
            "by_document_type": dict(results["by_document_type"]),
            "confusion_matrix": {k: dict(v) for k, v in results["confusion_matrix"].items()},
            "detailed_results": results["detailed_results"],
            "avg_processing_time": results.get("avg_processing_time"),
        }
        json.dump(results_clean, f, indent=2)

    print(f"\nDetailed results saved to: {output_file}")

    # Exit code based on success
    if results["accuracy"] >= 0.95:
        print("\n✓ Classification accuracy meets target (>95%)")
        return 0
    else:
        print(f"\n✗ Classification accuracy below target ({results['accuracy']:.2%} < 95%)")
        return 1


if __name__ == "__main__":
    exit(main())
