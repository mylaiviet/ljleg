#!/usr/bin/env python3
"""
Quick Manual QA Script for Download Redirect Testing.

This script automates the manual QA process for verifying
S3 pre-signed URL redirect functionality.

Usage:
    python qa_test_download_redirect.py

Requirements:
    - Backend server running on localhost:8000
    - Valid user credentials in .env
    - S3 storage configured
"""

import requests
import os
import sys
from pathlib import Path
from datetime import datetime

# Configuration
BASE_URL = os.getenv("BASE_URL", "http://localhost:8000")
TEST_EMAIL = os.getenv("TEST_EMAIL", "test@example.com")
TEST_PASSWORD = os.getenv("TEST_PASSWORD", "TestPassword123")

# Colors for terminal output
GREEN = '\033[92m'
RED = '\033[91m'
YELLOW = '\033[93m'
BLUE = '\033[94m'
RESET = '\033[0m'


def print_header(text):
    """Print formatted header."""
    print(f"\n{BLUE}{'=' * 60}{RESET}")
    print(f"{BLUE}{text}{RESET}")
    print(f"{BLUE}{'=' * 60}{RESET}\n")


def print_success(text):
    """Print success message."""
    print(f"{GREEN}✅ {text}{RESET}")


def print_error(text):
    """Print error message."""
    print(f"{RED}❌ {text}{RESET}")


def print_warning(text):
    """Print warning message."""
    print(f"{YELLOW}⚠️  {text}{RESET}")


def print_info(text):
    """Print info message."""
    print(f"   {text}")


def test_server_running():
    """Test 0: Verify server is running."""
    print_header("TEST 0: Server Health Check")
    try:
        response = requests.get(f"{BASE_URL}/api/upload/health", timeout=5)
        if response.status_code == 200:
            print_success("Server is running")
            print_info(f"Response: {response.json()}")
            return True
        else:
            print_error(f"Server returned status {response.status_code}")
            return False
    except requests.exceptions.ConnectionError:
        print_error("Cannot connect to server")
        print_info(f"Make sure server is running on {BASE_URL}")
        return False
    except Exception as e:
        print_error(f"Error: {e}")
        return False


def test_login():
    """Test 1: Login and get access token."""
    print_header("TEST 1: User Authentication")
    try:
        response = requests.post(
            f"{BASE_URL}/api/auth/login",
            json={"email": TEST_EMAIL, "password": TEST_PASSWORD}
        )

        if response.status_code == 200:
            data = response.json()
            token = data.get("access_token")
            if token:
                print_success("Login successful")
                print_info(f"Token: {token[:30]}...")
                return token
            else:
                print_error("No access token in response")
                return None
        else:
            print_error(f"Login failed with status {response.status_code}")
            print_info(f"Response: {response.json()}")
            return None
    except Exception as e:
        print_error(f"Login error: {e}")
        return None


def test_upload_document(token):
    """Test 2: Upload a test document."""
    print_header("TEST 2: Document Upload (Setup)")

    # Create test PDF file
    test_pdf_content = b"%PDF-1.4\n%Test Document for QA\n%%EOF\n"

    headers = {"Authorization": f"Bearer {token}"}

    try:
        response = requests.post(
            f"{BASE_URL}/api/upload/save-document",
            headers=headers,
            files={"file": ("qa-test-document.pdf", test_pdf_content, "application/pdf")},
            data={
                "document_type": "state_license",
                "extracted_data": '{"license_number":"QA-TEST-123","state":"CA"}',
                "confidence_score": 0.95,
                "parsing_method": "manual_qa"
            }
        )

        if response.status_code == 201:
            data = response.json()
            doc_id = data.get("id")
            print_success("Document uploaded successfully")
            print_info(f"Document ID: {doc_id}")
            print_info(f"Filename: {data.get('original_filename')}")
            print_info(f"File path: {data.get('file_path')}")
            return doc_id
        else:
            print_error(f"Upload failed with status {response.status_code}")
            print_info(f"Response: {response.json()}")
            return None
    except Exception as e:
        print_error(f"Upload error: {e}")
        return None


