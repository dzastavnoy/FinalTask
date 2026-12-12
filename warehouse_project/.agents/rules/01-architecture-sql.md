---
description: Архитектура слоёв и правила работы с PostgreSQL через Psycopg 3
alwaysApply: true
---

# Правила архитектуры и работы с БД

1. **Запрет ORM**: используй исключительно `psycopg` (Psycopg 3) с `AsyncConnectionPool` и `dict_row`. Не импортируй SQLAlchemy или другие ORM.
2. **Параметризация SQL**: передавай все параметры в `cur.execute(query, params)` только через плейсхолдеры `%s`. Использование f-строк при сборке SQL-запросов строго запрещено.
3. **Чистота слоёв**:
   - В `app/api/` запрещены прямые вызовы `conn.cursor()` и SQL-текст.
   - В `app/repositories/` запрещено вызывать `conn.commit()` или `conn.rollback()` — границами транзакций управляет только `app/services/`.
4. **Типы данных для количества**: для всех количественных полей (`quantity`, `qty_delta`, `min_stock`) в Python используй `decimal.Decimal`, а в PostgreSQL — `NUMERIC(12, 3)`. Не используй `float`.
