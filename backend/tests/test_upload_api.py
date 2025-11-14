"""
Test upload API endpoint directly to verify hybrid parser integration.

This tests the actual HTTP endpoint to see what's being returned to the frontend.

Usage:
    python test_upload_api.py <document_path> <auth_token>

Example:
    python test_upload_api.py "../.test_files/Fellowship Cert.png" "your-jwt-token"

Author: Claude Code
Created: 2025-11-06
"""

import sys
import json
import requests
from pathlib import Path


def test_upload_api(document_path: str, auth_token: str = None):
    """Test the upload API endpoint."""
    print("=" * 80)
    print("TESTING UPLOAD API ENDPOINT (HTTP)")
    print("=" * 80)
    print(f"Document: {document_path}")
    print(f"Auth token: {'Provided' if auth_token else 'None (will fail)'}")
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

    # Make API request
    url = "http://localhost:8000/api/upload/parse-document-auto"

    headers = {}
    if auth_token:
        headers["Authorization"] = f"Bearer {auth_token}"

    files = {
        'file': (filename, file_content)
    }

    print(f"\nSending request to: {url}")
    print(f"Headers: {headers}")
    print()

    try:
        response = requests.post(url, files=files, headers=headers)

        print(f"Status Code: {response.status_code}")
        print()

        if response.status_code == 200:
            result = response.json()

            print("=" * 80)
            print("API RESPONSE (SUCCESS)")
            print("=" * 80)

            print(f"\nDocument Type: {result.get('document_type')}")
            print(f"Parsing Method: {result.get('parsing_method')} ⭐")
            print(f"Overall Confidence: {result.get('confidence_score', 0):.2%}")

            # Parsing metadata
            metadata = result.get('parsing_metadata', {})
            if metadata:
                print(f"\nRouting Decision:")
                print(f"  Reason: {metadata.get('routing_reason')}")
                print(f"  Classification confidence: {metadata.get('classification_confidence', 0):.2%}")
                print(f"  Classification type: {metadata.get('classification_type')}")

            # Extracted data
            extracted = result.get('extracted_data', {})
            print(f"\nExtracted Data ({len(extracted)} fields):")
            for k, v in extracted.items():
                if k not in ['metadata', 'field_confidence']:
                    print(f"  {k}: {v}")

            # Field confidence
            field_confidence = result.get('field_confidence', {})
            if field_confidence:
                print(f"\nField Confidence:")
                for field, confidence in field_confidence.items():
                    if isinstance(confidence, (int, float)):
                        bar_length = int(confidence * 20)
                        bar = "#" * bar_length + "-" * (20 - bar_length)
                        print(f"  {field:25} {bar} {confidence:.2%}")

            # Warnings
            warnings = result.get('warnings', [])
            if warnings:
                print(f"\nWarnings:")
                for w in warnings:
                    print(f"  - {w}")

            # Save result
            output = f"api_test_result_{Path(filename).stem}.json"
            with open(output, 'w') as f:
                json.dump(result, f, indent=2, default=str)
            print(f"\n[OK] Full response saved to: {output}")

            # Check for hybrid parser
            parsing_method = result.get('parsing_method')
            if parsing_method in ['conversational', 'conversational_fallback', 'rigid_schema']:
                print("\n✅ HYBRID PARSER IS WORKING! (parsing_method field present)")
            else:
                print("\n❌ HYBRID PARSER NOT WORKING (missing parsing_method field)")
                print(f"   Got: {parsing_method}")

        else:
            print("=" * 80)
            print("API RESPONSE (ERROR)")
            print("=" * 80)
            print(f"\nStatus: {response.status_code}")
            print(f"Response: {response.text}")

            try:
                error = response.json()
                print(f"\nError Details:")
                print(json.dumps(error, indent=2))
            except:
                pass

    except requests.exceptions.ConnectionError:
        print("[ERROR] Could not connect to backend server")
        print("       Is the server running? (uvicorn app.main:app --reload)")
    except Exception as e:
        print(f"[ERROR] Request failed: {e}")
        import traceback
        traceback.print_exc()


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("Usage: python test_upload_api.py <document_path> [auth_token]")
        print("\nExample:")
        print("  python test_upload_api.py '../.test_files/Fellowship Cert.png'")
        print("\nNote: You may need a valid JWT token if authentication is required.")
        sys.exit(1)

    document_path = sys.argv[1]
    auth_token = sys.argv[2] if len(sys.argv) > 2 else None

    test_upload_api(document_path, auth_token)
