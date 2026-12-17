from decimal import Decimal

from psycopg import AsyncConnection
from psycopg.rows import dict_row


async def get_all_products(conn: AsyncConnection, archived: bool = False) -> list[dict]:
    async with conn.cursor(row_factory=dict_row) as cur:
        if archived:
            await cur.execute(
                "SELECT id, sku, barcode, name, unit, min_stock, is_archived, created_at "
                "FROM products WHERE is_archived = TRUE ORDER BY id ASC"
            )
        else:
            await cur.execute(
                "SELECT id, sku, barcode, name, unit, min_stock, is_archived, created_at "
                "FROM products WHERE is_archived = FALSE ORDER BY id ASC"
            )
        return await cur.fetchall()


async def get_product_by_id(conn: AsyncConnection, product_id: int) -> dict | None:
    async with conn.cursor(row_factory=dict_row) as cur:
        await cur.execute(
            "SELECT id, sku, barcode, name, unit, min_stock, is_archived, created_at "
            "FROM products WHERE id = %s",
            (product_id,),
        )
        return await cur.fetchone()


async def get_product_by_barcode(conn: AsyncConnection, barcode: str) -> dict | None:
    async with conn.cursor(row_factory=dict_row) as cur:
        await cur.execute(
            "SELECT id, sku, barcode, name, unit, min_stock, is_archived, created_at "
            "FROM products WHERE barcode = %s",
            (barcode,),
        )
        return await cur.fetchone()


async def search_products(conn: AsyncConnection, query: str) -> list[dict]:
    async with conn.cursor(row_factory=dict_row) as cur:
        await cur.execute(
            """
            SELECT id, sku, barcode, name, unit, min_stock, is_archived, created_at
            FROM products
            WHERE is_archived = FALSE
              AND (name ILIKE %s OR sku ILIKE %s OR barcode ILIKE %s)
            ORDER BY id ASC
            """,
            (f"%{query}%", f"%{query}%", f"%{query}%"),
        )
        return await cur.fetchall()


async def create_product(
    conn: AsyncConnection,
    *,
    sku: str,
    barcode: str | None,
    name: str,
    unit: str,
    min_stock: Decimal,
) -> dict:
    async with conn.cursor(row_factory=dict_row) as cur:
        # Создаём товар
        await cur.execute(
            """
            INSERT INTO products (sku, barcode, name, unit, min_stock)
            VALUES (%s, %s, %s, %s, %s)
            RETURNING id, sku, barcode, name, unit, min_stock, is_archived, created_at
            """,
            (sku, barcode, name, unit, min_stock),
        )
        product = await cur.fetchone()

        # Авто-создаём записи в stock_balances для всех складов
        await cur.execute(
            "SELECT id FROM warehouses WHERE is_active = TRUE"
        )
        warehouses = await cur.fetchall()
        for wh in warehouses:
            await cur.execute(
                """
                INSERT INTO stock_balances (product_id, warehouse_id, quantity)
                VALUES (%s, %s, 0)
                ON CONFLICT (product_id, warehouse_id) DO NOTHING
                """,
                (product["id"], wh["id"]),
            )

    return product


async def update_product(
    conn: AsyncConnection,
    product_id: int,
    *,
    name: str | None = None,
    unit: str | None = None,
    min_stock: Decimal | None = None,
    barcode: str | None = None,
) -> dict | None:
    async with conn.cursor(row_factory=dict_row) as cur:
        await cur.execute(
            """
            UPDATE products
            SET name = COALESCE(%s, name),
                unit = COALESCE(%s, unit),
                min_stock = COALESCE(%s, min_stock),
                barcode = COALESCE(%s, barcode)
            WHERE id = %s
            RETURNING id, sku, barcode, name, unit, min_stock, is_archived, created_at
            """,
            (name, unit, min_stock, barcode, product_id),
        )
        return await cur.fetchone()


async def archive_product(conn: AsyncConnection, product_id: int) -> dict | None:
    async with conn.cursor(row_factory=dict_row) as cur:
        await cur.execute(
            """
            UPDATE products SET is_archived = TRUE WHERE id = %s
            RETURNING id, sku, barcode, name, unit, min_stock, is_archived, created_at
            """,
            (product_id,),
        )
        return await cur.fetchone()
