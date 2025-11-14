#!/usr/bin/env python3
"""
Pre-commit hook: Detect drift between backend routes and OpenAPI contracts.

This hook validates that all backend API endpoints are properly documented
in OpenAPI contract files. It detects:
- Backend routes NOT in OpenAPI contracts (DRIFT - blocks commit)
- Contract routes NOT implemented in backend (WARNING - allows commit)

Usage: python scripts/check_contract_drift.py
Exit codes:
    0 - No drift detected or only warnings
    1 - Drift detected (fails pre-commit)

Compliance: HIPAA 45 CFR 164.312(b), SOC 2 CC6.6
"""

import sys
import yaml
import json
import os
from pathlib import Path
from typing import Set, Tuple, List, Dict

# Add backend to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))


def extract_backend_routes(backend_path: str = "backend/app") -> List[Dict]:
    """
    Extract all routes from backend application.

    Searches for FastAPI route definitions in all router files.
    Returns list of {path, method, name, file, line}
    """
    routes = []
    router_dir = Path(backend_path) / "routers"

    if not router_dir.exists():
        return routes

    for router_file in router_dir.glob("**/*.py"):
        try:
            with open(router_file) as f:
                content = f.read()

            # Extract routes using regex
            import re

            # First, extract router prefix: router = APIRouter(prefix="/api/something", ...)
            prefix_pattern = r'router\s*=\s*APIRouter\s*\([^)]*prefix\s*=\s*["\']([^"\']+)["\']'
            prefix_match = re.search(prefix_pattern, content)
            router_prefix = prefix_match.group(1) if prefix_match else ""

            # Match @router.get(), @router.post(), etc.
            route_pattern = r'@router\.(\w+)\(["\']([^"\']+)["\'][^)]*\)'

            for match in re.finditer(route_pattern, content):
                method = match.group(1).upper()
                route_path = match.group(2)

                if method in ['GET', 'POST', 'PUT', 'PATCH', 'DELETE', 'OPTIONS']:
                    # Combine router prefix with route path
                    full_path = router_prefix + route_path if route_path != "/" else router_prefix
                    # Normalize: if route is "/" and we have prefix, use just prefix
                    if route_path == "/":
                        full_path = router_prefix
                    else:
                        full_path = router_prefix + route_path

                    routes.append({
                        'path': full_path,
                        'method': method,
                        'file': str(router_file),
                        'pattern': f'@router.{match.group(1)}'
                    })
        except Exception as e:
            print(f"Warning: Failed to parse {router_file}: {e}", file=sys.stderr)

    return routes


def extract_contract_routes(contract_dir: str = "contracts") -> List[Dict]:
    """
    Extract all routes from OpenAPI contract files.

    Parses YAML contract files and extracts path + method definitions.
    Returns list of {path, method, operation_id, file}

    Note: OpenAPI contracts define paths without /api prefix (that's in servers section).
    We prepend /api to match backend router definitions.
    """
    routes = []

    contract_path = Path(contract_dir)
    if not contract_path.exists():
        print(f"Warning: Contract directory not found: {contract_dir}", file=sys.stderr)
        return routes

    for contract_file in contract_path.glob("**/*.yaml"):
        try:
            with open(contract_file) as f:
                contract = yaml.safe_load(f)

            if not contract or 'paths' not in contract:
                continue

            # Check if servers define /api prefix
            servers = contract.get('servers', [])
            has_api_prefix = any('/api' in server.get('url', '') for server in servers)

            for path, methods in contract.get('paths', {}).items():
                for method_key, spec in methods.items():
                    # Skip non-HTTP methods
                    if method_key.upper() not in ['GET', 'POST', 'PUT', 'PATCH', 'DELETE', 'OPTIONS']:
                        continue

                    # Prepend /api to contract paths to match backend router prefixes
                    full_path = f"/api{path}" if has_api_prefix and not path.startswith('/api') else path

                    routes.append({
                        'path': full_path,
                        'method': method_key.upper(),
                        'operation_id': spec.get('operationId', 'unnamed'),
                        'file': str(contract_file),
                        'summary': spec.get('summary', '')
                    })
        except Exception as e:
            print(f"Warning: Failed to parse {contract_file}: {e}", file=sys.stderr)

    return routes


def normalize_path(path: str) -> str:
    """Normalize path for comparison (remove trailing slashes, handle params)."""
    # Remove trailing slash
    path = path.rstrip('/')
    # Normalize FastAPI path parameters: {id:path} -> {id}, {id:int} -> {id}
    import re
    path = re.sub(r'\{([^:}]+):[^}]+\}', r'{\1}', path)
    # Normalize to lowercase for comparison
    return path.lower()


