# REPORT6.md — Работа с агентом (Warehouse System)

## Описание работы с агентом

### Цель агента

Агент предназначен для автоматизированного исправления ошибок и тестирования складского веб-приложения Warehouse System (FastAPI + React + PostgreSQL).

### Сценарий работы

1. **Получение задачи** — пользователю передаются замечания к проекту (ошибки авторизации, HTTP 401 при валидном токене, проблемы с состоянием React).

2. **Анализ кода** — агент изучает структуру проекта, находит проблемные файлы:
   - `backend/app/api/deps.py` — JWT токены
   - `frontend/src/AuthContext.tsx` — состояние авторизации
   - `backend/app/api/v1/operations.py` — создание операций

3. **Исправление ошибок** — агент вносит изменения:
   - JWT `sub` как строка (совместимость с PyJWT)
   - Обновление `token` состояния в React после входа
   - Нормализация items через Pydantic модели

4. **Тестирование** — агент запускает Docker Compose и проверяет:
   - Вход под администратором и сотрудником
   - Доступ к каталогу товаров
   - Создание операций (ISSUE, RETURN)
   - Проверка на дублирование

5. **Фиксация результатов** — создание тега `v1`, написание отчёта.

### Используемые инструменты

- **Docker Compose** — сборка и запуск всего стека
- **Python urllib** — HTTP-запросы к API (альтернатива curl на Windows)
- **Git** — контроль версий, теги, commit

### Команды для работы с агентом

```bash
# Запуск проекта
cd warehouse_project
docker compose up --build

# Проверка API
curl -X POST http://localhost:80/api/v1/auth \
  -H "Content-Type: application/json" \
  -d '{"login":"admin","password":"admin123"}'

# Просмотр тегов
git tag -l

# Логи бэкенда
docker logs warehouse_backend
```

### Демо-доступ

| Роль | Логин | Пароль |
|------|-------|--------|
| admin | admin | admin123 |
| worker | worker | worker123 |

### Структура исправлений

| Файл | Изменение |
|------|-----------|
| `backend/app/api/deps.py` | JWT `sub` как строка, `int()` при декодировании |
| `frontend/src/AuthContext.tsx` | `setToken()` после входа |
| `backend/app/api/v1/operations.py` | Pydantic `OperationItemIn` вместо dict |

## Ссылка на тег

**Тег v1:** `git tag v1` — исправленная версия с рабочим JWT и состоянием авторизации
