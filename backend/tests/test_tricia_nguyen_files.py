"""
Test document parser with Tricia Nguyen's credential documents.

This script tests the document parsing pipeline with real documents:
1. BNDD.pdf - Missouri Controlled Substance Registration
2. Nguyen certificate UTHSC.pdf - Medical certificate/diploma
3. Tricia Drivers License Mo exp 2031.pdf - Driver's license

Author: Claude Code
Date: 2025-11-06
"""

import sys
import os
import json
from pathlib import Path
from datetime import datetime

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from app.services.document_parser import DocumentParserService

def test_document(parser: DocumentParserService, file_path: str):
    """Test parsing a single document."""
    print(f"\n{'='*80}")
    print(f"Testing: {Path(file_path).name}")
    print(f"{'='*80}\n")

    try:
        # Parse document
        start_time = datetime.now()
        result = parser.parse_document_auto(file_path)
        elapsed = (datetime.now() - start_time).total_seconds()

        # Print results
        print(f"✅ Parsing successful!")
        print(f"⏱️  Processing time: {elapsed:.2f} seconds")
        print(f"\n📋 Results:")
        print(json.dumps(result, indent=2, default=str))

        # Analyze results
        print(f"\n📊 Analysis:")
        print(f"Document Type: {result.get('document_type', 'Unknown')}")

        if 'extracted_data' in result:
            data = result['extracted_data']
            confidence = result.get('confidence_score', 0.0)
            print(f"Overall Confidence: {confidence*100:.1f}%")

            # Count extracted fields
            non_null_fields = {k: v for k, v in data.items() if v is not None}
            print(f"Fields Extracted: {len(non_null_fields)}/{len(data)}")

            # Show key fields
            print(f"\n🔑 Key Fields:")
            for field, value in non_null_fields.items():
                if field not in ['metadata', 'field_confidence']:
                    field_conf = result.get('field_confidence', {}).get(field, 0.0)
                    print(f"  - {field}: {value} (confidence: {field_conf*100:.0f}%)")

        # Show warnings
        if result.get('warnings'):
            print(f"\n⚠️  Warnings:")
            for warning in result['warnings']:
                print(f"  - {warning}")

        return True

    except Exception as e:
        print(f"❌ Parsing failed!")
        print(f"Error: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """Test all Tricia Nguyen documents."""
    print("🧪 Testing Document Parser with Tricia Nguyen Files")
    print("="*80)

    # Initialize parser
    print("\n🔧 Initializing document parser...")
    try:
        aws_region = os.getenv("AWS_REGION", "us-east-1")
        use_mock = os.getenv("USE_MOCK_DOCUMENT_PARSER", "false").lower() == "true"

        parser = DocumentParserService(
            aws_region=aws_region,
            use_mock=use_mock
        )

        if use_mock:
            print("⚠️  Running in MOCK mode (no AWS credentials)")
        else:
            print("✅ Parser initialized with AWS Bedrock")
    except Exception as e:
        print(f"❌ Failed to initialize parser: {e}")
        import traceback
        traceback.print_exc()
        return

    # Test files
    test_files = [
        ".test_files/BNDD.pdf",  # Controlled Substance Registration
        ".test_files/Nguyen certificate UTHSC.pdf",  # Certificate/Diploma
        ".test_files/Tricia Drivers License Mo exp 2031.pdf",  # Driver's License
    ]

    results = []
    for file_path in test_files:
        if not os.path.exists(file_path):
            print(f"\n⚠️  File not found: {file_path}")
            results.append(False)
            continue

        success = test_document(parser, file_path)
        results.append(success)

    # Summary
    print(f"\n{'='*80}")
    print(f"📊 SUMMARY")
    print(f"{'='*80}")
    print(f"Total Tests: {len(results)}")
    print(f"Passed: {sum(results)}")
    print(f"Failed: {len(results) - sum(results)}")
    print(f"Success Rate: {sum(results)/len(results)*100:.1f}%")

    if sum(results) == len(results):
        print(f"\n✅ All tests passed!")
    else:
        print(f"\n⚠️  Some tests failed. Review errors above.")


if __name__ == "__main__":
    main()
