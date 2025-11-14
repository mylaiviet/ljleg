"""
Test Script for CME Requirements API

This script demonstrates how to test the CME Requirements endpoints.

Usage:
    python test_cme_api.py

Requirements:
    pip install requests
"""

import requests
import json
from datetime import datetime

BASE_URL = "http://localhost:8000"

def print_section(title):
    """Print a formatted section header"""
    print(f"\n{'='*70}")
    print(f"  {title}")
    print(f"{'='*70}\n")

def print_response(response, limit_output=True):
    """Print formatted API response"""
    print(f"Status Code: {response.status_code}")
    try:
        data = response.json()
        if limit_output and isinstance(data, list) and len(data) > 3:
            print(f"Response (showing first 3 of {len(data)} items):")
            print(json.dumps(data[:3], indent=2))
            print(f"... and {len(data) - 3} more items")
        else:
            print("Response:")
            print(json.dumps(data, indent=2, default=str))
    except:
        print("Response:", response.text)
    print()

def register_user():
    """Register a new test user"""
    print_section("1. REGISTERING TEST USER")

    user_data = {
        "email": f"cme_test_{datetime.now().strftime('%Y%m%d%H%M%S')}@example.com",
        "password": "TestPassword123!",
        "first_name": "CME",
        "last_name": "Tester",
        "npi": "9999999999"
    }

    response = requests.post(f"{BASE_URL}/api/auth/register", json=user_data)
    print_response(response, limit_output=False)

    if response.status_code in [200, 201]:
        return user_data["email"], user_data["password"]
    return None, None

def login_user(email, password):
    """Login and get access token"""
    print_section("2. LOGGING IN")

    login_data = {
        "username": email,
        "password": password
    }

    response = requests.post(
        f"{BASE_URL}/api/auth/login",
        data=login_data,  # form data, not JSON
        headers={"Content-Type": "application/x-www-form-urlencoded"}
    )
    print_response(response, limit_output=False)

    if response.status_code == 200:
        data = response.json()
        return data.get("access_token")
    return None

def test_health():
    """Test health endpoint (no auth required)"""
    print_section("0. HEALTH CHECK (No Auth Required)")

    response = requests.get(f"{BASE_URL}/health")
    print_response(response, limit_output=False)

def test_list_states(token):
    """Test listing all states"""
    print_section("3. LIST ALL STATES")

    headers = {"Authorization": f"Bearer {token}"}
    response = requests.get(f"{BASE_URL}/api/cme-requirements/states", headers=headers)
    print_response(response)

def test_get_state_details(token, state_code="CA-M"):
    """Test getting details for a specific state"""
    print_section(f"4. GET STATE DETAILS: {state_code}")

    headers = {"Authorization": f"Bearer {token}"}
    response = requests.get(
        f"{BASE_URL}/api/cme-requirements/states/{state_code}",
        headers=headers,
        params={
            "include_content": True,
            "include_exemptions": True,
            "include_special": True
        }
    )
    print_response(response, limit_output=False)

def test_filter_states(token):
    """Test filtering states by criteria"""
    print_section("5. FILTER STATES (MD providers only)")

    headers = {"Authorization": f"Bearer {token}"}
    response = requests.get(
        f"{BASE_URL}/api/cme-requirements/states",
        headers=headers,
        params={"provider_type": "MD"}
    )
    print_response(response)

def test_content_requirements(token):
    """Test content-specific requirements endpoint"""
    print_section("6. GET CONTENT-SPECIFIC REQUIREMENTS")

    headers = {"Authorization": f"Bearer {token}"}
    response = requests.get(
        f"{BASE_URL}/api/cme-requirements/content",
        headers=headers
    )
    print_response(response)

def test_statistics(token):
    """Test statistics endpoint"""
    print_section("7. GET STATISTICS")

    headers = {"Authorization": f"Bearer {token}"}
    response = requests.get(
        f"{BASE_URL}/api/cme-requirements/statistics",
        headers=headers
    )
    print_response(response, limit_output=False)

def test_board_contacts(token):
    """Test board contacts endpoint"""
    print_section("8. GET BOARD CONTACTS")

    headers = {"Authorization": f"Bearer {token}"}
    response = requests.get(
        f"{BASE_URL}/api/cme-requirements/boards",
        headers=headers
    )
    print_response(response)

def main():
    """Run all tests"""
    print("\n" + "="*70)
    print("  CME REQUIREMENTS API TEST SUITE")
    print("="*70)
    print("\nAPI Base URL:", BASE_URL)
    print("Time:", datetime.now().strftime("%Y-%m-%d %H:%M:%S"))

    # Test health endpoint (no auth)
    test_health()

    # Register and login
    email, password = register_user()
    if not email:
        print("\n[ERROR] Registration failed. Cannot proceed with tests.")
        print("\nAlternative: Use the Swagger UI at http://localhost:8000/api/docs")
        return

    token = login_user(email, password)
    if not token:
        print("\n[ERROR] Login failed. Cannot proceed with tests.")
        return

    print(f"\n[SUCCESS] Authentication successful! Token: {token[:20]}...")

    # Run authenticated tests
    test_list_states(token)
    test_get_state_details(token, "CA-M")
    test_filter_states(token)
    test_content_requirements(token)
    test_statistics(token)
    test_board_contacts(token)

    print_section("TEST SUITE COMPLETE")
    print("[SUCCESS] All tests executed successfully!")
    print("\nTo explore more endpoints, visit: http://localhost:8000/api/docs")

if __name__ == "__main__":
    try:
        main()
    except requests.exceptions.ConnectionError:
        print("\n[ERROR] Cannot connect to API server")
        print("Make sure the server is running: cd backend && uvicorn app.main:app --reload")
    except Exception as e:
        print(f"\n[ERROR] {e}")
        import traceback
        traceback.print_exc()
