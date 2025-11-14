"""
Database Backup Module
Phase 2: Automated backups with CM naming convention

Provides functions for creating, validating, and rotating PostgreSQL backups
using the CM-YYYYMMDD-HHMM-description.dump naming convention.

Author: Claude (DevOps)
Session: 20251112-214114
"""

import os
import subprocess
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Optional, List, Dict
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def create_backup(
    backup_dir: str,
    description: str,
    container_name: str = "credentialmate-postgres",
    user: str = "credentialmate",
    database: str = "credentialmate_dev",
    **kwargs
) -> Path:
    """
    Create a PostgreSQL backup with CM naming convention.

    Args:
        backup_dir: Directory to store backup file
        description: Description for backup filename (e.g., "automated", "pre-migration")
        container_name: Docker container name
        user: PostgreSQL username
        database: Database name

    Returns:
        Path to created backup file

    Raises:
        subprocess.CalledProcessError: If pg_dump fails
        PermissionError: If backup directory is not writable
    """
    # Ensure backup directory exists
    backup_path = Path(backup_dir)
    backup_path.mkdir(parents=True, exist_ok=True)

    # Generate CM-formatted timestamp
    timestamp = datetime.now().strftime("%Y%m%d-%H%M")

    # Create filename with CM naming convention
    filename = f"CM-{timestamp}-{description}.dump"
    backup_file = backup_path / filename

    logger.info(f"Creating backup: {backup_file}")

    # Execute pg_dump via Docker exec
    cmd = [
        "docker", "exec",
        container_name,
        "pg_dump",
        "-U", user,
        "-Fc",  # Custom format (compressed)
        database
    ]

    try:
        # Run pg_dump and save output
        result = subprocess.run(
            cmd,
            capture_output=True,
            check=True
        )

        # Write backup to file
        with open(backup_file, 'wb') as f:
            f.write(result.stdout)

        logger.info(f"✓ Backup created successfully: {backup_file} ({backup_file.stat().st_size} bytes)")

        return backup_file

    except subprocess.CalledProcessError as e:
        logger.error(f"✗ Backup failed: {e.stderr.decode()}")
        raise
    except Exception as e:
        logger.error(f"✗ Unexpected error during backup: {e}")
        raise


def list_tables_in_backup(
    backup_file: Path,
    container_name: str = "credentialmate-postgres",
    user: str = "credentialmate",
    **kwargs
) -> List[str]:
    """
    List all tables in a backup file.

    Args:
        backup_file: Path to backup file
        container_name: Docker container name
        user: PostgreSQL username

    Returns:
        List of table names in backup

    Raises:
        FileNotFoundError: If backup file doesn't exist
        subprocess.CalledProcessError: If pg_restore fails
    """
    if not backup_file.exists():
        raise FileNotFoundError(f"Backup file not found: {backup_file}")

    # Create temporary container path for backup
    container_backup_path = f"/tmp/{backup_file.name}"

    try:
        # Copy backup to container
        subprocess.run(
            ["docker", "cp", str(backup_file), f"{container_name}:{container_backup_path}"],
            check=True,
            capture_output=True
        )

        # Use pg_restore --list to get table of contents
        cmd = [
            "docker", "exec",
            container_name,
            "pg_restore",
            "--list",
            container_backup_path
        ]

        result = subprocess.run(
            cmd,
            capture_output=True,
            check=True,
            text=True
        )

        # Parse table names from output
        tables = []
        for line in result.stdout.splitlines():
            # Look for TABLE DATA lines
            if "TABLE DATA" in line:
                # Extract table name (format: "123; 1234 12345 TABLE DATA public tablename user")
                parts = line.split()
                if len(parts) >= 6 and parts[3] == "TABLE" and parts[4] == "DATA":
                    table_name = parts[6]
                    tables.append(table_name)

        # Clean up temporary file in container
        subprocess.run(
            ["docker", "exec", container_name, "rm", container_backup_path],
            check=True,
            capture_output=True
        )

        return tables

    except subprocess.CalledProcessError as e:
        logger.error(f"✗ Failed to list tables in backup: {e.stderr}")
        raise


def rotate_backups(
    backup_dir: str,
    keep_count: int = 7,
    pattern: str = "CM-*.dump"
) -> int:
    """
    Rotate backups, keeping only N most recent files.

    Args:
        backup_dir: Directory containing backups
        keep_count: Number of most recent backups to keep
        pattern: Glob pattern for backup files

    Returns:
        Number of backups deleted

    Raises:
        ValueError: If keep_count < 1
    """
    if keep_count < 1:
        raise ValueError("keep_count must be at least 1")

    backup_path = Path(backup_dir)

    if not backup_path.exists():
        logger.warning(f"Backup directory does not exist: {backup_dir}")
        return 0

    # Find all backup files matching pattern
    backups = list(backup_path.glob(pattern))

    if len(backups) <= keep_count:
        logger.info(f"Found {len(backups)} backups, keeping all (limit: {keep_count})")
        return 0

    # Sort by modification time (newest first)
    backups.sort(key=lambda p: p.stat().st_mtime, reverse=True)

    # Keep only the N most recent
    backups_to_delete = backups[keep_count:]

    deleted_count = 0
    for backup in backups_to_delete:
        try:
            logger.info(f"Deleting old backup: {backup.name}")
            backup.unlink()
            deleted_count += 1
        except Exception as e:
            logger.error(f"Failed to delete {backup.name}: {e}")

    logger.info(f"✓ Rotation complete: deleted {deleted_count} old backups, kept {keep_count} most recent")

    return deleted_count


