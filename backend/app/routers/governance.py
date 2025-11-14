"""
Governance API Router

Purpose: Provide API endpoints for governance dashboard
Provides real-time access to:
- Change dashboard data
- Risk register
- Security checklist
- Agent ownership configuration
- API contract versions
- Sync status
"""

from fastapi import APIRouter, HTTPException
from typing import Dict, Any
import yaml
import os
import subprocess
from pathlib import Path

router = APIRouter(prefix="/api/governance", tags=["governance"])

# Base paths
BASE_DIR = Path(__file__).resolve().parent.parent.parent.parent
DOCS_GOVERNANCE = BASE_DIR / "docs" / "governance"
ORCHESTRATION = BASE_DIR / ".orchestration"


def read_yaml(path: Path) -> Dict[str, Any]:
    """
    Read YAML file safely.

    Args:
        path: Path to YAML file

    Returns:
        Dictionary containing YAML data

    Raises:
        HTTPException: If file doesn't exist or is invalid
    """
    if not path.exists():
        return {}

    try:
        with open(path, "r", encoding="utf-8") as f:
            return yaml.safe_load(f) or {}
    except yaml.YAMLError as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error parsing YAML file {path}: {str(e)}"
        )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error reading file {path}: {str(e)}"
        )


def read_markdown(path: Path) -> str:
    """
    Read markdown file.

    Args:
        path: Path to markdown file

    Returns:
        String containing markdown content

    Raises:
        HTTPException: If file doesn't exist
    """
    if not path.exists():
        return f"# File Not Found\n\nThe file `{path.name}` does not exist yet."

    try:
        with open(path, "r", encoding="utf-8") as f:
            return f.read()
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error reading file {path}: {str(e)}"
        )


@router.get("/")
async def get_governance_data() -> Dict[str, Any]:
    """
    Get all governance data for dashboard.

    Returns comprehensive governance data including:
    - Change dashboard (recent changes)
    - Risk register (tracked risks)
    - Security checklist (compliance status)
    - Agent ownership (file ownership rules)
    - API contract versions (integration status)

    Returns:
        Dictionary containing all governance data
    """
    return {
        "change_dashboard": read_markdown(DOCS_GOVERNANCE / "CHANGE-DASHBOARD.md"),
        "risk_register": read_markdown(DOCS_GOVERNANCE / "RISK-REGISTER.md"),
        "security_checklist": read_markdown(DOCS_GOVERNANCE / "SECURITY-CHECKLIST.md"),
        "ownership": read_yaml(ORCHESTRATION / "AGENT-OWNERSHIP.yaml"),
        "contracts": read_yaml(ORCHESTRATION / "CONTRACT-VERSIONS.yaml")
    }


@router.get("/changes")
async def get_changes() -> Dict[str, str]:
    """
    Get change dashboard data.

    Returns:
        Dictionary with change dashboard markdown content
    """
    return {
        "content": read_markdown(DOCS_GOVERNANCE / "CHANGE-DASHBOARD.md")
    }


@router.get("/risks")
async def get_risks() -> Dict[str, str]:
    """
    Get risk register data.

    Returns:
        Dictionary with risk register markdown content
    """
    return {
        "content": read_markdown(DOCS_GOVERNANCE / "RISK-REGISTER.md")
    }


@router.get("/security")
async def get_security_checklist() -> Dict[str, str]:
    """
    Get security checklist data.

    Returns:
        Dictionary with security checklist markdown content
    """
    return {
        "content": read_markdown(DOCS_GOVERNANCE / "SECURITY-CHECKLIST.md")
    }


@router.get("/ownership")
async def get_ownership() -> Dict[str, Any]:
    """
    Get agent ownership configuration.

    Returns:
        Dictionary with agent ownership rules
    """
    return read_yaml(ORCHESTRATION / "AGENT-OWNERSHIP.yaml")


@router.get("/contracts")
async def get_contracts() -> Dict[str, Any]:
    """
    Get API contract versions.

    Returns:
        Dictionary with API contract version information
    """
    return read_yaml(ORCHESTRATION / "CONTRACT-VERSIONS.yaml")


@router.get("/sync-status")
async def get_sync_status() -> Dict[str, Any]:
    """
    Run sync checker and return status.

    Executes the SYNC-CHECK.py script to validate:
    - Agent ownership compliance
    - API contract synchronization
    - Module documentation completeness
    - Protected resource integrity

    Returns:
        Dictionary containing sync status:
        - passed: bool (True if all checks passed)
        - output: str (stdout from sync checker)
        - errors: str | None (stderr if checks failed)
    """
    sync_check_path = ORCHESTRATION / "SYNC-CHECK.py"

    if not sync_check_path.exists():
        raise HTTPException(
            status_code=404,
            detail="SYNC-CHECK.py not found. Ensure orchestration system is set up."
        )

    try:
        result = subprocess.run(
            ["python", str(sync_check_path)],
            capture_output=True,
            text=True,
            timeout=30,  # 30 second timeout
            cwd=BASE_DIR  # Run from project root
        )

        return {
            "passed": result.returncode == 0,
            "output": result.stdout,
            "errors": result.stderr if result.returncode != 0 else None
        }
    except subprocess.TimeoutExpired:
        raise HTTPException(
            status_code=500,
            detail="Sync check timed out (>30 seconds)"
        )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error running sync check: {str(e)}"
        )


@router.get("/issues")
async def get_issues_log() -> Dict[str, str]:
    """
    Get issues log.

    Returns:
        Dictionary with issues log markdown content
    """
    issues_log_path = BASE_DIR / "ISSUES_LOG.md"
    return {
        "content": read_markdown(issues_log_path)
    }


@router.get("/changes-log")
async def get_changes_log() -> Dict[str, str]:
    """
    Get changes log.

    Returns:
        Dictionary with changes log markdown content
    """
    changes_log_path = BASE_DIR / "CHANGES_LOG.md"
    return {
        "content": read_markdown(changes_log_path)
    }


@router.get("/knowledge-base")
async def get_knowledge_base() -> Dict[str, str]:
    """
    Get knowledge base.

    Returns:
        Dictionary with knowledge base markdown content
    """
    knowledge_base_path = BASE_DIR / "KNOWLEDGE_BASE.md"
    return {
        "content": read_markdown(knowledge_base_path)
    }


@router.get("/health")
async def health_check() -> Dict[str, str]:
    """
    Health check endpoint for governance API.

    Returns:
        Dictionary with status message
    """
    return {
        "status": "healthy",
        "message": "Governance API is operational"
    }
