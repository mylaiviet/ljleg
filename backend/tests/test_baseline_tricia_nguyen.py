"""
Baseline classification accuracy test for Tricia Nguyen documents.

Tests document type detection on Tricia Nguyen's credential files to establish
baseline accuracy metrics before prompt optimization.

Author: Claude Code
Created: 2025-11-08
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


# Ground truth labels for Tricia Nguyen's documents
TRICIA_NGUYEN_LABELS = {
    "BNDD.pdf": {
        "expected": "control_substance",
        "description": "Missouri Controlled Substance Registration (BNDD)"
    },
    "20251029_DEA-Reg-Receipt_W25158913C_20251029-171419164.pdf": {
        "expected": "other",  # This is an APPLICATION FORM, not a DEA certificate
        "description": "DEA Registration Application Receipt (NOT a certificate)"
    },
    "20251030_DEA-Cert-223_FN6220975_20251104-032418553.pdf": {
        "expected": "dea",
        "description": "DEA Certificate Schedule II-III"
    },
    "20251030_DEA-Cert-223_FN6220975_20251105-060535469.pdf": {
        "expected": "dea",
        "description": "DEA Certificate Schedule II-III (duplicate)"
    },
    "Missouri Medical License.png": {
        "expected": "state_license",
        "description": "Missouri State Medical License"
    },
    "ABIM IM.png": {
        "expected": "other",  # Board certification - out of scope for core 4 types
        "description": "ABIM Internal Medicine Board Certification (out of scope)"
    },
    "Geriatric Board.png": {
        "expected": "other",  # Board certification - out of scope for core 4 types
        "description": "Geriatric Medicine Board Certification (out of scope)"
    },
    "Fellowship Cert.png": {
        "expected": "other",  # Fellowship completion certificate, not a credential
        "description": "Fellowship Completion Certificate"
    },
    "Medical School.png": {
        "expected": "other",  # Diploma - out of scope for core 4 types
        "description": "Medical School Diploma (out of scope)"
    },
    "THE UNIVERSITY OF TENNESSEE.pdf": {
        "expected": "other",  # Diploma - out of scope for core 4 types
        "description": "University of Tennessee Medical Diploma (out of scope)"
    },
    "Nguyen certificate UTHSC.pdf": {
        "expected": "other",  # Diploma/residency cert - out of scope for core 4 types
        "description": "UTHSC Residency Certificate (out of scope)"
    },
    "Residency and Internship.png": {
        "expected": "other",  # Training completion certificate, not a credential
        "description": "Residency/Internship Completion Certificate"
    },
    "Continuing Medical Education (CME) _ ACP Online.pdf": {
        "expected": "cme",
        "description": "CME Certificate from ACP Online"
    },
    "Tricia Drivers License Mo exp 2031.pdf": {
        "expected": "other",  # Driver license - out of scope for core 4 types
        "description": "Missouri Driver's License (out of scope)"
    },
    "Trica Nguyen Photo.jpeg": {
        "expected": "other",  # Photo, not a credential
        "description": "Profile photo (not a document)"
    },
}


def load_tricia_nguyen_files(test_dir: Path) -> List[Tuple[str, bytes, str, str]]:
    """
    Load Tricia Nguyen's test files.

    Returns:
        List of (filename, content, expected_type, description) tuples
    """
    test_files = []

    for filename, metadata in TRICIA_NGUYEN_LABELS.items():
        file_path = test_dir / filename

        if not file_path.exists():
            print(f"Warning: File not found: {filename}")
            continue

        try:
            with open(file_path, "rb") as f:
                content = f.read()

            test_files.append((
                filename,
                content,
                metadata["expected"],
                metadata["description"]
            ))

        except Exception as e:
            print(f"Warning: Could not load {filename}: {e}")
            continue

    return test_files


def run_classification_test(
    detector: DocumentTypeDetector,
    parser: DocumentParserService,
    test_files: List[Tuple[str, bytes, str, str]],
    enable_qa_logging: bool = True
) -> Dict:
    """
    Run classification test on Tricia Nguyen's files.

    Args:
        detector: DocumentTypeDetector instance
        parser: DocumentParserService for image conversion
        test_files: List of (filename, content, expected_type, description) tuples
        enable_qa_logging: If True, log results to QA dashboard CSV files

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

    # Initialize QA logger
    qa_logger = QALogger() if enable_qa_logging else None

    print(f"\n{'='*80}")
    print(f"BASELINE CLASSIFICATION TEST - TRICIA NGUYEN DOCUMENTS")
    print(f"{'='*80}\n")
    print(f"Testing {len(test_files)} documents...\n")
    if enable_qa_logging:
        print(f"✓ QA logging enabled - results will be saved to qa_logs/\n")

    for i, (filename, content, expected_type, description) in enumerate(test_files, 1):
        print(f"[{i}/{len(test_files)}] {filename}")
        print(f"  Description: {description}")
        print(f"  Expected: {expected_type}")

        start_time = time.time()

        try:
            # Convert to image if needed
            if filename.lower().endswith('.pdf'):
                image_bytes, media_type = parser._convert_pdf_to_image(content)
            elif filename.lower().endswith(('.jpg', '.jpeg')):
                image_bytes = content
                media_type = 'image/jpeg'
            elif filename.lower().endswith('.png'):
                image_bytes = content
                media_type = 'image/png'
            else:
                raise ValueError(f"Unsupported file type: {filename}")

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
                print(f"  ✓ CORRECT: {predicted_type} (confidence: {classification.confidence:.2%})")
            else:
                results["incorrect"] += 1
                print(f"  ✗ INCORRECT:")
                print(f"    Predicted: {predicted_type} (confidence: {classification.confidence:.2%})")
                print(f"    Expected:  {expected_type}")

            # Show reasoning
            print(f"  Reasoning: {classification.reasoning[:100]}...")

            # Show visual features
            if classification.visual_features:
                keywords = classification.visual_features.get("detected_keywords", [])
                if keywords:
                    print(f"  Keywords: {', '.join(keywords[:5])}")

            # Show secondary type if present
            if classification.secondary_type:
                print(f"  Secondary: {classification.secondary_type} ({classification.secondary_confidence:.2%})")

            print(f"  Processing time: {processing_time:.2f}s")
            print()

            # Track by document type
            results["by_document_type"][expected_type]["total"] += 1
            if is_correct:
                results["by_document_type"][expected_type]["correct"] += 1

            # Update confusion matrix
            results["confusion_matrix"][expected_type][predicted_type] += 1

            # Store detailed result
            results["detailed_results"].append({
                "filename": filename,
                "description": description,
                "expected": expected_type,
                "predicted": predicted_type,
                "confidence": classification.confidence,
                "reasoning": classification.reasoning,
                "visual_features": classification.visual_features,
                "secondary_type": classification.secondary_type,
                "secondary_confidence": classification.secondary_confidence,
                "correct": is_correct,
                "processing_time": processing_time
            })

            # Log to QA dashboard
            if qa_logger:
                qa_logger.log_classification(ClassificationLog(
                    timestamp_cst=time.strftime('%Y-%m-%d %H:%M:%S'),
                    document_id=f"{filename}_{int(time.time())}",
                    filename=filename,
                    expected_type=expected_type,
                    predicted_type=predicted_type,
                    confidence=classification.confidence,
                    status='success',
                    error_flag='misclassification' if not is_correct else None,
                    message=classification.reasoning[:200],
                    processing_time=processing_time,
                    model_used=detector.model_id,
                    secondary_type=classification.secondary_type,
                    secondary_confidence=classification.secondary_confidence
                ))

        except Exception as e:
            results["errors"] += 1
            error_msg = str(e)
            print(f"  ⚠ ERROR: {error_msg}\n")

            # Classify error type
            error_flag = 'json_error' if 'JSON' in error_msg or 'visual_features' in error_msg else \
                        'image_size' if 'exceeds 5 MB' in error_msg or 'image size' in error_msg.lower() else \
                        'other_error'

            results["detailed_results"].append({
                "filename": filename,
                "description": description,
                "expected": expected_type,
                "predicted": None,
                "confidence": 0.0,
                "reasoning": f"Error: {error_msg}",
                "visual_features": {},
                "secondary_type": None,
                "secondary_confidence": None,
                "correct": False,
                "processing_time": time.time() - start_time
            })

            # Log error to QA dashboard
            if qa_logger:
                qa_logger.log_classification(ClassificationLog(
                    timestamp_cst=time.strftime('%Y-%m-%d %H:%M:%S'),
                    document_id=f"{filename}_{int(time.time())}",
                    filename=filename,
                    expected_type=expected_type,
                    predicted_type='ERROR',
                    confidence=0.0,
                    status='failure',
                    error_flag=error_flag,
                    message=error_msg[:200],
                    processing_time=time.time() - start_time,
                    model_used=detector.model_id
                ))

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
        results["min_processing_time"] = min(results["processing_times"])
        results["max_processing_time"] = max(results["processing_times"])

    # Generate aggregate summary for QA dashboard
    if qa_logger:
        print(f"\n{'='*80}")
        print("Generating QA Dashboard Summary...")
        print(f"{'='*80}\n")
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


