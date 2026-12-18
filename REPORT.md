# Отчёт: Проверка страницы авторизации — Warehouse Project

## 1. Инициальное состояние

### Найденные проблемы

1. **Дублирование логики логина на фронтенде** — `api.ts` содержит `api.login()`, но `AuthContext.tsx` делал `fetch()` напрямую. Два разных обработчика ошибок.

2. **Backend не использует Pydantic schema** — `LoginRequest` определён в `schemas/auth.py`, но endpoint принимал `body: dict`. Нет валидации `min_length`/`max_length`.

3. **Нет валидации JWT payload** — `AuthContext.tsx` создавал `User` из `payload.sub`, `payload.login`, `payload.role` без проверки на `undefined`. Повреждённый токен ломал авторизацию.

4. **logout вызывал полный рефреш** — `window.location.href = "/login"` вместо навигации через `react-router-dom`.

5. **Нет rate limiting** — на endpoint входа можно бесконечно подбирать пароль.

6. **Frontend не подключался к бэкенду** — `vite.config.ts` проксировал на `localhost:8000`, но бэкенд запущен только в Docker.

7. **Токен не передавался на запросы** — после успешного логина последующие запросы к API (например `GET /api/v1/operations`) возвращали 401 Unauthorized.

---

## 2. Выполненные исправления

### Backend — `app/api/v1/auth.py`

| До | После |
|---|---|
| `body: dict` | `body: LoginRequest` (Pydantic schema) |
| `return {"access_token": token, "token_type": "bearer"}` | `return TokenResponse(access_token=token)` |
| Нет проверки | Rate limiting: 10 попыток/IP за 60 сек |
| `HTTP 429 Too Many Requests` при превышении | |

**Добавлено:**
- `import time`, `defaultdict` для rate limiting
- `_check_rate_limit(ip)` — проверка лимита
- `_record_attempt(ip)` — запись неудачной попытки
- `response_model=TokenResponse`
- Убраны неиспользуемые импорты

### Frontend — `AuthContext.tsx`

| До | После |
|---|---|
| Прямой `fetch()` к API | `api.login()` |
| Нет валидации JWT | `parseJwtPayload()` с проверкой обязательных полей |
| `window.location.href = "/login"` | `navigate("/login", { replace: true })` |
| Нет логирования | `console.log/error` для отладки |

**Добавлено:**
- Импорт `useNavigate` из `react-router-dom`
- Импорт `api` из `./api`
- Функция `decodeJwtPayload(token)` — декодирование JWT с валидацией
- Логирование всех шагов авторизации

### Frontend — `api.ts`

| До | После |
|---|---|
| `token?: string | null` в options | Автополучение `token = localStorage.getItem("token")` |
| Нет логирования | `console.log` для каждого запроса |
| Сложные generics с `extra` | Упрощённый интерфейс |

### Frontend — `vite.config.ts`

| До | После |
|---|---|
| `target: 'http://localhost:8000'` | `target: 'http://host.docker.internal:8000'` |

Бэкенд запущен в Docker, `localhost:8000` не доступен с хост-машины.

---

## 3. Структурные изменения

### Изменённые файлы

| Файл | Изменения |
|---|---|
| `backend/app/api/v1/auth.py` | Pydantic schema, rate limiting, response_model |
| `frontend/src/AuthContext.tsx` | api.login(), JWT валидация, navigate, логирование |
| `frontend/src/api.ts` | Авто-токен, логирование запросов |
| `frontend/src/pages/LoginPage.tsx` | Логирование ошибок входа |
| `frontend/vite.config.ts` | `host.docker.internal` вместо `localhost` |

### Неизменённые файлы (согласно требованию)
- `SPEC.md`
- `to-do.txt`
- `GIGACHAT.md`
- `docker-compose.yml`
- `backend/Dockerfile`

---

## 4. Результат

- ✅ Бэкенд валидирует входные данные через Pydantic
- ✅ Rate limiting защищает от брутфорса
- ✅ JWT payload проверяется перед созданием User
- ✅ Logout использует React Router навигацию
- ✅ Frontend подключается к Docker бэкенду
- ✅ Токен сохраняется и передаётся на все запросы

### Логин по шагам

```
1. Пользователь вводит login/password
2. AuthContext.login() вызывает api.login()
3. API отправляет POST /api/v1/auth
4. Backend проверяет rate limit, возвращает JWT
5. AuthContext декодирует JWT, сохраняет token + user
6. Navigate на "/" (Dashboard)
7. Dashboard вызывает api.getOperations()
8. api.ts берёт token из localStorage, добавляет Bearer header
9. Backend валидирует JWT, возвращает данные (200 OK)
```

---

## 5. Демо-доступ

| Логин | Пароль | Роль |
|---|---|---|
| admin | admin123 | Admin |
| worker | worker123 | Worker |

---

*Отчёт сгенерирован: 2026-12-13*

