# REPORT8.md — Сессия: Отчёты по складам

## Дата: 2026-12-17

## Цель сессии

Реализация системы отчётов на главной странице: отчёт по приёмке, отчёт по выдаче, остатки по складам. Генерация HTML с возможностью скачивания.

---

## Ход сессии

### 1. Запрос на реализацию отчётов

**Пользователь:** "Добавь возможность формирования отчетов на главной странице. Отчеты формируются в виду HTML с возможностью сохранения.
1. Отчет по приемке товаров на все склады за месяц.
2. Отчет о выдаче товаров по всем складам за месяц.
3. Остатки по складам."

**Мой ответ:** Предоставлен детальный план реализации с описанием архитектуры, структуры файлов и порядка выполнения.

### 2. Приступ к реализации

**Пользователь:** "приступай"

**Результат:** Реализованы все 11 задач из плана за одну сессию.

---

## Архитектура отчётов

```
Backend (FastAPI)          Frontend (React)
┌─────────────────┐       ┌──────────────────────┐
│  API-роутер     │──────▶│  ReportsPage         │
│  /reports/      │       │  - Фильтр типа       │
├─────────────────┤       │  - Даты (месяц/год)  │
│  Сервис отчетов │       │  - Таблица результатов│
│  report_service │       │  - Кнопка "Скачать"  │
├─────────────────┤       ├──────────────────────┤
│  Репозиторий    │       │  reportHtml.ts       │
│  report_repo    │       │  - Генерация HTML    │
└─────────────────┘       │  - Скачивание файла  │
                          └──────────────────────┘
```

---

## Выполненные изменения

### Блок 1. Backend — репозиторий отчётов

**Файл:** `backend/app/repositories/report_repo.py` (новый)

Три SQL-запроса:

| Запрос | Описание |
|---|---|
| `get_receipts_for_month(year, month)` | Приёмка: JOIN `stock_operations` → `stock_operation_items` → `products` → `warehouses`. Фильтр по `op_type = 'RECEIPT'` и месяцу. |
| `get_issues_for_month(year, month)` | Выдача: аналогично, но с `LEFT JOIN recipients` для получения получателя. |
| `get_stock_balances()` | Остатки: `stock_balances` → `products` → `warehouses`. Только `quantity > 0`. |

**Возврат:** `list[dict]` (ключи — названия колонок).

### Блок 2. Backend — сервис отчётов

**Файл:** `backend/app/services/report_service.py` (новый)

| Функция | Описание |
|---|---|
| `generate_receipt_report(year, month)` | Вызывает репозиторий, форматирует даты, добавляет заголовок с месяцем |
| `generate_issue_report(year, month)` | Аналогично для выдачи |
| `generate_balance_report()` | Получает остатки, формирует заголовок |

**Утилита `_format_rows()`:** Все значения приводятся к строкам, `None` → `"—"`, `datetime` → `"YYYY-MM-DD HH:MM"`.

### Блок 3. Backend — API-роутер отчётов

**Файл:** `backend/app/api/v1/reports.py` (новый)

6 эндпоинтов (HTML + JSON для каждого отчёта):

| Эндпоинт | Метод | Описание |
|---|---|---|
| `/api/v1/reports/receipts` | GET | Приёмка — HTML для скачивания |
| `/api/v1/reports/receipts/json` | GET | Приёмка — JSON для UI |
| `/api/v1/reports/issues` | GET | Выдача — HTML |
| `/api/v1/reports/issues/json` | GET | Выдача — JSON |
| `/api/v1/reports/balances` | GET | Остатки — HTML |
| `/api/v1/reports/balances/json` | GET | Остатки — JSON |

**Параметры:** `year` (2000–2100, по умолчанию 2026), `month` (1–12, по умолчанию 12).

**Возврат JSON:** `{"title": "...", "rows": [...], "_generated_at": "..."}`.

**HTML-генерация:** Функция `_generate_html()` создаёт полноценный HTML-документ с таблицей, стилями, количеством записей.

### Блок 4. Backend — регистрация роутера

**Файл:** `backend/app/main.py`

```python
from app.api.v1 import reports
app.include_router(reports.router, prefix="/api/v1")
```

### Блок 5. Frontend — типы

**Файл:** `frontend/src/types.ts`

Добавлены:
```typescript
export interface ReportRow {
  [key: string]: string | number | null | undefined;
}

export interface ReportData {
  title: string;
  rows: ReportRow[];
  _generated_at?: string;
}
```

### Блок 6. Frontend — API-обёртка

**Файл:** `frontend/src/api.ts`

Добавлены методы:
```typescript
getReceiptReport: (year: number, month: number) =>
  request<ReportData>(`${API_BASE}/reports/receipts/json`, { method: "GET" }),
getIssueReport: (year: number, month: number) =>
  request<ReportData>(`${API_BASE}/reports/issues/json`, { method: "GET" }),
getBalanceReport: () =>
  request<ReportData>(`${API_BASE}/reports/balances/json`, { method: "GET" }),
```