def print_summary(results: Dict):
    """Print test summary."""
    print("\n" + "="*80)
    print("BASELINE ACCURACY TEST RESULTS - TRICIA NGUYEN DOCUMENTS")
    print("="*80 + "\n")

    print(f"Total files tested: {results['total_files']}")
    print(f"Correct classifications: {results['correct']}")
    print(f"Incorrect classifications: {results['incorrect']}")
    print(f"Errors: {results['errors']}")
    print(f"\n{'='*80}")
    print(f"BASELINE ACCURACY: {results['accuracy']:.2%}")
    print(f"TARGET ACCURACY:   95.00%")
    print(f"Status: {'✓ PASS' if results['accuracy'] >= 0.95 else '✗ NEEDS IMPROVEMENT'}")
    print(f"{'='*80}\n")

    # Per-document-type accuracy
    print("\nAccuracy by Document Type:")
    print("-" * 80)
    for doc_type, stats in sorted(results["by_document_type"].items()):
        accuracy = stats.get("accuracy", 0.0)
        status = "✓" if accuracy == 1.0 else "✗"
        print(f"  {status} {doc_type:20s}: {stats['correct']:2d}/{stats['total']:2d} = {accuracy:6.2%}")

    # Confusion matrix
    print("\nConfusion Matrix (Expected → Predicted):")
    print("-" * 80)
    all_types = sorted(set(
        list(results["confusion_matrix"].keys()) +
        [pred for preds in results["confusion_matrix"].values() for pred in preds.keys()]
    ))

    # Header
    print(f"{'Expected':20s} | ", end="")
    for pred_type in all_types:
        short_name = pred_type[:12]
        print(f"{short_name:13s}", end="")
    print()
    print("-" * 80)

    # Rows
    for expected in all_types:
        short_exp = expected[:20]
        print(f"{short_exp:20s} | ", end="")
        for predicted in all_types:
            count = results["confusion_matrix"][expected].get(predicted, 0)
            print(f"{count:13d}", end="")
        print()

    # Misclassifications details
    print("\nMisclassification Details:")
    print("-" * 80)
    misclassifications = [r for r in results["detailed_results"] if not r["correct"] and r["predicted"] is not None]
    if misclassifications:
        for mc in misclassifications:
            print(f"✗ {mc['filename']}")
            print(f"  Expected: {mc['expected']} | Predicted: {mc['predicted']} (conf: {mc['confidence']:.2%})")
            print(f"  Reason: {mc['reasoning'][:100]}...")
            print()
    else:
        print("  No misclassifications! 🎉\n")

    # Performance metrics
    if results.get("avg_processing_time"):
        print(f"\nProcessing Performance:")
        print(f"  Average: {results['avg_processing_time']:.2f}s per document")
        print(f"  Min:     {results['min_processing_time']:.2f}s")
        print(f"  Max:     {results['max_processing_time']:.2f}s")


