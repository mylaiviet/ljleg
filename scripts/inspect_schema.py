#!/usr/bin/env python3
"""Inspect database schema - shows all tables and columns."""

import os
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
BACKEND_DIR = REPO_ROOT / "backend"

sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(BACKEND_DIR))

from dotenv import load_dotenv
load_dotenv(BACKEND_DIR / ".env")

from sqlalchemy import create_engine, inspect

def inspect_database(db_url: str, db_name: str):
    """Inspect and print database schema."""
    engine = create_engine(db_url)
    inspector = inspect(engine)

    print(f"\n{'=' * 60}")
    print(f"{db_name.upper()} DATABASE SCHEMA")
    print('=' * 60)

    tables = inspector.get_table_names()
    print(f"\nTotal Tables: {len(tables)}\n")

    for table in sorted(tables):
        print(f"\n[{table}]")
        columns = inspector.get_columns(table)

        for col in columns:
            nullable = "NULL" if col["nullable"] else "NOT NULL"
            col_type = str(col["type"])
            default = f" DEFAULT {col.get('default')}" if col.get('default') else ""
            print(f"  {col['name']:30} {col_type:20} {nullable:10}{default}")

        # Show primary keys
        pk = inspector.get_pk_constraint(table)
        if pk and pk.get('constrained_columns'):
            print(f"  PRIMARY KEY: {', '.join(pk['constrained_columns'])}")

        # Show foreign keys
        fks = inspector.get_foreign_keys(table)
        if fks:
            print(f"  FOREIGN KEYS:")
            for fk in fks:
                print(f"    {fk['constrained_columns']} -> {fk['referred_table']}.{fk['referred_columns']}")

if __name__ == "__main__":
    # Local database
    local_url = os.getenv("DATABASE_URL")
    if local_url:
        inspect_database(local_url, "local")
    else:
        print("No DATABASE_URL found in .env")
