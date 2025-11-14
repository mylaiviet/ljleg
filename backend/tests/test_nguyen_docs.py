"""
Test document parser with Tricia Nguyen's credential documents.
"""

import sys
import os
import json
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent))

from app.services.document_parser import DocumentParserService


def test_document(parser, file_path):
    """Test parsing a single document."""
    print(f"\n{'='*80}")
    print(f"Testing: {Path(file_path).name}")
    print(f"{'='*80}\n")

    try:
        # Read file content
        with open(file_path, 'rb') as f:
            file_content = f.read()

        start_time = datetime.now()
        result = parser.parse_document_auto(
            file_content=file_content,
            filename=Path(file_path).name
        )
        elapsed = (datetime.now() - start_time).total_seconds()

        print(f"[OK] Parsing successful!")
        print(f"[TIME] Processing time: {elapsed:.2f} seconds")
        print(f"\n[RESULTS]:")
        print(json.dumps(result, indent=2, default=str))

        print(f"\n[ANALYSIS]:")
        print(f"Document Type: {result.get('document_type', 'Unknown')}")

        if 'extracted_data' in result:
            data = result['extracted_data']
            confidence = result.get('confidence_score', 0.0)
            print(f"Overall Confidence: {confidence*100:.1f}%")

            non_null_fields = {k: v for k, v in data.items() if v is not None}
            print(f"Fields Extracted: {len(non_null_fields)}/{len(data)}")

            print(f"\n[KEY] Key Fields:")
            for field, value in non_null_fields.items():
                if field not in ['metadata', 'field_confidence']:
                    field_conf = result.get('field_confidence', {}).get(field, 0.0)
                    print(f"  - {field}: {value} (confidence: {field_conf*100:.0f}%)")

        if result.get('warnings'):
            print(f"\n[WARN] Warnings:")
            for warning in result['warnings']:
                print(f"  - {warning}")

        return True

    except Exception as e:
        print(f"[ERROR] Parsing failed!")
        print(f"Error: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """Test all Tricia Nguyen documents."""
    print("[TEST] Testing Document Parser with Tricia Nguyen Files")
    print("="*80)

    print("\n[INIT] Initializing document parser...")
    try:
        aws_region = os.getenv("AWS_REGION", "us-east-1")
        use_mock = os.getenv("USE_MOCK_DOCUMENT_PARSER", "false").lower() == "true"

        parser = DocumentParserService(
            aws_region=aws_region,
            use_mock=use_mock
        )

        if use_mock:
            print("[WARN] Running in MOCK mode (no AWS credentials)")
        else:
            print("[OK] Parser initialized with AWS Bedrock")
    except Exception as e:
        print(f"[ERROR] Failed to initialize parser: {e}")
        import traceback
        traceback.print_exc()
        return

    # Use absolute paths
    base_dir = Path(__file__).parent.parent
    test_files = [
        str(base_dir / ".test_files" / "BNDD.pdf"),
        str(base_dir / ".test_files" / "Nguyen certificate UTHSC.pdf"),
        str(base_dir / ".test_files" / "Tricia Drivers License Mo exp 2031.pdf"),
    ]

    results = []
    for file_path in test_files:
        if not os.path.exists(file_path):
            print(f"\n[WARN] File not found: {file_path}")
            results.append(False)
            continue

        success = test_document(parser, file_path)
        results.append(success)

    print(f"\n{'='*80}")
    print(f"[SUMMARY]")
    print(f"{'='*80}")
    print(f"Total Tests: {len(results)}")
    print(f"Passed: {sum(results)}")
    print(f"Failed: {len(results) - sum(results)}")
    print(f"Success Rate: {sum(results)/len(results)*100:.1f}%")

    if sum(results) == len(results):
        print(f"\n[OK] All tests passed!")
    else:
        print(f"\n[WARN] Some tests failed. Review errors above.")


if __name__ == "__main__":
    main()
