-- 001_init.sql — Инициальная схема базы данных Warehouse System

CREATE TABLE IF NOT EXISTS users (
    id            BIGSERIAL PRIMARY KEY,
    login         VARCHAR(64)  NOT NULL UNIQUE,
    password_hash TEXT         NOT NULL,
    full_name     VARCHAR(128) NOT NULL,
    role          VARCHAR(16)  NOT NULL CHECK (role IN ('admin', 'worker')),
    is_active     BOOLEAN      NOT NULL DEFAULT TRUE,
    created_at    TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS products (
    id          BIGSERIAL PRIMARY KEY,
    sku         VARCHAR(64)    NOT NULL UNIQUE,
    barcode     VARCHAR(64)    UNIQUE,
    name        VARCHAR(255)   NOT NULL,
    unit        VARCHAR(16)    NOT NULL DEFAULT 'шт',
    min_stock   INT            NOT NULL DEFAULT 0 CHECK (min_stock >= 0),
    is_archived BOOLEAN        NOT NULL DEFAULT FALSE,
    created_at  TIMESTAMPTZ    NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_products_barcode ON products (barcode) WHERE barcode IS NOT NULL;

CREATE TABLE IF NOT EXISTS recipients (
    id         BIGSERIAL PRIMARY KEY,
    name       VARCHAR(128) NOT NULL,
    department VARCHAR(128),
    is_active  BOOLEAN      NOT NULL DEFAULT TRUE
);

CREATE TABLE IF NOT EXISTS stock_balances (
    product_id BIGINT         PRIMARY KEY REFERENCES products (id) ON DELETE RESTRICT,
    quantity   INT            NOT NULL DEFAULT 0 CHECK (quantity >= 0),
    updated_at TIMESTAMPTZ    NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS stock_operations (
    id                   BIGSERIAL PRIMARY KEY,
    op_type              VARCHAR(16) NOT NULL CHECK (
        op_type IN ('RECEIPT', 'ISSUE', 'RETURN', 'WRITEOFF', 'ADJUSTMENT')
    ),
    user_id              BIGINT      NOT NULL REFERENCES users (id),
    recipient_id         BIGINT      REFERENCES recipients (id),
    comment              TEXT,
    is_cancelled         BOOLEAN     NOT NULL DEFAULT FALSE,
    cancelled_by_user_id BIGINT      REFERENCES users (id),
    cancelled_at         TIMESTAMPTZ,
    cancel_reason        TEXT,
    created_at           TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT chk_recipient_required CHECK (
        op_type NOT IN ('ISSUE', 'RETURN') OR recipient_id IS NOT NULL
    )
);

CREATE TABLE IF NOT EXISTS stock_operation_items (
    id           BIGSERIAL PRIMARY KEY,
    operation_id BIGINT         NOT NULL REFERENCES stock_operations (id) ON DELETE CASCADE,
    product_id   BIGINT         NOT NULL REFERENCES products (id),
    qty_delta    INT            NOT NULL CHECK (qty_delta <> 0),
    UNIQUE (operation_id, product_id)
);

CREATE INDEX IF NOT EXISTS idx_op_items_operation_id ON stock_operation_items (operation_id);
CREATE INDEX IF NOT EXISTS idx_op_items_product_id   ON stock_operation_items (product_id);
