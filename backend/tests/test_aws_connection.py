"""
Simple AWS Bedrock connection test (no emojis for Windows compatibility).
"""

import sys
import os
from pathlib import Path

# Add backend directory to path
backend_dir = Path(__file__).parent
sys.path.insert(0, str(backend_dir))

# Load environment variables
from dotenv import load_dotenv
load_dotenv(backend_dir / ".env")

print("=" * 80)
print("AWS BEDROCK CONNECTION TEST")
print("=" * 80)

# Test 1: Check environment variables
print("\n1. Environment Variables:")
print(f"   AWS_REGION: {os.getenv('AWS_REGION', 'NOT SET')}")
print(f"   AWS_ACCESS_KEY_ID: {'SET' if os.getenv('AWS_ACCESS_KEY_ID') else 'NOT SET'}")
print(f"   AWS_SECRET_ACCESS_KEY: {'SET' if os.getenv('AWS_SECRET_ACCESS_KEY') else 'NOT SET'}")
print(f"   USE_MOCK: {os.getenv('USE_MOCK_DOCUMENT_PARSER', 'false')}")

# Test 2: Test boto3 and AWS connection
print("\n2. AWS Connection Test:")
try:
    import boto3
    print("   [OK] boto3 is installed")

    # Create Bedrock client
    try:
        bedrock_runtime = boto3.client(
            service_name='bedrock-runtime',
            region_name=os.getenv('AWS_REGION', 'us-east-1')
        )
        print("   [OK] Bedrock runtime client created")

        # Try to invoke a model (this tests credentials and model access)
        try:
            response = bedrock_runtime.invoke_model(
                modelId='anthropic.claude-3-sonnet-20240229-v1:0',
                body='{"anthropic_version": "bedrock-2023-05-31", "max_tokens": 10, "messages": [{"role": "user", "content": "Hello"}]}'
            )
            print("   [OK] Successfully invoked Claude 3 Sonnet model!")
            print("   [OK] AWS credentials are valid")
            print("   [OK] Bedrock model access is enabled")

        except Exception as e:
            error_msg = str(e)
            if 'AccessDeniedException' in error_msg:
                print("   [ERROR] Access denied - Model access not enabled")
                print("   ACTION: Go to AWS Console > Bedrock > Model Access")
                print("   ACTION: Enable 'Anthropic Claude 3 Sonnet' model")
            elif 'UnrecognizedClientException' in error_msg or 'InvalidSignature' in error_msg:
                print("   [ERROR] Invalid AWS credentials")
                print("   ACTION: Verify AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY")
            else:
                print(f"   [ERROR] {error_msg}")

    except Exception as e:
        print(f"   [ERROR] Failed to create Bedrock client: {e}")

except ImportError:
    print("   [ERROR] boto3 is NOT installed")
    print("   ACTION: pip install boto3")

# Test 3: Test DocumentParserService
print("\n3. DocumentParserService Test:")
try:
    from app.services.document_parser import DocumentParserService

    # Test with real AWS
    parser = DocumentParserService(use_mock=False)

    if parser.bedrock_runtime:
        print("   [OK] DocumentParserService initialized with AWS Bedrock")
        print(f"   [OK] Using model: {parser.model_id}")
    else:
        print("   [WARN] DocumentParserService fell back to mock mode")

    # Test mock mode
    print("\n4. Mock Mode Test:")
    parser_mock = DocumentParserService(use_mock=True)
    fake_file = b"fake image content for testing"
    fake_filename = "test_license.jpg"

    result = parser_mock.parse_license_document(fake_file, fake_filename)

    if result.success:
        print("   [OK] Mock parsing works!")
        print(f"   [OK] Returned license: {result.license_data.license_number}")
        print(f"   [OK] Processing time: {result.processing_time_seconds:.3f}s")
    else:
        print(f"   [ERROR] Mock parsing failed: {result.error}")

except Exception as e:
    print(f"   [ERROR] {e}")
    import traceback
    traceback.print_exc()

print("\n" + "=" * 80)
print("TEST COMPLETE")
print("=" * 80)
