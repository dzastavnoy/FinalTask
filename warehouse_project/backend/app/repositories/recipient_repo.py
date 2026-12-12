from psycopg import AsyncConnection
from psycopg.rows import dict_row


async def get_all_recipients(conn: AsyncConnection, active_only: bool = True) -> list[dict]:
    async with conn.cursor(row_factory=dict_row) as cur:
        if active_only:
            await cur.execute(
                "SELECT id, name, department, is_active FROM recipients ORDER BY id ASC"
            )
        else:
            await cur.execute(
                "SELECT id, name, department, is_active FROM recipients ORDER BY id ASC"
            )
        return await cur.fetchall()


async def get_recipient_by_id(conn: AsyncConnection, recipient_id: int) -> dict | None:
    async with conn.cursor(row_factory=dict_row) as cur:
        await cur.execute(
            "SELECT id, name, department, is_active FROM recipients WHERE id = %s",
            (recipient_id,),
        )
        return await cur.fetchone()


async def create_recipient(
    conn: AsyncConnection,
    *,
    name: str,
    department: str | None = None,
) -> dict:
    async with conn.cursor(row_factory=dict_row) as cur:
        await cur.execute(
            """
            INSERT INTO recipients (name, department)
            VALUES (%s, %s)
            RETURNING id, name, department, is_active
            """,
            (name, department),
        )
        return await cur.fetchone()


async def update_recipient(
    conn: AsyncConnection,
    recipient_id: int,
    *,
    name: str | None = None,
    department: str | None = None,
    is_active: bool | None = None,
) -> dict | None:
    async with conn.cursor(row_factory=dict_row) as cur:
        await cur.execute(
            """
            UPDATE recipients
            SET name = COALESCE(%s, name),
                department = COALESCE(%s, department),
                is_active = COALESCE(%s, is_active)
            WHERE id = %s
            RETURNING id, name, department, is_active
            """,
            (name, department, is_active, recipient_id),
        )
        return await cur.fetchone()
