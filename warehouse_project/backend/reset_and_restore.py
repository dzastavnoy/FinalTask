"""Полный сброс и восстановление БД."""
import os
import asyncio
import psycopg
from psycopg import sql

if os.name == "nt":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

def main():
    # Подключаемся к default database для DROP/CREATE
    conn = psycopg.connect(
        "postgresql://warehouse_user:warehouse_secret@localhost:5432/postgres",
        autocommit=True,
    )
    cur = conn.cursor()
    
    # Закрываем все другие соединения
    cur.execute("""
        SELECT pg_terminate_backend(pid) 
        FROM pg_stat_activity 
        WHERE datname = 'warehouse' AND pid <> pg_backend_pid()
    """)
    
    # Drop и recreate database
    cur.execute("DROP DATABASE IF EXISTS warehouse")
    cur.execute("CREATE DATABASE warehouse")
    conn.close()
    print("[OK] Database recreated")
    
    # Подключаемся к новой БД
    conn = psycopg.connect(
        "postgresql://warehouse_user:warehouse_secret@localhost:5432/warehouse",
        autocommit=True,
    )
    
    # Применяем миграции синхронно
    from app.db.migrate import apply_migrations
    from psycopg_pool import ConnectionPool
    
    # Используем sync cursor для миграций
    cur = conn.cursor()
    
    # Читаем и выполняем миграции вручную
    import pathlib
    migrations_dir = pathlib.Path(__file__).parent / "migrations"
    for migration_file in sorted(migrations_dir.glob("*.sql")):
        sql_text = migration_file.read_text(encoding="utf-8")
        cur.execute(sql_text)
        print(f"[OK] Applied {migration_file.name}")
    print("[OK] All migrations applied")
    
    # Seed demo data
    from app.db.seed import seed_demo_data
    
    # Создаём транзакцию для сиду
    conn.execute("BEGIN")
    try:
        # Для seed нужен async, но мы можем выполнить основные INSERT синхронно
        cur = conn.cursor()
        
        # 1. Склады
        cur.execute("""
            INSERT INTO warehouses (name) VALUES 
                ('Основной склад'), ('Склад Юг'), ('Склад Север')
            ON CONFLICT (name) DO NOTHING
        """)
        
        # 2. Пользователи
        from app.core.security import hash_password
        cur.execute("""
            INSERT INTO users (login, password_hash, full_name, role) VALUES
                ('admin', %s, 'Администратор Склада', 'admin'),
                ('worker', %s, 'Иванов И.И. (Кладовщик)', 'worker')
            ON CONFLICT (login) DO NOTHING
        """, (hash_password("admin123"), hash_password("worker123")))
        
        # 3. Получатели
        cur.execute("SELECT COUNT(*) FROM recipients")
        if (cur.fetchone())[0] == 0:
            cur.executemany(
                "INSERT INTO recipients (name, department) VALUES (%s, %s)",
                [
                    ("Отдел разработки", "IT"),
                    ("Сборочный цех №1", "Производство"),
                    ("Хозяйственная служба", "АХО"),
                ],
            )
        
        # 4. Товары
        demo_products = [
            ("SKU-001", "4600000000014", "Ноутбук рабочий 15.6\"", "шт", 10, 10),
            ("SKU-002", "4600000000021", "Мышь беспроводная оптическая", "шт", 5, 25),
            ("SKU-003", "4600000000038", "Кабель патч-корд Cat6 3м", "шт", 15, 50),
            ("SKU-004", "4600000000045", "Бумага офисная А4 (500 л.)", "уп", 10, 40),
            ("SKU-005", "4600000000052", "Перчатки нитриловые (пара)", "пар", 20, 100),
            ("SKU-006", "4600000000069", "Термоэтикетка 58x40 (рулон)", "шт", 5, 12),
        ]
        
        product_ids = []
        for sku, barcode, name, unit, min_stock, init_qty in demo_products:
            cur.execute("""
                INSERT INTO products (sku, barcode, name, unit, min_stock)
                VALUES (%s, %s, %s, %s, %s)
                ON CONFLICT (sku) DO NOTHING
                RETURNING id
            """, (sku, barcode, name, unit, min_stock))
            row = cur.fetchone()
            if row:
                product_ids.append(row[0])
        
        # 5. Начальный приходный документ
        if product_ids:
            cur.execute("SELECT id FROM users WHERE login = 'admin'")
            admin_id = cur.fetchone()[0]
            
            cur.execute("""
                INSERT INTO stock_operations (op_type, user_id, comment)
                VALUES ('RECEIPT', %s, 'Начальный ввод демо-остатков')
                RETURNING id
            """, (admin_id,))
            op_id = cur.fetchone()[0]
            
            # Получаем ID складов
            cur.execute("SELECT id FROM warehouses ORDER BY id")
            warehouse_ids = [r[0] for r in cur.fetchall()]
            
            # Распределяем остатки по складам (целые числа)
            for product_id in product_ids:
                # Находим quantity для этого товара
                qty = demo_products[product_id - 1][5]  # init_qty
                base_qty = qty // len(warehouse_ids)
                remainder = qty - base_qty * len(warehouse_ids)
                
                for idx, wh_id in enumerate(warehouse_ids):
                    qty_per_wh = base_qty + (1 if idx < remainder else 0)
                    cur.execute("""
                        INSERT INTO stock_balances (product_id, warehouse_id, quantity)
                        VALUES (%s, %s, %s)
                        ON CONFLICT (product_id, warehouse_id) DO UPDATE
                        SET quantity = stock_balances.quantity + EXCLUDED.quantity
                    """, (product_id, wh_id, qty_per_wh))
                    cur.execute("""
                        INSERT INTO stock_operation_items (operation_id, product_id, warehouse_id, qty_delta)
                        VALUES (%s, %s, %s, %s)
                    """, (op_id, product_id, wh_id, qty_per_wh))
        
        conn.execute("COMMIT")
        print("[OK] Demo data loaded")
        
    except Exception:
        conn.execute("ROLLBACK")
        raise
    
    # Verify
    print("\n=== warehouses ===")
    for r in conn.execute("SELECT id, name FROM warehouses ORDER BY id"):
        print(r)
    
    print("\n=== products with balances ===")
    for r in conn.execute("""
        SELECT p.id, p.name, w.name as warehouse, sb.quantity 
        FROM stock_balances sb 
        JOIN products p ON p.id = sb.product_id 
        JOIN warehouses w ON w.id = sb.warehouse_id 
        ORDER BY p.id, w.id
    """):
        print(r)
    
    conn.close()
    print("\n[OK] Done")

if __name__ == "__main__":
    main()
