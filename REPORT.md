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
