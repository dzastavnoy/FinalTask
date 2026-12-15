-- 002_add_client_operation_id.sql — Идентификатор клиента для идемпотентности операций

ALTER TABLE stock_operations
    ADD COLUMN IF NOT EXISTS client_operation_id VARCHAR(64);

CREATE UNIQUE INDEX IF NOT EXISTS uq_client_operation_id
    ON stock_operations (client_operation_id)
    WHERE client_operation_id IS NOT NULL;
