#!/usr/bin/env python3
"""
Phase 1: Contract Normalizer
Converts OpenAPI format contracts to standardized governance format
"""

import yaml
import csv
from pathlib import Path
from datetime import datetime

CONTRACTS_DIR = Path("c:/credentialmate/contracts")
GOVERNANCE_DIR = Path("c:/credentialmate/governance")


def get_endpoint_info_from_path(contract_path):
    """Extract endpoint information from file structure"""
    # contracts/{service}/{endpoint}.yaml
    service = contract_path.parent.name
    endpoint_name = contract_path.stem

    # Infer endpoint path and method from OpenAPI structure
    try:
        with open(contract_path, 'r') as f:
            openapi = yaml.safe_load(f)

        # Extract first path from OpenAPI paths
        if 'paths' in openapi:
            for path, methods in openapi['paths'].items():
                for method in ['get', 'post', 'put', 'delete', 'patch']:
                    if method in methods:
                        return {
                            'path': path,
                            'method': method.upper(),
                            'service': service,
                            'endpoint_name': endpoint_name,
                            'openapi': openapi
                        }
    except Exception as e:
        print(f"Error parsing {contract_path}: {e}")

    return None


def normalize_contract(openapi_data, service, method, path):
    """Convert OpenAPI contract to normalized governance format"""

    # Extract description from OpenAPI
    description = openapi_data.get('info', {}).get('description', '')
    version = openapi_data.get('info', {}).get('version', '1.0.0')

    # Determine if authentication required
    auth_required = False
    auth_dependency = None

    # Check security schemes
    if 'paths' in openapi_data:
        for p, methods in openapi_data['paths'].items():
            if p == path:
                op = methods.get(method.lower(), {})
                if 'security' in op:
                    auth_required = True
                    # Extract auth type from first security requirement
                    if op['security']:
                        auth_type = list(op['security'][0].keys())[0]
                        auth_dependency = auth_type

    # Extract request/response schemas
    request_schema = None
    response_schema = None

    if 'paths' in openapi_data and path in openapi_data['paths']:
        op = openapi_data['paths'][path].get(method.lower(), {})

        if 'requestBody' in op:
            request_schema = "application/json"

        if '200' in op.get('responses', {}):
            response_schema = "application/json"
        elif '201' in op.get('responses', {}):
            response_schema = "application/json"
        else:
            response_schema = "application/json"

    # Normalize path to ensure it starts with /api
    if path and not path.startswith('/api'):
        path = f"/api{path}"

    # Create normalized contract
    contract = {
        'endpoint': service,
        'method': method,
        'path': path,
        'description': description or f"{method} {path}",
        'auth_required': auth_required,
        'auth_dependency': auth_dependency or 'None',
        'request_schema': request_schema or 'None',
        'response_schema': response_schema or 'None',
        'owner': service.replace('_', ' ').title(),
        'version': version,
        'last_updated': datetime.now().isoformat(),
        'security': 'JWT' if auth_required else 'None',
        'status': 'Documented',
        'compliance_tags': ['HIPAA', 'SOC2']
    }

    return contract


def normalize_all_contracts():
    """Normalize all contracts to governance format"""

    normalized = []

    # Find all contract files
    contract_files = list(CONTRACTS_DIR.rglob("*.yaml")) + list(CONTRACTS_DIR.rglob("*.yml"))

    print(f"Found {len(contract_files)} contract files")

    for contract_file in contract_files:
        print(f"Processing: {contract_file}")

        info = get_endpoint_info_from_path(contract_file)
        if info:
            normalized_contract = normalize_contract(
                info['openapi'],
                info['service'],
                info['method'],
                info['path']
            )
            normalized.append(normalized_contract)
            print(f"  -> {info['method']} {info['path']}")

    print(f"\nNormalized {len(normalized)} contracts")
    return normalized


def save_normalized_contracts(contracts):
    """Save normalized contracts back to YAML files"""

    # Create normalized directory structure
    normalized_dir = CONTRACTS_DIR / "governance"
    normalized_dir.mkdir(exist_ok=True)

    for contract in contracts:
        endpoint = contract['endpoint']
        service_dir = normalized_dir / endpoint
        service_dir.mkdir(exist_ok=True)

        # Extract method and path for filename
        method = contract['method'].lower()
        path_clean = contract['path'].replace('/', '_').strip('_')
        filename = f"{method}_{path_clean}.yaml"

        filepath = service_dir / filename

        with open(filepath, 'w') as f:
            yaml.dump(contract, f, default_flow_style=False, sort_keys=False)

        print(f"Saved: {filepath}")


def generate_api_registry(contracts):
    """Generate API_REGISTRY.csv from normalized contracts"""

    csv_path = GOVERNANCE_DIR / "API_REGISTRY.csv"

    fieldnames = [
        'endpoint',
        'method',
        'path',
        'description',
        'owner',
        'version',
        'auth_required',
        'status',
        'compliance_tags',
        'last_updated'
    ]

    with open(csv_path, 'w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for contract in contracts:
            row = {k: contract.get(k, '') for k in fieldnames}
            writer.writerow(row)

    print(f"\nGenerated API_REGISTRY.csv with {len(contracts)} entries")
    return csv_path


if __name__ == "__main__":
    print("Phase 1: Contract Normalizer\n")
    print("=" * 60)

    # Step 1: Normalize all contracts
    normalized_contracts = normalize_all_contracts()

    # Step 2: Save normalized contracts
    if normalized_contracts:
        save_normalized_contracts(normalized_contracts)

    # Step 3: Generate registry
    if normalized_contracts:
        registry_path = generate_api_registry(normalized_contracts)
        print(f"\nAPI Registry: {registry_path}")

    print("\n" + "=" * 60)
    print("Contract normalization complete")
