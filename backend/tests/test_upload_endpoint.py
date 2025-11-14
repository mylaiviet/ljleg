"""
Test upload endpoint directly to debug the fellowship certificate issue.

This script simulates the frontend upload request to see exactly what the backend is returning.

Usage:
    python test_upload_endpoint.py <document_path>

Example:
    python test_upload_endpoint.py "../.test_files/Fellowship Cert.png"
"""

import sys
import json
from pathlib import Path

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent))

from app.services.document_parser import DocumentParserService


def test_upload_endpoint(document_path: str):
    """Test the upload endpoint logic directly."""
    print("=" * 80)
    print("TESTING UPLOAD ENDPOINT LOGIC")
    print("=" * 80)
    print(f"Document: {document_path}")
    print()

    # Load document
    try:
        with open(document_path, 'rb') as f:
            file_content = f.read()
        filename = Path(document_path).name
        print(f"[OK] Loaded: {filename} ({len(file_content):,} bytes)")
    except FileNotFoundError:
        print(f"[ERROR] File not found: {document_path}")
        return
    except Exception as e:
        print(f"[ERROR] Failed to load file: {e}")
        return

    # Initialize parser
    print("\nInitializing parser...")
    parser = DocumentParserService(use_mock=True, enable_conversational_fallback=True)
    print(f"[OK] Parser initialized (mock={parser.use_mock}, conversational={parser.conversational_parser is not None})")

    # Test NEW method
    print("\n" + "=" * 80)
    print("TEST: parse_document_hybrid() [NEW METHOD]")
    print("=" * 80)

    try:
        result = parser.parse_document_hybrid(file_content=file_content, filename=filename)
        print(f"\nDocument Type: {result.get('document_type')}")
        print(f"Parsing Method: {result.get('parsing_method')}")
        print(f"Confidence: {result.get('confidence_score', 0):.2%}")
        
        extracted = result.get('extracted_data', {})
        print(f"\nExtracted Data ({len(extracted)} fields):")
        for k, v in extracted.items():
            print(f"  {k}: {v}")
        
        warnings = result.get('warnings', [])
        if warnings:
            print(f"\nWarnings:")
            for w in warnings:
                print(f"  - {w}")
        
        # Save result
        output = f"test_result_{Path(filename).stem}.json"
        with open(output, 'w') as f:
            json.dump(result, f, indent=2, default=str)
        print(f"\n[OK] Saved to: {output}")
        
    except Exception as e:
        print(f"[ERROR] Failed: {e}")
        import traceback
        traceback.print_exc()


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("Usage: python test_upload_endpoint.py <document_path>")
        sys.exit(1)
    test_upload_endpoint(sys.argv[1])
