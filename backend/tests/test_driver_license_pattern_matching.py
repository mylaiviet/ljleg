"""
Test driver license pattern matching directly.
"""
import sys
import os
from pathlib import Path

# Set environment variables BEFORE any app imports
os.environ['DATABASE_URL'] = 'postgresql://postgres:Welcome2ppms1@localhost:5432/credentialmate'
os.environ['SECRET_KEY'] = 'dev-secret-key-for-testing-min-32-chars-required-here'

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent.parent))

# Import the detector
from app.services.document_type_detector import DocumentTypeDetector

# Initialize detector
detector = DocumentTypeDetector(
    aws_region="us-east-1",
    enable_two_stage=True
)

# Load driver's license
driver_license_path = Path(__file__).parent.parent.parent / ".test_files" / "Tricia Drivers License Mo exp 2031.pdf"

print(f"Loading: {driver_license_path}")
print(f"Exists: {driver_license_path.exists()}")

with open(driver_license_path, 'rb') as f:
    pdf_bytes = f.read()

print(f"File size: {len(pdf_bytes)} bytes")

# Convert PDF to image (like classify_document_type does)
print("\n" + "="*80)
print("Converting PDF to image...")
print("="*80)

media_type = 'application/pdf'
if media_type == 'application/pdf' or pdf_bytes[:4] == b'%PDF':
    print("PDF detected, converting to image...")
    image_bytes, media_type = detector._convert_pdf_to_image(pdf_bytes)
    print(f"Converted to {media_type}, size: {len(image_bytes)} bytes")
else:
    image_bytes = pdf_bytes

# Test pattern matching directly
print("\n" + "="*80)
print("Testing _check_for_driver_license() with converted image...")
print("="*80)

try:
    result = detector._check_for_driver_license(image_bytes)

    if result:
        print("SUCCESS: Driver license detected!")
        print(f"  Type: {result.document_type}")
        print(f"  Confidence: {result.confidence}")
        print(f"  Reasoning: {result.reasoning}")
    else:
        print("FAILED: Pattern matching returned None")
        print("  This means OCR extraction or keyword matching failed")

except Exception as e:
    print(f"ERROR: {type(e).__name__}: {e}")
    import traceback
    traceback.print_exc()
