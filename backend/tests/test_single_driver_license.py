"""
Test full classification flow for driver's license.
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

print(f"Testing: {driver_license_path.name}")
print()

# Load file
with open(driver_license_path, 'rb') as f:
    image_bytes = f.read()

# Test full classification (like the test does)
result = detector.classify_document_type(
    image_bytes=image_bytes,
    media_type='application/pdf'
)

print("=" * 80)
print("CLASSIFICATION RESULT")
print("=" * 80)
print(f"Document Type: {result.document_type}")
print(f"Confidence: {result.confidence:.2%}")
print(f"Reasoning: {result.reasoning[:200]}...")
print()

if "pattern matching" in result.reasoning.lower():
    print("STATUS: Pattern matching WORKED!")
else:
    print("STATUS: Pattern matching FAILED - Used ML classification")

print()
print("Expected: other (driver license)")
print(f"Actual: {result.document_type}")
print(f"Match: {result.document_type == 'other'}")
