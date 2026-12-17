"""Восстановление БД после accidental DROP."""
import asyncio
import os
import sys
import selectors
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

# Fix for Windows ProactorEventLoop + psycopg_pool
if os.name == "nt":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

from app.db.migrate import apply_migrations
from app.db.seed import seed_demo_data
from psycopg import AsyncConnection
from psycopg_pool import AsyncConnectionPool

DB_URL = "postgresql://warehouse_user:warehouse_secret@localhost:5432/warehouse"


async def main():
    print("Подключение к БД...")
    pool = AsyncConnectionPool(DB_URL, min_size=1, max_size=1, open=False)
    await pool.open()

    try:
        print("Применение миграций (001, 002, 003)...")
        async with pool.connection() as conn:
            await apply_migrations(conn)
        print("[OK] Миграции применены")

        print("Загрузка демо-данных...")
        async with pool.connection() as conn:
            await seed_demo_data(conn)
        print("[OK] Демо-данные загружены")

        # Проверка
        async with pool.connection() as conn:
            async with conn.cursor() as cur:
                await cur.execute("SELECT COUNT(*) FROM warehouses")
                wh_count = (await cur.fetchone())[0]
                await cur.execute("SELECT COUNT(*) FROM users")
                user_count = (await cur.fetchone())[0]
                await cur.execute("SELECT COUNT(*) FROM products")
                prod_count = (await cur.fetchone())[0]
                print(f"  Складов: {wh_count}")
                print(f"  Пользователей: {user_count}")
                print(f"  Товаров: {prod_count}")
        print("[OK] Восстановление завершено")
    finally:
        await pool.close()


if __name__ == "__main__":
    asyncio.run(main())
