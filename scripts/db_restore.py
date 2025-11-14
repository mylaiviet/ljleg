"""
Database Restore Module
Phase 2: Restore procedures with validation

Provides functions for restoring PostgreSQL backups with safety checks,
validation, and dry-run capabilities.

Author: Claude (DevOps)
Session: 20251112-214114
"""

import os
import sys
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional
import logging

# Add current directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))

import db_backup

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def restore_from_backup(
    backup_file: str,
    container_name: str = "credentialmate-postgres",
    user: str = "credentialmate",
    database: str = "credentialmate_dev",
    create_safety_backup: bool = False,
    safety_backup_dir: Optional[str] = None,
    dry_run: bool = False,
    **kwargs
) -> Dict[str, any]:
    """
    Restore database from backup file.

    Args:
        backup_file: Path to backup file
        container_name: Docker container name
        user: PostgreSQL username
        database: Database name
        create_safety_backup: Create backup before restore
        safety_backup_dir: Directory for safety backup (defaults to backups/)
        dry_run: Validate only, don't restore

    Returns:
        Dictionary with restore results:
        {
            "success": bool,
            "dry_run": bool (if dry_run=True),
            "safety_backup": str (if created),
            "tables_restored": int,
            "error": str (if failed)
        }
    """
    backup_path = Path(backup_file)

    # Validate backup file exists
    if not backup_path.exists():
        return {
            "success": False,
            "error": f"Backup file not found: {backup_file}"
        }

    # Validate backup format
    logger.info(f"Validating backup: {backup_file}")
    validation = db_backup.validate_backup(backup_path, container_name, user)

    if not validation["valid"]:
        return {
            "success": False,
            "error": f"Invalid backup file: {validation['errors']}"
        }

    # Dry run mode - validation only
    if dry_run:
        return {
            "success": True,
            "dry_run": True,
            "would_restore": {
                "tables": validation["tables_count"],
                "size_bytes": validation["size_bytes"],
                "format": validation["format"]
            }
        }

    result = {
        "success": True
    }

    # Create safety backup before restore
    if create_safety_backup:
        safety_dir = safety_backup_dir or "backups"
        logger.info("Creating safety backup before restore...")

        try:
            safety_backup = db_backup.create_backup(
                backup_dir=safety_dir,
                description="pre-restore",
                container_name=container_name,
                user=user,
                database=database
            )
            result["safety_backup"] = str(safety_backup)
            logger.info(f"✓ Safety backup created: {safety_backup}")

        except Exception as e:
            logger.error(f"✗ Failed to create safety backup: {e}")
            return {
                "success": False,
                "error": f"Safety backup failed: {e}"
            }

    # Copy backup to container
    container_backup_path = f"/tmp/{backup_path.name}"

    try:
        logger.info(f"Copying backup to container: {container_backup_path}")
        subprocess.run(
            ["docker", "cp", str(backup_path), f"{container_name}:{container_backup_path}"],
            check=True,
            capture_output=True
        )

        # Execute pg_restore
        logger.info(f"Restoring database from {backup_file}...")

        cmd = [
            "docker", "exec",
            container_name,
            "pg_restore",
            "-U", user,
            "-d", database,
            "-c",  # Clean (drop) database objects before recreating
            "--if-exists",  # Don't error if objects don't exist
            container_backup_path
        ]

        restore_result = subprocess.run(
            cmd,
            capture_output=True,
            text=True
        )

        # pg_restore may have warnings in stderr even on success
        # Check return code to determine success
        if restore_result.returncode != 0:
            # Check if it's just warnings about missing objects (which is normal)
            stderr = restore_result.stderr.lower()
            if "error" in stderr and "does not exist" not in stderr:
                logger.error(f"✗ Restore failed: {restore_result.stderr}")
                result["success"] = False
                result["error"] = restore_result.stderr
            else:
                logger.info("✓ Restore completed with warnings (normal)")
        else:
            logger.info("✓ Restore completed successfully")

        # Clean up temporary file in container
        subprocess.run(
            ["docker", "exec", container_name, "rm", container_backup_path],
            check=True,
            capture_output=True
        )

        # Verify schema after restore
        if result["success"]:
            tables = verify_schema(container_name, user, database)
            result["tables_restored"] = len(tables)
            logger.info(f"✓ Verified {len(tables)} tables restored")

        return result

    except subprocess.CalledProcessError as e:
        logger.error(f"✗ Restore failed: {e.stderr}")
        return {
            "success": False,
            "error": f"Restore command failed: {e.stderr.decode() if e.stderr else str(e)}"
        }
    except Exception as e:
        logger.error(f"✗ Unexpected error during restore: {e}")
        return {
            "success": False,
            "error": str(e)
        }