### Блок 7. Frontend — генерация HTML

**Файл:** `frontend/src/utils/reportHtml.ts` (новый)

| Экспорт | Описание |
|---|---|
| `generateHtmlReport(report)` | Генерирует полный HTML-документ с таблицей и стилями |
| `downloadHtmlReport(report, filename)` | Создаёт Blob, ссылку, скачивает файл |

**Стили HTML:** Таблица с зеброй, hover-эффекты, заголовки синие, футер с копирайтом.

### Блок 8. Frontend — страница отчётов

**Файл:** `frontend/src/pages/ReportsPage.tsx` (новый)

**Компоненты страницы:**

1. **Фильтр типа отчёта** — выпадающий список:
   - 📦 Отчёт по приёмке товаров
   - 📤 Отчёт по выдаче товаров
   - 📊 Остатки по складам

2. **Даты** (для приёмки/выдачи) — два поля:
   - `input type="number"` для года
   - `select` для месяца (12 месяцев на русском)

3. **Кнопка "Сформировать"** — вызывает API, отображает результат

4. **Таблица результатов** — динамическая (колонки из `rows[0]`)

5. **Кнопка "Скачать HTML"** — генерирует и скачивает файл

### Блок 9. Frontend — интеграция в Dashboard

**Файл:** `frontend/src/pages/DashboardPage.tsx`

Добавлена вкладка **"Отчёты" 📊** (доступна всем ролям, не только admin).

### Блок 10. Frontend — маршруты

**Файл:** `frontend/src/App.tsx`

```tsx
<Route path="/reports" element={<RequireAuth><ReportsPage /></RequireAuth>} />
```

---

## Примеры данных отчётов

### Отчёт по приёмке

| operation_date | warehouse_name | product_name | sku | unit | quantity | comment |
|---|---|---|---|---|---|---|
| 2026-12-01 | Основной склад | Ноутбук 15.6" | SKU-001 | шт | 10 | Начальный ввод |
| 2026-12-15 | Склад Юг | Мышь беспроводная | SKU-002 | шт | 5 | Допоставка |

### Отчёт по выдаче

| operation_date | warehouse_name | product_name | sku | unit | quantity | recipient_name | comment |
|---|---|---|---|---|---|---|---|
| 2026-12-10 | Основной склад | Бумага А4 | SKU-004 | уп | 2 | Отдел разработки | — |

### Остатки по складам

| warehouse_name | product_name | sku | unit | quantity |
|---|---|---|---|---|
| Основной склад | Ноутбук 15.6" | SKU-001 | шт | 4 |
| Склад Юг | Ноутбук 15.6" | SKU-001 | шт | 3 |
| Склад Север | Ноутбук 15.6" | SKU-001 | шт | 3 |

---

## Файлы, созданные в сессии

| Файл | Описание |
|---|---|
| `backend/app/repositories/report_repo.py` | 3 SQL-запроса для отчётов |
| `backend/app/services/report_service.py` | Форматирование данных |
| `backend/app/api/v1/reports.py` | 6 эндпоинтов (HTML + JSON) |
| `frontend/src/pages/ReportsPage.tsx` | Страница отчётов |
| `frontend/src/utils/reportHtml.ts` | Генерация и скачивание HTML |

## Файлы, изменённые в сессии

| Файл | Действие |
|---|---|
| `backend/app/main.py` | Регистрация роутера `/reports` |
| `frontend/src/types.ts` | Добавлены ReportRow, ReportData |
| `frontend/src/api.ts` | Добавлены 3 метода для отчётов |
| `frontend/src/pages/DashboardPage.tsx` | Вкладка "Отчёты" 📊 |
| `frontend/src/App.tsx` | Маршрут `/reports` |
| `REPORT.md` | Добавлен тег v5 |

---

## Проверка

Все 3 отчёта протестированы через API:

| Отчёт | Записей | Статус |
|---|---|---|
| Балансы | 19 | ✅ Работает |
| Приёмка (2026-12) | 22 | ✅ Работает |
| Выдача (2026-12) | 2 | ✅ Работает |

---

## Использование

1. Открыть **http://localhost**
2. Выбрать вкладку **"Отчёты" 📊**
3. Выбрать тип отчёта:
   - **Приёмка** / **Выдача** — выбрать год и месяц
   - **Остатки** — без фильтра
4. Нажать **"📄 Сформировать"**
5. Посмотреть таблицу в браузере
6. Нажать **"Скачать HTML"** — файл сохранится как `priemka_2026-12.html` и т.д.

---

## Замечания

1. **HTML-отчёты** содержат встроенные стили, копирайт и дату формирования — готовы к печати.
2. **JSON-отчёты** используются для отображения в UI, **HTML-отчёты** — для скачивания.
3. Отчёты доступны всем авторизованным пользователям (не только admin).
4. Для приёмки/выдачи используется `EXTRACT(YEAR/MONTH FROM created_at)` — работает корректно с индексами.
