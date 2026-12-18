-- 003_add_warehouses.sql — Склады и операции перемещения

-- 1. Таблица складов
CREATE TABLE IF NOT EXISTS warehouses (
    id         BIGSERIAL PRIMARY KEY,
    name       VARCHAR(128) NOT NULL UNIQUE,
    is_active  BOOLEAN      NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

-- 2. Создаём склады по умолчанию
INSERT INTO warehouses (name) VALUES
    ('Основной склад'),
    ('Склад Юг'),
    ('Склад Север')
ON CONFLICT (name) DO NOTHING;

-- 3. Добавляем warehouse_id в stock_balances
ALTER TABLE stock_balances ADD COLUMN IF NOT EXISTS warehouse_id BIGINT REFERENCES warehouses (id);

-- 4. Переносим текущие остатки на склад по умолчанию (id = 1)
UPDATE stock_balances SET warehouse_id = 1 WHERE warehouse_id IS NULL;

-- 5. Делаем warehouse_id NOT NULL
ALTER TABLE stock_balances ALTER COLUMN warehouse_id SET NOT NULL;

-- 6. Добавляем warehouse_id в stock_operation_items
ALTER TABLE stock_operation_items ADD COLUMN IF NOT EXISTS warehouse_id BIGINT REFERENCES warehouses (id);

-- 7. Добавляем source_warehouse_id и target_warehouse_id в stock_operations
ALTER TABLE stock_operations
    ADD COLUMN IF NOT EXISTS source_warehouse_id BIGINT REFERENCES warehouses (id),
    ADD COLUMN IF NOT EXISTS target_warehouse_id BIGINT REFERENCES warehouses (id);

-- 8. Обновляем composite PK для stock_balances
-- Удаляем старый PK и добавляем новый
ALTER TABLE stock_balances DROP CONSTRAINT IF EXISTS stock_balances_pkey;
ALTER TABLE stock_balances ADD PRIMARY KEY (product_id, warehouse_id);

-- 9. Обновляем UNIQUE constraint для stock_operation_items
ALTER TABLE stock_operation_items DROP CONSTRAINT IF EXISTS stock_operation_items_operation_id_product_id_key;
ALTER TABLE stock_operation_items ADD UNIQUE (operation_id, product_id, warehouse_id);

-- 10. Обновляем CHECK constraint для op_type — добавляем TRANSFER
-- Для этого создаём новую таблицу с обновлённым CHECK
CREATE TABLE IF NOT EXISTS stock_operations_tmp (
    id                   BIGSERIAL PRIMARY KEY,
    op_type              VARCHAR(16) NOT NULL CHECK (
        op_type IN ('RECEIPT', 'ISSUE', 'RETURN', 'WRITEOFF', 'ADJUSTMENT', 'TRANSFER')
    ),
    user_id              BIGINT      NOT NULL REFERENCES users (id),
    recipient_id         BIGINT      REFERENCES recipients (id),
    source_warehouse_id  BIGINT      REFERENCES warehouses (id),
    target_warehouse_id  BIGINT      REFERENCES warehouses (id),
    comment              TEXT,
    is_cancelled         BOOLEAN     NOT NULL DEFAULT FALSE,
    cancelled_by_user_id BIGINT      REFERENCES users (id),
    cancelled_at         TIMESTAMPTZ,
    cancel_reason        TEXT,
    created_at           TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    client_operation_id  VARCHAR(64),

    CONSTRAINT chk_recipient_required CHECK (
        op_type NOT IN ('ISSUE', 'RETURN') OR recipient_id IS NOT NULL
    )
);

-- Переносим данные (используем COALESCE для старых колонок)
INSERT INTO stock_operations_tmp (
    id, op_type, user_id, recipient_id, comment,
    is_cancelled, cancelled_by_user_id, cancelled_at, cancel_reason, created_at,
    source_warehouse_id, target_warehouse_id, client_operation_id
)
SELECT id, op_type, user_id, recipient_id, comment,
       is_cancelled, cancelled_by_user_id, cancelled_at, cancel_reason, created_at,
       source_warehouse_id, target_warehouse_id, client_operation_id
FROM stock_operations;

-- Удаляем старую таблицу и переименовываем новую
DROP TABLE stock_operations CASCADE;
ALTER TABLE stock_operations_tmp RENAME TO stock_operations;

-- Восстанавливаем sequence BIGSERIAL на максимальный id
SELECT setval(pg_get_serial_sequence('stock_operations', 'id'), COALESCE((SELECT MAX(id) FROM stock_operations), 0));

-- Восстанавливаем FK для stock_operation_items
ALTER TABLE stock_operation_items
    ADD CONSTRAINT stock_operation_items_operation_id_fkey
    FOREIGN KEY (operation_id) REFERENCES stock_operations (id) ON DELETE CASCADE;

-- Индексы
CREATE INDEX IF NOT EXISTS idx_op_items_operation_id ON stock_operation_items (operation_id);
CREATE INDEX IF NOT EXISTS idx_op_items_product_id   ON stock_operation_items (product_id);
CREATE INDEX IF NOT EXISTS idx_op_items_warehouse_id ON stock_operation_items (warehouse_id);
CREATE INDEX IF NOT EXISTS idx_balances_product_id   ON stock_balances (product_id);
CREATE INDEX IF NOT EXISTS idx_balances_warehouse_id ON stock_balances (warehouse_id);

CREATE UNIQUE INDEX IF NOT EXISTS uq_client_operation_id
    ON stock_operations (client_operation_id)
    WHERE client_operation_id IS NOT NULL;