def detect_drift(backend_routes: List[Dict], contract_routes: List[Dict]) -> Tuple[Set, Set]:
    """
    Detect drift between backend and contracts.

    Returns:
        (missing_in_contracts, missing_in_backend)
    """
    backend_set = {(normalize_path(r['path']), r['method']) for r in backend_routes}
    contract_set = {(normalize_path(r['path']), r['method']) for r in contract_routes}

    # Routes in backend but not in contracts (DRIFT - CRITICAL)
    missing_in_contracts = backend_set - contract_set

    # Routes in contracts but not in backend (IMPLEMENTATION GAP - WARNING)
    missing_in_backend = contract_set - backend_set

    return missing_in_contracts, missing_in_backend


def find_route_details(routes: List[Dict], path: str, method: str) -> Dict:
    """Find detailed route information."""
    for route in routes:
        if normalize_path(route['path']) == normalize_path(path) and route['method'] == method:
            return route
    return {}


def main():
    """Main pre-commit hook execution."""

    # Determine project root (handle execution from any directory)
    script_dir = Path(__file__).parent
    project_root = script_dir.parent

    # Change to project root for consistent path resolution
    os.chdir(project_root)

    # Check if backend and contracts exist
    if not Path("backend/app").exists():
        print("Error: backend/app directory not found", file=sys.stderr)
        return 1

    if not Path("contracts").exists():
        print("Error: contracts directory not found", file=sys.stderr)
        return 1

    # Extract routes
    backend_routes = extract_backend_routes()
    contract_routes = extract_contract_routes()

    if not backend_routes:
        print("No backend routes found", file=sys.stderr)
        return 0

    if not contract_routes:
        print("Warning: No contract routes found", file=sys.stderr)
        return 0

    # Detect drift
    missing_in_contracts, missing_in_backend = detect_drift(backend_routes, contract_routes)

    # Report drift (CRITICAL - blocks commit)
    if missing_in_contracts:
        print("\n" + "="*70, file=sys.stderr)
        print("GOVERNANCE VIOLATION: CONTRACT DRIFT DETECTED", file=sys.stderr)
        print("="*70, file=sys.stderr)
        print("\nThe following backend routes are NOT documented in OpenAPI contracts:", file=sys.stderr)
        print("This violates SOC 2 CC6.6 (Change Management Controls).\n", file=sys.stderr)

        for path, method in sorted(missing_in_contracts):
            # Find backend route details
            backend_details = find_route_details(backend_routes, path, method)
            print(f"  [{method:6s}] {path}", file=sys.stderr)
            if backend_details.get('file'):
                print(f"           File: {backend_details['file']}", file=sys.stderr)

        print("\n" + "-"*70, file=sys.stderr)
        print("REMEDIATION REQUIRED:", file=sys.stderr)
        print("  1. Add these routes to OpenAPI contract files in contracts/ directory", file=sys.stderr)
        print("  2. Use CONTRACT_FIRST development - add contract before backend code", file=sys.stderr)
        print("  3. Verify: python scripts/check_contract_drift.py", file=sys.stderr)
        print("  4. Run: python scripts/update_api_registry.py (after fixing contracts)", file=sys.stderr)
        print("\nReference: SOC 2 CC6.6 - Change Management", file=sys.stderr)
        print("="*70 + "\n", file=sys.stderr)

        return 1

    # Report implementation gaps (WARNING - allows commit)
    if missing_in_backend:
        print("\n" + "-"*70, file=sys.stderr)
        print("WARNING: IMPLEMENTATION GAP DETECTED", file=sys.stderr)
        print("-"*70, file=sys.stderr)
        print("\nThe following contract routes are NOT yet implemented in backend:", file=sys.stderr)
        print("This is acceptable during development (contract-first approach).\n", file=sys.stderr)

        for path, method in sorted(missing_in_backend):
            contract_details = find_route_details(contract_routes, path, method)
            print(f"  [{method:6s}] {path}", file=sys.stderr)
            if contract_details.get('operation_id'):
                print(f"           Operation: {contract_details['operation_id']}", file=sys.stderr)

        print("\n" + "-"*70, file=sys.stderr)
        print("NOTE: These routes are planned and documented.", file=sys.stderr)
        print("Implement them to complete the contract-first cycle.", file=sys.stderr)
        print("-"*70 + "\n", file=sys.stderr)

    # Success message
    if not missing_in_contracts:
        print(f"\n✓ Contract Drift Check PASSED", file=sys.stderr)
        print(f"  Backend routes: {len(backend_routes)}", file=sys.stderr)
        print(f"  Contract routes: {len(contract_routes)}", file=sys.stderr)
        print(f"  Drift: None detected", file=sys.stderr)
        print(f"  Status: All backend routes properly documented\n", file=sys.stderr)

    return 0


if __name__ == '__main__':
    sys.exit(main())
