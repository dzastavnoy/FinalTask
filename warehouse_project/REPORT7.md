# REPORT7.md — Восстановление БД и исправление типов данных

## Дата: 2026-12-16

## Цель сессии

Восстановление базы данных после accidental DROP TABLE, исправление типов данных с дробных на целочисленные, настройка event loop для Windows.

---

## Ход сессии

### 1. Запрос статуса проекта

**Пользователь:** "What did we done so far?"

**Результат:** Получен полный обзор выполненных работ:
- Реализованы склады (3 демо-склада, composite PK)
- Операция TRANSFER (перемещение между складами)
- Целочисленные количества (backend + frontend)
- Dropdown для выбора учётной записи на LoginPage
- Обязательный склад для RECEIPT/ISSUE с проверкой остатков
- Тесты для складов и TRANSFER

### 2. Критическая проблема: таблицы БД отсутствуют

**Пользователь:** "таблиц в БД нет. Создай таблицы с учетом нескольких складов, и заполни тестовыми данными."

**Проблема:** База данных `warehouse` пуста — все таблицы были удалены.

---

## Проблемы и исправления

### Проблема 1: ProactorEventLoop на Windows + psycopg_pool

**Симптом:**
```
Psycopg cannot use the 'ProactorEventLoop' to run in async mode.
Please use a compatible event loop, for instance by running
'asyncio.run(..., loop_factory=asyncio.SelectorEventLoop(selectors.SelectSelector()))'
```

**Причина:** Python 3.14 на Windows по умолчанию использует `ProactorEventLoop`, который не поддерживается `psycopg_pool`.

**Исправление:** Добавлен `WindowsSelectorEventLoopPolicy` в `restore_db.py`:

```python
import os
import asyncio

if os.name == "nt":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
```

**Файлы изменены:**
- `backend/restore_db.py` — добавлена настройка event loop
- `backend/verify_db.py` — создан для проверки БД
- `backend/reset_and_restore.py` — создан скрипт полного сброса

---

### Проблема 2: CASCADE dependency при миграции 003

**Симптом:**
```
psycopg.errors.DependentObjectsStillExist: cannot drop table stock_operations
because other objects depend on it.
DETAIL: constraint stock_operation_items_operation_id_fkey on table
stock_operation_items depends on table stock_operations
```

**Причина:** В миграции 003 создаётся `stock_operations_tmp` и удаляется старая `stock_operations`, но FK `stock_operation_items.operation_id → stock_operations.id` мешает удалению.

**Исправление:**
1. Добавлен `CASCADE` к `DROP TABLE stock_operations`
2. После переименования восстановлен FK-ограничение:

```sql
DROP TABLE stock_operations CASCADE;
ALTER TABLE stock_operations_tmp RENAME TO stock_operations;

ALTER TABLE stock_operation_items
    ADD CONSTRAINT stock_operation_items_operation_id_fkey
    FOREIGN KEY (operation_id) REFERENCES stock_operations (id) ON DELETE CASCADE;
```

**Файл изменён:**
- `backend/migrations/003_add_warehouses.sql`

---

### Проблема 3: UnicodeEncodeError с символами ✓

**Симптом:**
```
UnicodeEncodeError: 'charmap' codec can't encode character '\u2713'
```

**Причина:** Символ `✓` (U+2713) не поддерживается в кодировке cp1251 (Windows-1251), используемой PowerShell по умолчанию.

**Исправление:** Заменены Unicode-символы на ASCII:
- `✓` → `[OK]`

**Файлы изменены:**
- `backend/restore_db.py` — заменены все `✓` на `[OK]`

---

### Проблема 4: Дробные остатки вместо целых

**Симптом:**
```
Ноутбук рабочий 15.6" | Основной склад | Decimal('3.333')
Мышь беспроводная    | Основной склад | Decimal('8.333')
```

**Причина:** В seed.py использовалось деление `qty / len(warehouse_ids)` → `Decimal(10) / 3 = 3.333`.

**Исправление:**
1. Изменены типы в миграции 001: `NUMERIC(12, 3)` → `INT`
2. Изменён seed.py на целочисленное распределение:

