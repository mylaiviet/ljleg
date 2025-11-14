"""
Test script to verify fixes for:
1. field_confidence None values
2. Image preprocessing (5MB+ images)

Author: Claude Code
Created: 2025-11-06
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from dotenv import load_dotenv
load_dotenv()

from app.services.document_parser import DocumentParserService
from app.utils.image_preprocessing import preprocess_image_for_llm

# Test files
test_files_dir = Path(r'C:\Users\mylai\OneDrive - Delightful Healthcare\CredentialMate\.test_files')

print("=" * 80)
print("TESTING FIXES")
print("=" * 80)
print()

# Initialize parser
parser = DocumentParserService(use_mock=False)

# Test 1: field_confidence None values (ABIM IM.png)
print("Test 1: field_confidence None values fix")
print("-" * 80)
test_file1 = test_files_dir / "ABIM IM.png"
if test_file1.exists():
    with open(test_file1, 'rb') as f:
        content = f.read()

    print(f"File: {test_file1.name}")
    print(f"Size: {len(content):,} bytes")

    result = parser.parse_cme_certificate(content, test_file1.name)

    if result.success:
        print(f"[OK] Parse successful!")
        print(f"     Confidence: {result.cme_data.confidence_score:.0%}")
    else:
        print(f"[ERR] Parse failed: {result.error}")
else:
    print(f"[SKIP] File not found: {test_file1}")

print()

# Test 2: Image > 5MB preprocessing (Geriatric Board.png)
print("Test 2: Image compression for 5MB+ files")
print("-" * 80)
test_file2 = test_files_dir / "Geriatric Board.png"
if test_file2.exists():
    with open(test_file2, 'rb') as f:
        content = f.read()

    print(f"File: {test_file2.name}")
    print(f"Original size: {len(content):,} bytes ({len(content) / 1024 / 1024:.2f} MB)")

    # Test preprocessing
    processed, metadata = preprocess_image_for_llm(content)
    print(f"Processed size: {len(processed):,} bytes ({len(processed) / 1024 / 1024:.2f} MB)")
    print(f"Compression: {metadata.get('compression_ratio', 'N/A')}")
    print(f"Operations: {', '.join(metadata.get('operations', []))}")

    if len(processed) <= 5_242_880:
        print(f"[OK] Image compressed below 5MB limit!")
    else:
        print(f"[ERR] Image still too large: {len(processed):,} bytes")

    # Test parsing with preprocessed image
    print()
    print("Testing parse with preprocessed image...")
    result = parser.parse_cme_certificate(processed, test_file2.name)

    if result.success:
        print(f"[OK] Parse successful!")
        print(f"     Confidence: {result.cme_data.confidence_score:.0%}")
    else:
        print(f"[ERR] Parse failed: {result.error}")
else:
    print(f"[SKIP] File not found: {test_file2}")

print()
print("=" * 80)
print("TESTS COMPLETE")
print("=" * 80)
