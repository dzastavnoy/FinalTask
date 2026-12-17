from decimal import Decimal

from psycopg import AsyncConnection
from psycopg.rows import dict_row


async def get_all_warehouses(conn: AsyncConnection) -> list[dict]:
    async with conn.cursor(row_factory=dict_row) as cur:
        await cur.execute(
            "SELECT id, name, is_active, created_at FROM warehouses ORDER BY id ASC"
        )
        return await cur.fetchall()


async def get_warehouse_by_id(conn: AsyncConnection, warehouse_id: int) -> dict | None:
    async with conn.cursor(row_factory=dict_row) as cur:
        await cur.execute(
            "SELECT id, name, is_active, created_at FROM warehouses WHERE id = %s",
            (warehouse_id,),
        )
        return await cur.fetchone()


async def create_warehouse(
    conn: AsyncConnection,
    *,
    name: str,
) -> dict:
    async with conn.cursor(row_factory=dict_row) as cur:
        await cur.execute(
            """
            INSERT INTO warehouses (name)
            VALUES (%s)
            RETURNING id, name, is_active, created_at
            """,
            (name,),
        )
        return await cur.fetchone()


async def update_warehouse(
    conn: AsyncConnection,
    warehouse_id: int,
    *,
    name: str | None = None,
    is_active: bool | None = None,
) -> dict | None:
    async with conn.cursor(row_factory=dict_row) as cur:
        await cur.execute(
            """
            UPDATE warehouses
            SET name = COALESCE(%s, name),
                is_active = COALESCE(%s, is_active)
            WHERE id = %s
            RETURNING id, name, is_active, created_at
            """,
            (name, is_active, warehouse_id),
        )
        return await cur.fetchone()


async def get_product_balances_for_warehouse(
    conn: AsyncConnection,
    warehouse_id: int,
) -> list[dict]:
    """Возвращает остатки всех товаров на указанном складе."""
    async with conn.cursor(row_factory=dict_row) as cur:
        await cur.execute(
            """
            SELECT p.id AS product_id, p.name AS product_name,
                   w.id AS warehouse_id, w.name AS warehouse_name,
                   sb.quantity
            FROM stock_balances sb
            JOIN products p ON p.id = sb.product_id
            JOIN warehouses w ON w.id = sb.warehouse_id
            WHERE sb.warehouse_id = %s
            ORDER BY p.name ASC
            """,
            (warehouse_id,),
        )
        return await cur.fetchall()


async def get_product_balances_for_product(
    conn: AsyncConnection,
    product_id: int,
) -> list[dict]:
    """Возвращает остатки товара на всех складах."""
    async with conn.cursor(row_factory=dict_row) as cur:
        await cur.execute(
            """
            SELECT p.id AS product_id, p.name AS product_name,
                   w.id AS warehouse_id, w.name AS warehouse_name,
                   sb.quantity
            FROM stock_balances sb
            JOIN products p ON p.id = sb.product_id
            JOIN warehouses w ON w.id = sb.warehouse_id
            WHERE sb.product_id = %s
            ORDER BY w.name ASC
            """,
            (product_id,),
        )
        return await cur.fetchall()


async def get_balance(
    conn: AsyncConnection,
    product_id: int,
    warehouse_id: int,
) -> Decimal | None:
    """Возвращает остаток товара на складе, или None если нет записи."""
    async with conn.cursor(row_factory=dict_row) as cur:
        await cur.execute(
            """
            SELECT quantity FROM stock_balances
            WHERE product_id = %s AND warehouse_id = %s
            """,
            (product_id, warehouse_id),
        )
        row = await cur.fetchone()
        return row["quantity"] if row else None
