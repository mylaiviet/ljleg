#!/usr/bin/env python3
"""
Full pipeline test: Document classification + extraction
Tests if the API centralization affected LLM access
"""
import sys
from pathlib import Path

# Fix Windows console encoding
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8')

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent))

from app.services.document_parser import DocumentParserService

def test_full_pipeline():
    """Test document parsing end-to-end"""

    parser = DocumentParserService(use_mock=False)

    # Test with a known CME document
    cme_doc_path = Path(__file__).parent.parent / ".test_files" / "training_data" / "Hilliard_MD" / "CME info" / "CME 25hrs June 2025.pdf"

    if not cme_doc_path.exists():
        print(f"❌ Test file not found: {cme_doc_path}")
        return False

    print(f"Testing Full Pipeline: {cme_doc_path.name}")
    print("=" * 60)

    try:
        with open(cme_doc_path, 'rb') as f:
            file_content = f.read()

        print(f"\n1️⃣  Parsing document with auto-detect...")
        result = parser.parse_document_auto(file_content, cme_doc_path.name)

        print(f"\n📊 Classification Result:")
        print(f"  Document Type: {result.get('document_type')}")
        print(f"  Confidence: {result.get('confidence_score', 0):.0%}")

        print(f"\n📋 Extracted Data:")
        extracted = result.get('extracted_data', {})
        if extracted:
            for key, value in extracted.items():
                if value is not None:
                    value_str = str(value)[:50]
                    print(f"  - {key}: {value_str}")
        else:
            print(f"  (No data extracted)")

        print(f"\n🔍 Field Confidence Scores:")
        field_conf = result.get('field_confidence', {})
        if field_conf:
            for field, conf in field_conf.items():
                if conf is not None:
                    print(f"  - {field}: {conf:.0%}")

        print(f"\n⚠️  Warnings:")
        warnings = result.get('warnings', [])
        if warnings:
            for warning in warnings:
                print(f"  - {warning}")
        else:
            print(f"  (None)")

        # Verify the critical part: CME classification
        if result.get('document_type') == 'cme':
            print(f"\n✅ SUCCESS: Document correctly classified as CME")
            print(f"✅ LLM Access: WORKING (Bedrock responded correctly)")
            print(f"✅ Extraction: {'SUCCESS' if extracted else 'INCOMPLETE'}")
            return True
        else:
            print(f"\n❌ FAILED: Document classified as '{result.get('document_type')}' instead of 'cme'")
            return False

    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("FULL PIPELINE TEST: LLM Access & Document Parsing")
    print("=" * 60)

    success = test_full_pipeline()

    print("\n" + "=" * 60)
    if success:
        print("✅ All tests PASSED - LLM access is working")
    else:
        print("❌ Tests FAILED - Check errors above")
    print("=" * 60)

    sys.exit(0 if success else 1)
