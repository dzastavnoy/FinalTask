"""Debug migration."""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "app"))

from psycopg_pool import AsyncConnectionPool
from app.core.config import settings

DB_URL = settings.database_url


async def main():
    print(f"Connecting to {DB_URL}")
    pool = AsyncConnectionPool(DB_URL, min_size=1, max_size=1, open=False)
    await pool.open()

    try:
        # Check existing tables
        async with pool.connection() as conn:
            async with conn.cursor() as cur:
                await cur.execute("SELECT tablename FROM pg_tables WHERE schemaname = 'public' ORDER BY tablename")
                tables = await cur.fetchall()
                print("Existing tables:", [r[0] for r in tables])

        # Read and run migration 003
        migration_path = Path(__file__).resolve().parent / "migrations" / "003_add_warehouses.sql"
        sql = migration_path.read_text()
        print(f"\nRunning migration 003 from {migration_path}")

        async with pool.connection() as conn:
            try:
                async with conn.cursor() as cur:
                    await cur.execute(sql)
                print("Migration 003: SUCCESS")
            except Exception as e:
                print(f"Migration 003 FAILED: {type(e).__name__}: {e}")

    finally:
        await pool.close()


if __name__ == "__main__":
    asyncio.run(main())