---

# Отчёт: Миграция схемы — один склад → множество складов (v1 → v2)

## 1. Контекст

**Теги:** `v1` (один склад, `NUMERIC(12,3)` для quantities) → `v2` (множество складов, `INT`, TRANSFER, отчёты)

**Миграция applied:** один SQL-файл `003_add_warehouses.sql`, применяется автоматически при старте бэкенда через `migrate.py`.

---

## 2. SQL-миграция: `003_add_warehouses.sql`

### 2.1 Создана таблица `warehouses`

```sql
CREATE TABLE warehouses (
    id         BIGSERIAL PRIMARY KEY,
    name       VARCHAR(128) NOT NULL UNIQUE,
    is_active  BOOLEAN      NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);
```

Вставлены 3 склада по умолчанию: «Основной склад», «Склад Юг», «Склад Север».

### 2.2 `stock_balances` — из одной записи → на каждый склад

| Шаг | SQL |
|---|---|
| Добавить колонку | `ALTER TABLE stock_balances ADD COLUMN IF NOT EXISTS warehouse_id BIGINT REFERENCES warehouses(id)` |
| Перенести старые данные | `UPDATE stock_balances SET warehouse_id = 1 WHERE warehouse_id IS NULL` |
| Сделать обязательным | `ALTER TABLE stock_balances ALTER COLUMN warehouse_id SET NOT NULL` |
| Изменить PK | `DROP CONSTRAINT stock_balances_pkey; ADD PRIMARY KEY (product_id, warehouse_id)` |

**Ключевой момент:** все существующие остатки из v1 стали привязаны к складу `id=1`. Данные не потерялись.

### 2.3 `stock_operation_items` — привязка к складу

| Шаг | SQL |
|---|---|
| Добавить колонку | `ALTER TABLE stock_operation_items ADD COLUMN IF NOT EXISTS warehouse_id BIGINT REFERENCES warehouses(id)` |
| Изменить unique | `DROP CONSTRAINT stock_operation_items_operation_id_product_id_key; ADD UNIQUE (operation_id, product_id, warehouse_id)` |

### 2.4 `stock_operations` — поля для TRANSFER

Добавлены `source_warehouse_id` и `target_warehouse_id`. Таблицу нельзя было изменить через `ALTER` из-за `CHECK`-ограничения на `op_type` (нужно добавить `TRANSFER`), поэтому использован pattern **create-copy-rename**:

1. Создана `stock_operations_tmp` с обновлённым `CHECK ('RECEIPT','ISSUE','RETURN','WRITEOFF','ADJUSTMENT','TRANSFER')`
2. `INSERT INTO stock_operations_tmp SELECT ... FROM stock_operations`
3. `DROP TABLE stock_operations CASCADE`
4. `ALTER TABLE stock_operations_tmp RENAME TO stock_operations`

### 2.5 Индексы и уникальность

```sql
CREATE INDEX ON stock_operation_items (operation_id);
CREATE INDEX ON stock_operation_items (product_id);
CREATE INDEX ON stock_operation_items (warehouse_id);
CREATE INDEX ON stock_balances (product_id);
CREATE INDEX ON stock_balances (warehouse_id);
CREATE UNIQUE INDEX ON stock_operations (client_operation_id) WHERE client_operation_id IS NOT NULL;
```

---

## 3. Изменения в Python-коде

### 3.1 Repositories

| Файл | Что изменилось |
|---|---|
| `operation_repo.py` | Все SELECT включают `source_warehouse_id`, `target_warehouse_id`; `stock_operation_items` — `warehouse_id` |
| `product_repo.py` | Авто-создание баланса: вместо 1 записи — цикл по всем складам |
| `warehouse_repo.py` | **Новый файл** — CRUD складов, `get_product_balances_for_warehouse`, `get_balance` |
| `report_repo.py` | **Новый файл** — отчёты по приёмке/выдаче/остаткам (JOIN с `warehouses`) |

### 3.2 Schemas

| Файл | Изменения |
|---|---|
| `operation.py` | `Decimal` → `INT`; добавлены `warehouse_id`, `source_warehouse_id`, `target_warehouse_id`; `warehouse_id` в `OperationItemResponse` |
| `warehouse.py` | **Новый файл** — `WarehouseCreate`, `WarehouseUpdate`, `WarehouseResponse`, `ProductWarehouseBalance` |

### 3.3 Services

**`warehouse_service.py`** — ключевые изменения:

```python
# Новая сигнатура
async def execute_stock_operation(
    ...,
    warehouse_id: int | None = None,
    source_warehouse_id: int | None = None,
    target_warehouse_id: int | None = None,
):
```

