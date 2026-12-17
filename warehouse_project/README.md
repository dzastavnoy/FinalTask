# Warehouse System — Инструкция по запуску

## Требования

- **Docker Desktop** (или другой Docker-движок) с Docker Compose v2
- **Node.js 20+** и **npm** (для локального запуска фронтенда)
- **Python 3.12+** (для локального запуска бэкенда)
- **PostgreSQL 16** (только для локального запуска, в Docker не нужен)

---

## Способ 1. Docker Compose (рекомендуется)

Самый простой способ — всё запускается в контейнерах, включая базу данных.

```bash
# Перейдите в корень проекта
cd warehouse_project

# Соберите и запустите все сервисы
docker compose up --build

# Или запустите в фоновом режиме
docker compose up --build -d
```

Сервисы станут доступны по адресам:

| Сервис | Адрес | Описание |
|---|---|---|
| **Frontend + Nginx** | http://localhost | Основное веб-приложение |
| **API Swagger** | http://localhost/docs | Интерактивная документация FastAPI |
| **PostgreSQL** | localhost:5432 | База данных (для отладки) |

### Демо-склады

При первом запуске автоматически создаются 3 склада:

| Склад | Описание |
|---|---|
| Основной склад | Главный склад по умолчанию |
| Склад Юг | Южный филиал |
| Склад Север | Северный филиал |

### Остановка

```bash
# Остановить все сервисы (данные БД сохраняются)
docker compose down

# Остановить и удалить всё (включая данные БД)
docker compose down -v
```

### Переменные окружения (опционально)

Создайте файл `.env` в корне `warehouse_project/`:

```env
POSTGRES_DB=warehouse
POSTGRES_USER=warehouse_user
POSTGRES_PASSWORD=warehouse_secret
POSTGRES_PORT=5432
JWT_SECRET_KEY=your-secret-key-here
APP_PORT=80
```

---

## Способ 2. Локальный запуск (для разработки)

### 2.1. Запуск PostgreSQL

Если у вас уже установлен PostgreSQL:

```bash
# Создайте базу данных
createdb warehouse

# Или через psql
psql -c "CREATE DATABASE warehouse;"
psql -c "CREATE USER warehouse_user WITH PASSWORD 'warehouse_secret';"
psql -c "GRANT ALL PRIVILEGES ON DATABASE warehouse TO warehouse_user;"
```

Или запустите только БД через Docker:

```bash
docker run --name warehouse_db -e POSTGRES_DB=warehouse \
  -e POSTGRES_USER=warehouse_user -e POSTGRES_PASSWORD=warehouse_secret \
  -p 5432:5432 -d postgres:16-alpine
```

### 2.2. Backend

```bash
cd warehouse_project/backend

# Создайте виртуальное окружение
python -m venv .venv

# Активируйте
# Windows (PowerShell):
.venv\Scripts\Activate.ps1
# Linux/macOS:
source .venv/bin/activate

# Установите зависимости
pip install -e ".[dev]"

# Запустите сервер разработки
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Бэкенд станет доступен: http://localhost:8000

### 2.3. Frontend

```bash
cd warehouse_project/frontend

# Установите зависимости
npm install

# Запустите сервер разработки (с прокси API на бэкенд)
npm run dev
```

Фронтенд станет доступен: http://localhost:5173

> **Примечание:** `vite.config.ts` настроен на проксирование `/api/*` → `http://localhost:8000`.

---

## Способ 3. Комбинированный (бэкенд в Docker, фронтенд локально)

```bash
# Запустите только БД и бэкенд в Docker
docker compose up postgres backend -d

# Затем запустите фронтенд локально
cd warehouse_project/frontend
npm install
npm run dev
```

---

## Проверка запуска

1. Откройте http://localhost (или http://localhost:5173 при локальном фронтенде)
2. Войдите в систему:
   - **Администратор:** `admin` / `admin123`
   - **Сотрудник:** `worker` / `worker123`
3. Убедитесь, что видны демо-товары и кнопки навигации

---

## Тесты

```bash
cd warehouse_project/backend

# Запустите все тесты
pytest -v

# Запустите с выводом покрытия (опционально)
pip install pytest-cov
pytest -v --cov=app --cov-report=term-missing
```

---

## Линтер

```bash
cd warehouse_project/backend

# Проверка стиля
ruff check app tests

# Проверка форматирования
ruff format --check app tests

# Исправление форматирования
ruff format app tests
```

---

## Структура проекта

```
warehouse_project/
├── docker-compose.yml          # Описание всех сервисов
├── backend/
│   ├── app/
│   │   ├── api/                # HTTP-роутеры, JWT, RBAC
│   │   ├── core/               # Config, security
│   │   ├── db/                 # Migrate, seed
│   │   ├── repositories/       # SQL-запросы
│   │   ├── schemas/            # Pydantic модели
│   │   │   ├── auth.py
│   │   │   ├── operation.py
│   │   │   ├── product.py
│   │   │   ├── recipient.py
│   │   │   └── warehouse.py
│   │   ├── services/           # Бизнес-логика
│   │   └── main.py             # FastAPI app
│   ├── tests/                  # pytest + httpx
│   ├── Dockerfile
│   └── pyproject.toml
├── frontend/
│   ├── src/
│   │   ├── pages/              # React-компоненты
│   │   ├── api.ts              # API-обёртки
│   │   ├── AuthContext.tsx     # Авторизация
│   │   ├── types.ts            # TypeScript типы
│   │   └── App.tsx             # React Router
│   ├── Dockerfile
│   └── package.json
└── nginx/
    └── nginx.conf              # Reverse proxy
```

---

## Возможные проблемы

### Порт 5432 занят

```bash
# Измените порт в docker-compose.yml или .env
POSTGRES_PORT=5433
```

### Порт 80 занят

```bash
# Измените порт в docker-compose.yml или .env
APP_PORT=8080
# Тогда фронтенд будет доступен на http://localhost:8080
```

### Ошибка прав на Windows (PowerShell)

```powershell
# Для активации venv в PowerShell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.venv\Scripts\Activate.ps1
```

### Frontend не подключается к API

Убедитесь, что бэкенд запущен на `localhost:8000` — `vite.config.ts` проксирует все `/api/*` запросы туда.
