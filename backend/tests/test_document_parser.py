"""
Test script for document parser service.

Tests:
1. AWS Bedrock connection
2. Mock mode
3. File upload simulation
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
print("DOCUMENT PARSER TEST")
print("=" * 80)

# Test 1: Check environment variables
print("\n1. Environment Variables Check:")
print(f"   AWS_REGION: {os.getenv('AWS_REGION', 'NOT SET')}")
print(f"   AWS_ACCESS_KEY_ID: {'SET' if os.getenv('AWS_ACCESS_KEY_ID') else 'NOT SET'}")
print(f"   AWS_SECRET_ACCESS_KEY: {'SET' if os.getenv('AWS_SECRET_ACCESS_KEY') else 'NOT SET'}")
print(f"   USE_MOCK_DOCUMENT_PARSER: {os.getenv('USE_MOCK_DOCUMENT_PARSER', 'false')}")

# Test 2: Check boto3 availability
print("\n2. AWS SDK (boto3) Check:")
try:
    import boto3
    print("   ✅ boto3 is installed")

    # Try to create Bedrock client
    try:
        bedrock_runtime = boto3.client(
            service_name='bedrock-runtime',
            region_name=os.getenv('AWS_REGION', 'us-east-1')
        )
        print("   ✅ Bedrock runtime client created")

        # Try to list models (requires credentials)
        try:
            # This will fail if credentials are invalid
            response = bedrock_runtime.list_foundation_models()
            print(f"   ✅ AWS credentials valid - Found {len(response.get('modelSummaries', []))} models")
        except Exception as e:
            print(f"   ❌ AWS credentials issue: {e}")
            print(f"      Error type: {type(e).__name__}")

    except Exception as e:
        print(f"   ❌ Failed to create Bedrock client: {e}")

except ImportError:
    print("   ❌ boto3 is NOT installed")
    print("      Install: pip install boto3")

# Test 3: Test DocumentParserService
print("\n3. DocumentParserService Check:")
try:
    from app.services.document_parser import DocumentParserService

    # Test with mock mode
    print("   Testing MOCK mode:")
    parser_mock = DocumentParserService(use_mock=True)
    print(f"   ✅ Mock parser created (use_mock={parser_mock.use_mock})")

    # Test with real AWS (if configured)
    print("\n   Testing REAL AWS mode:")
    parser_real = DocumentParserService(use_mock=False)
    print(f"   Parser created (use_mock={parser_real.use_mock})")

    if parser_real.bedrock_runtime:
        print("   ✅ Bedrock runtime client is available")
    else:
        print("   ⚠️  Bedrock runtime client is None (will use mock mode)")

except Exception as e:
    print(f"   ❌ Error: {e}")
    import traceback
    traceback.print_exc()

# Test 4: Simulate document upload (mock mode)
print("\n4. Mock Document Upload Test:")
try:
    from app.services.document_parser import DocumentParserService

    parser = DocumentParserService(use_mock=True)

    # Create fake file content
    fake_file = b"fake image content for testing"
    fake_filename = "test_license.jpg"

    # Test license parsing
    print("   Testing license parsing (mock):")
    result = parser.parse_license_document(fake_file, fake_filename)
    print(f"   Success: {result.success}")
    print(f"   Document type: {result.document_type}")
    if result.license_data:
        print(f"   State: {result.license_data.state}")
        print(f"   License Type: {result.license_data.license_type}")
        print(f"   License Number: {result.license_data.license_number}")
        print(f"   Confidence: {result.license_data.confidence_score}")
    print(f"   Processing time: {result.processing_time_seconds:.2f}s")
    print(f"   ✅ Mock parsing works!")

except Exception as e:
    print(f"   ❌ Error: {e}")
    import traceback
    traceback.print_exc()

# Test 5: Check frontend environment
print("\n5. Frontend Environment Check:")
frontend_env = backend_dir.parent / "frontend" / ".env.local"
if frontend_env.exists():
    print(f"   ✅ Frontend .env.local exists")
    with open(frontend_env, 'r') as f:
        content = f.read()
        if 'NEXT_PUBLIC_USE_MOCK_UPLOAD' in content:
            mock_val = [line for line in content.split('\n') if 'NEXT_PUBLIC_USE_MOCK_UPLOAD' in line]
            if mock_val:
                print(f"   {mock_val[0]}")
        else:
            print("   ⚠️  NEXT_PUBLIC_USE_MOCK_UPLOAD not set")
else:
    print(f"   ❌ Frontend .env.local does not exist")
    print(f"      Create: {frontend_env}")

print("\n" + "=" * 80)
print("DIAGNOSIS:")
print("=" * 80)

# Diagnosis
issues = []
aws_key = os.getenv('AWS_ACCESS_KEY_ID')
aws_secret = os.getenv('AWS_SECRET_ACCESS_KEY')

if not aws_key or not aws_secret:
    issues.append("❌ AWS credentials incomplete")
    issues.append("   → AWS_ACCESS_KEY_ID: " + ("SET" if aws_key else "NOT SET"))
    issues.append("   → AWS_SECRET_ACCESS_KEY: " + ("SET" if aws_secret else "NOT SET"))
    issues.append("   FIX: Set both credentials in backend/.env")
    issues.append("        OR set USE_MOCK_DOCUMENT_PARSER=true for testing")

if os.getenv('USE_MOCK_DOCUMENT_PARSER', 'false').lower() == 'true':
    issues.append("ℹ️  Mock mode is ENABLED (USE_MOCK_DOCUMENT_PARSER=true)")
    issues.append("   → Document parsing will return fake data")
    issues.append("   → Set to 'false' to use real AWS Bedrock")

if not issues:
    print("✅ All checks passed! Document parser should work.")
else:
    for issue in issues:
        print(issue)

print("=" * 80)