| Логика | Было (v1) | Стало (v2) |
|---|---|---|
| Валидация | нет | `warehouse_id` обязателен для обычных операций; `source`+`target` для TRANSFER |
| Проверка остатков | `WHERE product_id = %s` | `WHERE product_id = %s AND warehouse_id = %s` |
| TRANSFER | не было | Уменьшение на source + увеличение на target в одной транзакции |
| Баланс | 1 запись на товар | 1 запись на **(товар, склад)** |
| Типы | `Decimal` | `INT` |
| `_calculate_delta` | `Decimal` | `INT` |

**`report_service.py`** — **новый файл**:
- `generate_receipt_report(conn, year, month)` — отчёт по приёмке за месяц
- `generate_issue_report(conn, year, month)` — отчёт по выдаче за месяц
- `generate_balance_report(conn)` — остатки товаров по складам

**`cancel_stock_operation`** — отмена теперь работает по `(product_id, warehouse_id)`, загружает `warehouse_id` из items.

---

## 4. Итоговая структура изменений

| Категория | Файлов | Описание |
|---|---|---|
| SQL-миграции | +1 новый | `003_add_warehouses.sql` |
| Repositories | +2 новых, 2 изменены | `warehouse_repo.py`, `report_repo.py`, изменены `operation_repo.py`, `product_repo.py` |
| Schemas | +1 новый, 1 изменён | `warehouse.py`, изменён `operation.py` |
| Services | +1 новый, 1 изменён | `report_service.py`, изменён `warehouse_service.py` |
| API | изменён | router для складов + маршруты для отчётов |

---

## 5. Сохранность данных

Все данные из v1 (остатки, операции, позиции) сохранены и автоматически привязаны к складу с `id=1` («Основной склад»). Старые операции отображаются как выполненные на основном складе.

*Отчёт сгенерирован: 2026-12-18*

---

# Отчёт: Сессия 18.12.2026 — фиксы TRANSFER и отчётов, коммит v2

## 1. Переход на тег v2

- Переключён репозиторий на тег `v2` (`git checkout v2`)
- Контейнеры пересобраны (`docker-compose up --build -d`)
- **База данных сохранена** — volume `warehouse_project_pg_data` не удалялся

## 2. Баг: TRANSFER падает с 500 Internal Server Error

### Симптомы

При создании операции перемещения между складами фронтенд получает:
```
Unexpected token 'I', "Internal S"... is not valid JSON
```

### Причина

В логах бэкенда:
```
psycopg.errors.UniqueViolation: duplicate key value violates unique constraint "stock_operations_tmp_pkey"
DETAIL: Key (id)=(1) already exists.
```

**Механизм бага:**
1. Миграция `003_add_warehouses.sql` создаёт новую таблицу `stock_operations_tmp` с `BIGSERIAL`
2. Данные копируются из старой `stock_operations` (где уже есть записи с `id=1,2,3`)
3. Старая таблица удаляется (`DROP TABLE stock_operations CASCADE`)
4. Новая переименовывается (`ALTER TABLE stock_operations_tmp RENAME TO stock_operations`)
5. **Sequence для `BIGSERIAL` не скорректирована** — она начинается с `1`, хотя в таблице уже есть `id=1`
6. При следующей вставке sequence генерирует `id=1` → конфликт с существующей записью

### Исправление

**В БД (на лету):**
```sql
SELECT setval(pg_get_serial_sequence('stock_operations', 'id'), 3);
```

**В миграции (навсегда):**
```sql
-- После ALTER TABLE stock_operations_tmp RENAME TO stock_operations;
SELECT setval(pg_get_serial_sequence('stock_operations', 'id'),
    COALESCE((SELECT MAX(id) FROM stock_operations), 0));
```

## 3. Баг: целые числа в отчётах отображаются как `2.0`

### Симптомы

В отчётах (приёмка, выдача, остатки) количество товаров, измеряемых штуками, выводится в десятичном виде: `2.0` вместо `2`.

### Причина

Функция `_format_rows()` в `report_service.py` делает `str(value)` для всех числовых полей. Если psycopg возвращает `INT` как `float` (например `2.0`), `str(2.0)` → `"2.0"`.

### Исправление

Добавлена проверка в `_format_rows()`:
```python
elif isinstance(value, float):
    if value == int(value):
        formatted[key] = str(int(value))
    else:
        formatted[key] = str(value)
```

## 4. Коммит и пуш

- Фиксы закоммичены: `5e11781` — "fix: migration sequence BIGSERIAL, integer display in reports, add migration docs"
- Пушнут в `master`
- Перезапись тега `v2` — не удалась (ошибка прав), тег остаётся на `cf20151`

## 5. Итоговые изменения в файлах

| Файл | Изменения |
|---|---|
| `migrations/003_add_warehouses.sql` | +3 строки: `setval()` после переименования таблицы |
| `services/report_service.py` | +6 строк: корректная обработка целых float-значений |
| `REPORT.md` | +135 строк: отчёт по миграции v1→v2 |

*Отчёт сгенерирован: 2026-12-18*
