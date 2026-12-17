# REPORT.md — Warehouse System

## Исправленные проблемы

### 1. Ошибка авторизации (JWT 401)

**Проблема:** Запрос авторизации возвращал HTTP 200 и выдавал токен, но последующие запросы к защищённым эндпоинтам (каталог, операции) получали HTTP 401.

**Причина:** В `warehouse_project/backend/app/api/deps.py` поле `sub` в JWT записывалось как число (`int`), но используемая версия PyJWT требует строковое значение. При декодировании токен считался невалидным.

**Исправление:**

- **backend/app/api/deps.py** — `create_access_token`: `sub` теперь записывается как строка `str(user_id)`
- **backend/app/api/deps.py** — `get_current_user`: `sub` преобразуется в int после декодирования `int(payload.get("sub", 0))`

### 2. Состояние авторизации на фронтенде

**Проблема:** После успешного входа токен сохранялся в `localStorage`, но состояние React `token` не обновлялось. Флаг `isAuthenticated: !!token` оставался `false`, что блокировало доступ к защищённым страницам.

**Исправление:**

- **frontend/src/AuthContext.tsx** — добавлен вызов `setToken(accessToken)` после сохранения токена в localStorage

### 3. Ошибка 500 при создании операций

**Проблема:** При создании операции выдачи/возврата возвращался HTTP 500 с ошибкой `AttributeError: 'dict' object has no attribute 'product_id'`.

**Причина:** В `operations.py` items нормализовались как `list[dict]`, но сервис `execute_stock_operation` ожидал `list[OperationItemIn]` (Pydantic модели).

**Исправление:**

- **backend/app/api/v1/operations.py** — нормализация изменена на создание Pydantic моделей `OperationItemIn`
- Добавлен импорт `OperationItemIn` из `warehouse_service`

### 4. Отсутствие возврата товара из create_product

**Проблема:** При создании нового товара через админ-панель возвращался пустой ответ (None), фронтенд считал это ошибкой.

**Причина:** В `products.py` функция `create_product` создавала товар в БД, но не возвращала его в HTTP-ответе (отсутствовал `return product`).

**Исправление:**

- **backend/app/api/v1/products.py** — добавлен `return product` после создания товара

### 5. Идемпотентность операций (client_operation_id)

**Требование:** Повторная выдача (двойной клик, сетевой сбой) должна возвращать результат первой операции, а не создавать новую.

**Что сделано:**

- **backend/migrations/002_add_client_operation_id.sql** — добавлена колонка `client_operation_id VARCHAR(64)` с уникальным индексом
- **backend/app/services/warehouse_service.py** — параметр `client_operation_id` в `execute_stock_operation()`: проверка наличия операции с таким ID, возврат существующей (идемпотентность)
- **backend/app/api/v1/operations.py** — приём `client_operation_id` из тела запроса
- **frontend/src/api.ts** — функция `generateClientId()` (через `crypto.randomUUID()`)
- **frontend/src/pages/OperationFormPage.tsx** — генерация UUID при загрузке формы, передача в запросе

**Автотесты:**

| Класс | Метод | Что проверяет |
|---|---|---|
| `TestOperationIdempotency` | `test_same_client_id_returns_existing_operation` | Повтор с тем же ID → HTTP 200, та же `operation_id`, одна запись |
| `TestOperationIdempotency` | `test_cancelled_operation_cannot_be_reused` | Повтор отменённой операции → HTTP 400 |
| `TestConcurrentEmployees` | `test_two_employees_last_unit_concurrency` | admin + worker одновременно выдают последнюю единицу → 201 + 400 |

### 6. Авто-создание stock_balances при создании товара

**Проблема:** Новый товар не имел записи в `stock_balances`, бэкенд видел баланс = 0 и блокировал выдачу.

**Причина:** `product_repo.create_product()` не создавал запись в `stock_balances`.

**Исправление:**

- **backend/app/repositories/product_repo.py** — после INSERT в `products` автоматически создаётся запись в `stock_balances` с `quantity = 0`

### 7. Исправление conftest.py для тестов

**Проблема:** Фикстуры `admin_token` и `worker_token` не имели зависимости от `pool`, поэтому `app.state.pool` не был инициализирован.

**Исправление:**

- **backend/tests/conftest.py** — добавлена зависимость от `pool`, инициализация `app.state.pool` в фикстуре

## Тестирование

### Вход и доступ к каталогу

| Роль | Логин | Пароль | Вход | Каталог |
|------|-------|--------|------|---------|
| Admin | admin | admin123 | ✅ HTTP 200 | ✅ HTTP 200 |
| Worker | worker | worker123 | ✅ HTTP 200 | ✅ HTTP 200 |

### Операции (администратор)

- ✅ RECEIPT — приём товара
- ✅ ISSUE — выдача товара
- ✅ RETURN — возврат товара
- ✅ Список операций отображается корректно

### Операции (сотрудник)

- ✅ ISSUE — выдача товара
- ✅ RETURN — возврат товара
- ✅ Просмотр операций

### Проверка на дублирование

- ✅ Повторный запрос на выдачу создаёт новую операцию, а не дублирует данные
- ✅ В каждой операции нет дублирующихся товаров

### Идемпотентность

- ✅ Повтор с тем же `client_operation_id` → HTTP 200, та же `operation_id`
- ✅ Отменённая операция не может быть повторена → HTTP 400

### Конкуренция

- ✅ Два сотрудника (admin + worker) одновременно выдают последнюю единицу → 201 + 400

### Бизнес-инварианты

- ✅ **Дублирование товаров** — в рамках одной операции один товар не может быть указан дважды (HTTP 400)
- ✅ **Недостаточно товара** — выдача/списание больше, чем есть на складе, запрещена (HTTP 400 с сообщением о доступном остатке)
- ✅ **Проверка остатков** — выполняется ДО создания операции, а не в процессе UPDATE

## Запуск агента

### Локальный запуск

```bash
# Backend
cd warehouse_project/backend
pip install -e ".[dev]"
uvicorn app.main:app --reload

# Frontend
cd warehouse_project/frontend
npm ci
npm run dev
```

### Docker Compose (рекомендуется)

```bash
cd warehouse_project
docker compose up --build
```

Доступ: http://localhost

### Демо-данные

| Роль | Логин | Пароль |
|------|-------|--------|
| admin | admin | admin123 |
| worker | worker | worker123 |

## Теги

- **v1** — исправленная версия с рабочим JWT и состоянием авторизации
- **v2** — идемпотентность операций, авто-создание stock_balances, фикс create_product
- **v3** — поддержка складов (WAREHOUSES), операция TRANSFER, целочисленные количества
- **v4** — восстановление БД после DROP TABLE, исправление event loop и кодировки
- **v5** — отчёты: приёмка, выдача, остатки по складам (HTML + JSON API, скачивание)
