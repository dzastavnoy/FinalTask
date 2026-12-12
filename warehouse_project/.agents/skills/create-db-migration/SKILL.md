---
name: create-db-migration
description: Создание идемпотентной SQL-миграции и обновление демо-данных (seed)
---

# Навык: Создание миграции БД и обновление демо-данных

1. **Именование файла**: создай файл в `backend/migrations/` с порядковым префиксом, например `002_add_field.sql`.
2. **Идемпотентность DDL**: используй конструкции `CREATE TABLE IF NOT EXISTS`, `ALTER TABLE ... ADD COLUMN IF NOT EXISTS`, `CREATE INDEX IF NOT EXISTS`, чтобы повторный запуск `migrate.py` был безопасным.
3. **Ограничения целостности**: дублируй критические правила на уровне БД через `CHECK`, `NOT NULL`, `UNIQUE` и `FOREIGN KEY ... ON DELETE RESTRICT`.
4. **Обновление сидов (`backend/app/db/seed.py`)**: если добавлена обязательная колонка или справочник, обнови `seed.py`, сохраняя идемпотентность через `INSERT ... ON CONFLICT DO NOTHING`.
5. **Проверка**: перезапусти стеки `docker compose down -v && docker compose up --build` и убедись, что приложение стартует без ошибок и загружает демо-данные.
