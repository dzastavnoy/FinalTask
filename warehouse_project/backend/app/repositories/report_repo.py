from psycopg import AsyncConnection
from psycopg.rows import dict_row


async def get_receipts_for_month(conn: AsyncConnection, year: int, month: int) -> list[dict]:
    """Отчет по приемке товаров за указанный месяц."""
    async with conn.cursor(row_factory=dict_row) as cur:
        await cur.execute(
            """
            SELECT
                so.id AS operation_id,
                to_char(so.created_at, 'YYYY-MM-DD') AS operation_date,
                w.name AS warehouse_name,
                p.name AS product_name,
                p.sku,
                p.unit,
                soi.qty_delta AS quantity,
                so.comment
            FROM stock_operations so
            JOIN stock_operation_items soi ON soi.operation_id = so.id
            JOIN products p ON p.id = soi.product_id
            JOIN warehouses w ON w.id = soi.warehouse_id
            WHERE so.op_type = 'RECEIPT'
              AND EXTRACT(YEAR FROM so.created_at) = %s
              AND EXTRACT(MONTH FROM so.created_at) = %s
            ORDER BY so.created_at DESC, w.name, p.name
            """,
            (year, month),
        )
        return await cur.fetchall()


async def get_issues_for_month(conn: AsyncConnection, year: int, month: int) -> list[dict]:
    """Отчет по выдаче товаров за указанный месяц."""
    async with conn.cursor(row_factory=dict_row) as cur:
        await cur.execute(
            """
            SELECT
                so.id AS operation_id,
                to_char(so.created_at, 'YYYY-MM-DD') AS operation_date,
                w.name AS warehouse_name,
                p.name AS product_name,
                p.sku,
                p.unit,
                soi.qty_delta AS quantity,
                r.name AS recipient_name,
                so.comment
            FROM stock_operations so
            JOIN stock_operation_items soi ON soi.operation_id = so.id
            JOIN products p ON p.id = soi.product_id
            JOIN warehouses w ON w.id = soi.warehouse_id
            LEFT JOIN recipients r ON r.id = so.recipient_id
            WHERE so.op_type = 'ISSUE'
              AND EXTRACT(YEAR FROM so.created_at) = %s
              AND EXTRACT(MONTH FROM so.created_at) = %s
            ORDER BY so.created_at DESC, w.name, p.name
            """,
            (year, month),
        )
        return await cur.fetchall()


async def get_stock_balances(conn: AsyncConnection) -> list[dict]:
    """Остатки товаров по складам."""
    async with conn.cursor(row_factory=dict_row) as cur:
        await cur.execute(
            """
            SELECT
                w.name AS warehouse_name,
                p.id AS product_id,
                p.name AS product_name,
                p.sku,
                p.unit,
                sb.quantity
            FROM stock_balances sb
            JOIN products p ON p.id = sb.product_id
            JOIN warehouses w ON w.id = sb.warehouse_id
            WHERE sb.quantity > 0
            ORDER BY w.name, p.name
            """
        )
        return await cur.fetchall()
