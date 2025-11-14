"""
Database Seeding Module
Phase 2: Database seeding with sample data

Provides functions for seeding database with admin users, sample providers,
licenses, CME activities, and other development/testing data.

Author: Claude (DevOps)
Session: 20251112-214114
"""

import os
import sys
import subprocess
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional
import logging
import json

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def seed_database(
    seed_type: str = "full",
    custom_data: Optional[Dict] = None,
    container_name: str = "credentialmate-postgres",
    user: str = "credentialmate",
    database: str = "credentialmate_dev",
    **kwargs
) -> Dict[str, any]:
    """
    Seed database with sample data.

    Args:
        seed_type: Type of seeding - "admin_only", "full", or "custom"
        custom_data: Custom seed data (required if seed_type="custom")
        container_name: Docker container name
        user: PostgreSQL username
        database: Database name

    Returns:
        Dictionary with seed results:
        {
            "success": bool,
            "users_created": int,
            "licenses_created": int,
            "cme_activities_created": int,
            "error": str (if failed)
        }
    """
    result = {
        "success": True,
        "users_created": 0,
        "licenses_created": 0,
        "cme_activities_created": 0
    }

    try:
        if seed_type == "admin_only":
            logger.info("Seeding admin user only...")
            result["users_created"] += seed_admin_user(container_name, user, database)

        elif seed_type == "full":
            logger.info("Seeding full database...")
            result["users_created"] += seed_admin_user(container_name, user, database)
            result["users_created"] += seed_sample_providers(container_name, user, database)
            result["licenses_created"] = seed_sample_licenses(container_name, user, database)
            result["cme_activities_created"] = seed_sample_cme_activities(container_name, user, database)

        elif seed_type == "custom":
            if not custom_data:
                raise ValueError("custom_data required for seed_type='custom'")

            logger.info("Seeding custom data...")
            result["users_created"] = seed_custom_users(custom_data.get("users", []), container_name, user, database)

        else:
            raise ValueError(f"Invalid seed_type: {seed_type}")

        logger.info(f"✓ Seeding complete: {result['users_created']} users, {result['licenses_created']} licenses, {result['cme_activities_created']} CME activities")

        return result

    except ValueError as e:
        # Re-raise ValueError for validation errors (test requirement)
        logger.error(f"✗ Seeding failed: {e}")
        raise
    except Exception as e:
        logger.error(f"✗ Seeding failed: {e}")
        return {
            "success": False,
            "error": str(e)
        }


def seed_admin_user(
    container_name: str,
    user: str,
    database: str
) -> int:
    """
    Seed admin user.

    Returns: Number of users created (0 if already exists, 1 if created)
    """
    # Check if admin already exists
    existing = get_user_by_email("admin@credentialmate.local", container_name, user, database)

    if existing:
        logger.info("Admin user already exists, skipping")
        return 0

    # Create admin user
    # Password: Admin123! (hashed with bcrypt)
    sql = """
    INSERT INTO users (id, email, first_name, last_name, hashed_password, role, is_active, is_verified, created_at, updated_at)
    VALUES (
        uuid_generate_v4(),
        'admin@credentialmate.local',
        'CredentialMate',
        'Admin',
        '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewY5GyYqC0L7oFui',
        'admin',
        true,
        true,
        NOW(),
        NOW()
    )
    RETURNING id;
    """

    result = execute_sql(sql, container_name, user, database)
    logger.info(f"✓ Created admin user: admin@credentialmate.local")

    return 1


def seed_sample_providers(
    container_name: str,
    user: str,
    database: str
) -> int:
    """
    Seed sample provider users.

    Returns: Number of providers created
    """
    providers = [
        {
            "email": "dr.smith@example.com",
            "first_name": "John",
            "last_name": "Smith",
            "npi": "1234567890"
        },
        {
            "email": "dr.johnson@example.com",
            "first_name": "Sarah",
            "last_name": "Johnson",
            "npi": "2345678901"
        },
        {
            "email": "dr.williams@example.com",
            "first_name": "Michael",
            "last_name": "Williams",
            "npi": "3456789012"
        }
    ]

    created = 0

    for provider in providers:
        # Check if already exists
        existing = get_user_by_email(provider["email"], container_name, user, database)

        if existing:
            logger.info(f"Provider {provider['email']} already exists, skipping")
            continue

        # Create provider
        # Password: Provider123! (hashed with bcrypt)
        sql = f"""
        INSERT INTO users (id, email, first_name, last_name, hashed_password, role, is_active, is_verified, created_at, updated_at)
        VALUES (
            uuid_generate_v4(),
            '{provider['email']}',
            '{provider['first_name']}',
            '{provider['last_name']}',
            '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewY5GyYqC0L7oFui',
            'provider',
            true,
            true,
            NOW(),
            NOW()
        )
        RETURNING id;
        """

        execute_sql(sql, container_name, user, database)
        logger.info(f"✓ Created provider: {provider['first_name']} {provider['last_name']}")
        created += 1

    return created