def verify_schema(
    container_name: str = "credentialmate-postgres",
    user: str = "credentialmate",
    database: str = "credentialmate_dev",
    **kwargs
) -> List[str]:
    """
    Verify database schema by listing all tables.

    Args:
        container_name: Docker container name
        user: PostgreSQL username
        database: Database name

    Returns:
        List of table names in database

    Raises:
        subprocess.CalledProcessError: If psql command fails
    """
    cmd = [
        "docker", "exec",
        container_name,
        "psql",
        "-U", user,
        "-d", database,
        "-t",  # Tuples only (no headers)
        "-c", "SELECT tablename FROM pg_tables WHERE schemaname = 'public' ORDER BY tablename;"
    ]

    result = subprocess.run(
        cmd,
        capture_output=True,
        check=True,
        text=True
    )

    # Parse table names (one per line, may have whitespace)
    tables = [line.strip() for line in result.stdout.splitlines() if line.strip()]

    return tables


def list_available_backups(
    backup_dir: str = "backups",
    pattern: str = "CM-*.dump"
) -> List[Dict[str, any]]:
    """
    List all available backup files.

    Args:
        backup_dir: Directory containing backups
        pattern: Glob pattern for backup files

    Returns:
        List of backup info dictionaries:
        [
            {
                "filename": str,
                "path": str,
                "size_bytes": int,
                "created": datetime,
                "description": str
            }
        ]
    """
    backup_path = Path(backup_dir)

    if not backup_path.exists():
        logger.warning(f"Backup directory does not exist: {backup_dir}")
        return []

    backups = []

    for backup_file in sorted(backup_path.glob(pattern), reverse=True):
        # Parse CM filename: CM-YYYYMMDD-HHMM-description.dump
        filename = backup_file.name
        parts = filename.replace("CM-", "").replace(".dump", "").split("-")

        description = "-".join(parts[2:]) if len(parts) > 2 else "unknown"

        backups.append({
            "filename": filename,
            "path": str(backup_file),
            "size_bytes": backup_file.stat().st_size,
            "created": datetime.fromtimestamp(backup_file.stat().st_mtime),
            "description": description
        })

    return backups


if __name__ == "__main__":
    """CLI entry point for manual restores"""
    import argparse

    parser = argparse.ArgumentParser(description="Restore PostgreSQL database from backup")
    parser.add_argument("backup_file", help="Path to backup file")
    parser.add_argument("--container", default="credentialmate-postgres", help="Container name")
    parser.add_argument("--user", "-u", default="credentialmate", help="PostgreSQL user")
    parser.add_argument("--database", "-db", default="credentialmate_dev", help="Database name")
    parser.add_argument("--safety-backup", action="store_true", help="Create safety backup before restore")
    parser.add_argument("--safety-dir", default="backups", help="Safety backup directory")
    parser.add_argument("--dry-run", action="store_true", help="Validate only, don't restore")
    parser.add_argument("--list", action="store_true", help="List available backups")

    args = parser.parse_args()

    # List backups mode
    if args.list:
        backups = list_available_backups()
        print(f"\nAvailable backups ({len(backups)}):\n")
        for backup in backups:
            print(f"  {backup['filename']}")
            print(f"    Created: {backup['created']}")
            print(f"    Size: {backup['size_bytes']:,} bytes")
            print(f"    Description: {backup['description']}\n")
        exit(0)

    # Restore mode
    result = restore_from_backup(
        backup_file=args.backup_file,
        container_name=args.container,
        user=args.user,
        database=args.database,
        create_safety_backup=args.safety_backup,
        safety_backup_dir=args.safety_dir,
        dry_run=args.dry_run
    )

    if result["success"]:
        if result.get("dry_run"):
            print(f"✓ Backup validation successful")
            print(f"  Would restore: {result['would_restore']['tables']} tables")
            print(f"  Size: {result['would_restore']['size_bytes']:,} bytes")
        else:
            print(f"✓ Restore completed successfully")
            if "safety_backup" in result:
                print(f"  Safety backup: {result['safety_backup']}")
            if "tables_restored" in result:
                print(f"  Tables restored: {result['tables_restored']}")
    else:
        print(f"✗ Restore failed: {result['error']}")
        exit(1)
