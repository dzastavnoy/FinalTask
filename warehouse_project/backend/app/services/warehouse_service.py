from typing import Literal

from psycopg import AsyncConnection
from psycopg.rows import dict_row
from pydantic import BaseModel

OpType = Literal["RECEIPT", "ISSUE", "RETURN", "WRITEOFF", "ADJUSTMENT", "TRANSFER"]


class WarehouseError(Exception):
    """Бизнес-ошибка складского учёта (переводится в HTTP 400)."""


class OperationItemIn(BaseModel):
    product_id: int
    quantity: int


async def execute_stock_operation(
    conn: AsyncConnection,
    *,
    op_type: OpType,
    user_id: int,
    items: list[OperationItemIn],
    recipient_id: int | None = None,
    comment: str | None = None,
    client_operation_id: str | None = None,
    warehouse_id: int | None = None,
    source_warehouse_id: int | None = None,
    target_warehouse_id: int | None = None,
) -> int:
    """Проводит складскую операцию в единой транзакции с соблюдением всех инвариантов.

    Для обычных операций (RECEIPT, ISSUE, RETURN, WRITEOFF, ADJUSTMENT):
        - warehouse_id обязателен
    Для операции TRANSFER:
        - source_warehouse_id и target_warehouse_id обязательны и должны различаться
    """
    if not items:
        raise WarehouseError("Документ должен содержать хотя бы одну товарную позицию")

    product_ids = [item.product_id for item in items]
    if len(product_ids) != len(set(product_ids)):
        raise WarehouseError("Дублирование товаров в рамках одного документа запрещено")

    normalized_comment = comment.strip() if comment else None
    _validate_operation_header(op_type, recipient_id, normalized_comment)

    # Валидация складов
    if op_type == "TRANSFER":
        if source_warehouse_id is None or target_warehouse_id is None:
            raise WarehouseError("Для операции TRANSFER необходимо указать source_warehouse_id и target_warehouse_id")
        if source_warehouse_id == target_warehouse_id:
            raise WarehouseError("Перемещение на тот же склад запрещено")
    else:
        if warehouse_id is None:
            raise WarehouseError(f"Для операции {op_type} необходимо указать warehouse_id")

    # Сортируем позиции по возрастанию product_id для исключения Deadlock
    sorted_items = sorted(items, key=lambda x: x.product_id)

    async with conn.transaction():
        async with conn.cursor(row_factory=dict_row) as cur:
            # 0. Проверка идемпотентности по client_operation_id
            if client_operation_id is not None:
                await cur.execute(
                    """
                    SELECT id, is_cancelled
                    FROM stock_operations
                    WHERE client_operation_id = %s
                    """,
                    (client_operation_id,),
                )
                existing = await cur.fetchone()
                if existing is not None:
                    if existing["is_cancelled"]:
                        raise WarehouseError(
                            "Повтор отменённой операции с тем же client_operation_id запрещён"
                        )
                    return existing["id"]

            # 1. Проверяем активность пользователя
            await cur.execute(
                "SELECT is_active FROM users WHERE id = %s",
                (user_id,),
            )
            user_row = await cur.fetchone()
            if user_row is None or not user_row["is_active"]:
                raise WarehouseError("Пользователь не найден или деактивирован")

            # 2. Проверяем получателя (если указан)
            if recipient_id is not None:
                await cur.execute(
                    "SELECT is_active FROM recipients WHERE id = %s",
                    (recipient_id,),
                )
                recipient_row = await cur.fetchone()
                if recipient_row is None:
                    raise WarehouseError(f"Получатель id={recipient_id} не найден")
                if op_type == "ISSUE" and not recipient_row["is_active"]:
                    raise WarehouseError("Выдача деактивированному получателю запрещена")

            # 3. Проверяем существование и неархивность всех товаров
            sorted_ids = [item.product_id for item in sorted_items]
            await cur.execute(
                """
                SELECT id, is_archived
                FROM products
                WHERE id = ANY(%s)
                ORDER BY id ASC
                FOR SHARE
                """,
                (sorted_ids,),
            )
            found_products = {row["id"]: row for row in await cur.fetchall()}

            if len(found_products) != len(sorted_ids):
                missing = set(sorted_ids) - set(found_products.keys())
                raise WarehouseError(f"Товары не найдены: {sorted(missing)}")

            archived_ids = [pid for pid, row in found_products.items() if row["is_archived"]]
            if archived_ids:
                raise WarehouseError(
                    f"Операции по архивным товарам запрещены (product_id={archived_ids})"
                )

            # 4. Проверка складов
            if op_type == "TRANSFER":
                for wh_id in (source_warehouse_id, target_warehouse_id):
                    await cur.execute(
                        "SELECT id, is_active FROM warehouses WHERE id = %s",
                        (wh_id,),
                    )
                    wh_row = await cur.fetchone()
                    if wh_row is None or not wh_row["is_active"]:
                        raise WarehouseError(f"Склад id={wh_id} не найден или деактивирован")
            else:
                await cur.execute(
                    "SELECT id, is_active FROM warehouses WHERE id = %s",
                    (warehouse_id,),
                )
                wh_row = await cur.fetchone()
                if wh_row is None or not wh_row["is_active"]:
                    raise WarehouseError(f"Склад id={warehouse_id} не найден или деактивирован")

            # 5. Проверка достаточности остатков
            if op_type == "TRANSFER":
                # Для TRANSFER проверяем только на складе-источнике
                for item in sorted_items:
                    delta = _calculate_delta(op_type, item.quantity)
                    if delta < 0:
                        await cur.execute(
                            """
                            SELECT quantity
                            FROM stock_balances
                            WHERE product_id = %s AND warehouse_id = %s
                            """,
                            (item.product_id, source_warehouse_id),
                        )
                        balance_row = await cur.fetchone()
                        current_balance = int(balance_row["quantity"]) if balance_row else 0
                        if current_balance < item.quantity:
                            raise WarehouseError(
                                f"Недостаточно товара на складе {source_warehouse_id}: "
                                f"«{item.product_id}» — запрошено {item.quantity}, "
                                f"доступно {current_balance}"
                            )
            else:
                # Для обычных операций проверяем на warehouse_id
                for item in sorted_items:
                    delta = _calculate_delta(op_type, item.quantity)
                    if delta < 0:
                        await cur.execute(
                            """
                            SELECT quantity
                            FROM stock_balances
                            WHERE product_id = %s AND warehouse_id = %s
                            """,
                            (item.product_id, warehouse_id),
                        )
                        balance_row = await cur.fetchone()
                        current_balance = int(balance_row["quantity"]) if balance_row else 0
                        if current_balance < item.quantity:
                            raise WarehouseError(
                                f"Недостаточно товара на складе: «{item.product_id}» — "
                                f"запрошено {item.quantity}, доступно {current_balance}"
                            )

            # 6. Создаём шапку документа
            await cur.execute(
                """
                INSERT INTO stock_operations (op_type, user_id, recipient_id, comment,
                                              client_operation_id, source_warehouse_id,
                                              target_warehouse_id)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                RETURNING id
                """,
                (op_type, user_id, recipient_id, normalized_comment,
                 client_operation_id, source_warehouse_id, target_warehouse_id),
            )
            operation_id: int = (await cur.fetchone())["id"]

            # 7. Обновляем остатки и пишем строки движения
            if op_type == "TRANSFER":
                # Перемещение: уменьшаем на источнике, увеличиваем на получателе
                for item in sorted_items:
                    qty = item.quantity

                    # Уменьшаем на складе-источнике
                    await cur.execute(
                        """
                        UPDATE stock_balances
                        SET quantity = quantity - %s,
                            updated_at = NOW()
                        WHERE product_id = %s AND warehouse_id = %s
                          AND (quantity - %s) >= 0
                        RETURNING quantity
                        """,
                        (qty, item.product_id, source_warehouse_id, qty),
                    )
                    if await cur.fetchone() is None:
                        raise WarehouseError(
                            f"Недостаточно товара на складе-источнике (product_id={item.product_id})"
                        )

                    # Увеличиваем на складе-получателе
                    await cur.execute(
                        """
                        INSERT INTO stock_balances (product_id, warehouse_id, quantity)
                        VALUES (%s, %s, 0)
                        ON CONFLICT (product_id, warehouse_id) DO NOTHING
                        """,
                        (item.product_id, target_warehouse_id),
                    )

                    await cur.execute(
                        """
                        UPDATE stock_balances
                        SET quantity = quantity + %s,
                            updated_at = NOW()
                        WHERE product_id = %s AND warehouse_id = %s
                        RETURNING quantity
                        """,
                        (qty, item.product_id, target_warehouse_id),
                    )

                    # Запись на складе-источнике (отрицательная дельта)
                    await cur.execute(
                        """
                        INSERT INTO stock_operation_items (operation_id, product_id, warehouse_id, qty_delta)
                        VALUES (%s, %s, %s, %s)
                        """,
                        (operation_id, item.product_id, source_warehouse_id, -qty),
                    )

                    # Запись на складе-получателе (положительная дельта)
                    await cur.execute(
                        """
                        INSERT INTO stock_operation_items (operation_id, product_id, warehouse_id, qty_delta)
                        VALUES (%s, %s, %s, %s)
                        """,
                        (operation_id, item.product_id, target_warehouse_id, qty),
                    )
            else:
                # Обычные операции: один склад
                for item in sorted_items:
                    delta = _calculate_delta(op_type, item.quantity)

                    await cur.execute(
                        """
                        INSERT INTO stock_balances (product_id, warehouse_id, quantity)
                        VALUES (%s, %s, 0)
                        ON CONFLICT (product_id, warehouse_id) DO NOTHING
                        """,
                        (item.product_id, warehouse_id),
                    )

                    await cur.execute(
                        """
                        UPDATE stock_balances
                        SET quantity = quantity + %s,
                            updated_at = NOW()
                        WHERE product_id = %s AND warehouse_id = %s
                          AND (quantity + %s) >= 0
                        RETURNING quantity
                        """,
                        (delta, item.product_id, warehouse_id, delta),
                    )
                    if await cur.fetchone() is None:
                        raise WarehouseError(
                            f"Недостаточно товара на складе (product_id={item.product_id})"
                        )

                    await cur.execute(
                        """
                        INSERT INTO stock_operation_items (operation_id, product_id, warehouse_id, qty_delta)
                        VALUES (%s, %s, %s, %s)
                        """,
                        (operation_id, item.product_id, warehouse_id, delta),
                    )

    return operation_id


