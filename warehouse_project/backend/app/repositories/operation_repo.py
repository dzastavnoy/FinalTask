from decimal import Decimal

from psycopg import AsyncConnection
from psycopg.rows import dict_row


async def get_all_operations(conn: AsyncConnection) -> list[dict]:
    async with conn.cursor(row_factory=dict_row) as cur:
        await cur.execute(
            """
            SELECT id, op_type, user_id, recipient_id, comment,
                   is_cancelled, cancelled_by_user_id, cancelled_at,
                   cancel_reason, created_at,
                   source_warehouse_id, target_warehouse_id
            FROM stock_operations
            ORDER BY created_at DESC
            """
        )
        return await cur.fetchall()


async def get_operation_by_id(conn: AsyncConnection, operation_id: int) -> dict | None:
    async with conn.cursor(row_factory=dict_row) as cur:
        await cur.execute(
            """
            SELECT id, op_type, user_id, recipient_id, comment,
                   is_cancelled, cancelled_by_user_id, cancelled_at,
                   cancel_reason, created_at,
                   source_warehouse_id, target_warehouse_id
            FROM stock_operations
            WHERE id = %s
            """,
            (operation_id,),
        )
        return await cur.fetchone()


async def get_operation_with_items(conn: AsyncConnection, operation_id: int) -> dict | None:
    async with conn.cursor(row_factory=dict_row) as cur:
        await cur.execute(
            """
            SELECT id, op_type, user_id, recipient_id, comment,
                   is_cancelled, cancelled_by_user_id, cancelled_at,
                   cancel_reason, created_at,
                   source_warehouse_id, target_warehouse_id
            FROM stock_operations
            WHERE id = %s
            """,
            (operation_id,),
        )
        operation = await cur.fetchone()

    if operation is None:
        return None

    async with conn.cursor(row_factory=dict_row) as cur:
        await cur.execute(
            """
            SELECT id, operation_id, product_id, warehouse_id, qty_delta
            FROM stock_operation_items
            WHERE operation_id = %s
            ORDER BY id ASC
            """,
            (operation_id,),
        )
        operation["items"] = await cur.fetchall()

    return operation


async def cancel_operation(
    conn: AsyncConnection,
    operation_id: int,
    admin_user_id: int,
    cancel_reason: str,
) -> dict | None:
    async with conn.cursor(row_factory=dict_row) as cur:
        await cur.execute(
            """
            UPDATE stock_operations
            SET is_cancelled = TRUE,
                cancelled_by_user_id = %s,
                cancelled_at = NOW(),
                cancel_reason = %s
            WHERE id = %s
            RETURNING id, op_type, user_id, recipient_id, comment,
                      is_cancelled, cancelled_by_user_id, cancelled_at,
                      cancel_reason, created_at,
                      source_warehouse_id, target_warehouse_id
            """,
            (admin_user_id, cancel_reason, operation_id),
        )
        return await cur.fetchone()