def validate_backup(
    backup_file: Path,
    container_name: str = "credentialmate-postgres",
    user: str = "credentialmate",
    **kwargs
) -> Dict[str, any]:
    """
    Validate a backup file.

    Args:
        backup_file: Path to backup file
        container_name: Docker container name
        user: PostgreSQL username

    Returns:
        Dictionary with validation results:
        {
            "valid": bool,
            "size_bytes": int,
            "format": str,
            "tables_count": int,
            "errors": List[str]
        }
    """
    result = {
        "valid": True,
        "size_bytes": 0,
        "format": "unknown",
        "tables_count": 0,
        "errors": []
    }

    # Check file exists
    if not backup_file.exists():
        result["valid"] = False
        result["errors"].append(f"File not found: {backup_file}")
        return result

    # Check file size
    size = backup_file.stat().st_size
    result["size_bytes"] = size

    if size == 0:
        result["valid"] = False
        result["errors"].append("Backup file is empty")
        return result

    # Check format (PostgreSQL custom format magic bytes)
    try:
        with open(backup_file, 'rb') as f:
            header = f.read(5)

        if header == b'PGDMP':
            result["format"] = "PostgreSQL custom format"
        else:
            result["valid"] = False
            result["errors"].append(f"Invalid format: expected PGDMP, got {header}")
            return result

    except Exception as e:
        result["valid"] = False
        result["errors"].append(f"Failed to read file: {e}")
        return result

    # Check tables count
    try:
        tables = list_tables_in_backup(backup_file, container_name, user)
        result["tables_count"] = len(tables)

        if len(tables) == 0:
            result["valid"] = False
            result["errors"].append("Backup contains no tables")

    except Exception as e:
        result["valid"] = False
        result["errors"].append(f"Failed to list tables: {e}")

    return result


def create_automated_backup(
    backup_dir: str = "backups",
    retention_days: int = 7,
    container_name: str = "credentialmate-postgres",
    user: str = "credentialmate",
    database: str = "credentialmate_dev",
    **kwargs
) -> Dict[str, any]:
    """
    Create automated backup with rotation.

    This is the main function for scheduled/automated backups.

    Args:
        backup_dir: Directory to store backups
        retention_days: Number of days to keep backups
        container_name: Docker container name
        user: PostgreSQL username
        database: Database name

    Returns:
        Dictionary with backup results:
        {
            "success": bool,
            "backup_file": str,
            "size_bytes": int,
            "tables_count": int,
            "deleted_count": int
        }
    """
    try:
        # Create backup
        backup_file = create_backup(
            backup_dir=backup_dir,
            description="automated",
            container_name=container_name,
            user=user,
            database=database
        )

        # Validate backup
        validation = validate_backup(
            backup_file,
            container_name=container_name,
            user=user
        )

        if not validation["valid"]:
            return {
                "success": False,
                "error": f"Backup validation failed: {validation['errors']}",
                "backup_file": str(backup_file)
            }

        # Rotate old backups
        deleted_count = rotate_backups(
            backup_dir=backup_dir,
            keep_count=retention_days
        )

        return {
            "success": True,
            "backup_file": str(backup_file),
            "size_bytes": validation["size_bytes"],
            "tables_count": validation["tables_count"],
            "deleted_count": deleted_count
        }

    except Exception as e:
        logger.error(f"✗ Automated backup failed: {e}")
        return {
            "success": False,
            "error": str(e)
        }


if __name__ == "__main__":
    """CLI entry point for manual backups"""
    import argparse

    parser = argparse.ArgumentParser(description="Create PostgreSQL database backup")
    parser.add_argument("--description", "-d", default="manual", help="Backup description")
    parser.add_argument("--backup-dir", default="backups", help="Backup directory")
    parser.add_argument("--container", default="credentialmate-postgres", help="Container name")
    parser.add_argument("--user", "-u", default="credentialmate", help="PostgreSQL user")
    parser.add_argument("--database", "-db", default="credentialmate_dev", help="Database name")
    parser.add_argument("--rotate", action="store_true", help="Rotate old backups")
    parser.add_argument("--keep", type=int, default=7, help="Number of backups to keep")

    args = parser.parse_args()

    # Create backup
    backup_file = create_backup(
        backup_dir=args.backup_dir,
        description=args.description,
        container_name=args.container,
        user=args.user,
        database=args.database
    )

    print(f"✓ Backup created: {backup_file}")

    # Validate
    validation = validate_backup(backup_file, container_name=args.container, user=args.user)
    print(f"  Format: {validation['format']}")
    print(f"  Size: {validation['size_bytes']:,} bytes")
    print(f"  Tables: {validation['tables_count']}")

    # Rotate if requested
    if args.rotate:
        deleted = rotate_backups(args.backup_dir, args.keep)
        print(f"  Deleted: {deleted} old backups")
