"""
Test script for hybrid document parser.

This script demonstrates the hybrid parsing approach:
- High confidence (>= 0.90): Uses rigid schema (fast)
- Low confidence (< 0.70): Uses conversational (flexible)
- Medium confidence: Uses conversational (better accuracy)

Usage:
    python test_hybrid_parser.py <document_path> [--force-conversational]

Examples:
    # Auto-route based on classification confidence
    python test_hybrid_parser.py .test_files/BNDD.pdf

    # Force conversational parsing
    python test_hybrid_parser.py .test_files/CME.pdf --force-conversational

Author: Claude Code
Created: 2025-11-06
"""

import sys
import json
import argparse
from pathlib import Path

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent))

from app.services.document_parser import DocumentParserService


def test_hybrid_parser(document_path: str, force_conversational: bool = False, use_mock: bool = False):
    """
    Test hybrid parser on a document.

    Args:
        document_path: Path to document file
        force_conversational: If True, force conversational parsing
        use_mock: If True, use mock mode (no AWS calls)
    """
    print("=" * 80)
    print("HYBRID DOCUMENT PARSER TEST")
    print("=" * 80)
    print(f"Document: {document_path}")
    print(f"Force conversational: {force_conversational}")
    print(f"Mock mode: {use_mock}")
    print()

    # Load document
    try:
        with open(document_path, 'rb') as f:
            file_content = f.read()
        filename = Path(document_path).name
        print(f"[OK] Loaded document: {filename} ({len(file_content):,} bytes)")
    except FileNotFoundError:
        print(f"[ERROR] Document not found: {document_path}")
        return
    except Exception as e:
        print(f"[ERROR] Error loading document: {e}")
        return

    # Initialize parser
    print("\nInitializing parser...")
    parser = DocumentParserService(
        use_mock=use_mock,
        enable_conversational_fallback=True
    )
    print("✓ Parser initialized")

    # Parse document
    print("\n" + "=" * 80)
    print("PARSING DOCUMENT...")
    print("=" * 80)

    try:
        result = parser.parse_document_hybrid(
            file_content=file_content,
            filename=filename,
            force_conversational=force_conversational
        )

        print(f"\n[OK] Parsing complete!")
        print(f"  Time: {result.get('processing_time_seconds', 0):.2f}s")
        print()

        # Display results
        print("=" * 80)
        print("PARSING RESULTS")
        print("=" * 80)

        print(f"\nDocument Type: {result.get('document_type')}")
        print(f"Parsing Method: {result.get('parsing_method')}")
        print(f"Overall Confidence: {result.get('confidence_score', 0):.2%}")

        # Parsing metadata
        metadata = result.get('parsing_metadata', {})
        print(f"\nRouting Decision:")
        print(f"  Reason: {metadata.get('routing_reason')}")
        print(f"  Classification confidence: {metadata.get('classification_confidence', 0):.2%}")
        print(f"  Classification type: {metadata.get('classification_type')}")

        if result.get('parsing_method') == 'conversational':
            print(f"  Conversational turns: {metadata.get('conversational_turns', 2)}")
            print(f"\nReview Analysis (preview):")
            print(f"  {metadata.get('review_analysis_preview', 'N/A')[:200]}...")

            uncertainties = metadata.get('uncertainties', [])
            if uncertainties:
                print(f"\nUncertainties:")
                for u in uncertainties:
                    print(f"  - {u}")

            recommendations = metadata.get('recommendations', [])
            if recommendations:
                print(f"\nRecommendations:")
                for r in recommendations:
                    print(f"  - {r}")

        # Extracted data
        extracted_data = result.get('extracted_data', {})
        print(f"\nExtracted Data:")
        for key, value in extracted_data.items():
            if key in ['metadata', 'field_confidence']:
                continue
            print(f"  {key}: {value}")

        # Field confidence
        field_confidence = result.get('field_confidence', {})
        if field_confidence:
            print(f"\nField Confidence:")
            for field, confidence in field_confidence.items():
                if isinstance(confidence, (int, float)):
                    bar_length = int(confidence * 20)
                    bar = "#" * bar_length + "-" * (20 - bar_length)
                    print(f"  {field:25} {bar} {confidence:.2%}")

        # Warnings
        warnings = result.get('warnings', [])
        if warnings:
            print(f"\nWarnings:")
            for w in warnings:
                print(f"  - {w}")

        # Save full result to JSON
        output_path = f"hybrid_parser_output_{Path(filename).stem}.json"
        with open(output_path, 'w') as f:
            json.dump(result, f, indent=2, default=str)
        print(f"\nFull results saved to: {output_path}")

        print("\n" + "=" * 80)
        print("TEST COMPLETE")
        print("=" * 80)

    except Exception as e:
        print(f"\n[ERROR] Error parsing document: {e}")
        import traceback
        traceback.print_exc()
        return


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description='Test hybrid document parser (rigid schema + conversational fallback)'
    )
    parser.add_argument(
        'document',
        type=str,
        help='Path to document file (PDF, JPG, PNG)'
    )
    parser.add_argument(
        '--force-conversational',
        action='store_true',
        help='Force conversational parsing (skip rigid schema)'
    )
    parser.add_argument(
        '--mock',
        action='store_true',
        help='Use mock mode (no AWS Bedrock calls)'
    )

    args = parser.parse_args()

    test_hybrid_parser(
        document_path=args.document,
        force_conversational=args.force_conversational,
        use_mock=args.mock
    )


if __name__ == '__main__':
    main()
