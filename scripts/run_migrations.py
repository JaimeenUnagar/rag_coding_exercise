"""
Apply src/db/schema.sql to the Supabase database.

Usage:
    source venv/bin/activate
    python scripts/run_migrations.py
"""

import asyncio
import os
from pathlib import Path

import asyncpg
from dotenv import load_dotenv

load_dotenv()

SCHEMA_PATH = Path(__file__).parent.parent / "src" / "db" / "schema.sql"


async def run() -> None:
    database_url = os.environ["DATABASE_URL"]
    sql = SCHEMA_PATH.read_text()

    print(f"Connecting to database...")
    conn = await asyncpg.connect(dsn=database_url)

    try:
        print(f"Applying schema from {SCHEMA_PATH}...")
        await conn.execute(sql)
        print("Migration complete.")
    finally:
        await conn.close()


if __name__ == "__main__":
    asyncio.run(run())
