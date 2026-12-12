# TODO_NEXT.md — Что нужно сделать для завершения Warehouse System

**Дата:** 2026-12-10
**Текущий статус:** ~15% (каркас + ядро)

---

## 🔴 Блок 1. REST API Backend (самый объёмный)

**Сейчас:** только `/health` в `main.py`.

**Нужно создать:**

### Зависимости и авторизация
| Путь | Назначение |
|---|---|
| `backend/app/api/deps.py` | `get_current_user`, `require_admin` (JWT + RBAC) |
| `backend/app/api/v1/auth.py` | POST `/login` — выдача JWT токена |

### Роутеры ресурсов
| Путь | Назначение |
|---|---|
| `backend/app/api/v1/products.py` | CRUD товаров (admin), поиск по штрихкоду |
| `backend/app/api/v1/recipients.py` | CRUD получателей (admin) |
| `backend/app/api/v1/operations.py` | Создание операций, сторнирование, журнал |

### Pydantic-схемы
| Путь | Назначение |
|---|---|
| `backend/app/schemas/auth.py` | LoginRequest, TokenResponse |
| `backend/app/schemas/product.py` | ProductCreate, ProductUpdate, ProductResponse |
| `backend/app/schemas/recipient.py` | RecipientCreate, RecipientUpdate, RecipientResponse |
| `backend/app/schemas/operation.py` | OperationCreate, OperationResponse, CancelRequest |

### Репозитории (чистый SQL)
| Путь | Назначение |
|---|---|
| `backend/app/repositories/user_repo.py` | SQL-запросы к users |
| `backend/app/repositories/product_repo.py` | SQL-запросы к products |
| `backend/app/repositories/recipient_repo.py` | SQL-запросы к recipients |
| `backend/app/repositories/operation_repo.py` | SQL-запросы к stock_operations + stock_operation_items |

**Сложность:** Высокая. 14 файлов, JWT/RBAC, 4 репозитория, 4 роутера, 4 схемы.

---

## 🔴 Блок 2. Интеграционные тесты

**Нужно создать:**

| Путь | Что тестировать |
|---|---|
| `backend/tests/conftest.py` | Фикстуры: пул БД, AsyncClient, тестовые пользователи |
| `backend/tests/test_operations.py` | Конкурентность, атомарность, сторнирование, RBAC |

**Ключевые тесты:**
1. Конкурентное списание последнего остатка (`asyncio.gather`) — один проходит, второй получает 400
2. Атомарность многострочного документа — если по одному товару не хватает, откатывается всё
3. Сторнирование (успешное и заблокированное при уже выданном товаре)
4. RBAC: worker получает 403 при попытке создать товар или отменить операцию

**Сложность:** Средняя. Требует `pytest-asyncio` + `httpx.AsyncClient`.

---

## 🔴 Блок 3. Frontend (все экраны)

**Сейчас:** заглушка `App.tsx` с проверкой `/health`.

**Нужно заменить на рабочие экраны:**

| Экран | Функциональность |
|---|---|
| **Вход** | Форма логин/пароль, сохранение JWT в localStorage |
| **Каталог товаров** | Таблица товаров, поиск по штрихкоду, CRUD (admin) |
| **Получатели** | Таблица получателей, CRUD (admin) |
| **Приёмка/Выдача** | Форма с выбором товаров, штрихкод-сканер, выбор получателя |
| **Журнал операций** | Таблица всех операций, сторнирование (admin) |
| **Пользователи** | CRUD пользователей (admin) |

**Стек:** React 18 + TypeScript + Tailwind CSS + Vite.

**Сложность:** Средняя. 6+ экранов с маршрутизацией и состоянием авторизации.

---

## 🟡 Блок 4. CI и обвязка

**Нужно создать:**

| Путь | Назначение |
|---|---|
| `.github/workflows/ci.yml` | Ruff check + ruff format + pytest с PostgreSQL 16 |
| `.pre-commit-config.yaml` | Автопроверка перед коммитом |
| `AGENTS.md` | Системная инструкция для AI-агентов |
| `.agents/agents/reviewer.md` | Агент-ревьюер кода |

**Сложность:** Низкая.

---

## Итоговая оценка

| Блок | Файлов | Статус | Приоритет |
|---|---|---|---|
| 1. REST API | ~14 файлов | ❌ Не начат | 🔴 Критический |
| 2. Тесты | 2 файла | ❌ Не начаты | 🔴 Критический |
| 3. Frontend | 6+ экранов | ❌ Не начат | 🔴 Критический |
| 4. CI/обвязка | 4 файла | ❌ Не начаты | 🟡 Средний |

---

## Рекомендация

**Начать с Блока 1 (REST API).** Это фундамент — без API невозможно запустить приложение, протестировать или показать фронтенд.

После Блока 1 → Блок 2 (тесты подтвердят корректность) → Блок 3 (фронтенд подключится к API) → Блок 4 (обвязка для CI).