async def cancel_stock_operation(
    conn: AsyncConnection,
    *,
    operation_id: int,
    admin_user_id: int,
    cancel_reason: str,
) -> None:
    """Сторнирование (отмена) операции администратором с откатом остатков."""
    reason = cancel_reason.strip()
    if not reason:
        raise WarehouseError("При отмене операции необходимо указать причину (cancel_reason)")

    async with conn.transaction():
        async with conn.cursor(row_factory=dict_row) as cur:
            # 1. Проверяем права и активность администратора
            await cur.execute(
                "SELECT role, is_active FROM users WHERE id = %s",
                (admin_user_id,),
            )
            admin_row = await cur.fetchone()
            if admin_row is None or not admin_row["is_active"] or admin_row["role"] != "admin":
                raise WarehouseError("Отмена операций доступна только активному администратору")

            # 2. Блокируем шапку операции
            await cur.execute(
                """
                SELECT id, op_type, is_cancelled, source_warehouse_id, target_warehouse_id
                FROM stock_operations
                WHERE id = %s
                FOR UPDATE
                """,
                (operation_id,),
            )
            op_row = await cur.fetchone()
            if op_row is None:
                raise WarehouseError(f"Операция id={operation_id} не найдена")
            if op_row["is_cancelled"]:
                raise WarehouseError("Операция уже была отменена ранее")

            op_type = op_row["op_type"]

            # 3. Загружаем позиции в порядке возрастания product_id
            await cur.execute(
                """
                SELECT product_id, warehouse_id, qty_delta
                FROM stock_operation_items
                WHERE operation_id = %s
                ORDER BY product_id ASC, warehouse_id ASC
                """,
                (operation_id,),
            )
            items = await cur.fetchall()

            # 4. Откатываем изменения остатков
            for item in items:
                reverse_delta = -item["qty_delta"]
                await cur.execute(
                    """
                    UPDATE stock_balances
                    SET quantity = quantity + %s,
                        updated_at = NOW()
                    WHERE product_id = %s AND warehouse_id = %s
                      AND (quantity + %s) >= 0
                    RETURNING quantity
                    """,
                    (reverse_delta, item["product_id"], item["warehouse_id"], reverse_delta),
                )
                if await cur.fetchone() is None:
                    raise WarehouseError(
                        f"Невозможно отменить операцию: товар (id={item['product_id']}) "
                        f"на складе {item['warehouse_id']} уже израсходован"
                    )

            # 5. Фиксируем сторнирование
            await cur.execute(
                """
                UPDATE stock_operations
                SET is_cancelled = TRUE,
                    cancelled_by_user_id = %s,
                    cancelled_at = NOW(),
                    cancel_reason = %s
                WHERE id = %s
                """,
                (admin_user_id, reason, operation_id),
            )


def _validate_operation_header(
    op_type: OpType,
    recipient_id: int | None,
    comment: str | None,
) -> None:
    if op_type in ("ISSUE", "RETURN") and recipient_id is None:
        raise WarehouseError(f"Для операции {op_type} необходимо указать получателя")

    if op_type in ("RECEIPT", "WRITEOFF", "ADJUSTMENT") and recipient_id is not None:
        raise WarehouseError(f"Для операции {op_type} получатель не указывается")

    if op_type in ("WRITEOFF", "ADJUSTMENT") and not comment:
        raise WarehouseError(f"Для операции {op_type} обязателен комментарий с указанием причины")


def _calculate_delta(op_type: OpType, qty: int) -> int:
    if op_type in ("RECEIPT", "RETURN"):
        if qty <= 0:
            raise WarehouseError(f"Количество для операции {op_type} должно быть больше 0")
        return qty

    if op_type in ("ISSUE", "WRITEOFF"):
        if qty <= 0:
            raise WarehouseError(f"Количество для операции {op_type} должно быть больше 0")
        return -qty

    # TRANSFER: дельта зависит от склада
    if qty <= 0:
        raise WarehouseError(f"Количество для операции {op_type} должно быть больше 0")
    return qty
