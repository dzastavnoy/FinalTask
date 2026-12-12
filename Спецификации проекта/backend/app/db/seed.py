from decimal import Decimal
from psycopg import AsyncConnection
from psycopg.rows import dict_row

from app.core.security import hash_password


async def seed_demo_data(conn: AsyncConnection) -> None:
    async with conn.transaction():
        async with conn.cursor(row_factory=dict_row) as cur:
            # 1. Пользователи (admin / admin123 и worker / worker123)
            users = [
                ("admin", hash_password("admin123"), "Администратор Склада", "admin"),
                ("worker", hash_password("worker123"), "Иванов И.И. (Кладовщик)", "worker"),
            ]
            for login, pwd_hash, full_name, role in users:
                await cur.execute(
                    """
                    INSERT INTO users (login, password_hash, full_name, role)
                    VALUES (%s, %s, %s, %s)
                    ON CONFLICT (login) DO NOTHING
                    """,
                    (login, pwd_hash, full_name, role),
                )

            # 2. Получатели (отделы/участки)
            await cur.execute("SELECT COUNT(*) AS cnt FROM recipients")
            if (await cur.fetchone())["cnt"] == 0:
                recipients = [
                    ("Отдел разработки", "IT"),
                    ("Сборочный цех №1", "Производство"),
                    ("Хозяйственная служба", "АХО"),
                ]
                for name, dept in recipients:
                    await cur.execute(
                        "INSERT INTO recipients (name, department) VALUES (%s, %s)",
                        (name, dept),
                    )

            # 3. Демо-товары со штрихкодами
            demo_products = [
                ("SKU-001", "4600000000014", "Ноутбук рабочий 15.6\"", "шт", Decimal("2"), Decimal("10")),
                ("SKU-002", "4600000000021", "Мышь беспроводная оптическая", "шт", Decimal("5"), Decimal("25")),
                ("SKU-003", "4600000000038", "Кабель патч-корд Cat6 3м", "шт", Decimal("15"), Decimal("50")),
                ("SKU-004", "4600000000045", "Бумага офисная А4 (500 л.)", "уп", Decimal("10"), Decimal("40")),
                ("SKU-005", "4600000000052", "Перчатки нитриловые (пара)", "пар", Decimal("20"), Decimal("100")),
                ("SKU-006", "4600000000069", "Термоэтикетка 58x40 (рулон)", "шт", Decimal("5"), Decimal("12")),
            ]

            created_items: list[tuple[int, Decimal]] = []
            for sku, barcode, name, unit, min_stock, init_qty in demo_products:
                await cur.execute(
                    """
                    INSERT INTO products (sku, barcode, name, unit, min_stock)
                    VALUES (%s, %s, %s, %s, %s)
                    ON CONFLICT (sku) DO NOTHING
                    RETURNING id
                    """,
                    (sku, barcode, name, unit, min_stock),
                )
                row = await cur.fetchone()
                if row is not None:
                    created_items.append((row["id"], init_qty))

            # 4. Начальный приходный документ (если товары были созданы впервые)
            if created_items:
                await cur.execute("SELECT id FROM users WHERE login = 'admin'")
                admin_id = (await cur.fetchone())["id"]

                await cur.execute(
                    """
                    INSERT INTO stock_operations (op_type, user_id, comment)
                    VALUES ('RECEIPT', %s, 'Начальный ввод демо-остатков')
                    RETURNING id
                    """,
                    (admin_id,),
                )
                op_id = (await cur.fetchone())["id"]

                for product_id, qty in sorted(created_items, key=lambda x: x[0]):
                    await cur.execute(
                        """
                        INSERT INTO stock_balances (product_id, quantity)
                        VALUES (%s, %s)
                        ON CONFLICT (product_id) DO UPDATE
                        SET quantity = stock_balances.quantity + EXCLUDED.quantity
                        """,
                        (product_id, qty),
                    )
                    await cur.execute(
                        """
                        INSERT INTO stock_operation_items (operation_id, product_id, qty_delta)
                        VALUES (%s, %s, %s)
                        """,
                        (op_id, product_id, qty),
                    )


