# SPEC.md — Система автоматизации складской деятельности (Warehouse System)

## 1. Назначение и ролевая модель (RBAC)
Веб-приложение для учёта ТМЦ и расходников на внутреннем складе. Доступ разграничен по двум ролям:

* **Администратор (`admin`)**:
  * Ведёт справочник товаров (создание, редактирование, архивация, штрихкоды, неснижаемый остаток).
  * Ведёт справочник получателей (отделы, объекты, сотрудники).
  * Управляет пользователями системы (создание, блокировка).
  * Просматривает полный журнал операций и отменяет (сторнирует) ошибочные операции.
  * Имеет доступ ко всем операциям сотрудника склада.
* **Сотрудник склада (`worker`)**:
  * Просматривает каталог товаров и текущие остатки (включая поиск по штрихкоду).
  * Проводит операции приёмки, выдачи, возврата, списания брака и инвентаризации.
  * Просматривает журнал операций.

---

## 2. Бизнес-операции склада
1. **Ведение карточки товара (`admin`)**: добавление и обновление позиций каталога (`sku`, `barcode`, `name`, `unit`, `min_stock`).
2. **Приёмка товара (`RECEIPT`)**: оприходование поступления на склад (`+` к остатку).
3. **Выдача товара (`ISSUE`)**: передача ТМЦ конкретному получателю (`-` от остатка).
4. **Возврат товара (`RETURN`)**: возврат ранее выданного товара от получателя на склад (`+` к остатку).
5. **Списание брака/порчи (`WRITEOFF`)**: вывод испорченного или просроченного товара (`-` от остатка).
6. **Инвентаризация (`ADJUSTMENT`)**: приведение учётных остатков к фактическим после пересчёта (`+` или `-` дельта).
7. **Сторнирование (`admin`)**: отмена ошибочно проведённой операции с откатом остатков и фиксацией факта отмены (`is_cancelled = TRUE`).

---

## 3. Технологический стек
* **Backend**: Python 3.12, FastAPI, Uvicorn, Pydantic v2, `pydantic-settings`.
* **Работа с БД**: чистый SQL через **Psycopg 3** (`psycopg[binary,pool]`, `AsyncConnectionPool`). Использование ORM запрещено.
* **База данных**: PostgreSQL 16.
* **Безопасность**: JWT (Bearer) + хеширование паролей (`pwdlib` / `argon2` или `bcrypt`).
* **Frontend**: React 18, TypeScript, Vite, Tailwind CSS.
* **Инфраструктура и CI**: Docker, Docker Compose, Nginx, Ruff, Pytest (`pytest`, `pytest-asyncio`, `httpx`).

---

## 4. Архитектура и структура репозитория

### Архитектурная диаграмма
```mermaid
flowchart LR
    Client["Браузер (ПК / Планшет)<br/>+ USB/BT Сканер ШК"]
    
    subgraph DockerNet["Docker Compose Network"]
        Nginx["Nginx<br/>Reverse Proxy (:80)"]
        Frontend["React 18 SPA<br/>(Статика)"]
        
        subgraph Backend["FastAPI Application (:8000)"]
            API["API Layer (app/api/v1)<br/>Pydantic + JWT + RBAC"]
            Service["Service Layer (app/services)<br/>Транзакции и бизнес-правила"]
            Repo["Repository Layer (app/repositories)<br/>Чистый SQL (%s) + dict_row"]
            Core["Core & DB (app/core, app/db)<br/>AsyncConnectionPool + Migrate/Seed"]
        end
        
        Postgres[("PostgreSQL 16 (:5432)<br/>Volume: pg_data")]
    end

    Client -- "HTTP / JSON" --> Nginx
    Nginx -- "GET /*" --> Frontend
    Nginx -- "/api/v1/*, /docs" --> API
    API --> Service
    Service --> Repo
    Repo --> Core
    Core -- "TCP / Psycopg 3" --> Postgres
```

### Слои приложения
1. **`app/api/v1/`**: HTTP-роутеры, валидация Pydantic, проверка JWT и ролей (`get_current_user`, `require_admin`). SQL в этом слое запрещён.
2. **`app/services/`**: бизнес-правила склада, валидация бизнес-ограничений и управление границами транзакций (`async with conn.transaction():`).
3. **`app/repositories/`**: параметризованные SQL-запросы (`%s`) с использованием `dict_row`.
4. **`app/db/`**: автозапуск SQL-миграций (`migrate.py`) и идемпотентная загрузка демо-данных (`seed.py`) при старте.
5. **`app/core/`**: конфигурация с дефолтными значениями, жизненный цикл пула `AsyncConnectionPool`, JWT и хеширование паролей.

### Структура репозитория
```text
warehouse-system/
├── .github/workflows/ci.yml
├── .agents/
│   ├── rules/
│   │   ├── 01-architecture-sql.md
│   │   ├── 02-business-invariants.md
│   │   └── 03-security-testing.md
│   ├── skills/
│   │   ├── add-warehouse-operation/SKILL.md
│   │   ├── write-concurrency-test/SKILL.md
│   │   └── create-db-migration/SKILL.md
│   └── agents/reviewer.md
├── .claude/settings.json
├── .pre-commit-config.yaml
├── AGENTS.md
├── SPEC.md
├── docker-compose.yml
├── backend/
│   ├── migrations/001_init.sql
│   ├── app/
│   │   ├── api/{deps.py, v1/{auth.py, products.py, recipients.py, operations.py}}
│   │   ├── core/{config.py, db.py, security.py}
│   │   ├── db/{migrate.py, seed.py}
│   │   ├── repositories/{user_repo.py, product_repo.py, recipient_repo.py, operation_repo.py}
│   │   ├── schemas/{auth.py, product.py, recipient.py, operation.py}
│   │   ├── services/warehouse_service.py
│   │   └── main.py
│   ├── tests/
│   │   ├── conftest.py
│   │   └── test_operations.py
│   ├── Dockerfile
│   └── pyproject.toml
├── frontend/
└── nginx/nginx.conf
```

