"""
Test CME transcript parsing with AWS Bedrock.

This script tests the actual AWS Bedrock integration for parsing CME transcripts.
"""

import os
import sys
from pathlib import Path

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent))

# Load environment
from dotenv import load_dotenv
load_dotenv()

print("=" * 80)
print("CME TRANSCRIPT PARSING TEST")
print("=" * 80)

# Import parser
from app.services.document_parser import DocumentParserService

print("\n1. Configuration:")
print(f"   AWS_REGION: {os.getenv('AWS_REGION', 'NOT SET')}")
print(f"   AWS credentials: {'SET' if os.getenv('AWS_ACCESS_KEY_ID') and os.getenv('AWS_SECRET_ACCESS_KEY') else 'NOT SET'}")
print(f"   USE_MOCK: {os.getenv('USE_MOCK_DOCUMENT_PARSER', 'false')}")
print(f"   MODEL: {os.getenv('AWS_BEDROCK_MODEL', 'anthropic.claude-3-sonnet-20240229-v1:0')}")

# Create parser with real AWS
print("\n2. Creating parser with REAL AWS...")
parser = DocumentParserService(
    use_mock=False,
    model_id=os.getenv('AWS_BEDROCK_MODEL', 'anthropic.claude-3-haiku-20240307-v1:0')
)

print(f"   Parser created: use_mock={parser.use_mock}")
print(f"   Bedrock client: {'AVAILABLE' if parser.bedrock_runtime else 'NOT AVAILABLE'}")

if not parser.bedrock_runtime:
    print("\n   ERROR: Bedrock client not available. Exiting.")
    sys.exit(1)

# Create a simple test image (1x1 white pixel PNG)
print("\n3. Creating test image (1x1 white pixel)...")
import base64
# This is a 1x1 white PNG image
test_png_base64 = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8/5+hHgAHggJ/PchI7wAAAABJRU5ErkJggg=="
test_image = base64.b64decode(test_png_base64)
print(f"   Test image size: {len(test_image)} bytes")

# Test CME parsing with mock first
print("\n4. Testing MOCK mode CME parsing...")
parser_mock = DocumentParserService(use_mock=True)
result_mock = parser_mock.parse_cme_certificate(test_image, "test_cme.png")
print(f"   Success: {result_mock.success}")
if result_mock.cme_data:
    print(f"   Title: {result_mock.cme_data.title}")
    print(f"   Credits: {result_mock.cme_data.credits}")
    print(f"   Confidence: {result_mock.cme_data.confidence_score}")

# Test CME parsing with REAL AWS
print("\n5. Testing REAL AWS CME parsing...")
print("   WARNING: This will make an actual API call to AWS Bedrock (costs ~$0.001)")
print("   Calling AWS Bedrock with test image...")

try:
    result = parser.parse_cme_certificate(test_image, "test_cme.png")

    print(f"\n   SUCCESS: {result.success}")
    print(f"   Processing time: {result.processing_time_seconds:.2f}s")
    print(f"   AI model used: {result.ai_model_used}")

    if result.success and result.cme_data:
        print(f"\n   Extracted CME Data:")
        print(f"   - Title: {result.cme_data.title}")
        print(f"   - Credits: {result.cme_data.credits}")
        print(f"   - Completion date: {result.cme_data.completion_date}")
        print(f"   - Activity type: {result.cme_data.activity_type}")
        print(f"   - Category: {result.cme_data.category}")
        print(f"   - Provider: {result.cme_data.provider}")
        print(f"   - Confidence: {result.cme_data.confidence_score}")

        print(f"\n   Field Confidence Scores:")
        for field, conf in result.cme_data.field_confidence.items():
            print(f"   - {field}: {conf:.2f}")

        if result.warnings:
            print(f"\n   Warnings:")
            for warning in result.warnings:
                print(f"   - {warning}")

    elif not result.success:
        print(f"\n   FAILED: {result.error}")

except Exception as e:
    print(f"\n   ERROR: {type(e).__name__}: {str(e)}")
    import traceback
    traceback.print_exc()

print("\n" + "=" * 80)
print("TEST COMPLETE")
print("=" * 80)