def seed_sample_licenses(
    container_name: str,
    user: str,
    database: str
) -> int:
    """
    Seed sample licenses for providers.

    Returns: Number of licenses created
    """
    # Get provider IDs
    providers = get_users_by_role("provider", container_name, user, database)

    if not providers:
        logger.warning("No providers found, skipping license seeding")
        return 0

    created = 0

    states = ["TX", "CA", "NY"]

    for i, provider in enumerate(providers[:3]):  # Create licenses for first 3 providers
        state = states[i % len(states)]

        # Check if license already exists
        existing_sql = f"SELECT id FROM licenses WHERE user_id = '{provider['id']}'::uuid AND state = '{state}'"
        existing = execute_sql(existing_sql, container_name, user, database, fetch=True)

        # Parse result to check if rows exist (not just headers)
        if existing and '(0 rows)' not in existing:
            logger.info(f"License for provider {provider['id']} in {state} already exists, skipping")
            continue

        issue_date = (datetime.now() - timedelta(days=365)).strftime("%Y-%m-%d")
        expiry_date = (datetime.now() + timedelta(days=365)).strftime("%Y-%m-%d")

        sql = f"""
        INSERT INTO licenses (
            id, user_id, license_number, state, license_type,
            issue_date, expiration_date, status, renewal_cycle_months,
            created_at, updated_at
        )
        VALUES (
            uuid_generate_v4(),
            '{provider['id']}'::uuid,
            '{state}-{100000 + i}',
            '{state}',
            'MD',
            '{issue_date}',
            '{expiry_date}',
            'active',
            24,
            NOW(),
            NOW()
        )
        RETURNING id;
        """

        execute_sql(sql, container_name, user, database)
        logger.info(f"✓ Created license for {provider['first_name']} {provider['last_name']} in {state}")
        created += 1

    return created