```python
qty_int = int(qty)
base_qty = qty_int // len(warehouse_ids)
remainder = qty_int - base_qty * len(warehouse_ids)
for idx, wh_id in enumerate(warehouse_ids):
    qty_per_wh = base_qty + (1 if idx < remainder else 0)
```

**Файлы изменены:**
- `backend/migrations/001_init.sql` — `quantity INT`, `qty_delta INT`, `min_stock INT`
- `backend/app/db/seed.py` — целочисленное распределение остатков

---

### Проблема 5: Неполная перераспределение остатков

**Симптом:** Кабель Cat6: 17 + 16 + 16 = 49 вместо 50.

**Причина:** `remainder` распределялся только на первый склад (`idx == 0`), а не на первые `remainder` складов.

**Исправление:**
```python
qty_per_wh = base_qty + (1 if idx < remainder else 0)
```

---

## Итоговый результат

### Скрипт полного сброса

**Файл:** `backend/reset_and_restore.py`

Синхронный скрипт (без asyncio), который:
1. Подключается к `postgres` для DROP/CREATE базы
2. Применяет все миграции (001, 002, 003)
3. Загружает демо-данные синхронно

### Восстановленная база данных

**Склады (3):**
| ID | Название |
|---|---|
| 1 | Основной склад |
| 2 | Склад Юг |
| 3 | Склад Север |

**Пользователи (2):**
| Логин | Роль |
|---|---|
| admin | admin |
| worker | worker |

**Товары с остатками по складам (целые числа):**

| Товар | Основной | Юг | Север | Итого |
|---|---|---|---|---|
| Ноутбук 15.6" | 4 | 3 | 3 | 10 |
| Мышь беспроводная | 9 | 8 | 8 | 25 |
| Кабель Cat6 3м | 17 | 17 | 16 | 50 |
| Бумага А4 | 14 | 13 | 13 | 40 |
| Перчатки нитриловые | 34 | 33 | 33 | 100 |
| Термоэтикетка | 4 | 4 | 4 | 12 |

### Схема БД

```
users (id, login, password_hash, full_name, role, is_active, created_at)
products (id, sku UNIQUE, barcode UNIQUE, name, unit, min_stock INT, is_archived, created_at)
recipients (id, name, department, is_active)
warehouses (id, name UNIQUE, is_active, created_at)
stock_balances (product_id, warehouse_id, quantity INT) — composite PK
stock_operations (id, op_type, user_id, recipient_id, comment,
    source_warehouse_id, target_warehouse_id, is_cancelled,
    cancelled_by_user_id, cancelled_at, cancel_reason, created_at,
    client_operation_id UNIQUE)
stock_operation_items (id, operation_id, product_id, warehouse_id, qty_delta INT)
```

---

## Файлы, изменённые в сессии

| Файл | Действие | Описание |
|---|---|---|
| `backend/restore_db.py` | Изменён | Добавлен WindowsSelectorEventLoopPolicy, заменены ✓ на [OK] |
| `backend/migrations/003_add_warehouses.sql` | Изменён | Добавлен CASCADE, восстановлен FK |
| `backend/migrations/001_init.sql` | Изменён | NUMERIC → INT для quantity, qty_delta, min_stock |
| `backend/app/db/seed.py` | Изменён | Целочисленное распределение остатков |
| `backend/reset_and_restore.py` | **Создан** | Синхронный скрипт полного сброса и восстановления |
| `backend/verify_db.py` | **Создан** | Скрипт проверки содержимого БД |
| `REPORT.md` | Обновлён | Добавлены теги v3, v4 |

---

## Команды для восстановления БД

```bash
cd warehouse_project/backend
.venv\Scripts\python.exe reset_and_restore.py
```

---

## Замечания

1. **Python 3.14 + Windows:** `WindowsSelectorEventLoopPolicy` помечен как deprecated и будет удалён в Python 3.16. Необходимо следить за обновлением зависимостей.
2. **Кодировка PowerShell:** Избегать Unicode-символов (✓, ✗, →) в выводе — использовать ASCII-эквиваленты.
3. **Целочисленные остатки:** При распределении `N` единиц на `M` складов остаток `N % M` распределяется поровну между первыми `N % M` складами.