def main():
    """Main test execution."""
    # Locate test files
    test_dir = Path(__file__).parent.parent.parent / ".test_files"
    if not test_dir.exists():
        print(f"Error: Test directory not found: {test_dir}")
        print("Please ensure .test_files/ directory exists")
        return 1

    # Load Tricia Nguyen's files
    print(f"Loading Tricia Nguyen's test files from: {test_dir}")
    test_files = load_tricia_nguyen_files(test_dir)
    print(f"Found {len(test_files)}/{len(TRICIA_NGUYEN_LABELS)} files")

    if len(test_files) == 0:
        print("Error: No test files found!")
        return 1

    # Initialize detector and parser
    print("\nInitializing AWS Bedrock services...")
    try:
        detector = DocumentTypeDetector(use_mock=False)
        parser = DocumentParserService(use_mock=False)

        if detector.use_mock:
            print("⚠ WARNING: Detector is in mock mode. Results will not be accurate.")
            print("Ensure AWS credentials are configured for real testing.")
            return 1

    except Exception as e:
        print(f"Error initializing services: {e}")
        return 1

    # Run baseline test
    results = run_classification_test(detector, parser, test_files)

    # Print summary
    print_summary(results)

    # Save detailed results to JSON
    output_file = Path(__file__).parent / "baseline_tricia_nguyen_results.json"
    with open(output_file, "w") as f:
        # Convert defaultdict to dict for JSON serialization
        results_clean = {
            "test_date": time.strftime("%Y-%m-%d %H:%M:%S"),
            "test_subject": "Tricia Nguyen Documents",
            "model_used": detector.model_id,
            "total_files": results["total_files"],
            "correct": results["correct"],
            "incorrect": results["incorrect"],
            "errors": results["errors"],
            "accuracy": results["accuracy"],
            "by_document_type": dict(results["by_document_type"]),
            "confusion_matrix": {k: dict(v) for k, v in results["confusion_matrix"].items()},
            "detailed_results": results["detailed_results"],
            "avg_processing_time": results.get("avg_processing_time"),
            "min_processing_time": results.get("min_processing_time"),
            "max_processing_time": results.get("max_processing_time"),
        }
        json.dump(results_clean, f, indent=2)

    print(f"\n✓ Detailed results saved to: {output_file}")

    # Return exit code
    if results["accuracy"] >= 0.95:
        print(f"\n✓ Baseline accuracy meets target (≥95%)")
        return 0
    else:
        print(f"\n⚠ Baseline accuracy below target ({results['accuracy']:.2%} < 95%)")
        print(f"  Gap: {(0.95 - results['accuracy']) * 100:.1f} percentage points")
        return 0  # Don't fail, this is a baseline measurement


if __name__ == "__main__":
    exit(main())
