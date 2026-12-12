---
name: add-warehouse-operation
description: Пошаговый регламент добавления новой складской операции или бизнес-правила в Backend
---

# Навык: Добавление или изменение складской операции

Выполняй шаги строго по порядку:

1. **Сверка со SPEC.md**: проверь требования к типу операции (`op_type`), знаку количества, обязательности `recipient_id`, `comment` и правам доступа (`admin` или `worker`).
2. **Схема БД (`backend/migrations/`)**: если требуется новый тип операции или колонка, добавь новую SQL-миграцию `00X_*.sql` с `IF NOT EXISTS` и `CHECK`-ограничениями.
3. **Pydantic-схемы (`backend/app/schemas/`)**: опиши входную и выходную модели, используя `Decimal` для количества и валидаторы Pydantic v2.
4. **Репозиторий (`backend/app/repositories/`)**: напиши чистые параметризованные SQL-запросы (`%s`) с `row_factory=dict_row`. Не открывай внутри репозитория новую транзакцию.
5. **Сервисный слой (`backend/app/services/warehouse_service.py`)**:
   - Проверь активность пользователя и товара (`is_archived = FALSE`).
   - Отсортируй позиции по `product_id ASC`.
   - Выполни операции внутри единого блока `async with conn.transaction():`.
   - Обнови `stock_balances` атомарным `UPDATE ... WHERE (quantity + %s) >= 0 RETURNING quantity`.
6. **API-роутер (`backend/app/api/v1/`)**: подключи эндпоинт, навесь `Depends(get_current_user)` или `Depends(require_admin)`, преобразуй `WarehouseError` в `HTTPException(status_code=400)`.
7. **Тесты и линтер**: добавь позитивный и негативный кейсы в `backend/tests/test_operations.py` и запусти `ruff check . && pytest`.