---

## 5. Схема базы данных (PostgreSQL 16)

### ER-диаграмма
```mermaid
erDiagram
    users ||--o{ stock_operations : "проводит (user_id)"
    users ||--o{ stock_operations : "отменяет (cancelled_by_user_id)"
    recipients ||--o{ stock_operations : "получает/возвращает"
    stock_operations ||--|{ stock_operation_items : "содержит позиции"
    products ||--o{ stock_operation_items : "участвует в движении"
    products ||--|| stock_balances : "имеет текущий остаток"

    users {
        bigserial id PK
        varchar login UK
        text password_hash
        varchar full_name
        varchar role "admin | worker"
        boolean is_active
        timestamptz created_at
    }

    products {
        bigserial id PK
        varchar sku UK
        varchar barcode UK
        varchar name
        varchar unit
        numeric min_stock
        boolean is_archived
        timestamptz created_at
    }

    recipients {
        bigserial id PK
        varchar name
        varchar department
        boolean is_active
    }

    stock_balances {
        bigint product_id PK, FK
        numeric quantity "CHECK >= 0"
        timestamptz updated_at
    }

    stock_operations {
        bigserial id PK
        varchar op_type "RECEIPT | ISSUE | RETURN | WRITEOFF | ADJUSTMENT"
        bigint user_id FK
        bigint recipient_id FK
        text comment
        boolean is_cancelled
        bigint cancelled_by_user_id FK
        timestamptz cancelled_at
        text cancel_reason
        timestamptz created_at
    }

    stock_operation_items {
        bigserial id PK
        bigint operation_id FK
        bigint product_id FK
        numeric qty_delta "CHECK <> 0"
    }
```

### DDL (`backend/migrations/001_init.sql`)
```sql
CREATE TABLE IF NOT EXISTS users (
    id            BIGSERIAL PRIMARY KEY,
    login         VARCHAR(64)  NOT NULL UNIQUE,
    password_hash TEXT         NOT NULL,
    full_name     VARCHAR(128) NOT NULL,
    role          VARCHAR(16)  NOT NULL CHECK (role IN ('admin', 'worker')),
    is_active     BOOLEAN      NOT NULL DEFAULT TRUE,
    created_at    TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS products (
    id          BIGSERIAL PRIMARY KEY,
    sku         VARCHAR(64)    NOT NULL UNIQUE,
    barcode     VARCHAR(64)    UNIQUE,
    name        VARCHAR(255)   NOT NULL,
    unit        VARCHAR(16)    NOT NULL DEFAULT 'шт',
    min_stock   NUMERIC(12, 3) NOT NULL DEFAULT 0 CHECK (min_stock >= 0),
    is_archived BOOLEAN        NOT NULL DEFAULT FALSE,
    created_at  TIMESTAMPTZ    NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_products_barcode ON products (barcode) WHERE barcode IS NOT NULL;

CREATE TABLE IF NOT EXISTS recipients (
    id         BIGSERIAL PRIMARY KEY,
    name       VARCHAR(128) NOT NULL,
    department VARCHAR(128),
    is_active  BOOLEAN      NOT NULL DEFAULT TRUE
);

CREATE TABLE IF NOT EXISTS stock_balances (
    product_id BIGINT         PRIMARY KEY REFERENCES products (id) ON DELETE RESTRICT,
    quantity   NUMERIC(12, 3) NOT NULL DEFAULT 0 CHECK (quantity >= 0),
    updated_at TIMESTAMPTZ    NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS stock_operations (
    id                   BIGSERIAL PRIMARY KEY,
    op_type              VARCHAR(16) NOT NULL CHECK (
        op_type IN ('RECEIPT', 'ISSUE', 'RETURN', 'WRITEOFF', 'ADJUSTMENT')
    ),
    user_id              BIGINT      NOT NULL REFERENCES users (id),
    recipient_id         BIGINT      REFERENCES recipients (id),
    comment              TEXT,
    is_cancelled         BOOLEAN     NOT NULL DEFAULT FALSE,
    cancelled_by_user_id BIGINT      REFERENCES users (id),
    cancelled_at         TIMESTAMPTZ,
    cancel_reason        TEXT,
    created_at           TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT chk_recipient_required CHECK (
        op_type NOT IN ('ISSUE', 'RETURN') OR recipient_id IS NOT NULL
    )
);

CREATE TABLE IF NOT EXISTS stock_operation_items (
    id           BIGSERIAL PRIMARY KEY,
    operation_id BIGINT         NOT NULL REFERENCES stock_operations (id) ON DELETE CASCADE,
    product_id   BIGINT         NOT NULL REFERENCES products (id),
    qty_delta    NUMERIC(12, 3) NOT NULL CHECK (qty_delta <> 0),
    UNIQUE (operation_id, product_id)
);

CREATE INDEX IF NOT EXISTS idx_op_items_operation_id ON stock_operation_items (operation_id);
CREATE INDEX IF NOT EXISTS idx_op_items_product_id   ON stock_operation_items (product_id);
```

---

## 6. Бизнес-ограничения и инварианты

### Общие правила операций
1. **Активность пользователя**: операции разрешены только при `users.is_active = TRUE`.
2. **Непустой состав**: документ должен содержать минимум 1 позицию (`len(items) >= 1`).
3. **Уникальность позиций**: дублирование `product_id` внутри одного документа запрещено (`UNIQUE (operation_id, product_id)`).
