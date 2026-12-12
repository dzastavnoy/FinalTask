from psycopg import AsyncConnection
from psycopg.rows import dict_row

from app.core.security import verify_password


async def get_user_by_login(conn: AsyncConnection, login: str) -> dict | None:
    async with conn.cursor(row_factory=dict_row) as cur:
        await cur.execute(
            "SELECT id, login, password_hash, full_name, role, is_active FROM users WHERE login = %s",
            (login,),
        )
        return await cur.fetchone()


async def get_all_users(conn: AsyncConnection) -> list[dict]:
    async with conn.cursor(row_factory=dict_row) as cur:
        await cur.execute(
            "SELECT id, login, full_name, role, is_active, created_at FROM users ORDER BY id ASC"
        )
        return await cur.fetchall()


async def create_user(
    conn: AsyncConnection,
    *,
    login: str,
    password_hash: str,
    full_name: str,
    role: str,
) -> dict:
    async with conn.cursor(row_factory=dict_row) as cur:
        await cur.execute(
            """
            INSERT INTO users (login, password_hash, full_name, role)
            VALUES (%s, %s, %s, %s)
            RETURNING id, login, full_name, role, is_active, created_at
            """,
            (login, password_hash, full_name, role),
        )
        return await cur.fetchone()


async def update_userIsActive(
    conn: AsyncConnection,
    user_id: int,
    is_active: bool,
) -> dict | None:
    async with conn.cursor(row_factory=dict_row) as cur:
        await cur.execute(
            """
            UPDATE users SET is_active = %s WHERE id = %s
            RETURNING id, login, full_name, role, is_active, created_at
            """,
            (is_active, user_id),
        )
        return await cur.fetchone()
