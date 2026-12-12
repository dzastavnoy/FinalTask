# Отчёт о проделанной работе — Warehouse System

## Дата: 2026-12-12

---

## 1. Запуск проекта

### Проблема
Docker не запускался из-за `EPERM` (permission denied) в PowerShell 5.1 при использовании оператора `&&`.

### Решение
- Использован `workdir` вместо `cd &&` для запуска команд в нужной директории
- Увеличен таймаут команд (до 600000 мс) из-за медленного скачивания образов Docker
- Docker Desktop запущен вручную, контейнеры собраны и запущены через `docker compose up --build -d`

### Запущенные сервисы
| Сервис | Образ | Порт | Статус |
|---|---|---|---|
| `warehouse_postgres` | postgres:16-alpine | 5432 | ✅ |
| `warehouse_backend` | warehouse_project-backend | 8000 (internal) | ✅ |
| `warehouse_frontend` | warehouse_project-frontend | 80 (internal) | ✅ |
| `warehouse_nginx` | nginx:1.27-alpine | 80 | ✅ |

---

## 2. Исправление ошибки 502 Bad Gateway

### Причина
Backend постоянно падал с ошибкой `FastAPIError: Invalid args for response field! Hint: check that <class 'psycopg.AsyncConnection'> is a valid Pydantic field type`.

### Корень проблемы
В `backend/app/api/deps.py` параметр `conn: AsyncConnection` в `get_current_user` был указан **без `Depends()`** — FastAPI пытался обработать `AsyncConnection` как Pydantic field type, что невозможно.

Во всех endpoint'ах использовался паттерн `conn=Depends(lambda: None)` для получения `Request` — это некорректный подход.

### Исправления

#### `backend/app/api/deps.py`
- Убран импорт `from psycopg import AsyncConnection`
- Параметр `conn: AsyncConnection` заменён на `request: Request`
- Connection pool теперь берётся из `request.app.state.pool` внутри функции

#### `backend/app/api/v1/products.py`
- `conn=Depends(lambda: None)` заменён на `request: Request = None`
- `request = conn` убран, `pool` берётся напрямую из `request.app.state.pool`
- `import Decimal` перенесён в начало файла

#### `backend/app/api/v1/auth.py`
- Аналогичная замена `conn=Depends(lambda: None)` → `request: Request`
- `from fastapi import Request` перенесён в top-level импорты

#### `backend/app/api/v1/recipients.py`
- Аналогичная замена всех endpoint'ов

#### `backend/app/api/v1/operations.py`
- Аналогичная замена всех endpoint'ов

---

## 3. Исправление пустой страницы после авторизации

### Причина
В `frontend/src/pages/DashboardPage.tsx` использовался `React.useEffect` без импорта `React`.

### Исправление
```diff
- import { useState } from "react";
+ import React, { useState } from "react";
```

---

## 4. Исправление 404 Not Found после авторизации (SPA роутинг)

### Причина
Nginx не знал о React Router роутах. При обновлении страницы `/products`, `/operations` и т.д. Nginx искал физические файлы и возвращал 404.

### Исправления

#### `nginx/nginx.conf`
- Убран прокси на frontend для `/`
- Добавлен `proxy_pass http://backend:8000` для `/api/`, `/docs`, `/redoc`, `/openapi.json`
- Backend API маршруты вынесены в отдельные location блоки

#### `frontend/Dockerfile`
- Добавлен `COPY frontend.conf /etc/nginx/conf.d/default.conf`
- Frontend теперь использует собственный nginx.conf

#### `nginx/frontend.conf` (новый файл)
```nginx
server {
    listen 80;
    server_name _;
    root /usr/share/nginx/html;
    index index.html;
    location / {
        try_files $uri $uri/ /index.html;  # SPA fallback
    }
}
```

---

## 5. Исправление бесконечной авторизации

### Причина
`AuthContext.tsx` проверял только наличие токена в localStorage, но не проверял его срок действия. Истёкший токен приводил к `isAuthenticated = true` → редирект на `/` → 401 → редирект на `/login` → цикл.

### Исправление (`frontend/src/AuthContext.tsx`)
```typescript
useEffect(() => {
  const storedToken = localStorage.getItem("token");
  const storedUser = localStorage.getItem("user");
  if (storedToken && storedUser) {
    try {
      const payload = JSON.parse(atob(storedToken.split(".")[1]));
      const exp = payload.exp * 1000;
      if (Date.now() < exp) {
        setToken(storedToken);
        setUser(JSON.parse(storedUser));
      } else {
        localStorage.removeItem("token");
        localStorage.removeItem("user");
      }
    } catch {
      localStorage.removeItem("token");
      localStorage.removeItem("user");
    }
  }
}, []);
```

### Исправление `DashboardPage.tsx` (передача токена)
```diff
- fetch("/api/v1/operations", {
-   headers: { Authorization: `Bearer ${token}` },
- })
+ api.getOperations()
```

Теперь используется `api.ts` модуль, который автоматически подставляет токен.

---

## Итоговый список файлов

### Изменены:
- `warehouse_project/backend/app/api/deps.py`
- `warehouse_project/backend/app/api/v1/auth.py`
- `warehouse_project/backend/app/api/v1/products.py`
- `warehouse_project/backend/app/api/v1/recipients.py`
- `warehouse_project/backend/app/api/v1/operations.py`
- `warehouse_project/frontend/src/AuthContext.tsx`
- `warehouse_project/frontend/src/pages/DashboardPage.tsx`
- `warehouse_project/frontend/Dockerfile`
- `warehouse_project/nginx/nginx.conf`

### Созданы:
- `warehouse_project/nginx/frontend.conf`

### Не трогались:
- `Спецификации проекта/*` — файлы в этой папке не изменялись

---

## Демо-доступ

| Роль | Логин | Пароль |
|---|---|---|
| admin | admin | admin123 |
| worker | worker | worker123 |

## Доступ

- Приложение: **http://localhost:80**
- Swagger UI: **http://localhost:80/docs**

---

## 6. Публикация на GitHub

### Дата: 2026-12-12

Репозиторий создан и запушен:
- **URL:** https://github.com/dzastavnoy/FinalTask
- **Бранч:** master
- **Коммит:** `2c51e0e` — "ver.1: Warehouse System - full stack with Docker Compose"
- **Файлов:** 91, строк: 7183

### Исключения из репозитория
- `.gitignore` в `warehouse_project/backend/` исключает виртуальное окружение (`venv/`, `.venv/`), `__pycache__/`, и другие временные файлы
