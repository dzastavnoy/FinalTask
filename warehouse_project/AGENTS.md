# AGENTS.md — Руководство для AI-агентов (Warehouse System)

## О проекте

Warehouse System — веб-приложение для складского учёта ТМЦ с поддержкой нескольких складов. Backend: Python 3.12, FastAPI, Psycopg 3 (чистый SQL, без ORM), PostgreSQL 16. Frontend: React 18, TypeScript, Vite, Tailwind CSS. Инфраструктура: Docker Compose, Nginx.

## Структура репозитория

```
warehouse_project/
├── .agents/               # Инструкции для AI-агентов
│   ├── rules/             # Правила проекта
│   ├── skills/            # Навыки (skills)
│   └── agents/            # Агенты (reviewer.md)
├── .github/workflows/     # CI (ruff, pytest, build)
├── .pre-commit-config.yaml
├── SPEC.md                # Спецификация
├── docker-compose.yml
├── backend/
│   ├── migrations/        # SQL-миграции
│   ├── app/
│   │   ├── api/           # HTTP-роутеры, JWT, RBAC
│   │   ├── core/          # Config, security
│   │   ├── db/            # Migrate, seed
│   │   ├── repositories/  # SQL-запросы (%s, dict_row)
│   │   ├── schemas/       # Pydantic модели
│   │   ├── services/      # Бизнес-логика, транзакции
│   │   └── main.py        # FastAPI app, lifespan
│   ├── tests/             # pytest + httpx
│   ├── Dockerfile
│   └── pyproject.toml
├── frontend/
│   ├── src/
│   │   ├── pages/         # React-компоненты страниц
│   │   ├── api.ts         # API-обёртки
│   │   ├── AuthContext.tsx
│   │   ├── types.ts
│   │   └── App.tsx        # React Router
│   ├── Dockerfile
│   └── package.json
└── nginx/
    └── nginx.conf
```

## Ключевые правила

### Backend
- **Запрещено использовать ORM** — только чистый SQL через Psycopg 3 с параметризованными запросами (`%s`).
- **Транзакции** — все операции изменения данных в `async with conn.transaction():`.
- **SQL-запросы** — в `repositories/`, HTTP-логика — в `api/`, бизнес-правила — в `services/`.
- **JWT + RBAC** — `get_current_user` (deps.py), `require_admin` (deps.py).
- **Бизнес-инварианты** — проверка активности пользователя/товара/получателя, обязательный комментарий для WRITEOFF/ADJUSTMENT, блокировка отрицательных остатков.

### Frontend
- React 18 + TypeScript + Vite + Tailwind CSS.
- JWT хранится в `localStorage`.
- `react-router-dom` для маршрутизации.
- Tailwind CDN подключён в `index.html` для быстрого старта.

### БД
- Миграции в `backend/migrations/*.sql`, применяются автоматически при старте (`migrate.py`).
- Демо-данные загружаются при старте (`seed.py`).

## Запуск

```bash
# Docker Compose (рекомендуется)
docker compose up --build

# Локально
cd backend && pip install -e ".[dev]" && uvicorn app.main:app --reload
cd frontend && npm ci && npm run dev
```

## Тесты

```bash
cd backend && pytest -v
```

## Линтер

```bash
cd backend && ruff check app tests && ruff format --check app tests
```

## Роли и доступ

| Действие | admin | worker |
|---|---|---|
| CRUD товаров | ✅ | ❌ (403) |
| CRUD получателей | ✅ | ❌ (403) |
| CRUD складов | ✅ | ❌ (403) |
| Операции (RECEIPT, ISSUE, RETURN, WRITEOFF, ADJUSTMENT, TRANSFER) | ✅ | ✅ |
| Отмена операций | ✅ | ❌ (403) |
| Просмотр операций | ✅ | ✅ |

## Склады

Проект поддерживает несколько складов. Каждый товар хранится отдельно на каждом складе.

- **Демо-склады**: "Основной склад", "Склад Юг", "Склад Север"
- **Остатки**: `stock_balances` имеет composite PK `(product_id, warehouse_id)`
- **Перемещение (TRANSFER)**: уменьшает остаток на складе-источнике, увеличивает на складе-получателе, сохраняя общее количество

## Операции

| Тип | Описание | Склад | Получатель | Комментарий |
|---|---|---|---|---|
| RECEIPT | Приёмка | ✅ обязателен | ❌ | Опционально |
| ISSUE | Выдача | ✅ обязателен | ✅ обязателен | Опционально |
| RETURN | Возврат | ✅ обязателен | ✅ обязателен | Опционально |
| WRITEOFF | Списание | ✅ обязателен | ❌ | ✅ обязателен |
| ADJUSTMENT | Инвентаризация | ✅ обязателен | ❌ | ✅ обязателен |
| TRANSFER | Перемещение | source + target | ❌ | Опционально |

## Демо-данные

- admin / admin123
- worker / worker123
