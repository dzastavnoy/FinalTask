import asyncio
from pathlib import Path
from psycopg import AsyncConnection

MIGRATIONS_DIR = Path(__file__).resolve().parents[2] / "migrations"


async def apply_migrations(conn: AsyncConnection, max_retries: int = 3) -> None:
    """Применяет SQL-миграции с retry-логикой при временных ошибках подключения."""
    for attempt in range(1, max_retries + 1):
        try:
            async with conn.cursor() as cur:
                await cur.execute(
                    """
                    CREATE TABLE IF NOT EXISTS schema_migrations (
                        filename   VARCHAR(255) PRIMARY KEY,
                        applied_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                    )
                    """
                )
                await cur.execute("SELECT filename FROM schema_migrations")
                applied = {row[0] for row in await cur.fetchall()}

                for sql_file in sorted(MIGRATIONS_DIR.glob("*.sql")):
                    if sql_file.name in applied:
                        continue
                    sql_text = sql_file.read_text(encoding="utf-8")
                    async with conn.transaction():
                        await cur.execute(sql_text)
                        await cur.execute(
                            "INSERT INTO schema_migrations (filename) VALUES (%s)",
                            (sql_file.name,),
                        )
            return  # Успешно — выходим
        except Exception as exc:
            if attempt == max_retries:
                raise RuntimeError(f"Не удалось применить миграции после {max_retries} попыток") from exc
            # Ждём перед повторной попыткой (экспоненциальная задержка)
            await asyncio.sleep(2 ** attempt)