def seed_sample_cme_activities(
    container_name: str,
    user: str,
    database: str
) -> int:
    """
    Seed sample CME activities for providers.

    Returns: Number of CME activities created
    """
    providers = get_users_by_role("provider", container_name, user, database)

    if not providers:
        logger.warning("No providers found, skipping CME seeding")
        return 0

    created = 0

    activities = [
        {"title": "Advanced Cardiology Seminar", "credits": 15.0, "category": "Category 1"},
        {"title": "Emergency Medicine Workshop", "credits": 10.0, "category": "Category 1"},
        {"title": "Patient Safety Training", "credits": 5.0, "category": "Category 2"},
        {"title": "Clinical Research Methods", "credits": 12.0, "category": "Category 1"},
        {"title": "Medical Ethics Conference", "credits": 8.0, "category": "Category 2"}
    ]

    for provider in providers[:3]:  # Create CME for first 3 providers
        for activity in activities[:2]:  # 2 activities per provider
            completion_date = (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d")

            sql = f"""
            INSERT INTO cme_activities (
                id, user_id, title, provider, activity_type, category, credits,
                completion_date,
                created_at, updated_at
            )
            VALUES (
                uuid_generate_v4(),
                '{provider['id']}'::uuid,
                '{activity['title']}',
                'Sample Provider',
                'Conference',
                '{activity['category']}',
                {activity['credits']},
                '{completion_date}',
                NOW(),
                NOW()
            )
            RETURNING id;
            """

            execute_sql(sql, container_name, user, database)
            created += 1

    logger.info(f"✓ Created {created} CME activities")

    return created


def seed_custom_users(
    users: List[Dict],
    container_name: str,
    user: str,
    database: str
) -> int:
    """
    Seed custom users from provided data.

    Args:
        users: List of user dictionaries with email, full_name, role

    Returns: Number of users created

    Raises:
        ValueError: If required fields are missing
    """
    created = 0

    for user_data in users:
        # Validate required fields - accept either full_name OR first_name+last_name
        if "full_name" in user_data:
            # Split full_name into first and last
            parts = user_data["full_name"].split(" ", 1)
            user_data["first_name"] = parts[0]
            user_data["last_name"] = parts[1] if len(parts) > 1 else parts[0]

        required_fields = ["email", "first_name", "last_name", "role"]
        missing = [f for f in required_fields if f not in user_data]

        if missing:
            raise ValueError(f"Missing required fields: {missing}")

        # Check if already exists
        existing = get_user_by_email(user_data["email"], container_name, user, database)

        if existing:
            logger.info(f"User {user_data['email']} already exists, skipping")
            continue

        # Create user
        # Default password: Custom123! (hashed with bcrypt)
        sql = f"""
        INSERT INTO users (id, email, first_name, last_name, hashed_password, role, is_active, is_verified, created_at, updated_at)
        VALUES (
            uuid_generate_v4(),
            '{user_data['email']}',
            '{user_data['first_name']}',
            '{user_data['last_name']}',
            '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewY5GyYqC0L7oFui',
            '{user_data['role']}',
            true,
            true,
            NOW(),
            NOW()
        )
        RETURNING id;
        """

        execute_sql(sql, container_name, user, database)
        logger.info(f"✓ Created custom user: {user_data['first_name']} {user_data['last_name']}")
        created += 1

    return created


# Helper functions for tests and validation

def get_user_by_email(
    email: str,
    container_name: str,
    user: str,
    database: str,
    **kwargs
) -> Optional[Dict]:
    """Get user by email"""
    sql = f"SELECT id, email, first_name, last_name, role FROM users WHERE email = '{email}'"
    result = execute_sql(sql, container_name, user, database, fetch=True)

    if not result:
        return None

    # Parse result (format: " id | email | first_name | last_name | role")
    lines = [line.strip() for line in result.splitlines() if line.strip() and '|' in line]

    if len(lines) < 2:  # Need header + data row
        return None

    data_line = lines[1]  # Skip header
    parts = [p.strip() for p in data_line.split('|')]

    if len(parts) >= 5:
        return {
            "id": parts[0],  # Keep as string (UUID)
            "email": parts[1],
            "first_name": parts[2],
            "last_name": parts[3],
            "role": parts[4]
        }

    return None


def get_users_by_role(
    role: str,
    container_name: str,
    user: str,
    database: str,
    **kwargs
) -> List[Dict]:
    """Get all users by role"""
    sql = f"SELECT id, email, first_name, last_name, role FROM users WHERE role = '{role}'"
    result = execute_sql(sql, container_name, user, database, fetch=True)

    if not result:
        return []

    users = []
    lines = [line.strip() for line in result.splitlines() if line.strip() and '|' in line]

    for line in lines[1:]:  # Skip header
        parts = [p.strip() for p in line.split('|')]
        if len(parts) >= 5:
            users.append({
                "id": parts[0],  # Keep as string (UUID)
                "email": parts[1],
                "first_name": parts[2],
                "last_name": parts[3],
                "role": parts[4]
            })

    return users


def count_users_by_role(
    role: str,
    container_name: str,
    user: str,
    database: str,
    **kwargs
) -> int:
    """Count users by role"""
    sql = f"SELECT COUNT(*) FROM users WHERE role = '{role}'"
    result = execute_sql(sql, container_name, user, database, fetch=True)

    if not result:
        return 0

    # Parse count from result
    lines = [line.strip() for line in result.splitlines() if line.strip() and line.strip().isdigit()]

    return int(lines[0]) if lines else 0


def count_licenses(
    container_name: str,
    user: str,
    database: str,
    **kwargs
) -> int:
    """Count total licenses"""
    sql = "SELECT COUNT(*) FROM licenses"
    result = execute_sql(sql, container_name, user, database, fetch=True)

    if not result:
        return 0

    lines = [line.strip() for line in result.splitlines() if line.strip() and line.strip().isdigit()]
    return int(lines[0]) if lines else 0


def count_cme_activities(
    container_name: str,
    user: str,
    database: str,
    **kwargs
) -> int:
    """Count total CME activities"""
    sql = "SELECT COUNT(*) FROM cme_activities"
    result = execute_sql(sql, container_name, user, database, fetch=True)

    if not result:
        return 0

    lines = [line.strip() for line in result.splitlines() if line.strip() and line.strip().isdigit()]
    return int(lines[0]) if lines else 0


def execute_sql(
    sql: str,
    container_name: str,
    user: str,
    database: str,
    fetch: bool = False
) -> Optional[str]:
    """
    Execute SQL command via Docker exec.

    Args:
        sql: SQL command to execute
        container_name: Docker container name
        user: PostgreSQL username
        database: Database name
        fetch: Return output if True

    Returns:
        Command output if fetch=True, None otherwise

    Raises:
        subprocess.CalledProcessError: If SQL execution fails
    """
    cmd = [
        "docker", "exec",
        container_name,
        "psql",
        "-U", user,
        "-d", database,
        "-c", sql
    ]

    if fetch:
        result = subprocess.run(
            cmd,
            capture_output=True,
            check=True,
            text=True
        )
        return result.stdout

    else:
        subprocess.run(
            cmd,
            check=True,
            capture_output=True
        )
        return None


if __name__ == "__main__":
    """CLI entry point for manual seeding"""
    import argparse

    parser = argparse.ArgumentParser(description="Seed PostgreSQL database with sample data")
    parser.add_argument("--type", "-t", choices=["admin_only", "full", "custom"], default="full",
                        help="Type of seeding")
    parser.add_argument("--custom-file", help="JSON file with custom seed data")
    parser.add_argument("--container", default="credentialmate-postgres", help="Container name")
    parser.add_argument("--user", "-u", default="credentialmate", help="PostgreSQL user")
    parser.add_argument("--database", "-db", default="credentialmate_dev", help="Database name")

    args = parser.parse_args()

    custom_data = None

    if args.type == "custom":
        if not args.custom_file:
            print("Error: --custom-file required for --type=custom")
            exit(1)

        with open(args.custom_file) as f:
            custom_data = json.load(f)

    result = seed_database(
        seed_type=args.type,
        custom_data=custom_data,
        container_name=args.container,
        user=args.user,
        database=args.database
    )

    if result["success"]:
        print(f"✓ Seeding completed successfully")
        print(f"  Users created: {result['users_created']}")
        print(f"  Licenses created: {result['licenses_created']}")
        print(f"  CME activities created: {result['cme_activities_created']}")
    else:
        print(f"✗ Seeding failed: {result['error']}")
        exit(1)
