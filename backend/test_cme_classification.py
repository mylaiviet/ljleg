#!/usr/bin/env python3
"""
Quick test to verify CME classification is working with the new prompt.
"""
import sys
from pathlib import Path

# Fix Windows console encoding
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8')

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent))

from app.services.document_type_detector import DocumentTypeDetector

def test_cme_classification():
    """Test if CME documents are classified correctly"""

    detector = DocumentTypeDetector(use_mock=False)

    # Test with a known CME document
    cme_doc_path = Path(__file__).parent.parent / ".test_files" / "training_data" / "Hilliard_MD" / "CME info" / "CME 25hrs June 2025.pdf"

    if not cme_doc_path.exists():
        print(f"❌ Test file not found: {cme_doc_path}")
        return False

    print(f"Testing: {cme_doc_path.name}")

    try:
        with open(cme_doc_path, 'rb') as f:
            image_bytes = f.read()

        result = detector.classify_document_type(image_bytes, media_type='application/pdf')

        print(f"\n📊 Classification Result:")
        print(f"  Type: {result.document_type}")
        print(f"  Confidence: {result.confidence:.0%}")
        print(f"  Reasoning: {result.reasoning[:100]}...")

        if result.document_type == "cme":
            print(f"\n✅ SUCCESS: Document correctly classified as CME")
            return True
        else:
            print(f"\n❌ FAILED: Document classified as '{result.document_type}' instead of 'cme'")
            return False

    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_cme_classification()
    sys.exit(0 if success else 1)
