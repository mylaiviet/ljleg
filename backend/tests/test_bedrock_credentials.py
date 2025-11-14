"""
Test AWS Bedrock credentials with a different model to verify credentials work.
"""

import os
import sys
from pathlib import Path
from dotenv import load_dotenv

# Load environment
backend_dir = Path(__file__).parent
sys.path.insert(0, str(backend_dir))
load_dotenv(backend_dir / ".env")

print("=" * 80)
print("AWS BEDROCK CREDENTIALS VERIFICATION")
print("=" * 80)

try:
    import boto3
    from botocore.exceptions import ClientError

    print("\n1. Testing AWS Credentials with Bedrock...")
    print(f"   Region: {os.getenv('AWS_REGION', 'us-east-1')}")

    # Create Bedrock client
    bedrock = boto3.client(
        service_name='bedrock',
        region_name=os.getenv('AWS_REGION', 'us-east-1')
    )

    print("   [OK] Bedrock client created")

    # Try to list foundation models (this doesn't require model-specific access)
    print("\n2. Listing available foundation models...")
    try:
        response = bedrock.list_foundation_models()
        models = response.get('modelSummaries', [])

        print(f"   [OK] Successfully listed {len(models)} available models")
        print("   [OK] AWS credentials are VALID!")

        # Find Anthropic models
        anthropic_models = [m for m in models if 'anthropic' in m.get('modelId', '').lower()]

        if anthropic_models:
            print(f"\n3. Found {len(anthropic_models)} Anthropic models:")
            for model in anthropic_models:
                model_id = model.get('modelId', 'Unknown')
                model_name = model.get('modelName', 'Unknown')
                status = model.get('modelLifecycle', {}).get('status', 'Unknown')
                print(f"   - {model_name}")
                print(f"     ID: {model_id}")
                print(f"     Status: {status}")
        else:
            print("\n3. No Anthropic models found in this region")
            print("   Try a different region or check model availability")

        # Check if we can get model details
        print("\n4. Checking Claude 3 Haiku access...")
        try:
            model_details = bedrock.get_foundation_model(
                modelIdentifier='anthropic.claude-3-haiku-20240307-v1:0'
            )
            print("   [OK] Claude 3 Haiku model details retrieved")
            print(f"   Model Name: {model_details.get('modelDetails', {}).get('modelName', 'Unknown')}")
        except ClientError as e:
            error_code = e.response['Error']['Code']
            print(f"   [INFO] Cannot access model details: {error_code}")

        print("\n5. Checking Claude 3 Sonnet access...")
        try:
            model_details = bedrock.get_foundation_model(
                modelIdentifier='anthropic.claude-3-sonnet-20240229-v1:0'
            )
            print("   [OK] Claude 3 Sonnet model details retrieved")
            print(f"   Model Name: {model_details.get('modelDetails', {}).get('modelName', 'Unknown')}")
        except ClientError as e:
            error_code = e.response['Error']['Code']
            print(f"   [INFO] Cannot access model details: {error_code}")

    except ClientError as e:
        error_code = e.response['Error']['Code']
        error_msg = e.response['Error']['Message']

        if error_code == 'AccessDeniedException':
            print("   [ERROR] Access denied - Check IAM permissions")
            print("   Your IAM user needs 'AmazonBedrockFullAccess' policy")
        elif error_code == 'UnrecognizedClientException':
            print("   [ERROR] Invalid AWS credentials")
            print("   Check AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY")
        else:
            print(f"   [ERROR] {error_code}: {error_msg}")

except ImportError:
    print("   [ERROR] boto3 not installed")
    print("   Run: pip install boto3")

except Exception as e:
    print(f"   [ERROR] Unexpected error: {e}")
    import traceback
    traceback.print_exc()

print("\n" + "=" * 80)
print("CREDENTIAL CHECK COMPLETE")
print("=" * 80)
