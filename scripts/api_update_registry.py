#!/usr/bin/env python3
"""
Update API Registry from Contract Specifications
Phase 1 - GovernanceBuilder: API Registry generation script
Compliance: HIPAA 45 CFR 164.312(b), SOC 2 CC6.6
"""

import csv
import json
import sys
from pathlib import Path
from typing import List, Dict, Any
import yaml
from datetime import datetime

PROJECT_ROOT = Path(__file__).parent.parent
CONTRACTS_DIR = PROJECT_ROOT / "contracts"
GOVERNANCE_DIR = PROJECT_ROOT / "GOVERNANCE"
OUTPUT_FILE = GOVERNANCE_DIR / "API_REGISTRY.csv"

# Ensure governance directory exists
GOVERNANCE_DIR.mkdir(exist_ok=True)


def extract_endpoints_from_contract(file_path: Path) -> List[Dict[str, Any]]:
    """Extract endpoint definitions from a contract YAML file."""
    endpoints = []

    with open(file_path, 'r') as f:
        contract = yaml.safe_load(f)

    service_name = contract.get("info", {}).get("title", "Unknown")
    service_owner = contract.get("x-owner", "unknown")
    version = contract.get("info", {}).get("version", "unknown")
    compliance_tags = contract.get("x-compliance", [])

    paths = contract.get("paths", {})
    for path, path_item in paths.items():
        for method, operation in path_item.items():
            if method not in ["get", "post", "put", "patch", "delete"]:
                continue

            endpoint_def = {
                "service": service_name,
                "owner": service_owner,
                "path": path,
                "method": method.upper(),
                "operation_id": operation.get("operationId", ""),
                "summary": operation.get("summary", ""),
                "description": operation.get("description", ""),
                "version": version,
                "auth_required": operation.get("x-auth-required", False),
                "rate_limit": operation.get("x-rate-limit", "unlimited"),
                "tags": ",".join(operation.get("tags", [])),
                "compliance_level": "HIPAA" if "HIPAA" in str(compliance_tags) else "SOC2",
                "status": "ACTIVE",
                "last_updated": datetime.now().isoformat(),
                "contract_file": str(file_path.relative_to(PROJECT_ROOT)),
            }
            endpoints.append(endpoint_def)

    return endpoints


def generate_api_registry() -> int:
    """Generate API registry CSV from all contracts."""
    print(f"\nGenerating API Registry from contracts...\n")

    # Find all contract files
    contract_files = list(CONTRACTS_DIR.rglob("*.yaml"))
    contract_files += list(CONTRACTS_DIR.rglob("*.yml"))

    if not contract_files:
        print("No contract files found")
        return 1

    print(f"Found {len(contract_files)} contract file(s)")

    # Extract all endpoints
    all_endpoints = []
    for contract_file in contract_files:
        print(f"  Processing: {contract_file.relative_to(PROJECT_ROOT)}")
        endpoints = extract_endpoints_from_contract(contract_file)
        all_endpoints.extend(endpoints)
        print(f"    Extracted {len(endpoints)} endpoint(s)")

    print(f"\nTotal endpoints extracted: {len(all_endpoints)}\n")

    # Write to CSV
    if not all_endpoints:
        print("No endpoints found in contracts")
        return 1

    try:
        fieldnames = list(all_endpoints[0].keys())

        with open(OUTPUT_FILE, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(all_endpoints)

        print(f"API Registry written to: {OUTPUT_FILE}")
        print(f"Total endpoints registered: {len(all_endpoints)}")

        # Generate summary statistics
        print("\nRegistry Summary:")
        print("-" * 50)

        services = set(e["service"] for e in all_endpoints)
        print(f"  Services: {len(services)}")
        for service in sorted(services):
            count = len([e for e in all_endpoints if e["service"] == service])
            print(f"    - {service}: {count} endpoint(s)")

        methods = {}
        for endpoint in all_endpoints:
            method = endpoint["method"]
            methods[method] = methods.get(method, 0) + 1

        print(f"\n  Methods:")
        for method, count in sorted(methods.items()):
            print(f"    - {method}: {count}")

        auth_required = len([e for e in all_endpoints if e["auth_required"]])
        print(f"\n  Auth Required: {auth_required}/{len(all_endpoints)}")

        # Write JSON mirror
        json_output = PROJECT_ROOT / "observability" / "api_census.json"
        json_output.parent.mkdir(exist_ok=True)

        with open(json_output, 'w') as f:
            json.dump({
                "generated_at": datetime.now().isoformat(),
                "total_endpoints": len(all_endpoints),
                "services": list(services),
                "endpoints": all_endpoints
            }, f, indent=2)

        print(f"\nJSON mirror written to: {json_output}")
        return 0

    except Exception as e:
        print(f"Error writing registry: {str(e)}")
        return 1


if __name__ == "__main__":
    sys.exit(generate_api_registry())
