---
description: Бизнес-ограничения складских операций, блокировок и RBAC
alwaysApply: true
---

# Бизнес-инварианты склада

1. **Сортировка перед блокировкой**: перед любым изменением `stock_balances` сортируй позиции по `product_id` по возрастанию (`sorted(items, key=lambda x: x.product_id)`), чтобы исключить Deadlock.
2. **Атомарное списание**: проверяй достаточность остатка непосредственно в `UPDATE stock_balances ... WHERE product_id = %s AND (quantity + %s) >= 0 RETURNING quantity`. Если вернулся `None` — выбрасывай `WarehouseError` с откатом всей транзакции.
3. **Валидация типов операций**:
   - `RECEIPT` и `RETURN`: `quantity > 0`.
   - `ISSUE` и `WRITEOFF`: `quantity > 0`, дельта отрицательная.
   - `ISSUE` и `RETURN`: `recipient_id` обязателен; для `ISSUE` получатель должен иметь `is_active = TRUE`.
   - `WRITEOFF` и `ADJUSTMENT`: непустой `comment` обязателен.
   - Операции по архивным товарам (`is_archived = TRUE`) запрещены.
4. **Неизменяемость истории**: не пиши `DELETE` для `stock_operations` и `stock_operation_items`. Отмена операции доступна только роли `admin` с обязательным `cancel_reason`.
