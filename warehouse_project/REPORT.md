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
