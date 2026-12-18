## Как была сделана миграция: v1 (один склад) → v2 (множество складов)

Миграция состояла из **одного SQL-файла** `003_add_warehouses.sql`, который применялся автоматически при старте бэкенда через `migrate.py`. Вот пошагово:

---

### 1. Создана таблица `warehouses`

```sql
CREATE TABLE warehouses (
    id         BIGSERIAL PRIMARY KEY,
    name       VARCHAR(128) NOT NULL UNIQUE,
    is_active  BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ
);
```

И вставлены 3 склада по умолчанию: «Основной склад», «Склад Юг», «Склад Север».

### 2. `stock_balances` — из одной записи → на каждый склад

- Добавлен столбец `warehouse_id BIGINT REFERENCES warehouses(id)`
- **Все существующие остатки перенесены** на склад с `id = 1`:
  ```sql
  UPDATE stock_balances SET warehouse_id = 1 WHERE warehouse_id IS NULL;
  ```
- `warehouse_id` сделан `NOT NULL`
- **Composite PK изменён**: вместо `(product_id)` → `(product_id, warehouse_id)`

### 3. `stock_operation_items` — привязка к складу

- Добавлен столбец `warehouse_id BIGINT REFERENCES warehouses(id)`
- **Unique constraint изменён**: вместо `(operation_id, product_id)` → `(operation_id, product_id, warehouse_id)`

### 4. `stock_operations` — новые поля для TRANSFER

- Добавлены `source_warehouse_id` и `target_warehouse_id`
- Таблицу **не удалось изменить через `ALTER`** — из-за `CHECK`-ограничения на `op_type` (нужно было добавить `TRANSFER`), поэтому:
  1. Создана временная таблица `stock_operations_tmp` с обновлённым `CHECK`
  2. Данные скопированы `INSERT ... SELECT`
  3. Старая таблица удалена, новая переименована

### 5. Python-код — все запросы стали aware warehouse

| Что изменилось | Было | Стало |
|---|---|---|
| `stock_balances` | `WHERE product_id = %s` | `WHERE product_id = %s AND warehouse_id = %s` |
| `stock_operation_items` | `(operation_id, product_id)` | `(operation_id, product_id, warehouse_id)` |
| Создание товара | 1 запись баланса | Цикл по всем складам |
| TRANSFER | не было | Уменьшение на source + увеличение на target |
| Типы количества | `Decimal` | `INT` |

### 6. Новый функционал, добавленный заодно

- **`warehouse_repo.py`** — CRUD складов, баланс по складу/товару
- **`report_repo.py`** — отчёты по приёмке, выдаче, остаткам (все JOIN с `warehouses`)
- **`report_service.py`** — логика формирования отчётов
- **`warehouse_service.py`** — валидация складов, логика TRANSFER (двойное обновление баланса)

---

### Ключевой момент миграции данных

Все существующие данные из v1 (остатки, операции, позиции) **сохранились и стали привязаны к складу с `id = 1`** («Основной склад»). Это значит, что все старые операции автоматически «принадлежат» главному складу, и ничего не потерялось.
