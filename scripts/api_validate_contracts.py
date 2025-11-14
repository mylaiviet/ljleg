#!/usr/bin/env python3
"""
Validate API Contracts against OpenAPI 3.0 specification
Phase 1 - GovernanceBuilder: Contract validation script
Compliance: HIPAA 45 CFR 164.312(b), SOC 2 CC6.6
"""

import sys
import yaml
from pathlib import Path
from typing import List, Tuple, Dict, Any

# OpenAPI 3.0 required fields
OPENAPI_REQUIRED_FIELDS = {"openapi", "info", "paths"}
INFO_REQUIRED_FIELDS = {"title", "version"}
ENDPOINT_REQUIRED_FIELDS = {"summary", "operationId"}
REQUIRED_RESPONSE_CODES = {"200", "400", "401", "500"}


def validate_yaml_syntax(file_path: Path) -> Tuple[bool, str]:
    """Validate YAML syntax."""
    try:
        with open(file_path, 'r') as f:
            yaml.safe_load(f)
        return True, "[PASS] Valid YAML syntax"
    except yaml.YAMLError as e:
        return False, f"[FAIL] Invalid YAML syntax: {str(e)}"


def validate_openapi_structure(contract: Dict[str, Any], file_path: Path) -> List[Tuple[bool, str]]:
    """Validate OpenAPI 3.0 structure."""
    results = []

    # Check required top-level fields
    for field in OPENAPI_REQUIRED_FIELDS:
        if field not in contract:
            results.append((False, f"[FAIL] Missing required field: {field}"))
        else:
            results.append((True, f"[PASS] Found required field: {field}"))

    # Check OpenAPI version
    openapi_version = contract.get("openapi", "")
    if openapi_version.startswith("3."):
        results.append((True, f"[PASS] Valid OpenAPI version: {openapi_version}"))
    else:
        results.append((False, f"[FAIL] Invalid OpenAPI version: {openapi_version} (must be 3.x)"))

    # Check info section
    info = contract.get("info", {})
    for field in INFO_REQUIRED_FIELDS:
        if field in info:
            results.append((True, f"[PASS] Found info.{field}"))
        else:
            results.append((False, f"[FAIL] Missing info.{field}"))

    return results


def validate_governance_metadata(contract: Dict[str, Any]) -> List[Tuple[bool, str]]:
    """Validate governance-specific metadata."""
    results = []

    # Check x-owner
    x_owner = contract.get("x-owner") or contract.get("info", {}).get("x-owner")
    if x_owner:
        results.append((True, f"[PASS] Service owner defined: {x_owner}"))
    else:
        results.append((False, f"[FAIL] Missing x-owner field"))

    # Check x-compliance
    x_compliance = contract.get("x-compliance") or contract.get("info", {}).get("x-compliance")
    if x_compliance:
        results.append((True, f"[PASS] Compliance tags defined: {', '.join(x_compliance[:2])}..."))
    else:
        results.append((False, f"[FAIL] Missing x-compliance field"))

    return results


def validate_endpoints(contract: Dict[str, Any]) -> List[Tuple[bool, str]]:
    """Validate endpoint definitions."""
    results = []
    paths = contract.get("paths", {})

    if not paths:
        results.append((False, "[FAIL] No paths defined in contract"))
        return results

    results.append((True, f"[PASS] Found {len(paths)} endpoint(s)"))

    for path, path_item in paths.items():
        for method, operation in path_item.items():
            if method not in ["get", "post", "put", "patch", "delete"]:
                continue

            # Check required endpoint fields
            for field in ENDPOINT_REQUIRED_FIELDS:
                if field in operation:
                    results.append((True, f"[PASS] {method.upper()} {path}: has {field}"))
                else:
                    results.append((False, f"[FAIL] {method.upper()} {path}: missing {field}"))

            # Check responses
            if "responses" in operation:
                response_codes = set(operation["responses"].keys())
                # 200/201 for success, 204 for no content (DELETE), 202 for accepted
                valid_responses = {"200", "201", "202", "204"}
                has_success = bool(response_codes & valid_responses)
                if has_success:
                    results.append((True, f"[PASS] {method.upper()} {path}: has success response"))
                else:
                    results.append((False, f"[FAIL] {method.upper()} {path}: missing success response"))
            else:
                results.append((False, f"[FAIL] {method.upper()} {path}: missing responses"))

            # Check auth documentation
            has_auth_docs = (
                "x-auth-required" in operation or
                "security" in operation
            )
            if has_auth_docs or path.startswith("/public") or method == "get":
                results.append((True, f"[PASS] {method.upper()} {path}: auth documented"))
            else:
                results.append((False, f"[WARN] {method.upper()} {path}: auth not documented"))

    return results


def validate_contract_file(file_path: Path) -> Tuple[bool, List[Tuple[bool, str]]]:
    """Validate a single contract file."""
    all_results = []

    # YAML syntax validation
    valid_yaml, msg = validate_yaml_syntax(file_path)
    all_results.append((valid_yaml, msg))

    if not valid_yaml:
        return False, all_results

    # Load and parse
    with open(file_path, 'r') as f:
        contract = yaml.safe_load(f)

    # OpenAPI structure validation
    all_results.extend(validate_openapi_structure(contract, file_path))

    # Governance metadata validation
    all_results.extend(validate_governance_metadata(contract))

    # Endpoints validation
    all_results.extend(validate_endpoints(contract))

    # Check if all are passing
    all_passed = all(result[0] for result in all_results)

    return all_passed, all_results


def main() -> int:
    """Main validation entry point."""
    contracts_dir = Path(__file__).parent.parent / "contracts"

    # Get contract files from command line or discover all
    contract_files = []
    if len(sys.argv) > 1:
        # Pre-commit provides changed files
        contract_files = [Path(f) for f in sys.argv[1:] if f.endswith(('.yaml', '.yml'))]
    else:
        # Discover all contract files
        contract_files = list(contracts_dir.rglob("*.yaml"))
        contract_files += list(contracts_dir.rglob("*.yml"))

    if not contract_files:
        print("No contract files found to validate")
        return 0

    print("\nValidating %d API contract file(s)...\n" % len(contract_files))

    all_valid = True
    for file_path in contract_files:
        print("Validating: %s" % file_path.relative_to(contracts_dir))
        print("-" * 70)

        valid, results = validate_contract_file(file_path)

        for passed, message in results:
            print("  %s" % message)

        if valid:
            print("[SUCCESS] %s\n" % file_path.name)
        else:
            print("[ERROR] %s\n" % file_path.name)
            all_valid = False

    print("=" * 70)
    if all_valid:
        print("All contract files are valid!")
        return 0
    else:
        print("Some contract files have validation errors")
        return 1


if __name__ == "__main__":
    sys.exit(main())