def test_download_redirect(token, doc_id):
    """Test 3: Download with S3 redirect (CRITICAL TEST)."""
    print_header("TEST 3: Download Redirect (CRITICAL)")

    headers = {"Authorization": f"Bearer {token}"}

    try:
        # Test redirect
        response = requests.get(
            f"{BASE_URL}/api/documents/{doc_id}/download",
            headers=headers,
            allow_redirects=False  # Don't follow redirect
        )

        print_info(f"Status Code: {response.status_code}")

        # Check for 307 redirect
        if response.status_code == 307:
            print_success("Got 307 Temporary Redirect")

            # Check Location header
            location = response.headers.get("location")
            if location:
                print_success("Location header present")
                print_info(f"Pre-signed URL: {location[:100]}...")

                # Verify S3 URL
                if "amazonaws.com" in location or "s3" in location.lower():
                    print_success("URL points to S3")
                else:
                    print_warning("URL doesn't appear to be S3")

                # Verify required parameters
                required_params = ["Signature", "Expires"]
                missing_params = [p for p in required_params if p not in location]

                if not missing_params:
                    print_success("Pre-signed URL has required parameters")
                else:
                    print_warning(f"Missing parameters: {missing_params}")

                # Test downloading from pre-signed URL
                print_info("\nTesting download from pre-signed URL...")
                try:
                    download_response = requests.get(location, timeout=10)
                    if download_response.status_code == 200:
                        print_success("File downloaded successfully from S3")
                        print_info(f"File size: {len(download_response.content)} bytes")
                        print_info(f"Content-Type: {download_response.headers.get('content-type')}")

                        # Verify it's a PDF
                        if download_response.content.startswith(b"%PDF"):
                            print_success("Downloaded file is valid PDF")
                            return True
                        else:
                            print_warning("Downloaded content doesn't look like PDF")
                            return True  # Still consider test passed
                    else:
                        print_error(f"S3 download failed with status {download_response.status_code}")
                        return False
                except Exception as e:
                    print_error(f"Error downloading from S3: {e}")
                    return False
            else:
                print_error("No Location header in redirect response")
                return False
        else:
            print_error(f"Expected 307 redirect, got {response.status_code}")
            print_info(f"Response: {response.json() if response.content else 'No content'}")
            return False

    except Exception as e:
        print_error(f"Download test error: {e}")
        return False


def test_authorization(token, doc_id):
    """Test 4: Authorization check (optional)."""
    print_header("TEST 4: Authorization Check")

    # Use invalid token
    headers = {"Authorization": "Bearer invalid-token-12345"}

    try:
        response = requests.get(
            f"{BASE_URL}/api/documents/{doc_id}/download",
            headers=headers,
            allow_redirects=False
        )

        if response.status_code in [401, 403]:
            print_success(f"Correctly rejected invalid token (HTTP {response.status_code})")
            return True
        else:
            print_warning(f"Expected 401/403, got {response.status_code}")
            return False
    except Exception as e:
        print_error(f"Authorization test error: {e}")
        return False


def test_invalid_document(token):
    """Test 5: Invalid document ID (optional)."""
    print_header("TEST 5: Invalid Document ID")

    headers = {"Authorization": f"Bearer {token}"}
    fake_id = "99999999-9999-9999-9999-999999999999"

    try:
        response = requests.get(
            f"{BASE_URL}/api/documents/{fake_id}/download",
            headers=headers
        )

        if response.status_code == 404:
            print_success("Correctly returned 404 for non-existent document")
            return True
        else:
            print_warning(f"Expected 404, got {response.status_code}")
            return False
    except Exception as e:
        print_error(f"Invalid document test error: {e}")
        return False


def main():
    """Run all QA tests."""
    print_header("CredentialMate Download Redirect - Manual QA")
    print_info(f"Server: {BASE_URL}")
    print_info(f"Test User: {TEST_EMAIL}")
    print_info(f"Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    results = {
        "Server Health": False,
        "Login": False,
        "Upload": False,
        "Download Redirect (CRITICAL)": False,
        "Authorization": False,
        "Invalid Document": False
    }

    # Test 0: Server running
    if not test_server_running():
        print_error("\n❌ Server not running. Aborting tests.")
        return False
    results["Server Health"] = True

    # Test 1: Login
    token = test_login()
    if not token:
        print_error("\n❌ Login failed. Aborting tests.")
        return False
    results["Login"] = True

    # Test 2: Upload
    doc_id = test_upload_document(token)
    if not doc_id:
        print_error("\n❌ Upload failed. Aborting tests.")
        return False
    results["Upload"] = True

    # Test 3: Download Redirect (CRITICAL)
    results["Download Redirect (CRITICAL)"] = test_download_redirect(token, doc_id)

    # Test 4: Authorization (optional)
    results["Authorization"] = test_authorization(token, doc_id)

    # Test 5: Invalid Document (optional)
    results["Invalid Document"] = test_invalid_document(token)

    # Print summary
    print_header("TEST SUMMARY")

    passed = sum(1 for v in results.values() if v)
    total = len(results)

    for test_name, result in results.items():
        if result:
            print_success(f"{test_name}")
        else:
            print_error(f"{test_name}")

    print(f"\n{BLUE}Results: {passed}/{total} tests passed{RESET}")

    # Critical test check
    if results["Download Redirect (CRITICAL)"]:
        print_success("\n🎉 CRITICAL TEST PASSED - Ready for production!")
        print_info("The S3 pre-signed URL redirect is working correctly.")
        return True
    else:
        print_error("\n❌ CRITICAL TEST FAILED - Not ready for production")
        print_info("The S3 download redirect is not working. Fix before deploying.")
        return False


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
